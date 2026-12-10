"""Intelligence layer V001: Scout memory, Jev interpretation and evaluation.

This package is a library of bounded, offline components. It is not another
research conductor: it never executes a campaign, calls a provider, acquires
data, writes a scientific conclusion or authorises an experiment.

It extends the existing owners instead of replacing them:

* Scout workflow: ``src.research.lab_v1.scout`` (lanes, criticism, refinement).
* Memory: ``src.research.armoury_v1`` and ``src.research.lab_v1.memory``.
* Campaign results: read-only inputs supplied by the caller.

Every output is advisory, evidence-linked and marked ``authorises: []``.
"""
from __future__ import annotations

BANNER = ("INTELLIGENCE_LAYER_V001: advisory research assistance; "
          "no evidence, authority or scientific conclusion.")
SCHEMA = "INTELLIGENCE_LAYER_V001"


class IntelligenceError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise IntelligenceError(message)
