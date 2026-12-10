# Verification performance V001: profile, parallel development checks and limits

**2026-12-10. DEVELOPMENT TOOLING. THE GUARDED SUITE IS UNCHANGED. NO TEST WAS REMOVED, SKIPPED OR WEAKENED.**

The complete offline suite is the main development bottleneck. This note records the profile, the options considered and the one change that gives a large speed gain without changing release acceptance.

## 1. Baseline

Windows 10 host, Python 3.13, `python -s`, commit `89c8c74`, 2026-12-10.

| Suite | Tests | Wall time |
| --- | --- | --- |
| `python -s -m src.research.offline_checks` | 732 run, 11 declared exclusions | **2021.6 s** (33.7 min) |
| `python -s -m src.research.public_checks` | 521 | **625.8 s** (10.4 min) |
| Focused 13-module suite | 222 | 107.1 s |

The offline suite runs 56 reviewed modules. The public suite runs 36 separately named modules. Several modules appear in both, but they run under different guards and different suites.

## 2. Method

`tools/test_timings.py` runs the reviewed modules, applies the declared exclusions and records `perf_counter` time for each test with a `TextTestResult` subclass. It is a development profiler: it does not apply the offline guard. Its result is timing data, not verification.

```sh
python -s tools/test_timings.py --runner additional --json /tmp/timings.json
```

## 3. Profile

All 56 reviewed modules ran in individual processes, 8 at a time. Every module exited 0. The summed module time was **1518.8 s**; the wall time was **306.3 s**. The slowest module sets the floor for module-level sharding.

| Module | Seconds | Share |
| --- | --- | --- |
| `test_campaign_continuity_v1` | 283.6 | 18.7% |
| `test_research_operator_v1` | 281.8 | 18.5% |
| `test_campaign_evidence_v1` | 235.5 | 15.5% |
| `test_jev_navigation_integration_v1` | 162.0 | 10.7% |
| `test_campaign_connected_v1` | 132.1 | 8.7% |
| `test_lab_v1` | 111.2 | 7.3% |
| `test_source_custody_v1` | 72.4 | 4.8% |
| `test_source_retrieval_v1` | 67.7 | 4.5% |
| `test_pipeline_v1` | 25.0 | 1.6% |
| `test_quarry_v1` | 19.2 | 1.3% |

The top six modules account for **79%** of the summed time. The top 25 individual tests account for 639.8 s, or **45%** of the sequential test time. The slowest single test is `test_jev_navigation_integration_v1.IntegrationTests.test_complete_offline_demo_with_injected_provider_transport` at 62.4 s.

The sequential profiler covered 692 tests. Two modules (`test_jev_navigation_v1`, `test_sec_pilot_reconciliation`) failed to import because the profiler had not added `tests/` to `sys.path`; the later module profile ran all 56 modules with exit 0. The guarded suite still ran all 732 reviewed tests.

## 4. Where the time goes

The profile shows four costs:

1. **Repeated model fitting.** Whetstone and Lab tests fit ridge, OLS, forest and boosting models over multiple folds. Many tests build a fresh synthetic panel and rerun the campaign chain. This is the dominant cost and it is scientific work, not waste.
2. **Repeated campaign construction.** A Lab campaign test can build a dataset, write specs, run three stages, tune, build PBO groups and confirm. Each test repeats the setup to keep isolation.
3. **Process and filesystem overhead.** The guard patches `os.open`, audits every file event and redirects the temp directory. On Windows, each create-once write and each `Path.resolve()` is slower than on Linux. Process-assurance tests also start real child processes by design.
4. **Import and collection.** Importing 56 modules costs seconds, not minutes. It is not the bottleneck.

## 5. Options considered

| Option | Benefit | Risk | Decision |
| --- | --- | --- | --- |
| Parallel module shards | Large: modules are independent and the host has spare cores | The guard is process-global and patches `os.open`; running it in threads would share state. Each shard must be a separate process | **Implemented for development only** |
| Duration-based sharding | Better balance than test count | Durations drift with the host and with test changes | Use declared test counts, largest first; add measured durations in a later version |
| Shared fixtures | Could remove repeated dataset builds | Tests mutate campaign roots and rely on create-once failures; a shared tree causes order dependence and false passes | Rejected |
| Cache fitted models or panels | Saves model time | A cache keyed by spec is another artifact that can go stale; a wrong key hides a leak | Rejected |
| Fewer duplicate tests | Saves time | Removes coverage; the public and offline guards test different boundaries | Rejected |
| Dependency cache | Faster clean install | Does not affect a warm local run; CI already uses pip cache | Not applicable locally |
| WSL or Linux verification | Often faster filesystem and process start | Not measured on this host; the platform-specific Windows guard tests must still run on Windows | Not measured; CI runs Ubuntu and Windows |
| Guard inside each shard | Full assurance in parallel | Each shard needs its own guard, temp root and readable set; a partial copy could silently weaken the guard | Not attempted; release acceptance stays sequential |

## 6. Implemented development runner

`tools/dev_checks.py` runs the same 56 reviewed modules and applies the same declared exclusions as `offline_checks`. Each shard is a separate `python -s` process. By default, modules are sorted by declared test count and assigned to the least-loaded shard. A measured duration file gives a better balance:

```sh
python -s tools/module_timings.py --jobs 8 --json /tmp/module_durations.json
python -s tools/dev_checks.py --jobs 8 --durations /tmp/module_durations.json
```

`test_sec_pilot_acquisition` runs alone after the parallel phase because it asserts lock contention; under full load its own eight threads timed out once.

It prints a JSON summary with `guard: NOT_APPLIED_DEV_ONLY`.

The runner is for fast feedback only. It is not acceptance. A release still needs:

```sh
python -s -m src.research.offline_checks
python -s -m src.research.public_checks
```

## 7. Before and after

| Run | Scope | Jobs | Wall time | Speedup | All pass |
| --- | --- | --- | --- | --- | --- |
| Guarded `offline_checks` (acceptance) | 732 tests, 11 exclusions | 1 | **2021.6 s** | 1.0× | yes |
| Guarded test profiler | 692 tests, 2 import errors | 1 | 1441.9 s | 1.4× | no (profiler path bug) |
| Dev runner, test-count weights | 56 modules | 8 | **419.5 s** | **4.8×** | yes |
| Module profile, one process per module | 56 modules | 8 | **306.3 s** | **6.6×** | yes |
| Dev runner, measured-duration weights | 56 modules | 8 + 1 serial | **302.7 s** | **6.7×** | yes |

The parallel runs use the same reviewed modules and the same 11 exclusions. The guarded sequential run remains the only acceptance result.

The module profile shows the limit of module-level parallelism: one module takes 283.6 s, so no shard plan can finish faster than that without splitting a module. The duration-weighted dev run adds a final serial pass for the lock-contention test, which failed once when it competed with seven other shards. With that pass alone (1.1 s), all 56 modules passed. Shard times were 118–302 s; the longest carries `test_campaign_continuity_v1`.

## 8. What did not change

- The offline guard, its readable set, its audit hooks and its forbidden-operation list are unchanged.
- No reviewed test, exclusion or reason was removed.
- The inventory still matches the test files exactly.
- The release command is still sequential and guarded.
- The public suite is unchanged.
- Platform-specific process-assurance tests still run in their own suites.

## 9. Limits

- The parallel runner bypasses the guard, so it can pass a test that the guarded run would refuse. It must never be cited as verification.
- The profile is from one Windows host. A different CPU, disk or Python build will change absolute times.
- No WSL run was measured. A future comparison should use the same commit and the same suite.
- Sharding by declared test count is a proxy. A duration file can improve balance, but it must be regenerated after large test changes.
