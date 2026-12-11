# Workstream H — Security hardening

## Mission

Close the confirmed path, injection and supply-chain weaknesses that do not require a scientific decision. This is cheap work that prevents a later rewrite.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-21, WP-22, WP-23.
- `../specialists/S13_security_adversarial.md` and `../specialists/S13_findings.json`.
- `../challenges/C3_security_adaptation.md`.
- `../SECURITY_AUDIT.md`.
- `src/research/artifact_v1/`, `src/research/lab_v1/campaign.py` (path handling), `src/research/source_v1/transport.py`, `.github/workflows/`, `requirements*.txt`, `AGENTS.md`.

## Branch and ownership

Branch `impl/v1-security`, cut after G0 (wave 1).

You own:

- new `src/research/artifact_v1/paths.py`, `write.py`;
- `src/research/lab_v1/campaign.py` path-handling helpers only (coordinate with A, which owns `run`/`status`);
- `src/research/source_v1/transport.py` (User-Agent only);
- `.github/workflows/`, `requirements*.txt`, `.gitignore`, `AGENTS.md` (split only);
- new `tests/test_paths_v2.py`, `tests/test_injection_disclosure.py`, `tests/test_supply_chain.py`.

You must not edit `operational.py` (B owns the prompt wrapping), `provider_transport.py` (C), `programme.py` (A), `repro.py` (G) or any engine.

## Tasks

### WP-21 — Paths and writes

- `safe_relative`: reject absolute, drive, UNC, `..`, resolved outside base, symlink/junction, casefold collision.
- IDs `[A-Za-z0-9_-]{1,64}`; no separator or dot.
- `atomic_write_once`: `O_CREAT|O_EXCL`, flush, fsync, no manifest after a crash.
- Temp under a private per-run directory, removed on success.

### WP-22 — Injection and disclosure

- Specify the `UNTRUSTED_DATA` wrapper and the rule that retrieved text and memory never carry instructions.
- Specify that a model output path is an identifier, never a filesystem input; no tool use in generation.
- `disclosure.evaluate(payload, licence, provider)`: licensed data needs an owner-decision hash and zero-retention; otherwise refuse.
- Audit records hold hashes and counts only; logs redact bodies and credentials.
- Implement the wrapper where you can do so without editing B's files: provide the helper and the tests. B wires it in `operational.py`; record a cross-component request.

### WP-23 — Supply chain and CI

- Pin every action by SHA; least privilege; no `pull_request_target`; no credential cache.
- Requirements hashes or a lock file; remove an unused dependency; vendor or remove `nexustrade` if unused.
- Split `AGENTS.md` into a short operating file (≤300 lines) and `docs/history/agent_rules_2026.md`. Delete no rule.
- `.gitignore`: `.mcp.json`, `.vscode/`, `.claude/worktrees/`, local scratch.
- `source_v1` User-Agent includes a contact from config.

## Tests

- `../` refused; `C:\` refused; UNC refused; junction refused; `E01/e01` refused.
- Crash leaves no manifest.
- An injected instruction cannot change an output schema (helper-level test).
- Licensed payload without a decision refused.
- Audit has no body.
- Workflow actions pinned; permissions least privilege.
- Requirements hashes present.
- `AGENTS.md` under the size limit.
- UA contains a contact.

Each test must fail on the base commit.

## Acceptance — G1-H, G2-H

- S13-F07/F09/F14, S03-F02 and C3-F03 reverse.
- The offline guard still runs exactly as before.
- No rule is deleted from `AGENTS.md`.
- No live service or credential is used.

## Prohibited

- Calling the guard a sandbox.
- A secret in a workflow.
- Deleting historical rules.
- A path helper that only checks a string prefix.

## Report

State the files, the tests, the findings closed, the cross-component request for B, the CI changes and the remaining supply-chain risk.
