# Verification performance V002: independent review of guarded sharding

**2026-12-10. DEVELOPMENT TOOLING. NO TEST WAS REMOVED, SKIPPED OR WEAKENED. THE GUARD IS UNCHANGED.**

This note is an independent review of the guarded shard driver `tools/guarded_shards.py` at
baseline `b993142` on branch `completion/evidence-operations`. It records what the driver
proves, what it did not prove in V001, and the corrections made here.

The guarded sequential command is still the reference:

```sh
python -s -m src.research.offline_checks
python -s -m src.research.public_checks
```

The shard driver is an alternative acceptance path for the same reviewed `additional` modules,
the same declared exclusions and the same per-shard guard. It is not a new suite and not a
replacement for the sequential run.

## 1. What V001 claimed

Guarded release acceptance fell from 2021.6 s to 281.6 s (7.2x) with 732 tests, 11 exclusions and
full guard coverage in every shard, on one Windows 10 host at `89c8c74`. That claim is about
wall time and about the guard. It is not a claim that the parallel run selects the same test set,
and V001 did not test that.

## 2. Verdicts

| # | Requirement | Verdict at `b993142` | Finding | Action |
| --- | --- | --- | --- | --- |
| 1 | Exact test-set equality | **PARTIAL** | The driver compared module-name unions and per-shard `run == planned`. A module that lost one test and gained another would still pass. Nothing compared the run with the sequential selection. | **FIXED.** The driver now predicts planned and excluded counts statically from `tests/offline_inventory.json` and fails on any difference, per shard and in total. |
| 2 | Shard isolation | **PASS** | Each shard is its own `python -s -m src.research.offline_checks --modules ...` process with its own `Guard`, its own readable set from `git ls-files` and its own temporary root. The guard patches `os.open` and adds an audit hook inside that process only. | No change. |
| 3 | Missing-result refusal | **PASS** | A shard with no `OFFLINE_RESULT` line adds a problem and the driver returns 1. A non-zero exit also fails even when the summary is present. | **HARDENED.** A driver-side exception is now a recorded problem, not a bare traceback. |
| 4 | Exclusion accounting | **FAIL** | `excluded` was summed and printed, never checked. V001 would report any exclusion total and still return 0. | **FIXED.** Per-shard and total exclusion counts must equal the inventory prediction. |
| 5 | Resource contention | **PASS** | `reviewed.CONTENTION_MODULES` is removed from the parallel set and run alone after the parallel phase. Coverage is checked: the union of shards plus contention modules must equal the reviewed set. | No change. |
| 6 | Determinism | **PARTIAL** | Assignment was greedy over a sorted list, so it was stable in practice, but there was no way to inspect or diff a plan. A duration file that omitted a module gave that module weight 1.0 and silently unbalanced the shards. | **FIXED.** `plan()` is a pure function with the module name as the final tie-break. A missing duration falls back to the declared test count and is reported. `--plan-only` prints the exact plan. |
| 7 | Failure propagation | **PARTIAL** | `subprocess.run` and the log write were unguarded. A log-open failure raised inside the pool and hid every other shard's result. | **FIXED.** `run_shard` catches `OSError` and a malformed `OFFLINE_RESULT`, and returns them as a problem. |
| 8 | Platform-specific assurance | **PARTIAL** | The summary named no platform, interpreter or version, so a saved result could not be tied to a host. | **FIXED.** The summary now records `sys.platform`, the Python version, the resolved interpreter, `cpu_count` and the machine type. |
| 9 | CI compatibility | **PARTIAL** | The JSON went to stdout only, so a CI job could not keep it. | **FIXED.** `--write-summary PATH` writes the JSON, in run mode and in plan mode. Exit code 0 only on a clean run. |

## 3. The equality check, with the real numbers

`tests/offline_inventory.json` declares 61 reviewed `additional` modules and 830 test methods on
this branch. The branch review added five reviewed modules (83 methods) and refreshed one module
(four methods), so the V001 baseline of 56 modules and 743 methods is now 61 and 830.
Three of those modules declare exclusions: `test_exp001.py`, `test_exp004_design.py` and
`test_research_os.py`.

The exclusion rule in `offline_checks.load_additional` is a prefix rule: a declared method is
excluded when its short id equals a key or starts with `key + '.'`. One key therefore excludes a
whole class. `test_exp001.py` has one key, `FinalTestIntegrationTests`, and that key excludes
nine methods. Counting keys instead of methods would give 3, not 11.

| Quantity | Value |
| --- | --- |
| Reviewed `additional` modules | 61 |
| Declared test methods | 830 |
| Declared exclusions (methods) | 11 |
| Planned tests | 819 |

The exclusion and module totals still match the V001 rule exactly: 11 excluded, so 819 planned.
The V001 run of 732 planned tests covered 56 modules; the arithmetic and the exclusion rule are
unchanged, only the reviewed set grew. The shard
driver now recomputes this prediction without importing a test module and refuses a run whose
totals differ. `expected_counts()` also reports a *stale* exclusion key, meaning a key that
matches no declared method, because the guarded runner refuses that case.

This is still not a proof that each test *id* is identical. It is a proof of the same module
set, the same declared method set, the same exclusion set and the same counts, and the
inventory already refuses any drift between a declared method list and the module source
(`inventory()` compares the AST). A per-id manifest would be the next step, and it would
duplicate the inventory without adding evidence.

## 4. What changed

`tools/guarded_shards.py` now separates pure logic from execution:

| Function | Purpose |
| --- | --- |
| `expected_counts(entries, modules=None)` | Static planned, excluded and declared counts, plus stale exclusion keys. No import. |
| `weights(modules, entries, durations)` | Duration weight, declared-count fallback, and the list of modules that needed the fallback. |
| `plan(modules, jobs, entries, durations)` | Deterministic shard plan, duplicate refusal, coverage check. |
| `run_shard(index, names, output_dir)` | One guarded subprocess; every failure becomes data. |
| `audit(results, entries, expected)` | Per-shard and total accounting, duplicate-module detection, failure and guard-violation detection. |
| `runtime()` | Platform and interpreter identity for the saved summary. |
| `write_summary(path, value)` | Persist the JSON for CI. |

New command lines:

```sh
python -s tools/guarded_shards.py --plan-only --jobs 8
python -s tools/guarded_shards.py --jobs 8 --write-summary acceptance.json
```

The sequential command is unchanged and remains documented as the fallback. The offline guard,
its readable set, its audit hook and its forbidden-operation list are untouched. No reviewed
module, test or exclusion was removed. `tests/offline_inventory.json` is unchanged by this work.

## 5. Verification performed

On this host (Windows, Python 3.13.15, AMD64, 12 CPUs, CPython at the Program Files path):

| Command | Result |
| --- | --- |
| `python -m unittest tests.test_guarded_shards_v1` | 25 tests, OK |
| `python -s tools/guarded_shards.py --plan-only --jobs 4` | exit 0; 61 modules, 60 parallel plus 1 contention module; expected 830 declared, 11 excluded, 819 planned; 4 shards, 0 stale exclusions |
| Two `--plan-only` runs, compared | byte-identical JSON |
| One-module guarded shard through `run_shard` and `audit` | recorded `no OFFLINE_RESULT` and exit 1, as designed |

The last row needs an explanation. The one-module attempt failed because the new test module
`tests/test_guarded_shards_v1.py` had no `tests/offline_inventory.json` entry at that moment and
the offline runner validates the whole inventory before it loads a shard. The driver did the right
thing: it recorded the missing result as a problem.

The integration change has since added the entry, with all 25 declared methods, runner
`additional`, no exclusions and a review reason. `python -m src.research.offline_checks
--inventory` accepts the whole inventory. Because the guard builds its readable set from
`git ls-files`, the new files must be committed before a guarded run can read them; the plan-only
run above was made after the entry was added and after the files were staged.

## 6. What was not verified here

- **No full parallel acceptance run was made.** Central integration owns complete acceptance.
  The measured 281.6 s figure is a V001 measurement. The 830/819/11 equality is a static recount
  against the inventory on this branch, not a timed run.
- **No CI run.** Both workflows still run the sequential guarded command. The shard driver is
  not wired into CI by this change, so its CI behaviour on `windows-latest` and
  `ubuntu-latest` is unverified. The recorded runtime fields are the input a later CI job would
  need.
- **One host only.** Absolute times and shard balance are host-specific. The floor is the
  slowest module, 283.6 s at V001, so no plan can finish faster than that without splitting a
  module.
- **No duration refresh.** A stale duration file still plans correctly (coverage is checked) but
  balances worse. `tools/module_timings.py` must be rerun after large test changes.

## 7. Recommendation

Keep the shard driver as an acceptance option and keep the sequential command as the reference.
Do not wire it into CI until one full run on each platform has produced a clean
`acceptance: PASS` summary with matching planned, run and excluded totals. Do not split a module
to beat the 283.6 s floor without its own stability evidence: module-level fixtures and global
state do not survive a naive split.
