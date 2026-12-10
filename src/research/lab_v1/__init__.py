"""Lab V001: one bounded research campaign with durable accounting.

This package is the operational layer above Crucible, Whetstone and Temper. It
adds four things the stages do not own: a point-in-time dataset manifest, a
trial ledger, a declared experiment-selection policy and a campaign record.

It does not acquire data, call a model, place an order or authorise a result.
Every output is an association, a historical simulation or a research record.
"""
from __future__ import annotations

BANNER = "LAB_V001: bounded research campaign; no forecast, investment advice or authority."
# V002 requires a declared comparison family per experiment and a budget that
# covers the whole plan. A V001 manifest cannot promise either, so it is refused
# rather than reinterpreted.
SCHEMA = "LAB_CAMPAIGN_V002"
DATASET_SCHEMA = "LAB_DATASET_V001"
LEDGER_SCHEMA = "LAB_TRIAL_LEDGER_V001"


class LabError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise LabError(message)
