"""Report deterministic confirmation and PBO feasibility.

Examples:
    python -m tools.feasibility_check --dates 250 --horizon 1
    python -m tools.feasibility_check --dates 250 --horizon 5 --effect 0.03 --sigma 0.10
    python -m tools.feasibility_check --pbo-groups 5,5

No data, provider, credential or campaign run is used.
"""
from __future__ import annotations

import argparse
import json

from src.research.lab_v1 import feasibility as F


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dates", type=int, default=250,
                        help="declared confirmation trading dates")
    parser.add_argument("--horizon", type=int, default=1,
                        help="prediction horizon in market periods")
    parser.add_argument("--effect", type=float, default=None,
                        help="declared minimum scientifically relevant effect")
    parser.add_argument("--sigma", type=float, default=None,
                        help="per-period dispersion of the effect estimate")
    parser.add_argument("--minimum-periods", type=int, default=36)
    parser.add_argument("--inference", default="EWC",
                        choices=("EWC", "HAC", "BLOCK_BOOTSTRAP", "IID"))
    parser.add_argument("--pbo-groups", default=None,
                        help="declared comparison-family sizes, e.g. 5,5")
    args = parser.parse_args(argv)
    value = {"confirmation": F.assess_confirmation(
        args.dates, args.horizon, inference=args.inference,
        minimum_periods=args.minimum_periods,
        effect=args.effect, sigma=args.sigma)}
    if args.pbo_groups:
        sizes = [int(item) for item in args.pbo_groups.split(",") if item.strip()]
        value["pbo"] = F.assess_pbo_families(
            {f"family-{index + 1}": size for index, size in enumerate(sizes)})
    print(json.dumps(value, indent=2, sort_keys=True))
    return 0 if value["confirmation"]["status"] != "STRUCTURALLY_INCAPABLE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
