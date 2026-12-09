# Search V001: bounded campaign conductor

**2026-12-09. IMPLEMENTED OFFLINE; NO HYPOTHESIS GENERATION OR AUTHORITY.**

Search V001 connects the three new scientific stages. It takes a manifest of predeclared hypotheses and runs each through its declared stage sequence. It records every result hash and continues after a failed branch.

It does **not** invent hypotheses, call a model, acquire data, place an order or approve a study. Scout remains the hypothesis source. Human and evidence gates remain outside this controller.

## Commands

```sh
python -m src.research.search_v1 run --manifest campaign.json --out runs/SRCH-001 --owner "Owner name"
python -m src.research.search_v1 status --out runs/SRCH-001
```

The optional `--armoury PATH` writes outcomes to a shared memory file. The default is `runs/SRCH-001/armoury.jsonl`.

For a single command over Search, PBO and an optional forward freeze, use `python -m src.research.pipeline_v1 run`; see `docs/pipeline_v001.md`. Search itself remains the stage owner.

## Manifest

`SEARCH_CAMPAIGN_MANIFEST_V001` contains:

- `campaign_id` — `SRCH-...`;
- `question`;
- `hypotheses` — each with `id`, `rationale`, `tags` and an ordered `stages` list;
- `rules` — `max_stage_runs` and `stop_on_candidate`.

Each stage entry names `CRUCIBLE`, `WHETSTONE` or `TEMPER` and a relative specification path.

## Behaviour

1. Validate every specification path and the manifest.
2. Freeze the manifest and start a hash-chained event journal.
3. For each hypothesis, run each stage in order into its own write-once directory.
4. Record the classification, result hash and whether the stage passed.
5. Stop that hypothesis at the first failed stage. Continue with the next hypothesis.
6. Mark a hypothesis `CANDIDATE` only when every declared stage passed.
7. Record each result in Armoury, with the result hash, and write a summary.

A stage passes only on its strict positive label: `SUPPORTED_ASSOCIATION`, `INCREMENTAL_SKILL_SUPPORTED` or `POSITIVE_NET_PERFORMANCE_AFTER_COSTS`. A null result is a valid research outcome but stops the branch.

The controller is resumable. An existing result is verified and reused. An existing summary is returned. A lock left by a crash refuses a new run; it is never removed automatically.

## Limits

- No hypothesis generation, critique, source acquisition or live data.
- No scheduler or bandit. The declared order is the order.
- `max_stage_runs` is a hard ceiling, not a measure of statistical power.
- A candidate is not an edge, a validated strategy or a reason to trade.
- The trial count for a later deflated Sharpe must include every configuration actually run, including failed branches.

## Tests

`python -m unittest discover -s tests -p "test_search_v1.py" -v` uses one passing and one failing Crucible branch. It checks continuation, Armoury recording, resumability, status and manifest refusal.
