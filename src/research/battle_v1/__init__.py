"""Battle V001: append-only forward forecast and outcome ledger.

A forecast is frozen before its horizon ends. An observation is accepted only
after that horizon and only once. The ledger is a record, not a market feed,
trading system or authority.
"""

VERSION = "BATTLE_FORWARD_LEDGER_V001"
FORECAST_SCHEMA = "BATTLE_FORECAST_V001"
BANNER = "FORWARD RECORD ONLY: NO TRADING, CAPITAL OR PROVIDER CALL"
