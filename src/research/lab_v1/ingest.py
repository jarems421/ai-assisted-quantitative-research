"""Turn one retained acquisition body into declared tables.

An adapter is a pure function from bytes plus declared options to tables. It
never fetches, never repairs and never guesses a missing clock. It refuses a body
whose source does not match the adapter, a duplicate key with two values, a
non-finite number and a date it cannot parse.

The derivation receipt binds the acquisition receipt, its SHA-256, the adapter
version, the options, every output table and its SHA-256, the row counts, the
refusals and the limits. ``verify`` re-derives every table from the retained
bytes and refuses a changed output.

The adapters here are deliberately few:

* SEC companyconcept facts to as-filed fundamental vintages;
* SEC Financial Statement Data Sets to as-filed fundamental vintages;
* SEC submissions to filing metadata;
* Alpha Vantage daily prices to prices, splits and distributions;
* FRED or ALFRED observations to a macro feature table.

A vendor file under an owner licence does not need an adapter: it enters the PIT
builder as the documented CSV inputs in ``docs/data_access_v002.md``.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json, write_once

from . import LabError, need

SCHEMA = "DATA_DERIVATION_RECEIPT_V001"
MAX_TABLE_ROWS = 5_000_000

ADAPTERS = {
    "SEC_COMPANYCONCEPT_FUNDAMENTALS": {
        "source": "SEC_EDGAR_API", "version": "001",
        "required": ("entity", "unit"), "optional": ("tag", "taxonomy", "forms"),
        "tables": ("fundamentals",),
        "about": "One XBRL concept's facts, each with its filing date as a vintage.",
    },
    "SEC_FSDS_FUNDAMENTALS": {
        "source": "SEC_FINANCIAL_STATEMENT_DATASETS", "version": "001",
        "required": ("tag", "unit", "qtrs"), "optional": ("forms", "cik", "coreg"),
        "tables": ("fundamentals", "filings"),
        "about": "One quarterly as-filed archive, one tag and one unit.",
    },
    "SEC_SUBMISSIONS_FILINGS": {
        "source": "SEC_EDGAR_API", "version": "001",
        "required": ("entity",), "optional": ("forms",),
        "tables": ("filings",),
        "about": "Recent filings with filing and acceptance timestamps.",
    },
    "ALPHA_VANTAGE_DAILY": {
        "source": "ALPHA_VANTAGE", "version": "001",
        "required": ("symbol", "retrieved_at"), "optional": ("entity",),
        "tables": ("prices", "corporate_actions", "distributions", "security_master"),
        "about": "Raw close, split coefficient and cash dividend per trading day.",
    },
    "FRED_SERIES": {
        "source": "FRED_ALFRED", "version": "001",
        "required": ("series_id",), "optional": ("entity", "publication_lag_days"),
        "tables": ("features",),
        "about": "One macro series with a declared publication lag or ALFRED realtime.",
    },
}

_FIELDS = {"schema", "adapter", "adapter_version", "source_id", "receipt",
           "input", "options", "tables", "facts", "refusals", "limitations",
           "note", "created_at_utc", "authorises"}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _iso_date(value, where):
    text = str(value or "").strip()
    if not text:
        raise LabError(f"{where}: empty date")
    for pattern in ("%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(text[:10] if pattern == "%Y-%m-%d" else text[:8],
                                     pattern).date().isoformat()
        except ValueError:
            pass
    raise LabError(f"{where}: unparsable date")


def _accepted_date(value, filed):
    """Parse an SEC acceptance stamp to a date. Fall back to ``filed``."""
    text = str(value or "").strip()
    if not text:
        return _iso_date(filed, "FILED")
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        return _iso_date(text, "ACCEPTED")
    if len(text) >= 8 and text[:8].isdigit():
        return _iso_date(text[:8], "ACCEPTED")
    return _iso_date(filed, "FILED")


def _next_day(value):
    """Move a date-only public clock one day forward.

    A filing or release dated D may have become public at any time on D. A
    decision dated D cannot safely use it, so the conservative public date is
    D+1. The original date stays in the source table where it is available.
    """
    return (date.fromisoformat(value) + timedelta(days=1)).isoformat()


def _number(value, where):
    if isinstance(value, str):
        value = value.strip().replace(",", "")
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise LabError(f"{where}: not numeric") from error
    need(math.isfinite(number), f"{where}: non-finite")
    return number


def _decode(name, raw):
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise LabError(f"INGEST_DECODE:{name}")


def _tsv(text):
    reader = csv.DictReader(io.StringIO(text), delimiter="\t",
                            quoting=csv.QUOTE_NONE)
    need(reader.fieldnames, "INGEST_TSV_HEADER")
    return reader.fieldnames, list(reader)


def _table(header, rows):
    need(len(header) == len(set(header)), "INGEST_DUPLICATE_COLUMN")
    for row in rows:
        need(len(row) == len(header), "INGEST_ROW_WIDTH")
    return {"header": list(header), "rows": rows}


def _csv_bytes(table):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(table["header"])
    writer.writerows(table["rows"])
    return buffer.getvalue().encode("utf-8")


def _clean_options(adapter, options):
    meta = ADAPTERS[adapter]
    need(isinstance(options, dict), "INGEST_OPTIONS")
    unknown = sorted(set(options) - set(meta["required"]) - set(meta["optional"]))
    need(not unknown, f"INGEST_OPTION_UNKNOWN:{unknown}")
    missing = [key for key in meta["required"] if key not in options]
    need(not missing, f"INGEST_OPTION_MISSING:{missing}")
    clean = dict(options)
    if "entity" in clean:
        need(isinstance(clean["entity"], str) and clean["entity"].strip(),
             "INGEST_ENTITY")
        clean["entity"] = clean["entity"].strip()[:80]
    if "forms" in clean:
        need(isinstance(clean["forms"], list) and clean["forms"],
             "INGEST_FORMS")
        clean["forms"] = [str(item).strip().upper() for item in clean["forms"]]
    if "publication_lag_days" in clean:
        need(type(clean["publication_lag_days"]) is int
             and 0 <= clean["publication_lag_days"] <= 30, "INGEST_LAG")
    return clean


# ---------------------------------------------------------------------------
# SEC companyconcept
# ---------------------------------------------------------------------------
def _sec_companyconcept(body, options, receipt):
    try:
        value = json.loads(_decode("companyconcept", body))
    except json.JSONDecodeError as error:
        raise LabError("INGEST_JSON") from error
    need(isinstance(value, dict) and isinstance(value.get("units"), dict),
         "INGEST_SEC_CONCEPT")
    unit = options["unit"]
    need(unit in value["units"], f"INGEST_SEC_UNIT:{unit}")
    response_cik = str(value.get("cik") or "").strip()
    need(response_cik.isdigit(), "INGEST_SEC_CIK")
    canonical = f"CIK{response_cik.zfill(10)}"
    entity = str(options["entity"]).strip()
    need(entity in (canonical, response_cik.zfill(10), response_cik),
         f"INGEST_SEC_ENTITY:{entity}:{canonical}")
    entity = canonical
    response_tag = str(value.get("tag") or "").strip()
    response_taxonomy = str(value.get("taxonomy") or "").strip()
    tag = str(options.get("tag") or response_tag).strip()
    taxonomy = str(options.get("taxonomy") or response_taxonomy).strip()
    need(isinstance(tag, str) and tag, "INGEST_SEC_TAG")
    need(isinstance(taxonomy, str) and taxonomy, "INGEST_SEC_TAXONOMY")
    need(not response_tag or tag == response_tag, "INGEST_SEC_TAG_MISMATCH")
    need(not response_taxonomy or taxonomy == response_taxonomy,
         "INGEST_SEC_TAXONOMY_MISMATCH")
    forms = set(options.get("forms") or [])
    refusals, rows, seen = [], [], {}
    for fact in value["units"][unit]:
        need(isinstance(fact, dict), "INGEST_SEC_FACT")
        if forms and str(fact.get("form") or "").upper() not in forms:
            continue
        if not fact.get("end") or not fact.get("filed"):
            refusals.append({"code": "SEC_FACT_WITHOUT_CLOCK", "count": 1})
            continue
        try:
            period_end = _iso_date(fact["end"], "SEC_END")
            published = _next_day(_iso_date(fact["filed"], "SEC_FILED"))
            number = _number(fact.get("val"), "SEC_VALUE")
        except LabError:
            refusals.append({"code": "SEC_FACT_MALFORMED", "count": 1})
            continue
        key = (period_end, published)
        row = [entity, period_end, published,
               str(fact.get("accn") or f"{taxonomy}:{tag}:{published}")[:80],
               f"{number:.12g}"]
        if key in seen:
            if seen[key][-1] == row[-1]:
                refusals.append({"code": "SEC_FACT_DUPLICATE", "count": 1})
                continue
            refusals.append({"code": "SEC_AMBIGUOUS_VINTAGE", "count": 1})
            continue
        seen[key] = row
        rows.append(row)
    rows.sort(key=lambda row: (row[1], row[2]))
    need(rows, "INGEST_NO_ROWS")
    periods = {row[1] for row in rows}
    restated = sum(1 for period in periods
                   if sum(1 for row in rows if row[1] == period) > 1)
    return {"tables": {"fundamentals": _table(
                ["entity", "period_end", "published_at", "vintage", "value"], rows)},
            "facts": {"entity": entity, "cik": response_cik, "taxonomy": taxonomy,
                      "tag": tag, "unit": unit,
                      "facts_read": len(value["units"][unit]), "rows": len(rows),
                      "periods": len(periods), "restated_periods": restated,
                      "published_clock": "NEXT_DAY_AFTER_FILED",
                      "first_published": min(row[2] for row in rows),
                      "last_published": max(row[2] for row in rows)},
            "refusals": refusals,
            "limitations": [
                "Only facts present in this concept response are available.",
                "The filing date is date-only; the public clock is moved to the next day to avoid same-day look-ahead.",
                "A current taxonomy response may omit a value removed by a later amendment.",
            ]}


# ---------------------------------------------------------------------------
# SEC Financial Statement Data Sets
# ---------------------------------------------------------------------------
def _zip_member(archive, name):
    for member in archive.namelist():
        if Path(member).name.lower() == name:
            need(not member.startswith("/") and ".." not in member,
                 "INGEST_ZIP_PATH")
            return member
    raise LabError(f"INGEST_ZIP_MEMBER:{name}")


def _sec_fsds(body, options, receipt):
    try:
        archive = zipfile.ZipFile(io.BytesIO(body))
    except zipfile.BadZipFile as error:
        raise LabError("INGEST_ZIP") from error
    with archive:
        need(len(archive.namelist()) <= 64, "INGEST_ZIP_MEMBERS")
        sub_header, subs = _tsv(_decode("sub", archive.read(_zip_member(archive, "sub.txt"))))
        num_header, nums = _tsv(_decode("num", archive.read(_zip_member(archive, "num.txt"))))
    need({"adsh", "cik", "form", "period", "filed", "accepted"} <= set(sub_header),
         "INGEST_FSDS_SUB_COLUMNS")
    need({"adsh", "tag", "ddate", "qtrs", "uom", "value"} <= set(num_header),
         "INGEST_FSDS_NUM_COLUMNS")
    qtrs = options["qtrs"]
    need(type(qtrs) is int and qtrs in (0, 1, 4), "INGEST_FSDS_QTRS")
    coreg = str(options.get("coreg") or "").strip()
    forms = set(options.get("forms") or ["10-K", "10-Q", "10-K/A", "10-Q/A"])
    ciks = {str(item).zfill(10) for item in options.get("cik") or []}
    filings = {}
    for row in subs:
        adsh = str(row.get("adsh") or "").strip()
        if not adsh or str(row.get("form") or "").strip().upper() not in forms:
            continue
        cik = str(row.get("cik") or "").strip()
        if not cik.isdigit():
            continue
        if ciks and cik.zfill(10) not in ciks:
            continue
        filings[adsh] = {
            "entity": f"CIK{cik.zfill(10)}", "cik": cik,
            "form": str(row.get("form") or "").strip()[:24],
            "period": _safe_date(row.get("period")),
            "filed": _safe_date(row.get("filed")),
            "accepted": _accepted_date(row.get("accepted"), row.get("filed")),
            "name": str(row.get("name") or "").strip()[:120],
        }
    need(filings, "INGEST_FSDS_NO_FILINGS")
    tag, unit = options["tag"], options["unit"]
    refusals, rows, seen = [], [], {}
    for row in nums:
        if str(row.get("tag") or "").strip() != tag:
            continue
        if str(row.get("uom") or "").strip() != unit:
            continue
        if str(row.get("coreg") or "").strip() != coreg:
            continue
        try:
            row_qtrs = int(str(row.get("qtrs") or "").strip())
        except ValueError:
            refusals.append({"code": "FSDS_ROW_QTRS", "count": 1})
            continue
        if row_qtrs != qtrs:
            continue
        adsh = str(row.get("adsh") or "").strip()
        filing = filings.get(adsh)
        if filing is None or not str(row.get("value") or "").strip():
            continue
        try:
            period_end = _iso_date(row.get("ddate"), "FSDS_DDATE")
            number = _number(row.get("value"), "FSDS_VALUE")
        except LabError:
            refusals.append({"code": "FSDS_ROW_MALFORMED", "count": 1})
            continue
        published = _next_day(filing["accepted"] or filing["filed"])
        key = (filing["entity"], period_end, published)
        out = [filing["entity"], period_end, published, adsh[:80], f"{number:.12g}"]
        if key in seen:
            if seen[key][-1] == out[-1]:
                refusals.append({"code": "FSDS_DUPLICATE", "count": 1})
                continue
            refusals.append({"code": "FSDS_AMBIGUOUS_VINTAGE", "count": 1})
            continue
        seen[key] = out
        rows.append(out)
    rows.sort(key=lambda row: (row[1], row[0], row[2]))
    need(rows, "INGEST_NO_ROWS")
    filing_rows = [[value["entity"], adsh, value["form"], value["period"] or "",
                    value["filed"] or "", value["accepted"] or ""]
                   for adsh, value in sorted(filings.items())]
    return {"tables": {
                "fundamentals": _table(
                    ["entity", "period_end", "published_at", "vintage", "value"], rows),
                "filings": _table(
                    ["entity", "accession", "form", "period_end", "filed",
                     "accepted"], filing_rows)},
            "facts": {"tag": tag, "unit": unit, "qtrs": qtrs, "coreg": coreg,
                      "filings_in_scope": len(filings), "rows": len(rows),
                      "published_clock": "NEXT_DAY_AFTER_ACCEPTANCE",
                      "periods": len({row[1] for row in rows}),
                      "entities": len({row[0] for row in rows}),
                      "restated_periods": sum(
                          1 for entity_period in {(row[0], row[1]) for row in rows}
                          if sum(1 for row in rows
                                 if (row[0], row[1]) == entity_period) > 1)},
            "refusals": refusals,
            "limitations": [
                "Face statements only; notes and segment detail are a separate product.",
                "A quarterly archive holds only the filings filed in that quarter.",
                "Tags vary by filer; the SEC does not normalise line items.",
                "The acceptance date is date-only; the public clock is moved to the next day to avoid same-day look-ahead.",
                "Only the declared qtrs and coreg rows are used; a consolidated annual flow is not mixed with a quarterly flow.",
            ]}


def _safe_date(value):
    try:
        return _iso_date(value, "DATE")
    except LabError:
        return None


# ---------------------------------------------------------------------------
# SEC submissions
# ---------------------------------------------------------------------------
def _sec_submissions(body, options, receipt):
    try:
        value = json.loads(_decode("submissions", body))
    except json.JSONDecodeError as error:
        raise LabError("INGEST_JSON") from error
    need(isinstance(value, dict) and isinstance(value.get("filings"), dict),
         "INGEST_SEC_SUBMISSIONS")
    recent = value["filings"].get("recent") or {}
    need(isinstance(recent, dict) and isinstance(recent.get("accessionNumber"), list),
         "INGEST_SEC_RECENT")
    keys = ("accessionNumber", "filingDate", "acceptanceDateTime", "form",
            "reportDate", "primaryDocument")
    lengths = {key: len(recent[key]) for key in keys if isinstance(recent.get(key), list)}
    need(len(set(lengths.values())) == 1, "INGEST_SEC_RECENT_COLUMNS")
    response_cik = str(value.get("cik") or "").strip()
    need(response_cik.isdigit(), "INGEST_SEC_CIK")
    canonical = f"CIK{response_cik.zfill(10)}"
    entity = str(options["entity"]).strip()
    need(entity in (canonical, response_cik.zfill(10), response_cik),
         f"INGEST_SEC_ENTITY:{entity}:{canonical}")
    entity = canonical
    forms = set(options.get("forms") or [])
    refusals, rows, seen = [], [], set()
    for index in range(next(iter(lengths.values()), 0)):
        row = {key: recent.get(key, [""] * index + [""])[index] for key in keys}
        form = str(row["form"] or "").upper()
        if forms and form not in forms:
            continue
        accession = str(row["accessionNumber"] or "").strip()
        if not accession or accession in seen:
            refusals.append({"code": "SUBMISSION_DUPLICATE_OR_EMPTY", "count": 1})
            continue
        seen.add(accession)
        filed = _safe_date(row["filingDate"])
        accepted = str(row["acceptanceDateTime"] or "").strip()[:40]
        if filed is None:
            refusals.append({"code": "SUBMISSION_WITHOUT_FILING_DATE", "count": 1})
            continue
        rows.append([entity, accession[:40], form[:24], filed, accepted,
                     _safe_date(row["reportDate"]) or ""])
    rows.sort(key=lambda item: (item[3], item[1]))
    need(rows, "INGEST_NO_ROWS")
    facts = {"entity": entity, "cik": value.get("cik"), "name": value.get("name"),
             "tickers": value.get("tickers") or [], "exchanges": value.get("exchanges") or [],
             "former_names": value.get("formerNames") or [], "rows": len(rows),
             "files_not_fetched": len(value["filings"].get("files") or [])}
    return {"tables": {"filings": _table(
                ["entity", "accession", "form", "filing_date",
                 "acceptance_datetime", "period_end"], rows)},
            "facts": facts, "refusals": refusals,
            "limitations": [
                "The recent block is a bounded window; older filings are in linked files that this body did not include.",
                "Tickers and exchanges are current metadata, not a historical identity map.",
                "A filing date is not a market availability time for every fact in the filing.",
            ]}


# ---------------------------------------------------------------------------
# Alpha Vantage
# ---------------------------------------------------------------------------
def _alpha_vantage(body, options, receipt):
    try:
        value = json.loads(_decode("alpha", body))
    except json.JSONDecodeError as error:
        raise LabError("INGEST_JSON") from error
    need(isinstance(value, dict), "INGEST_ALPHA_OBJECT")
    for key in ("Error Message", "Note", "Information"):
        if key in value:
            raise LabError(f"INGEST_ALPHA_REFUSED:{key}")
    series = value.get("Time Series (Daily)")
    need(isinstance(series, dict) and series, "INGEST_ALPHA_SERIES")
    symbol = str(options["symbol"]).strip().upper()
    entity = str(options.get("entity") or symbol).strip()[:80]
    ingested = _iso_date(options["retrieved_at"], "ALPHA_RETRIEVED_AT")
    prices, actions, dividends, refusals = [], [], [], []
    seen = set()
    for when, row in series.items():
        if not isinstance(row, dict):
            refusals.append({"code": "ALPHA_ROW_NOT_OBJECT", "count": 1})
            continue
        try:
            day = _iso_date(when, "ALPHA_DATE")
            close = _number(row.get("4. close"), "ALPHA_CLOSE")
            adjusted = _number(row.get("5. adjusted close"), "ALPHA_ADJUSTED")
            volume = _number(row.get("6. volume"), "ALPHA_VOLUME")
            split = _number(row.get("8. split coefficient") or 1.0, "ALPHA_SPLIT")
            dividend = _number(row.get("7. dividend amount") or 0.0, "ALPHA_DIVIDEND")
        except LabError:
            refusals.append({"code": "ALPHA_ROW_MALFORMED", "count": 1})
            continue
        if day in seen:
            refusals.append({"code": "ALPHA_DUPLICATE_DATE", "count": 1})
            continue
        seen.add(day)
        if close <= 0 or adjusted <= 0:
            refusals.append({"code": "ALPHA_NONPOSITIVE_PRICE", "count": 1})
            continue
        prices.append([day, entity, symbol, f"{close:.10g}", f"{adjusted:.10g}",
                       day, max(day, ingested), f"{volume:.10g}"])
        if split and split > 0 and split != 1.0:
            actions.append([entity, day, f"{split:.12g}"])
        if dividend and dividend > 0:
            dividends.append([entity, day, f"{dividend:.12g}"])
    need(prices, "INGEST_NO_ROWS")
    prices.sort(key=lambda item: item[0])
    actions.sort(key=lambda item: item[1])
    dividends.sort(key=lambda item: item[1])
    first, last = prices[0][0], prices[-1][0]
    master = [[entity, symbol, symbol, first, ""]]
    return {"tables": {
                "prices": _table(["date", "entity", "sec_id", "price",
                                  "price_adjusted", "available_at", "ingested_at",
                                  "volume"], prices),
                "corporate_actions": _table(["entity", "ex_date", "split_ratio"], actions),
                "distributions": _table(["entity", "ex_date", "distribution"], dividends),
                "security_master": _table(["entity", "sec_id", "symbol",
                                           "valid_from", "valid_to"], master)},
            "facts": {"symbol": symbol, "rows": len(prices), "start": first, "end": last,
                      "splits": len(actions), "dividends": len(dividends),
                      "meta": value.get("Meta Data") or {}},
            "refusals": refusals,
            "limitations": [
                "The adjusted close is recomputed for later actions; it is not a historical view.",
                "The raw close is used as price; splits and cash dividends are separate tables.",
                "A ticker is used as identity with one open window; no historical ticker or merger map.",
                "No delisting date or delisting return is supplied.",
                "Every row is marked ingested on the retrieval date, so the decision clock must be AVAILABLE_AT.",
            ]}


# ---------------------------------------------------------------------------
# FRED / ALFRED
# ---------------------------------------------------------------------------
def _fred(body, options, receipt):
    text = _decode("fred", body).strip()
    observations = []
    if text.startswith("{"):
        try:
            value = json.loads(text)
        except json.JSONDecodeError as error:
            raise LabError("INGEST_JSON") from error
        need(isinstance(value, dict), "INGEST_FRED_OBJECT")
        if "error_message" in value:
            raise LabError("INGEST_FRED_REFUSED:" + str(value["error_message"])[:120])
        observations = value.get("observations") or []
    else:
        header, rows = None, []
        reader = csv.DictReader(io.StringIO(text))
        need(reader.fieldnames and {"observation_date", "value"} <= set(reader.fieldnames),
             "INGEST_FRED_CSV_COLUMNS")
        observations = [{"date": row["observation_date"], "value": row["value"],
                         "realtime_start": row.get("realtime_start")}
                        for row in reader]
    need(isinstance(observations, list) and observations, "INGEST_FRED_OBSERVATIONS")
    lag = int(options.get("publication_lag_days", 1))
    entity = str(options.get("entity") or "MACRO")[:80]
    series_id = options["series_id"]
    rows, refusals, seen = [], [], set()
    for item in observations:
        need(isinstance(item, dict), "INGEST_FRED_OBSERVATION")
        raw = str(item.get("value") or "").strip()
        if raw in ("", "."):
            continue
        try:
            day = _iso_date(item.get("date"), "FRED_DATE")
            number = _number(raw, "FRED_VALUE")
        except LabError:
            refusals.append({"code": "FRED_ROW_MALFORMED", "count": 1})
            continue
        realtime = str(item.get("realtime_start") or "").strip()
        if realtime:
            available = _next_day(_iso_date(realtime, "FRED_REALTIME"))
        else:
            available = (date.fromisoformat(day) + timedelta(days=lag)).isoformat()
        if day in seen:
            refusals.append({"code": "FRED_DUPLICATE_DATE", "count": 1})
            continue
        seen.add(day)
        rows.append([day, entity, series_id, f"{number:.12g}", available])
    rows.sort(key=lambda item: item[0])
    need(rows, "INGEST_NO_ROWS")
    return {"tables": {"features": _table(
                ["date", "entity", "series", "value", "available_at"], rows)},
            "facts": {"series_id": series_id, "entity": entity, "rows": len(rows),
                      "publication_lag_days": lag, "clock_adjustment_days": 1,
                      "vintage_clock": bool(any(item.get("realtime_start")
                                                for item in observations))},
            "refusals": refusals,
            "limitations": [
                "Without an ALFRED realtime parameter the values are latest-vintage, not point-in-time.",
                "FRED terms restrict caching and archiving; the retained body needs an owner decision.",
                "The publication lag is a declared assumption when no realtime date is present.",
                "A realtime date is moved to the next day to avoid same-day look-ahead.",
            ]}


_FUNCTIONS = {
    "SEC_COMPANYCONCEPT_FUNDAMENTALS": _sec_companyconcept,
    "SEC_FSDS_FUNDAMENTALS": _sec_fsds,
    "SEC_SUBMISSIONS_FILINGS": _sec_submissions,
    "ALPHA_VANTAGE_DAILY": _alpha_vantage,
    "FRED_SERIES": _fred,
}


def _render(receipt_path, adapter, options):
    """Return the tables and facts without writing anything."""
    from . import acquire as A
    need(adapter in ADAPTERS, f"INGEST_ADAPTER:{adapter}")
    meta = ADAPTERS[adapter]
    receipt_path = Path(receipt_path)
    checked = A.verify(receipt_path)
    receipt = read_json(receipt_path)
    need(receipt.get("source_id") == meta["source"],
         f"INGEST_SOURCE_MISMATCH:{receipt.get('source_id')}!={meta['source']}")
    clean = _clean_options(adapter, options or {})
    body = Path(checked["path"]).read_bytes()
    need(hashlib.sha256(body).hexdigest() == receipt["sha256"], "INGEST_INPUT_HASH")
    result = _FUNCTIONS[adapter](body, clean, receipt)
    unknown = sorted(set(result["tables"]) - set(meta["tables"]))
    need(not unknown, f"INGEST_TABLE_UNDECLARED:{unknown}")
    for name, table in result["tables"].items():
        need(len(table["rows"]) <= MAX_TABLE_ROWS, f"INGEST_TABLE_LARGE:{name}")
    return {"receipt_path": receipt_path, "receipt": receipt, "checked": checked,
            "options": clean, "result": result}


def derive(receipt_path, adapter, out_dir, *, options=None):
    """Write the declared tables and one create-once derivation receipt."""
    rendered = _render(receipt_path, adapter, options)
    result, receipt = rendered["result"], rendered["receipt"]
    out_dir = Path(out_dir)
    tables_dir = out_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)
    tables = {}
    for name, table in sorted(result["tables"].items()):
        raw = _csv_bytes(table)
        path = tables_dir / f"{name}.csv"
        write_once(path, raw)
        tables[name] = {"path": f"tables/{name}.csv",
                        "sha256": hashlib.sha256(raw).hexdigest(),
                        "rows": len(table["rows"]), "columns": list(table["header"])}
    receipt_path = Path(receipt_path)
    receipt_raw = receipt_path.read_bytes()
    manifest = {
        "schema": SCHEMA, "adapter": adapter,
        "adapter_version": ADAPTERS[adapter]["version"],
        "source_id": receipt["source_id"],
        "receipt": {"path": str(receipt_path.resolve()),
                    "sha256": hashlib.sha256(receipt_raw).hexdigest()},
        "input": {"sha256": receipt["sha256"], "bytes": receipt["bytes"]},
        "options": rendered["options"], "tables": tables,
        "facts": result["facts"], "refusals": result["refusals"],
        "limitations": list(receipt.get("limitations") or []) + list(result["limitations"]),
        "note": "Derived deterministically from the retained body. No fetch, repair or guess.",
        "created_at_utc": _now(), "authorises": [],
    }
    path = out_dir / "derivation.json"
    write_once(path, (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
    verify(path)
    return manifest, path


def verify(manifest_path):
    """Re-derive from the retained body and refuse any changed table."""
    manifest_path = Path(manifest_path)
    manifest = read_json(manifest_path)
    need(isinstance(manifest, dict) and manifest.get("schema") == SCHEMA,
         "DERIVATION_SCHEMA")
    need(set(manifest) == _FIELDS, "DERIVATION_FIELDS")
    adapter = manifest.get("adapter")
    need(adapter in ADAPTERS, "DERIVATION_ADAPTER")
    need(manifest.get("adapter_version") == ADAPTERS[adapter]["version"],
         "DERIVATION_VERSION")
    rendered = _render(Path(manifest["receipt"]["path"]), adapter, manifest.get("options"))
    need(hashlib.sha256(Path(manifest["receipt"]["path"]).read_bytes()).hexdigest()
         == manifest["receipt"]["sha256"], "DERIVATION_RECEIPT_CHANGED")
    need(rendered["result"]["facts"] == manifest.get("facts"), "DERIVATION_FACTS_CHANGED")
    for name, stored in sorted((manifest.get("tables") or {}).items()):
        need(name in rendered["result"]["tables"], f"DERIVATION_TABLE_REMOVED:{name}")
        on_disk = (manifest_path.parent / stored["path"]).read_bytes()
        need(hashlib.sha256(on_disk).hexdigest() == stored["sha256"],
             f"DERIVATION_TABLE_CHANGED:{name}")
        raw = _csv_bytes(rendered["result"]["tables"][name])
        need(hashlib.sha256(raw).hexdigest() == stored["sha256"],
             f"DERIVATION_TABLE_CHANGED:{name}")
    return {"status": "VERIFIED", "adapter": adapter, "source_id": manifest["source_id"],
            "tables": sorted(manifest["tables"]), "rows": sum(
                int(item["rows"]) for item in manifest["tables"].values()),
            "input_sha256": manifest["input"]["sha256"], "authorises": []}


def table_path(manifest_path, name):
    """Resolve one declared table by name. Read-only."""
    manifest = read_json(Path(manifest_path))
    need(name in (manifest.get("tables") or {}), f"DERIVATION_TABLE:{name}")
    return Path(manifest_path).parent / manifest["tables"][name]["path"]


def schemas():
    return {"schema": "DATA_INGEST_ADAPTERS_V001",
            "adapters": [{"adapter": key, **{field: list(value) if isinstance(value, tuple)
                                             else value
                                             for field, value in meta.items()}}
                         for key, meta in sorted(ADAPTERS.items())],
            "authorises": []}
