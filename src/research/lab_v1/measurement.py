"""Measurement plan V002 and its deterministic feasibility probe.

A plan is a claim about what could be measured. The probe does not fetch a
source, call a model or certify access. It checks the declared plan against the
declared catalogue and dataset columns, and returns one observed row per check.

``PASS`` means the declaration is internally consistent with the supplied
evidence. ``FAIL`` names a defect. ``NOT_COMPUTED`` means the evidence was not
supplied; it is never a pass.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from . import LabError, need

SCHEMA = "MEASUREMENT_PLAN_V002"
CLOCKS = ("OBSERVATION", "AVAILABILITY", "INGESTION", "TARGET_REALISATION")
STATES = ("VERIFIED_ACCESSIBLE", "DECLARED_ACCESSIBLE", "UNKNOWN", "STOPPED")
STATUSES = ("PASS", "FAIL", "NOT_COMPUTED")
COMPARATORS = ("<", "<=", ">", ">=")


def _text(value, where, limit=1200):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value) <= limit, f"{where}_TOO_LONG")
    return value.strip()


def _hash(value, where):
    need(isinstance(value, str) and len(value) == 64
         and all(character in "0123456789abcdef" for character in value),
         f"{where}_SHA256")
    return value


def _number(value, where, *, positive=False):
    need(type(value) in (int, float) and value == value and abs(value) != float("inf"),
         f"{where}_NUMBER")
    if positive:
        need(value > 0, f"{where}_POSITIVE")
    return value


def canonical_source(value):
    """One spelling for a source route: no scheme, no leading www, no slash.

    The forms ``https://www.example.com/data/`` and ``example.com/data`` are one
    route. A query and a fragment are retained because they can select a
    different extract.
    """
    text = _text(value, "SOURCE", 2000).strip().lower()
    if "://" in text:
        parts = urlsplit(text)
        host = (parts.hostname or "").lower()
        path = parts.path
        query = f"?{parts.query}" if parts.query else ""
        return host.removeprefix("www.") + path.rstrip("/") + query
    text = text.split("#", 1)[0]
    host, _, rest = text.partition("/")
    return host.removeprefix("www.") + ("/" + rest.rstrip("/") if rest else "")


def validate_plan(plan):
    """Strict shape check for ``MEASUREMENT_PLAN_V002``. Returns the plan."""
    need(isinstance(plan, dict), "MEASUREMENT_PLAN_OBJECT")
    required = {"predictor", "outcome", "population", "join", "sample", "falsifier",
                "mde", "competing_explanations", "cheapest_weakening", "source_bindings"}
    missing = sorted(required - set(plan))
    need(not missing, f"MEASUREMENT_PLAN_MISSING:{missing}")
    extra = sorted(set(plan) - required)
    need(not extra, f"MEASUREMENT_PLAN_FIELDS:{extra}")

    predictor = plan["predictor"]
    need(isinstance(predictor, dict), "MEASUREMENT_PREDICTOR")
    for key in ("name", "definition", "unit", "source_fields", "decision_clock"):
        need(key in predictor, f"MEASUREMENT_PREDICTOR_{key.upper()}")
    _text(predictor.get("name"), "MEASUREMENT_PREDICTOR_NAME")
    _text(predictor.get("definition"), "MEASUREMENT_PREDICTOR_DEFINITION")
    _text(predictor.get("unit"), "MEASUREMENT_PREDICTOR_UNIT", 80)
    need(isinstance(predictor.get("source_fields"), list) and predictor["source_fields"],
         "MEASUREMENT_PREDICTOR_FIELDS")
    need(all(isinstance(field, str) and field for field in predictor["source_fields"]),
         "MEASUREMENT_PREDICTOR_FIELD")
    need(predictor.get("decision_clock") in CLOCKS, "MEASUREMENT_DECISION_CLOCK")

    outcome = plan["outcome"]
    need(isinstance(outcome, dict), "MEASUREMENT_OUTCOME")
    for key in ("name", "definition", "horizon_periods", "realisation_clock"):
        need(key in outcome, f"MEASUREMENT_OUTCOME_{key.upper()}")
    _text(outcome.get("name"), "MEASUREMENT_OUTCOME_NAME")
    _text(outcome.get("definition"), "MEASUREMENT_OUTCOME_DEFINITION")
    need(type(outcome.get("horizon_periods")) is int and outcome["horizon_periods"] >= 1,
         "MEASUREMENT_HORIZON")
    need(outcome.get("realisation_clock") in CLOCKS, "MEASUREMENT_REALISATION_CLOCK")

    population = plan["population"]
    need(isinstance(population, dict), "MEASUREMENT_POPULATION")
    for key in ("description", "universe_rule", "survivorship_treatment"):
        _text(population.get(key), f"MEASUREMENT_POPULATION_{key.upper()}", 1000)

    join = plan["join"]
    need(isinstance(join, dict), "MEASUREMENT_JOIN")
    need(isinstance(join.get("keys"), list) and join["keys"], "MEASUREMENT_JOIN_KEYS")
    need(type(join.get("max_lag_periods")) is int and join["max_lag_periods"] >= 0,
         "MEASUREMENT_JOIN_LAG")

    sample = plan["sample"]
    need(isinstance(sample, dict), "MEASUREMENT_SAMPLE")
    for key in ("expected_n", "history_start", "min_periods"):
        need(key in sample, f"MEASUREMENT_SAMPLE_{key.upper()}")
    need(type(sample.get("expected_n")) is int, "MEASUREMENT_EXPECTED_N")
    need(type(sample.get("min_periods")) is int and sample["min_periods"] >= 1,
         "MEASUREMENT_MIN_PERIODS")
    need(isinstance(sample.get("history_start"), str) and sample["history_start"],
         "MEASUREMENT_HISTORY_START")

    falsifier = plan["falsifier"]
    need(isinstance(falsifier, dict), "MEASUREMENT_FALSIFIER")
    for key in ("stage", "metric", "comparator", "threshold"):
        need(key in falsifier, f"MEASUREMENT_FALSIFIER_{key.upper()}")
    _text(falsifier.get("stage"), "MEASUREMENT_FALSIFIER_STAGE", 80)
    _text(falsifier.get("metric"), "MEASUREMENT_FALSIFIER_METRIC", 120)
    need(falsifier.get("comparator") in COMPARATORS, "MEASUREMENT_FALSIFIER_COMPARATOR")
    _number(falsifier.get("threshold"), "MEASUREMENT_FALSIFIER_THRESHOLD")

    mde = plan["mde"]
    need(isinstance(mde, dict), "MEASUREMENT_MDE")
    for key in ("metric", "value", "basis"):
        need(key in mde, f"MEASUREMENT_MDE_{key.upper()}")
    _text(mde.get("metric"), "MEASUREMENT_MDE_METRIC", 120)
    _number(mde.get("value"), "MEASUREMENT_MDE_VALUE", positive=True)
    _text(mde.get("basis"), "MEASUREMENT_MDE_BASIS")

    explanations = plan["competing_explanations"]
    need(isinstance(explanations, list) and explanations, "MEASUREMENT_EXPLANATIONS")
    need(all(isinstance(item, str) and item.strip() for item in explanations),
         "MEASUREMENT_EXPLANATION_TEXT")
    _text(plan["cheapest_weakening"], "MEASUREMENT_WEAKENING")

    bindings = plan["source_bindings"]
    need(isinstance(bindings, list) and bindings, "MEASUREMENT_SOURCE_BINDING")
    for index, binding in enumerate(bindings):
        need(isinstance(binding, dict), f"MEASUREMENT_BINDING_{index}_OBJECT")
        need(set(binding) == {"source_id", "state", "evidence_sha256", "fields"},
             f"MEASUREMENT_BINDING_{index}_FIELDS")
        _text(binding.get("source_id"), f"MEASUREMENT_BINDING_{index}_SOURCE", 2000)
        need(binding.get("state") in STATES, f"MEASUREMENT_BINDING_{index}_STATE")
        _hash(binding.get("evidence_sha256"), f"MEASUREMENT_BINDING_{index}_EVIDENCE")
        need(isinstance(binding.get("fields"), list) and binding["fields"],
             f"MEASUREMENT_BINDING_{index}_FIELDS")
        need(all(isinstance(field, str) and field for field in binding["fields"]),
             f"MEASUREMENT_BINDING_{index}_FIELD")
    return plan


def _row(check, status, observed, *, limit=None, detail=""):
    need(status in STATUSES, "MEASUREMENT_ROW_STATUS")
    return {"check": check, "status": status, "observed": observed,
            "limit": limit, "detail": detail}


def _falsifier_looser(falsifier, gate):
    """True when the declared falsifier would accept more than the gate."""
    need(isinstance(gate, dict) and gate.get("comparator") in COMPARATORS,
         "MEASUREMENT_GATE")
    left, right = falsifier["comparator"], gate["comparator"]
    value, bound = falsifier["threshold"], gate["threshold"]
    if left in ("<", "<=") and right in ("<", "<="):
        return value > bound
    if left in (">", ">=") and right in (">", ">="):
        return value < bound
    return True


def probe(plan, *, catalogue=None, dataset_columns=None, executed_gate=None,
          field_units=None):
    """Run every deterministic check and return one observed row per check.

    ``catalogue`` maps a source id or route to ``STOPPED``/``UNKNOWN``/
    ``ACCESSIBLE``, or is a list of ``{source_id|url, state}``. A source absent
    from the catalogue is ``NOT_COMPUTED``, never accepted.
    """
    validate_plan(plan)
    rows = []
    states = {}
    if isinstance(catalogue, dict):
        states = {canonical_source(key): value for key, value in catalogue.items()}
    elif isinstance(catalogue, list):
        for item in catalogue:
            if not isinstance(item, dict):
                continue
            source = item.get("source_id") or item.get("url")
            if source:
                states[canonical_source(source)] = item.get("state")
    columns = {str(name) for name in (dataset_columns or [])}
    units = {str(key): str(value) for key, value in (field_units or {}).items()}

    stopped, unknown, fields, predictor_after, outcome_before = [], [], [], [], []
    for binding in plan["source_bindings"]:
        route = canonical_source(binding["source_id"])
        declared = binding["state"]
        observed = states.get(route, "NOT_IN_CATALOGUE")
        if declared == "STOPPED" or observed == "STOPPED":
            stopped.append(binding["source_id"])
        elif declared == "UNKNOWN" or observed in ("UNKNOWN", "NOT_IN_CATALOGUE"):
            unknown.append(binding["source_id"])
        for field in binding["fields"]:
            if columns and field not in columns:
                fields.append(field)
    rows.append(_row("SOURCE_STOPPED", "FAIL" if stopped else "PASS",
                     {"stopped": sorted(set(stopped)), "bindings": len(plan["source_bindings"])},
                     limit="0 stopped sources",
                     detail="; ".join(sorted(set(stopped)))))
    rows.append(_row("SOURCE_UNKNOWN", "NOT_COMPUTED" if unknown else "PASS",
                     {"unknown": sorted(set(unknown))}, limit="0 unknown sources",
                     detail="; ".join(sorted(set(unknown)))))
    rows.append(_row("FIELD_UNKNOWN", "FAIL" if fields else
                     "PASS" if columns else "NOT_COMPUTED",
                     {"missing": sorted(set(fields)), "columns": len(columns)},
                     limit="0 missing fields",
                     detail="; ".join(sorted(set(fields)))))

    predictor = plan["predictor"]
    lag = predictor.get("available_lag_periods", 0)
    horizon = plan["outcome"]["horizon_periods"]
    need(type(lag) is int and lag >= 0, "MEASUREMENT_PREDICTOR_LAG")
    predictor_after = lag > horizon
    outcome_before = horizon < lag
    rows.append(_row("PREDICTOR_AFTER_CLOCK", "FAIL" if predictor_after else "PASS",
                     {"lag": lag, "horizon": horizon}, limit="lag <= horizon",
                     detail="predictor is available after the outcome horizon"))
    rows.append(_row("OUTCOME_BEFORE_PREDICTOR", "FAIL" if outcome_before else "PASS",
                     {"lag": lag, "horizon": horizon},
                     limit="outcome realised on or after predictor availability",
                     detail="outcome is realised before the predictor exists"))

    declared_units = {predictor["unit"].lower()}
    mismatch = []
    for binding in plan["source_bindings"]:
        for field in binding["fields"]:
            if field in units and units[field].lower() not in declared_units:
                mismatch.append({"field": field, "unit": units[field],
                                 "declared": predictor["unit"]})
    if not predictor["unit"].strip() or predictor["unit"].upper() in {"UNKNOWN", "N/A", "TBD"}:
        mismatch.append({"field": "predictor", "unit": predictor["unit"],
                         "declared": "a named unit"})
    rows.append(_row("UNIT_MISMATCH", "FAIL" if mismatch else
                     "PASS" if units else "NOT_COMPUTED",
                     {"mismatches": mismatch, "unit": predictor["unit"]},
                     limit="every field unit matches the predictor unit",
                     detail="; ".join(item["field"] for item in mismatch)))

    expected, floor = plan["sample"]["expected_n"], plan["sample"]["min_periods"]
    rows.append(_row("SAMPLE_TOO_SMALL", "FAIL" if expected < floor else "PASS",
                     {"expected_n": expected, "min_periods": floor},
                     limit="expected_n >= min_periods",
                     detail=f"{expected} < {floor}" if expected < floor else ""))
    if executed_gate is None:
        rows.append(_row("FALSIFIER_LOOSER_THAN_GATE", "NOT_COMPUTED",
                         {"falsifier": plan["falsifier"], "gate": None},
                         limit="falsifier at least as strict as the executed gate",
                         detail="no executed gate was supplied"))
    else:
        looser = _falsifier_looser(plan["falsifier"], executed_gate)
        rows.append(_row("FALSIFIER_LOOSER_THAN_GATE", "FAIL" if looser else "PASS",
                         {"falsifier": plan["falsifier"], "gate": executed_gate},
                         limit="falsifier at least as strict as the executed gate",
                         detail="the declared falsifier is looser" if looser else ""))
    refusals = sorted({row["check"] for row in rows if row["status"] != "PASS"})
    return {"schema": "MEASUREMENT_PROBE_V001",
            "status": "PASS" if not refusals else "BLOCKED",
            "rows": rows, "refusals": refusals,
            "note": "A NOT_COMPUTED check is never a pass and does not certify access.",
            "authorises": []}


def refusal_codes(result):
    """Map probe refusals to the stable code names used by the programme."""
    mapping = {"SOURCE_STOPPED": "SOURCE_STOPPED", "SOURCE_UNKNOWN": "SOURCE_UNKNOWN",
               "FIELD_UNKNOWN": "FIELD_UNKNOWN", "PREDICTOR_AFTER_CLOCK": "PREDICTOR_AFTER_CLOCK",
               "OUTCOME_BEFORE_PREDICTOR": "OUTCOME_BEFORE_PREDICTOR",
               "UNIT_MISMATCH": "UNIT_MISMATCH", "SAMPLE_TOO_SMALL": "SAMPLE_TOO_SMALL",
               "FALSIFIER_LOOSER_THAN_GATE": "FALSIFIER_LOOSER_THAN_GATE"}
    return [mapping.get(code, code) for code in result.get("refusals", [])]
