# Freebuff handover

**This folder contains the standalone prompts for the V1 implementation programme. The audit is complete; the implementation has not started.**

## 1. Order

Give the prompts in this order. Do not start a wave before its gate.

| Step | Prompt | Work packages | Gate |
| --- | --- | --- | --- |
| 0 | `W0_CONTRACTS.md` | WP-00 | G0 |
| 1 | `A_PROGRAMME.md` | WP-01, WP-02, WP-03 | G1-A |
| 1 | `C_PROVIDERS_JEV.md` | WP-09, WP-10 | G1-C |
| 1 | `D_INFERENCE_ML.md` | WP-13, WP-14 | G1-D |
| 1 | `E_PORTFOLIO_SELECTION.md` | WP-15, WP-16 | G1-E |
| 1 | `H_SECURITY.md` | WP-21, WP-22, WP-23 | G1-H |
| 2a | `E_PORTFOLIO_SELECTION.md` (Phase E2) | WP-17 | G2-E |
| 2a | `F_BATTLE.md` | WP-18 | G2-F |
| 2b | `B_SCOUT_MEMORY.md` | WP-05, WP-06, WP-07, WP-08 | G2-B |
| 2c | `C_PROVIDERS_JEV.md` (resume) | WP-11 | G2-C |
| 3 | `G_VERIFICATION_FRONTDOOR.md` | WP-19, WP-20 | G3 |
| 3 | `I_INTEGRATION.md` | WP-04, WP-12, WP-24 | G4 / G5 |

Wave 1 has five agents. Wave 2a has two. Wave 2b has one. Wave 2c has one. Wave 3 has two, in order. Do not run two agents on `campaign.py`, `driver.py` or `__main__.py` at the same time. Do not start WP-11 before B's WP-08 merges.

## 2. Read before any edit

1. `../FINAL_IMPLEMENTATION_SPECIFICATION.md` — your work packages.
2. `../INTERFACE_AND_SCHEMA_CONTRACTS.md` — field names and refusals.
3. `../WORKSTREAM_DEPENDENCIES.md` — ownership and waves.
4. `../VERIFICATION_AND_ACCEPTANCE_PLAN.md` — the tests and thresholds.
5. The specialist findings named in your work package, in `../specialists/`.
6. `../challenges/CHALLENGE_RESOLUTION.md` — where a specialist was overruled.

## 3. Shared rules

- Work on your branch only. Open a draft PR to `development/v1-implementation`. Do not merge to `main`. Do not push to a shared branch.
- Edit only the files your workstream owns. If you need another file, write a `CROSS-COMPONENT` request in the tracking register.
- Every test must fail on the old code and pass on the new. A test that passes on both is not a regression test.
- Do not weaken, skip or delete a test. If a test is wrong, stop and report.
- `python -s` on Windows. The offline guard is not weakened.
- No live provider, credential, dataset, human record, order or capital. Fixtures only.
- Every new artifact carries `authorises: []`.
- Update `tests/offline_inventory.json` after adding a test module, with a real review reason.
- Run `python -m src.research.docs_index build` after editing `docs/**`.
- Keep temporary files in the system temp folder, never in the repository.
- Report: what changed, the exact commands and results, the findings closed, the tests added, and anything open.

## 4. Definition of done for a workstream

1. Every owned WP merged with its named tests.
2. `0` open CRITICAL and `0` open HIGH in the owned scope.
3. The acceptance evidence is attached: test names, commands, output, commit.
4. The tracking register is updated.
5. The PR description names the findings closed and the tests that fail before and pass after.

## 5. What the implementation must not do

- Add a second conductor.
- Add a model to hide an accounting defect.
- Declare a scientific result.
- Draft a human record, accept a licence, spend money or authorise a call.
- Treat a green test as evidence about markets.
- Change a historical document to fit a new design.
- Rewrite a frozen V001/V002 artifact in place.

## 6. Files in this folder

- `COORDINATION_AND_GIT.md` — the branch, commit and review rules.
- `TRACKING_REGISTER.md` — the 25 WPs and their state.
- `ACCEPTANCE_CHECKLIST.md` — G0–G5, in checkable form.
- One prompt per workstream, named above.
