"""Battle V001/V002: append-only forward forecast and outcome ledger.

A forecast is frozen before its horizon ends. An observation is accepted only
after that horizon and only once. The ledger is a record, not a market feed,
trading system or authority.

V002 adds the prospective layer the V001 scalar could not express: a frozen
strategy state, typed forecast representations, proper scoring, pre-declared
sequential monitoring, a forward paper account and one versioned execution
boundary. The ledger envelope is unchanged, so V001 ledgers replay byte for
byte; every record payload carries its own schema version.
"""

VERSION = "BATTLE_FORWARD_LEDGER_V001"
FORECAST_SCHEMA = "BATTLE_FORECAST_V001"
FORECAST_SCHEMA_V2 = "BATTLE_FORECAST_V002"
STRATEGY_SCHEMA = "BATTLE_STRATEGY_STATE_V001"
OBSERVATION_SCHEMA = "BATTLE_OBSERVATION_V001"
PAPER_PANEL_SCHEMA = "BATTLE_PAPER_PANEL_V001"
PAPER_RESULT_SCHEMA = "BATTLE_PAPER_RESULT_V001"
SCOREBOARD_SCHEMA = "BATTLE_SCOREBOARD_V001"
MONITORING_SCHEMA = "BATTLE_MONITORING_V001"
EXECUTION_SCHEMA = "BATTLE_EXECUTION_SPEC_V001"
DISCREPANCY_SCHEMA = "BATTLE_DISCREPANCY_V001"
BANNER = "FORWARD RECORD ONLY: NO TRADING, CAPITAL OR PROVIDER CALL"
