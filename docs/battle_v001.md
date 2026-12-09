# Battle V001: forward forecast and outcome ledger

**2026-12-09. IMPLEMENTED OFFLINE; NO TRADING OR MARKET FEED.**

Battle V001 freezes a forecast before its horizon ends and accepts one outcome after the horizon has elapsed. It is the forward-observation stage: the only evidence that time has passed.

It does not fetch prices, place orders, hold capital or certify a strategy.

## Commands

```sh
python -m src.research.battle_v1 freeze --ledger battle.jsonl --forecast forecast.json
python -m src.research.battle_v1 observe --ledger battle.jsonl --forecast-id BTL-001 --realized 0.031 --observed-at 2026-02-01T12:00:00+00:00 --source-sha256 <hex>
python -m src.research.battle_v1 status --ledger battle.jsonl
```

## Forecast

`BATTLE_FORECAST_V001` declares:

- `forecast_id` — `BTL-...`;
- `subject`;
- `fixture` — `SYNTHETIC`, `RETROSPECTIVE` or `LIVE`;
- `frozen_at_utc` — must not be after the `as_of` date; a `LIVE` forecast must be frozen within two days of the current clock;
- `as_of` and `horizon_end`;
- `forecast` — a finite number;
- `source_sha256`;
- optional notes;
- `authorises: []`.

## Rules

- A forecast ID is frozen once. A second freeze is refused.
- An observation is refused before `horizon_end`.
- An observation is accepted once. A second observation is refused.
- Every entry is hash-chained. A changed byte refuses the ledger.
- A lock left by a crash refuses a new write. It is never removed automatically.
- The caller supplies the observed timestamp and source hash. The ledger does not verify that a publisher or market produced them.

## Status

`status` reports forecasts, observations, pending count and, for paired rows, bias, mean absolute error, root mean squared error and sign hit rate. These are descriptive. They do not establish statistical significance or investment value.

## Limits

- No market feed, order, capital, borrow or execution model.
- A forecast can be edited before it is written. The ledger proves only what was written and when the writer says it was written. The `LIVE` clock check narrows backfilling but is not an external timestamp authority.
- One outcome per forecast. A revision needs a new forecast ID, not an edit.
- A positive hit rate can be luck. The sample is usually small.

## Tests

`python -m unittest discover -s tests -p "test_battle_v1.py" -v` checks freeze, early-observation refusal, elapsed observation, metrics, duplicate refusal, backdated freeze refusal and tamper detection.
