"""Synthetic point-in-time panels for the eligibility and reproducibility tests.

Not a test module. It builds one small, valid panel so a test can change one
declared fact and observe exactly one refusal.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import pit

ENTITIES = ("A", "B", "C")


def days(count=20):
    out, day = [], date(2021, 1, 4)
    while len(out) < count:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def csv_inputs(dates, entities=ENTITIES, fundamentals=True):
    prices = ["date,entity,sec_id,price,available_at,ingested_at"]
    master = ["entity,sec_id,symbol,valid_from,valid_to"]
    series = []
    for entity in entities:
        price = 100.0
        master.append(f"{entity},S{entity},{entity},{dates[0]},OPEN")
        for when in dates:
            prices.append(f"{when},{entity},S{entity},{price:.6f},{when},{when}")
            price *= 1.001
    files = {"prices": "\n".join(prices) + "\n",
             "security_master": "\n".join(master) + "\n"}
    if fundamentals:
        rows = ["entity,period_end,published_at,vintage,value"]
        for entity in entities:
            rows.append(f"{entity},2020-12-31,2020-12-31,ORIGINAL,1.0")
            rows.append(f"{entity},2020-12-31,2021-01-04,RESTATED,1.1")
        files["fundamentals"] = "\n".join(rows) + "\n"
    return files


def spec(fixture="SYNTHETIC", source_kind="SYNTHETIC_FIXTURE", licence="SYNTHETIC_ONLY",
         survivorship="POINT_IN_TIME", delisting="REQUIRE_RETURN", defects=None,
         inputs=None, **policy):
    limits = {"minimum_entities": 2, "minimum_history_days": 5,
              "minimum_period_fraction": 0.5, "minimum_coverage": 0.5,
              "max_abs_daily_return": 0.25, "maximum_extreme_returns": 0}
    limits.update(policy)
    names = inputs or ("prices", "security_master", "fundamentals")
    return {
        "schema": pit.SPEC_SCHEMA, "dataset_id": "PIT-ELIG-001", "version": "001",
        "fixture": fixture,
        "source": {"kind": source_kind, "name": "synthetic fixture",
                   "licence": licence, "received_at": "2026-12-10"},
        "columns": {"date": "date", "entity": "entity", "price": "price",
                    "available_at": "available_at"},
        "universe": {"description": "three synthetic entities", "survivorship": survivorship},
        "inputs": {name: f"{name}.csv" for name in names},
        "policy": {"schema": pit.POLICIES[0], "decision_clock": "INGESTED_AT",
                   "delisting": delisting, "feature_lag_days": 1,
                   "target_horizon_rows": 1, "adjust_prices": True, **limits},
        "known_defects": list(defects or []),
    }


def build_panel(root, name="panel", *, with_fundamentals=True, **overrides):
    """Write inputs, a spec and one built panel. Returns (manifest, path)."""
    root = Path(root)
    folder = root / name
    folder.mkdir(parents=True)
    dates = days()
    for key, text in csv_inputs(dates, fundamentals=with_fundamentals).items():
        (folder / f"{key}.csv").write_text(text, encoding="utf-8")
    names = ("prices", "security_master") + (("fundamentals",) if with_fundamentals else ())
    value = spec(inputs=names, **overrides)
    (folder / "spec.json").write_text(json.dumps(value), encoding="utf-8")
    manifest, path = pit.build(folder / "spec.json", folder / "out")
    return manifest, path


def legacy_panel(root, name="legacy"):
    """A V001 dataset: bytes verify, metadata is asserted and not bound."""
    from src.research.lab_v1 import dataset as D

    folder = Path(root) / name
    folder.mkdir(parents=True)
    dates = days()
    rows = ["date,entity,price"]
    for entity in ENTITIES:
        price = 100.0
        for when in dates:
            rows.append(f"{when},{entity},{price:.6f}")
            price *= 1.001
    raw = folder / "panel.csv"
    raw.write_text("\n".join(rows) + "\n", encoding="utf-8")
    meta = {"schema": "LAB_DATASET_META_V001", "dataset_id": "LEGACY-001", "version": "001",
            "fixture": "SYNTHETIC",
            "source": {"kind": "SYNTHETIC_FIXTURE", "name": "legacy",
                       "licence": "SYNTHETIC_ONLY", "received_at": "2026-12-10"},
            "columns": {"date": "date", "entity": "entity", "price": "price"},
            "universe": {"description": "legacy", "survivorship": "UNKNOWN"},
            "known_defects": []}
    meta_path = folder / "meta.json"
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    return D.build(raw, meta_path, folder / "out")
