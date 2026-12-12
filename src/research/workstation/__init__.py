"""Forgehall: a local operator workstation for Research OS.

The package is a presentation and orchestration layer only. It reads recorded
Lab artifacts, creates real programme declarations, scaffolds declared synthetic
campaigns and starts the existing ``lab_v1`` conductor. It never writes a stage
result, changes a hash, approves a scientific claim or grants authority.

Everything served is local: ``127.0.0.1`` only. A live Scout can call the
configured provider through the existing transport; the server stores only the
credential's environment-variable name and never receives its value. There is no
market-data acquisition route, order route or credential of its own.
"""
from __future__ import annotations

VERSION = "FORGEHALL_V001"
BANNER = "LOCAL WORKSTATION: READS RECORDED ARTIFACTS; AUTHORISES NOTHING"

DEFAULT_ROOT = ".research/workstation"
DEFAULT_PORT = 8787


class WorkstationError(ValueError):
    """A refused workstation operation with an operator-readable reason."""


def need(ok, message):
    if not ok:
        raise WorkstationError(message)
