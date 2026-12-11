"""Whetstone V001: frozen walk-forward evaluation of incremental prediction.

This stage asks whether declared features carry information about a declared
target in periods the model did not train on. It does not construct a
portfolio, apply trading costs or claim an investable edge.
"""

VERSION = "WHETSTONE_EVALUATION_V001"
SPEC_SCHEMA = "WHETSTONE_EVALUATION_SPEC_V001"
SPEC_SCHEMA_V002 = "WHETSTONE_EVALUATION_SPEC_V002"
PLAN_SCHEMA = "WHETSTONE_PLAN_V001"
RESULT_SCHEMA = "WHETSTONE_EVALUATION_RESULT_V001"
BANNER = "PREDICTIVE ASSOCIATION ONLY: NO PORTFOLIO, COST OR TRADING CLAIM"
