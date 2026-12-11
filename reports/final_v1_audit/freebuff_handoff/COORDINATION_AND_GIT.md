# Coordination and Git discipline

## 1. Repository and branches

- Base: `main` at `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`, or the commit the owner names as the implementation base.
- Integration branch: `development/v1-implementation`. Create it from `main` once, before W0.
- Each workstream: `impl/v1-<name>`, cut from `development/v1-implementation`.
- The integration agent merges a workstream only after its gate.
- Never merge to `main` in this programme. The owner decides the release.
- Never force-push a branch that another agent has based work on.

## 2. Commits

One commit per coherent change. The message says **why**, not only what.

```
<area>: <imperative summary>

<one or two sentences: the defect and the property the change restores>

Findings: S06-F01, S06-F02
Tests: tests/test_inference_v2.py
```

Do not commit a generated report, a temp file, a credential, a `.partial` file or a local agent config. Do not use `git add -A`; stage the files of the change.

## 3. Pull requests

Each PR states:

1. Work packages and findings.
2. Files owned and files read.
3. The design decision and any deviation from the specification.
4. The tests that fail before and pass after, with the exact command.
5. The acceptance evidence.
6. Open issues and cross-component requests.
7. Confirmation that no live provider, dataset, credential or human record was used.

A PR with a skipped test, a weakened assertion, an unexplained file outside ownership or a missing evidence line is not ready.

## 4. Test discipline

- Run the smallest test that covers the change, then the workstream module.
- Do not run the full guarded suite per commit. The integration agent runs it once on the final commit.
- `python -s -m unittest tests.test_<module> -v` on Windows.
- The reviewed inventory must equal the test code. A new module needs a real reason, not "coverage".
- A calibration test states its tolerance before the run and records the seed and the Monte Carlo standard error.
- A security test uses a safe local fixture. It never attacks an external service.

## 5. Evidence

Every claim in a PR carries one of: `VERIFIED-CODE` (path:line), `VERIFIED-RUN` (command + output), `RECORDED` (a repository record), `REPORTED` (an external source with date), `PROPOSED`, `UNVERIFIED`.

A green test is `VERIFIED-RUN` for the code path. It is not evidence that a financial mechanism exists.

## 6. File ownership

The table in `../WORKSTREAM_DEPENDENCIES.md` is binding. If you need a change outside your ownership:

1. Do not edit the file.
2. Write a `CROSS-COMPONENT` entry in `TRACKING_REGISTER.md` with the file, the reason and the owner.
3. Continue on the part you own.
4. The integration agent schedules the change.

## 7. Contract changes

A field name or refusal code in `../INTERFACE_AND_SCHEMA_CONTRACTS.md` is frozen at G0. A change needs:

1. A written reason.
2. A version bump or a new schema name.
3. A migration note for any old record.
4. Notification to every owner.
5. A rebase and re-run by the affected branches.

No silent field. No silent enum value.

## 8. Windows and environment

- Git Bash. Use POSIX syntax. Paths with forward slashes.
- `python -s` is required because a user-site `glcontext` breaks the offline guard.
- Do not use `sudo`, `doas` or `pkexec`.
- Start any local server on `127.0.0.1`, never `0.0.0.0`.
- Keep temp files under the system temp directory and delete them.

## 9. Secrets and external services

- Never read `.env`, `.mcp.json`, `%LOCALAPPDATA%\ResearchOS`, `~/.codex`, `~/.claude`, `~/.gemini`, a keyring or a token store.
- Never print, copy or summarise a secret value.
- Never call a provider, CLI or external endpoint. Use a fixture.
- Never acquire a dataset, accept a licence or sign a record.
- If a scan finds a possible secret in tracked content, record the file, the line and the pattern label only. Do not reproduce the value.

## 10. Stop conditions

Stop and report if:

- a gate fails and the fix needs a contract change;
- a test must be weakened to pass;
- a fix needs a live provider, dataset or human record;
- you need a file you do not own;
- a calibration misses its band and the only way to pass is to tune the threshold;
- two workstreams disagree and the integration agent cannot resolve it in one day.

A correct stop is a result. A silent workaround is a failure.

## 11. Handover to the integration agent

At the end of a workstream, leave:

- the branch and the PR;
- the exact test command and its output;
- the findings closed, by ID;
- the findings opened or re-graded;
- the contract changes requested;
- the remaining risk;
- the next workstream's dependency state.
