"""Print compact statistics for every specialist and challenge digest.

Usage: python -s reports/final_v1_audit/tools/digest_stats.py
"""

from __future__ import annotations

import glob
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    for path in sorted(glob.glob(os.path.join(ROOT, "specialists", "*_findings.json"))):
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        findings = data.get("findings", [])
        counts = Counter(item.get("severity", "?") for item in findings)
        statuses = ", ".join(
            f"{row.get('criterion')}={row.get('status')}"
            for row in data.get("readiness", [])
        )
        print(f"== {os.path.basename(path)}")
        print(f"   {data.get('specialist')} | {data.get('title')}")
        print(f"   {dict(sorted(counts.items()))} | total {len(findings)}")
        print(f"   readiness: {statuses or 'none'}")
        print(f"   summary: {data.get('summary', '')[:400]}")
        for item in findings:
            print(f"   - {item.get('id')} [{item.get('severity')}/{item.get('priority')}] {item.get('title')}")
        print()
    for path in sorted(glob.glob(os.path.join(ROOT, "challenges", "*.json"))):
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        verdicts = data.get("verdicts", [])
        counts = Counter(item.get("verdict", "?") for item in verdicts)
        print(f"== {os.path.basename(path)}")
        print(f"   {dict(sorted(counts.items()))} | verdicts {len(verdicts)}")
        print(f"   summary: {data.get('summary', '')[:400]}")
        for item in verdicts:
            print(f"   - [{item.get('verdict')}] {item.get('claim')}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
