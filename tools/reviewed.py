"""Shared reviewed test loading for development tooling.

The inventory is the source of truth. This helper applies the same declared
exclusions as the guarded runner, so a development run does not silently change
the reviewed set. It does not apply the guard.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Tests that assert lock contention or bounded concurrency. Run them alone so
# their own locks do not time out under a full parallel shard load.
CONTENTION_MODULES = {"tests/test_sec_pilot_acquisition.py"}


def entries():
    return json.loads((ROOT / "tests/offline_inventory.json").read_text(encoding="utf-8"))


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def module_name(path):
    return path.removesuffix(".py").replace("/", ".")


def load(names, inventory=None):
    # Import lazily so simple name/partition callers do not pay for validation.
    from src.research.offline_checks import inventory as validate_inventory
    inventory = inventory or validate_inventory()
    for entry_point in (ROOT, ROOT / "tests"):
        if str(entry_point) not in sys.path:
            sys.path.insert(0, str(entry_point))
    selected, excluded = [], []
    for name in names:
        module = module_name(name)
        tests = list(flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
        rules = inventory[name].get("exclude", {})
        seen = set()
        for test in tests:
            short = test.id().removeprefix(module + ".")
            matches = [key for key in rules if short == key or short.startswith(key + ".")]
            if matches:
                seen.update(matches)
                excluded.append(short)
            else:
                selected.append(test)
        if seen != set(rules):
            raise ValueError(f"Stale exclusions for {name}: {sorted(set(rules) - seen)}")
    return unittest.TestSuite(selected), excluded


def selected_names(runner):
    return sorted(name for name, entry in entries().items() if entry["runner"] == runner)


def partition(modules, count, durations=None):
    """Balance modules across shards, longest first."""
    bins = [{"modules": [], "weight": 0.0} for _ in range(count)]
    inventory = entries()
    if durations:
        weight = lambda name: float(durations.get(name, 1.0))
    else:
        weight = lambda name: max(1, len(inventory[name].get("declared_tests", [])))
    for name in sorted(modules, key=lambda item: (-weight(item), item)):
        target = min(bins, key=lambda item: item["weight"])
        target["modules"].append(name)
        target["weight"] += weight(name)
    return [item for item in bins if item["modules"]]
