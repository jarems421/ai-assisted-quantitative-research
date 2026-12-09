"""Temper V001: one cost-aware cross-sectional backtest.

The stage ranks a declared signal, forms equal weights, applies costs and
reports net performance. It does not optimise weights, search parameters or
claim that a historical result will persist.
"""

VERSION = "TEMPER_BACKTEST_V001"
SPEC_SCHEMA = "TEMPER_BACKTEST_SPEC_V001"
PLAN_SCHEMA = "TEMPER_PLAN_V001"
RESULT_SCHEMA = "TEMPER_BACKTEST_RESULT_V001"
BANNER = "NET HISTORICAL PERFORMANCE ONLY: NO FORECAST OR INVESTMENT ADVICE"
