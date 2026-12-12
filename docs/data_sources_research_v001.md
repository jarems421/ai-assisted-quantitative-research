# Data sources research V001: what can support real point-in-time research

**2026-12-12. RESEARCH AND PLANNING ONLY. No subscription, purchase, download or
acquisition is performed by this repository.** Opened pages and observed responses
are labelled `VERIFIED_LIVE`; provider documentation is `VERIFIED_DOCS`; anything
else is `UNCONFIRMED`. Prices are re-check before spending.

The machine-readable form of this note is `src/research/lab_v1/sources.py`. The
catalogue there names a host, licence, clocks, coverage, capability and evidence
state for every route. The ingestion adapters are in `src/research/lab_v1/ingest.py`.

## 1. The short answer

No free route supplies a survivorship-bias-free daily price panel with delisting
returns. A defensible cross-sectional return pilot therefore needs one paid or
institutional price source. The cheapest credible combination found here is:

| Layer | Route | Cost | Why |
| --- | --- | --- | --- |
| Prices, actions, delistings | Sharadar Bundle (or Tiingo/EODHD) | US$69/month or US$499/year | Listed and delisted US names, splits and dividends, as-reported fundamentals |
| As-filed facts and filing times | SEC EDGAR APIs and Financial Statement Data Sets | Free, no key | Per-fact `filed` date, accession number, restatements as separate facts |
| Macro controls | FRED/ALFRED (key) or the original statistical agency | Free | Vintage selection with `realtime_start` |
| Best scientific route if available | CRSP + Compustat PIT through WRDS | Institutional | Delisting returns and true point-in-time fundamentals |

Sharadar does not supply a delisting return. Without CRSP `DLRET`, a panel with
Sharadar delistings is `RETROSPECTIVE`, not `LIVE_PILOT`. That is a real limit,
not a bookkeeping detail (Shumway 1997).

## 2. Free official sources

### 2.1 SEC EDGAR APIs

- Access: free, no key (`VERIFIED_DOCS`, https://www.sec.gov/search-filings/edgar-application-programming-interfaces).
  A descriptive `User-Agent` with a contact is required; a generic agent gets
  HTTP 403 (`VERIFIED_DOCS`, https://www.sec.gov/about/developer-resources).
  Limit: 10 requests per second across all machines.
- `submissions/CIK##########.json`: name, former names, exchanges, current
  tickers, recent filings with `filingDate` and `acceptanceDateTime`.
- `companyconcept/CIK…/{taxonomy}/{tag}.json` and `companyfacts/CIK….json`:
  every XBRL fact with `end`, `val`, `accn`, `fy`, `fp`, `form` and `filed`.
  Restatements appear as a later fact, not as an overwrite (`VERIFIED_LIVE`
  on 2026-12-12: the same 2008-09-27 value appears from a 10-K filed
  2009-10-27 and a 10-K/A filed 2010-01-25).
- `frames/`: **one last-filed fact per entity and period**. Do not use it for
  point-in-time work (`VERIFIED_DOCS`).
- Coverage: XBRL from 2009. No prices, returns, splits, dividends, delisting
  returns, security master, or historical ticker map. CIK is the only identifier.
- Licence: US government work; the SEC site policy governs automated access.
- What it supports: as-filed fundamentals and filing metadata. It cannot support
  a return panel alone.

### 2.2 SEC Financial Statement Data Sets

- Quarterly ZIPs from 2009 to the present, described as numeric data from the
  face statements of XBRL filings (`VERIFIED_DOCS`,
  https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets).
- `sub.txt` carries `adsh`, `cik`, `form`, `period`, `filed` and `accepted`.
  `num.txt` carries `adsh`, `tag`, `ddate`, `qtrs`, `uom` and `value`. The
  acceptance timestamp is the public clock. A quarterly archive is a population
  of filings, not a single as-of snapshot of all companies.
- Limit: face statements only, taxonomy tags vary by filer, no normalised line
  items, no prices or delistings.
- What it supports: a cross-sectional as-filed fundamental vintage layer from
  2009, joined to a separate price and identity source.

### 2.3 FRED and ALFRED

- Access: free key (`VERIFIED_DOCS`, https://fred.stlouisfed.org/docs/api/fred/v2/api_key.html).
- `realtime_start` / `realtime_end` and `vintage_dates` select what was published
  on a date (`VERIFIED_DOCS`, https://fred.stlouisfed.org/docs/api/fred/realtime_period.html).
  `fred/series/vintagedates` lists revision dates.
- Important licence limit: the 2024 terms prohibit storing, caching or archiving
  FRED content, or incorporating it into a database (`VERIFIED_DOCS`,
  https://fred.stlouisfed.org/news/2024/06/weve-updated-our-terms-of-use-action-requested).
  A retained macro panel should come from the original publisher (BLS, BEA, ONS)
  or from a licence that permits storage.
- What it supports: macro controls and an honest vintage demonstration. Not a
  security-level panel.

### 2.4 Nasdaq Trader symbol directory

- Free `nasdaqlisted.txt` and `otherlisted.txt`, refreshed through the day
  (`VERIFIED_LIVE`, footer `File Creation Time` read on 2026-12-12).
- Current listings only. No history, no delisted symbols, no prices, no
  identifiers. Personal and non-commercial use; redistribution needs consent
  (`VERIFIED_DOCS`, https://www.nasdaqtrader.com/Trader.aspx?id=CopyDisclaimMain).
- What it supports: a current listing cross-check. It cannot define a historical
  universe.

### 2.5 UK official sources

- Companies House API: free key, 600 requests per 5 minutes, filing history with
  dates and document metadata (`VERIFIED_DOCS`,
  https://developer.company-information.service.gov.uk/developer-guidelines).
  Free daily/monthly XBRL accounts products and a live-company snapshot exist.
- FCA National Storage Mechanism: documents from 2008, but **no API and no
  permitted direct programmatic access** (`VERIFIED_DOCS`,
  https://data.fca.org.uk/artefacts/PUBLISHING_HUB_FAQs_v0.1.pdf).
- Neither supplies prices, returns, corporate actions or delisting returns. UK
  return research needs a licensed price source.

## 3. Prices and identity

| Source | Access and price | Coverage | Delistings | PIT clocks | Main limit |
| --- | --- | --- | --- | --- | --- |
| Sharadar Bundle | Personal, US$69/month or US$499/year | US stocks and funds, listed and delisted, Dec 1997 onward | Yes, with reason; no delisting return | As-reported ARQ/ARY/ART indexed to filing date | Personal licence; no UK; delisting return absent |
| Tiingo | Free 50 req/hour, 500 symbols/month; Power US$30/month; Commercial US$50/month | 30+ years US EOD; fundamentals with `asReported=true` | Yes | As-reported fundamentals; adjusted prices recomputed | Redistribution is a separate US$250–500/month licence |
| EODHD | Free 20 calls/day; EOD US$19.99/month; All-in-One US$99.99/month | US from the 1970s; 26,000+ delisted US tickers from 2000 | Yes | Filing dates, no documented as-reported vintage | No as-reported vintages; commercial use needs a higher plan |
| Polygon (Massive) | Free 5 calls/min and 2 years; US$29–199/month | US only, tick history from 2004 | Yes via `active=false` | Adjusted aggregates | No as-reported fundamentals |
| Norgate Platinum | US$630/year, Windows updater, no API | US/AU/CA, delisted, index constituents, 1990 | Yes | Current fundamentals only | No point-in-time fundamentals; no Linux |
| CRSP via WRDS | Institutional; no public price | 32,000+ active and inactive US securities from 1925 | Yes, with `DLRET` | Survivor-bias-free record, monthly re-release | Institutional access only; no fundamentals |
| Compustat PIT via WRDS | Institutional | 1980-02 to present, quarterly update | Via CRSP link | True point-in-time snapshots | Institutional only; quarterly lag |
| LSEG Datastream | Institutional; no public price | Global, 120 years | Yes | Point-in-time content advertised | 10m data-point monthly academic cap; licence restricts bulk |
| Bloomberg | Terminal or Data License; no public price | Global | Yes | As-reported and restated data | Terminal export restrictions; Data License needed for storage |
| Alpha Vantage | Free 25 calls/day; US$49.99–249.99/month | US and global daily | No documented delisted coverage | Adjusted series recomputed | Not a PIT panel |
| Stooq | Free bulk, personal only | US/UK/JP/HK/PL/HU | Unknown | None documented | A CSV request on 2026-12-12 returned a JavaScript challenge; do not bypass |
| Yahoo chart | No official API; terms forbid automated collection and redistribution | Global | Partial, undocumented | Adjusted close recomputed | Not a lawful retained dataset |

## 4. Corporate actions, revisions and identity

- Splits and dividends are separate events. A split-only adjustment does not
  produce a total return. The PIT builder derives split adjustments from
  `corporate_actions` and, for `TOTAL_RETURN`, needs a `distributions` table.
- A revised fundamental is a new vintage with its own publication time. A
  feature built "today" from a latest-only table is not point-in-time, even when
  each row carries a period end.
- A ticker is not an identity. A security master needs `valid_from` and
  `valid_to` windows. CIK is stable but maps to a filer, not always to one
  tradable security. CRSP PERMNO and Sharadar's ticker table are better.
- A panel that stops when an entity stops trading, without a delisting return,
  overstates returns. The `DELISTING_COVERAGE` gate refuses it.

## 5. Ranking for a first genuine campaign

1. **Sharadar + SEC + a declared retrospective label.** Lowest cost for prices,
   actions, delisted names and as-reported fundamentals. Accept no delisting
   return: run `RETROSPECTIVE_PILOT`, not `LIVE_PILOT`.
2. **Tiingo Power + SEC.** Similar, with a documented `asReported` flag and a
   better identifier (`permaTicker`), at a higher price for redistribution.
3. **CRSP + Compustat PIT through WRDS.** The strongest scientific route if the
   owner has an institutional seat. It supplies delisting returns and true
   vintages.
4. **Free-only.** SEC plus Companies House plus FRED can support a documentary
   or fundamental study and pipeline development. It cannot support a
   survivorship-free return conclusion. Say so in the report.

## 6. Owner decisions that implementation cannot make

- Who is the licensee: a person or an institution. Sharadar direct and Norgate
  sell personal licences.
- Whether extracted rows may be retained after the project, and for how long.
- Whether derived output may be published. A personal licence forbids
  redistribution of rows.
- Whether the first campaign is US-only or includes the UK, which needs a paid
  UK price source.
- Which spend ceiling is approved. The repository records the decision; it does
  not buy.
- Whether an institutional CRSP/WRDS seat exists and permits an undergraduate
  or supervised account.

## 7. Claim-to-evidence table

| Claim | Source | State |
| --- | --- | --- |
| SEC APIs need no key | https://www.sec.gov/search-filings/edgar-application-programming-interfaces | VERIFIED_DOCS |
| SEC limits automated access to 10 req/s and requires a declared agent | https://www.sec.gov/about/developer-resources | VERIFIED_DOCS |
| SEC facts carry accession, form and `filed`; restatements are separate | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/AccountsPayableCurrent.json | VERIFIED_LIVE |
| SEC `frames` returns the last-filed fact | https://www.sec.gov/search-filings/edgar-application-programming-interfaces | VERIFIED_DOCS |
| SEC Financial Statement Data Sets start in 2009 | https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets | VERIFIED_DOCS |
| FRED requires a key and exposes ALFRED vintages | https://fred.stlouisfed.org/docs/api/fred/realtime_period.html | VERIFIED_DOCS |
| FRED terms bar caching and archiving | https://fred.stlouisfed.org/news/2024/06/weve-updated-our-terms-of-use-action-requested | VERIFIED_DOCS |
| Nasdaq free files are current-listing only | https://www.nasdaqtrader.com/Trader.aspx?id=SymbolDirDefs | VERIFIED_DOCS |
| Stooq CSV was challenged on 2026-12-12 | A single request returned a JavaScript challenge | VERIFIED_LIVE |
| Yahoo has no official finance API and forbids redistribution | https://developer.yahoo.com/api/ | VERIFIED_DOCS |
| Sharadar covers delisted US names from Dec 1997 | https://sharadar.com/docs/stocks | VERIFIED_DOCS |
| Sharadar ARQ/ARY/ART is filing-date point-in-time | https://sharadar.com/docs/faqs | VERIFIED_DOCS |
| Sharadar direct plans are personal use | https://sharadar.com/prices | VERIFIED_DOCS |
| Tiingo fundamentals include delisted tickers and `asReported` | https://www.tiingo.com/products/fundamental-data-api | VERIFIED_DOCS |
| EODHD lists 26,000+ delisted US tickers from 2000 | https://eodhd.com/llms-full.txt | VERIFIED_DOCS |
| Polygon delisted tickers are reachable with `active=false` | https://polygon.io/docs/stocks/getting-started | VERIFIED_DOCS |
| Norgate has no API and current-only fundamentals | https://norgatedata.com/ | VERIFIED_DOCS |
| CRSP covers active and inactive US securities with delisting data | https://www.crsp.org/research/crsp-us-stock-databases-2025-layout | VERIFIED_DOCS |
| Compustat PIT spans 1980-02 to 2026-11, quarterly | https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/sp-global-market-intelligence | VERIFIED_DOCS |
| LSEG academic Datastream has a 10m point monthly cap | https://libanswers.citystgeorges.ac.uk/faq/281947 | VERIFIED_DOCS |
| Companies House API is free, 600 requests per 5 minutes | https://developer.company-information.service.gov.uk/developer-guidelines | VERIFIED_DOCS |
| FCA NSM permits no direct programmatic access | https://data.fca.org.uk/artefacts/PUBLISHING_HUB_FAQs_v0.1.pdf | VERIFIED_DOCS |

## 8. Not verified

- No primary price for CRSP, Compustat PIT, LSEG or Bloomberg was obtained; all
  are quote-only. A reported Bloomberg seat price is `UNCONFIRMED`.
- EODHD and Polygon's absence of an as-reported vintage dimension is inferred
  from their documentation, not from a vendor refusal.
- The Stooq challenge was observed once. No attempt was made to solve or bypass it.
- Sharadar's direct API rate limits are not published.
- LSEG field-level point-in-time behaviour was not checked.

## 9. Consequences for this repository

- `sources.py` marks Stooq and Yahoo as unavailable/excluded so no adapter can
  call them by accident.
- `acquire.py` refuses a stopped source, a non-allowlisted host, a redirect and
  a contactless request. It stores the exact bytes and a receipt.
- `ingest.py` refuses to derive a price panel from a source with no delisting
  evidence for a `LIVE_PILOT` claim; that refusal belongs to eligibility.
- The default synthetic fixtures remain synthetic. Nothing in this note
  authorises a purchase, a live call or a market claim.
