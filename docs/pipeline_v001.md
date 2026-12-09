# Pipeline V001: one command for the offline research chain

**2026-12-09. IMPLEMENTED OFFLINE; NO LIVE DATA, TRAINING OR AUTHORITY.**

Pipeline V001 runs a declared Search campaign, an optional PBO diagnostic and an
optional forward forecast freeze in one command. It removes the need to call
each owner by hand.

It does not generate hypotheses, acquire data, train on live data, observe a
market outcome, place an order or approve a result.

## Command

```sh
python -m src.research.pipeline_v1 check --manifest pipeline.json
python -m src.research.pipeline_v1 run --manifest pipeline.json --out runs/PIPE-001 --owner "Owner name"
python -m src.research.pipeline_v1 status --out runs/PIPE-001
```

One `run` command does the full declared first pass. A second run returns the
same summary. It does not duplicate a stage result or a frozen forecast.

## Manifest

`RESEARCH_PIPELINE_MANIFEST_V001`:

```json
{
  "schema": "RESEARCH_PIPELINE_MANIFEST_V001",
  "pipeline_id": "PIPE-001",
  "question": "What is being tested?",
  "search": "search.json",
  "pbo": {"matrix": "returns.csv", "blocks": 12, "hypothesis_id": "HYP-001",
          "matrix_sha256": "<64 hex>"},
  "forward": {"forecast": "forecast.json", "hypothesis_id": "HYP-001",
              "forecast_sha256": "<64 hex>"},
  "rules": {"require_full_chain": true, "maximum_pbo": 0.5},
  "notes": "Optional."
}
```

- `search` points to a `SEARCH_CAMPAIGN_MANIFEST_V001`. Search runs Crucible,
  Whetstone and Temper in the declared order.
- `pbo` is optional. It needs a true `T x N` matrix of compared configurations,
  the exact `matrix_sha256`, and a `hypothesis_id` that exists in the Search
  manifest. A changed matrix is refused before output.
- `forward` is optional. It points to a valid `BATTLE_FORECAST_V001`, carries
  the exact `forecast_sha256`, and names the same hypothesis identity as `pbo`
  when both are declared. A changed forecast is refused. The pipeline freezes
  it and never observes it.
- `rules.require_full_chain` is required. When true, every hypothesis must
  declare Crucible, Whetstone and Temper in that order, and PBO and forward are
  required.
- `rules.maximum_pbo` is required, from 0 to 1. The pipeline marks the
  candidate `PASS`, `FAIL`, `NOT_COMPUTED` or `NOT_APPLICABLE`. It does not edit
  the Search candidate.

All paths are relative to the pipeline manifest.

### Migration from manifests without hypothesis identity

Early V001 manifests had `pbo: {matrix, blocks}` and
`forward: {forecast}`. Add `hypothesis_id` to each object, using an ID from
`search.hypotheses`. Also add `matrix_sha256` and `forecast_sha256`, the SHA-256
of the exact input bytes. If both objects are present, their IDs must match. A
manifest without these fields is refused; it is not silently bound to the first
hypothesis or the first matching file.

## Output

```text
out/
  manifest.json       frozen pipeline manifest
  source.json         frozen source root and manifest hash
  search/             Search summary, event journal and Armoury
  pbo.json            PBO result, if declared
  battle.jsonl        frozen forward record, if declared
  summary.json        one combined result
  report.md           short human-readable report
```

The summary records `scope` (`FULL_CHAIN` or `PARTIAL`), the binding identity
and both expected input hashes, the Search summary hash, stage-spec hashes,
candidate count, stage runs, Armoury path, PBO result or `NOT_COMPUTED`, the
PBO screen, and forward status or `NOT_DECLARED`. It always carries
`authorises: []`. `status` refuses a summary whose binding fields do not match
the frozen inputs.

## Behaviour

0. `check` runs the same validation and PBO computation without creating output. It returns `READY` or a refusal.
1. Validate the manifest, binding identity, stage specifications, dataset hashes, PBO matrix and forecast before creating output. A bad input leaves no output directory.
2. Freeze the pipeline manifest and source root.
3. Run Search. Each stage result is write-once and resumable.
4. Run PBO on the declared matrix.
5. Freeze the declared forecast, if any.
6. Write one summary and one report.
7. Remove the pipeline lock. A lock left by a crash is never removed blindly.
8. On a second run, validate the source datasets again and verify the summary, stage-spec hashes, PBO artifact and forward ledger. A missing report is regenerated; a missing or changed evidence artifact is refused.
9. `status` is read-only. It re-validates the frozen source root and reports `STALE_INPUT` when a source dataset, matrix or forecast changed or disappeared. It reports `ARTIFACT_MISSING` when a stored evidence file is gone.

`manifest.json`, `source.json`, `pbo.json` and `battle.jsonl` are written once.
The Artifact module owns create-once writes, hashing and strict JSON reading for
Search, PBO and the pipeline. The PBO screen uses the bound hypothesis, not the
campaign-wide candidate count, so another candidate cannot turn it into `PASS`.

## Tests

`python -m unittest discover -s tests -p "test_pipeline_v1.py" -v` uses
synthetic data. It checks a full chain, a real PBO `FAIL`, PBO screen tie and
non-applicable cases, forecast freeze, hypothesis binding, source-root
`STALE_INPUT`, scope/status/screen tamper refusals, report repair, resume,
read-only `check`, shared artifact ownership and refusals. No live data, model
call, capital or order is used.

## Limits that need a real experiment

- The forward ledger cannot observe before the declared horizon closes. Close it by running `battle observe` after that date with the real outcome.
- A PBO result is only a selection diagnostic on the declared sample. Close it by running the same frozen configurations on a new, pre-registered out-of-sample period.
- The declared sample can be biased. Close it by repeating the chain on a source built with point-in-time availability and a pre-registered sampling rule.
