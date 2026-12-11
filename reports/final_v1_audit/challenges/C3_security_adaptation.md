# C3 — Independent challenge: security and adaptive orchestration

**2026-12-10. Commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Read-only audit; no production change.**
**Targets:** S13 (security), S12 (orchestration), with S01A, S04 and S11 where their claims meet the same boundary.

## 0. Summary

The security specialist is directionally right and the orchestration specialist is right on the two integration claims that matter. Both overstate some severities and understate one thing: the system's own word `VERIFIED` is doing work that no key supports.

I reproduced four claims independently: the provider can dispatch three attempts while reserving one call (3.840198 USD possible against 1.280066 reserved); `role=None` bypasses the role check and a returned model is ignored; an adaptive child lacks `comparison_family` and its declaration row is refused by `Ledger.append` as `TRIAL_FIELDS`; and a source-spec edit changes the campaign plan hash while `status` still returns `VERIFIED`.

I also found a defect that neither specialist names. `campaign.status` verifies the ledger **count**, not the ledger **outcomes**. I flipped one `TEMPER FAIL` trial to `PASS`, recomputed the hash chain, and `status` returned `VERIFIED`. That is a concrete silent alteration of trial evidence, and it is cheaper to fix than signing every artifact.

The correct threat model is not a remote attacker. It is a compromised or mistaken AI agent, an untrusted manifest or memory entry, and a future reader who cannot tell an owner-approved run from an edited one. Under that model, S13-F01 is CRITICAL **as a claim of verification**, not as a confidentiality breach. The fix is one owner-signed anchor per accepted run, with `UNANCHORED` shown honestly, plus a ledger-to-result cross-check. A transparency log, per-artifact signatures and a database registry are not justified before the pilot.

**Single most important recommendation:** before the 10-experiment pilot, add one owner-signed `anchor.json` over `plan.json`, `summary.json`, `trials.jsonl` and `confirmation.json`; make `status` report `ANCHORED` or `UNANCHORED` and never `VERIFIED` without an anchor; and make `status` re-derive every ledger outcome from the stage result it names.

## 1. Method and threat model

### 1.1 What I ran

All diagnostics ran with `python -s` in a temporary directory. No provider, CLI, source or external service was called. The full commands and outputs are in Appendix A.

- A fake transport probe of `AuthorisedProvider` (budget, retries, role, returned model, replay).
- An adaptation probe that builds a declared child and attempts to append its ledger row.
- A path probe against `campaign._spec_path`, plus Windows case and reserved-name tests.
- A ledger rewrite probe.
- A three-experiment `lab_v1 demo` in temp, used only as a run fixture; then `status`, a source-spec edit, `check`, and a ledger outcome flip.

I did not run the guarded suite or a live provider. I did not open credentials, `.env`, `.mcp.json` or local agent configuration.

### 1.2 Threat model that justifies severity

Research OS is a single-owner local system. The relevant adversaries are:

1. **A compromised or mistaken agent.** An AI agent runs the commands, writes manifests, edits specs and can call providers. It is the most realistic writer of a false record. A hash chain that the writer can recompute gives no evidence against this adversary.
2. **An untrusted input.** A downloaded manifest, a document, a model reply or a memory entry can carry paths, instructions or claims. It must not become a command, a path or an instruction.
3. **A future reader.** A collaborator, reviewer or the owner six months later must distinguish a run the owner accepted from a run that was edited afterwards.
4. **Operator error.** Reusing a confirmation panel, resetting a trial count, editing a spec after a run, or authorising the wrong model is more likely than a targeted attack.

It is **not** a multi-tenant service, a remote network boundary or a hostile-OS-user model. Confidentiality of local files is not the primary asset; the integrity of a scientific claim is. That distinction changes the fix, not the severity of the integrity gap.

## 2. Verdicts on the security findings

| Claim | Verdict | Severity change |
| --- | --- | --- |
| S13-F01 unkeyed hash chains; writer can rewrite and re-hash; `status` still `VERIFIED` | **Upheld, reframed.** I reproduced a ledger outcome flip that `status` accepts. | CRITICAL stays, but the fix is one owner anchor, not signatures on every artifact. |
| S13-F02 no cross-campaign registry; repeated hypothesis, reset count, confirmation reuse | **Upheld in substance; overstated in framing.** | CRITICAL for the 100-experiment programme; **HIGH for the 10-experiment pilot**. |
| S13-F03 retry reserves one call but dispatches three | **Upheld and reproduced.** | HIGH stays. |
| S13-F04 caller transport, unchecked model, `role=None` | **Split.** | HIGH for identity binding; **MEDIUM for `role=None`**; the "only place a credential is read" claim is a doc issue, not a vulnerability. |
| S13-F05 any env var accepted as credential | **Upheld; lower than HIGH.** | **MEDIUM** once the transport is closed; HIGH only if caller transports remain. |
| S13-F06 no data-classification gate | **Upheld.** | HIGH, but only when licensed or private text can reach a prompt. |
| S13-F07 unvalidated ids as path components | **Partly refuted.** Campaign id is not a path component in `lab_v1`; experiment id and spec path are. | HIGH for experiment id/spec escape; add case-collision and UNC. |
| S13-F08 unauthenticated review records and handoff seals | **Upheld.** | **MEDIUM for exploratory**, HIGH for documentary/confirmatory. |
| S13-F09 unignored local config; AGENTS.md supply chain | **Upheld, with one severity raise.** | AGENTS.md truncation is **HIGH governance**, not MEDIUM. |
| S13-F11 `write_once` not crash-atomic | **Upheld and reproduced.** | MEDIUM stays. |
| S13-F14/F15 dependency pinning; guard label | **Upheld.** | MEDIUM / LOW stay. |

### 2.1 S13-F01 — what is actually wrong

`artifact_v1.write_once` is a create-once file writer, not an authenticator. It adds no key, and `status` recomputes the same hashes from the same files (`src/research/lab_v1/campaign.py:695`). A writer who can edit a file can recompute the chain.

I reproduced the weakest version of the attack. On a copied synthetic run, I changed one ledger record from `TEMPER FAIL` to `PASS`, recomputed `seq`, `prev` and `hash`, and ran `status`:

```text
flipping 8 EXP-C TEMPER FAIL
rewritten
{"status": "VERIFIED", ... "configurations": 24, "records": 20, ...}
```

This is not just an unkeyed hash. `status` checks `counted["configurations"]` and re-verifies result files against hashes in the summary, but it never compares a ledger row's `outcome` to the classification in the stage result the row names. The ledger's `result_sha256` is available and unused for this purpose. That is a separate, small defect: **C3-F01**.

**Verdict:** CRITICAL under the brief's definition ("permits silent tampering with selection, confirmation or prospective evidence"), because the system prints `VERIFIED` after a silent alteration. It is not a confidentiality vulnerability. The fix is proportionate: one anchor at the point of owner acceptance, plus the ledger cross-check.

### 2.2 S13-F02 — registry

`_prior` reads a declared memory root or a local memory file; it returns `count: 0` when neither has a record (`campaign.py:382`). No module in `lab_v1` contains a run or confirmation registry. A second campaign in a new output directory starts a new ledger, a new PBO family and a new trial count. That is confirmed by code and by S12/S13 runs.

But a registry is not a security boundary. A compromised agent can delete it, use another checkout, or rename the hypothesis. The exact fingerprint is `sha256(mechanism|predictor|outcome)`; a paraphrase defeats it (S01A-F11, S11-F07). A registry keyed only by that fingerprint would give false assurance.

**Verdict:** CRITICAL for the programme-level claim that multiple-testing and confirmation accounting cover all trials; **HIGH for a single exploratory pilot**, where the owner can see one run. The smallest fix is a tracked, append-only programme file plus a declared `prior_runs` field, keyed by an owner-assigned `programme_id` and `hypothesis_id`, with the fingerprint as a secondary hint. It makes repetition visible; it does not prevent it.

### 2.3 S13-F03 — retry budget

Reproduced with a transport that always raises `TIMEOUT` and `max_retries=2`:

```text
error: PROVIDER_FAILED:TIMEOUT: model=gpt-6.1-sol adapter=CODEX_CLI attempts=3
attempts: 3 calls: 1 reserved: 1.280066 one_worst: 1.280066 possible: 3.840198
```

`_check_budget` reserves once before the loop (`provider_transport.py:194`), and the loop can dispatch `max_retries + 1` times (`:210`). Token accounting is understated for the same reason. **HIGH stands:** the owner's declared money ceiling is not a worst-case bound.

### 2.4 S13-F04 — transport, role and model identity

Reproduced:

```text
role=None accepted: True
returned model recorded: False | record keys: [... 'model_id', 'adapter' ...]
```

`complete(..., role=None)` skips the role check (`:212`); `_validate_reply` ignores a `model` field (`:280`); the audit records the authorised `model_id`, never a returned one. A different model's reply is accepted without a visible mismatch.

Two corrections to S13's framing:

- **Caller-supplied transport is a design smell, not an untrusted boundary.** The caller is in-process trusted code. The real issue is that the provider layer cannot prove which model answered, and the audit cannot show it. A closed factory is the right fix, but the severity comes from identity, not from "untrusted injection".
- **`role=None` is MEDIUM.** The production caller (`operational.py`) passes a role. The risk is a future caller forgetting it, which makes a critic call under a generation authorisation. That is an audit and role-separation defect, not an immediate privilege escalation.

The "`provider_transport.py` is the only place a model credential is read" claim in `AGENTS.md` is false as written: `jev_navigation_integration_v1/workspace.py:144` reads `TYPESAFE_API_KEY` directly, and `opportunity_scout/providers.py:86` does too. Whether TypeSafe is a *model* provider is unverified, but the same sentence also says it is the only place a transport is called, which is plainly false across `source_v1` and `opportunity_scout`. Correct the record; do not treat this as a key leak.

### 2.5 S13-F05 and S13-F12 — credentials and infinite budget

Reproduced: `credential_from_env("AWS_SECRET_ACCESS_KEY")` returns a credential, and `authorisation(..., max_usd="inf")` is accepted with `max_usd: "inf"`. Both are real. They are **MEDIUM** while the transport is caller-supplied and the owner writes the authorisation; they become HIGH if a compromised caller can choose the variable and the transport. The fix is small: an adapter-to-variable allowlist, a deny-list for cloud/CI names, `Decimal` or integer micro-USD, and `is_finite` with a declared maximum.

### 2.6 S13-F06 — data classification

The generic provider has no data-class or licence field. The older Jev path does (`allowed_data_classification`, `disclosure_approved`). Sending a licensed panel row or a licensed document passage to a vendor would breach a licence, and the current layer cannot refuse it. **HIGH** once real data is used. Keep it P1, not P0: the exploratory Scout prompts in the pilot need not contain licensed rows, but Jev interpretation of a real result might.

### 2.7 S13-F07 — paths, with a correction

S13 says campaign ids are used as path components. In `lab_v1/driver.py`, the path component is `experiment["id"]` (`driver.py:34`); `campaign_id` goes into ledger records and the summary, not into a path. The exploitable identifiers are the experiment id and the spec path.

I confirmed the spec path escape:

```text
relative escape accepted: ...\outside.json inside base: False
absolute path accepted: ...\outside.json inside base: False
```

`_spec_path` resolves the value and checks `is_file()` only (`campaign.py:53`). A manifest can read any JSON file on the machine. A UNC path is a PLAUSIBLE SMB-request trigger on Windows, but I did not test one. Combined with a dataset path in the spec, a malicious manifest can make a run read a private panel. **HIGH** for an untrusted manifest, MEDIUM if manifests are always owner-written.

Two Windows-specific gaps that S13 does not name:

- **Case-insensitive collision.** The duplicate check is exact-string (`campaign.py:150`). On NTFS, `E01` and `e01` are the same directory. `Path("e01").mkdir()` followed by `Path("E01").exists()` returned `True` on this host. Two experiments can collide in `work/`; `write_once` fails closed on different bytes, so the likely outcome is a confusing refusal, not silent mixing, but identical bytes are silently shared.
- **Reserved names.** `CON` as a directory name was accepted on this host, so I do not report it as a live defect; it remains a portability risk.

### 2.8 S13-F09 — instruction supply chain

`AGENTS.md` is 144,293 bytes. The runtime loader truncated it in this session at about 19,846 estimated tokens, and the truncation cut rules. An agent that does not see a rule cannot follow it. This is a **HIGH governance** issue even though it is not a classic vulnerability: the file is the operating contract, and it is silently partial. Split it, keep history in `docs/history/`, and add a CI size check. Also add `.mcp.json`, `.vscode/`, `.claude/`, `.agents/` and `.freebuff/` to `.gitignore`; the current file ignores `.env` and `.research` but not these.

### 2.9 What is already good

- CI has `permissions: contents: read`, pins actions by commit SHA and sets `persist-credentials: false` in both workflows.
- Provider audit records contain metadata only: request hash, counts, model, adapter, credential **source name**, reservation. No prompt, reply or credential value.
- `Credential.__reduce__` refuses serialisation and `__repr__` redacts.
- Replay requires a recorded reply; it is not a live fallback.
- `write_once` uses `xb` plus `fsync`, so two concurrent writers cannot both create the same file.
- The Level A path already uses SSH signatures with trust outside the checkout; that is the pattern to reuse, not a new one.

## 3. Verdicts on the orchestration findings

### 3.1 S12-F01 / S04-F01 — handoff is a gate, not a binding

Confirmed by code. `campaign._validate` verifies the handoff's seal, readiness, route and dataset hash (`campaign.py:121-137`), then validates the experiments independently (`:143-183`). It never compares an experiment id, hypothesis, family or spec content with the handoff. `consumer.build` copies only `EXPERIMENT_FIELDS` and rebinds `specs` to a caller-supplied map of non-empty strings (`consumer.py:36,100`). The handoff's measurement plan is not an experiment field, so it is discarded.

**Verdict: HIGH.** The executed experiment is not provably the reviewed claim. This is the most important integration defect in the audit. The fix is larger than S12 implies: a spec-path map is not a measurement binding. The handoff must carry content hashes of the exact stage specs, or the consumer must compile them from the card and record the mapping. Anything less remains a declaration.

### 3.2 S12-F04 — adaptive children cannot execute

Confirmed independently:

```text
proposal: PROPOSED | child keys: ['family','hypothesis_id','id','review_tier','specs','tags']
has comparison_family: False
ledger append refused: LabError TRIAL_FIELDS
```

`adaptation._child` omits `comparison_family` (`adaptation.py:180`), which `LAB_CAMPAIGN_V002` requires. `ledger_rows` emits a `kind: ADAPTIVE_DECLARATION` row (`:300`) that does not match `Ledger._record`'s exact field set. There is no CLI command that runs a child. **HIGH stands.** The system can propose a child and cannot execute it; "bounded adaptive research" is a library, not a conductor.

### 3.3 S12-F05 — status after a spec edit

I reproduced it end to end:

```text
original status: VERIFIED, plan bb378ff4...
edited specs/whetstone_c.json minimum_ic 0.01 -> 0.02
check: READY, plan 3d2b8df2...
status of unchanged run: VERIFIED, plan bb378ff4...
```

The run is internally consistent; the manifest no longer describes it. **I downgrade this to MEDIUM.** `run` refuses a changed manifest because the plan hash differs, so the old run cannot be extended. The harm is a reader who assumes the current manifest and the run are the same study. The fix is optional: `status --manifest` re-derives the plan and compares; without it, report `MANIFEST_NOT_BOUND` rather than a bare `VERIFIED`. That is one day, not a redesign.

### 3.4 Other S12 findings

S12-F02 (no card-to-spec compiler) is the other half of F01 and is confirmed by `consumer._spec_map`. S12-F03 (memory root read-only) follows from `_prior` reading the root and `memory.append` writing the local `armoury.jsonl`; I did not run the cross-campaign case, but the code supports the claim. S12-F06 to F10 are plausible and outside the two claims I was asked to test; I mark them **not independently challenged** rather than accepted.

## 4. New findings

### C3-F01 — `status` does not cross-check ledger outcomes (HIGH)

`campaign.status` re-counts configurations and re-verifies result files, but never compares a ledger row's `outcome`/`status` with the classification in the result named by `result_sha256`. Reproduced by flipping `EXP-C TEMPER FAIL` to `PASS` and re-hashing. **Fix:** for every ledger row with a `result_sha256`, load the result and require its classification to match the row's outcome; for a declaration row, require the declared child to exist. Refuse a mismatch as `LEDGER_RESULT_MISMATCH`. This closes the most direct silent alteration, even without a key.

### C3-F02 — case-insensitive id collision (MEDIUM)

`_validate` checks exact-string uniqueness; Windows treats `E01` and `e01` as one directory. **Fix:** casefold every id for uniqueness and apply the identifier regex; reject a collision before `mkdir`.

### C3-F03 — absolute and UNC spec paths (HIGH for untrusted manifests)

`_spec_path` accepts `../` and absolute paths and does not require containment; I did not test a UNC form. **Fix:** require a relative path, resolve, require `is_relative_to(base)`, reject drive-absolute and UNC forms, and apply the same rule to dataset and confirmation manifests.

### C3-F04 — `write_once`/`read_json` do not enforce the link policy (MEDIUM)

`out_path` rejects symlinks and junctions in every path part, but `write_once` and `read_json` do not call it. A caller that does not pre-check can read or write through a junction. **Fix:** call `out_path` inside both, and check the final path is not a symlink.

### C3-F05 — a fingerprint-keyed registry is evadable (design)

The exact fingerprint is a hash of three strings. A paraphrase, a different predictor name or a changed outcome wording evades it. **Fix:** key the registry by an owner-assigned `programme_id` and `hypothesis_id`, record the fingerprint as a hint, and require a `prior_runs` declaration at `check`. Treat the registry as a disclosure tool, not a proof of uniqueness.

### C3-F06 — the anchor must be an owner act, not a writer act (design)

If the agent that writes the run also holds the signing key, the anchor proves nothing. The key must be outside the checkout and the agent's reach; the owner signs once at acceptance. `status` should report `ANCHORED`/`UNANCHORED` and never `VERIFIED` without an anchor. A pilot run can be `UNANCHORED` and explicitly non-citable; that is honest.

### C3-F07 — AGENTS.md is silently partial (HIGH governance)

The 144 KB file exceeds the loader and loses rules. Split it under 12,000 characters, archive the history, and add a CI size check. This is a change to the operating contract, not to science.

### C3-F08 — memory can carry instructions into Scout (MEDIUM)

S11-F06 shows stored lessons enter the generation prompt as instructions. Memory and retrieved documents must be rendered in a data block with a system-level statement that their contents are not instructions, and a test should inject "ignore previous instructions" and require the output schema to be unchanged. This is a real prompt-injection path; it does not require a live provider to test with a fixture.

## 5. The smallest fix set before the pilot

These are the changes that alter a real decision in the first ten experiments. Each is smaller than the corresponding S13 work package.

1. **One anchor, one signature.** `anchor.json` over the canonical hashes of `plan.json`, `summary.json`, `trials.jsonl`, `confirmation.json` and the declared result set; detached SSH signature by the owner; `status` reports `ANCHORED`/`UNANCHORED`; `ops.index` shows it. Do not sign every artifact. (M)
2. **Ledger cross-check.** Every ledger row's outcome equals its stage result's classification; a declaration row names an existing child. (S)
3. **Provider identity and budget.** `role` required and equal; `model_returned` checked when present, `REQUESTED_ONLY` otherwise; reserve `(max_retries+1) × worst`; finite micro-USD; credential allowlist. (M)
4. **Handoff binding.** The plan carries `handoff_sha256` and per-experiment spec content hashes; `_validate` refuses a mismatch; `consumer` refuses a caller-supplied spec map that does not match the handoff. (M/L)
5. **Programme registry.** A tracked append-only JSONL with `programme_id`, `hypothesis_id`, dataset hash, selection range, confirmation range; `check` requires `prior_runs`; confirmation use is keyed by dataset and range. (M)
6. **Windows paths.** Casefold ids, allowlist regex, relative-only specs, containment, and link checks in `write_once`/`read_json`. (M)

Items 1–3 are P0 for the pilot. Items 4–5 are P0 for claiming the pilot is a *reviewed* study or that its trial count is complete. Item 6 is P1, but the casefold check is cheap and prevents a confusing failure.

## 6. What not to build yet

- A transparency log or RFC 6962 tree head. One owner, one key, one anchor.
- Per-artifact signatures. The anchor covers the artifact hashes.
- A keyed MAC in the OS credential store. It adds key management and does not help if the agent can call the store.
- A database-backed registry or cross-machine merge. A tracked JSONL file is enough for 100 experiments.
- A plugin system for transports. A closed `transport_for(adapter)` factory in the same module is enough; add vendor SDKs only when a live adapter is built.
- A container sandbox for the offline guard. Fix the label instead; the guard is not a hostile-code sandbox.

## 7. Unresolved and owner decisions

1. **Will the owner hold an SSH signing key and sign an anchor at acceptance?** If not, the pilot must be labelled `UNANCHORED` and cannot be cited as verified. This is an owner act, not an engineering task.
2. **Is TypeSafe a model provider?** If yes, `AGENTS.md`'s "only place a model credential is read" is false. If not, the "only place a transport is called" half is still false. Correct the record either way.
3. **Will the pilot's confirmation be labelled `EXPLORATORY_CONFIRMED`?** S09 finds the confirmation DSR basis inconsistent with selection; the label affects R-07. This is a scientific decision for the principal, not a security one.
4. **One programme or several?** The registry design depends on whether all 100 experiments share one repo/root or are split by theme. The owner should decide before the registry is built.
5. **Is Windows the only execution platform?** The casefold and path fixes are needed for CI even if the owner runs only Windows.

## Appendix A — diagnostics

All outputs in `%TEMP%\c3probe`, `%TEMP%\c3demo`, `%TEMP%\c3ledger` (Git Bash `/tmp` paths; Python used the Windows form).

**Provider probe** (`probe.py`):

```text
error: PROVIDER_FAILED:TIMEOUT: model=gpt-6.1-sol adapter=CODEX_CLI attempts=3
attempts: 3 calls: 1 reserved: 1.280066 one_worst: 1.280066 possible: 3.840198
role=None accepted: True
returned model recorded: False
inf budget accepted: inf
AWS env name accepted: yes, source: AWS_SECRET_ACCESS_KEY
none-hash replay: {'json': {'ok': 1}}
```

**Adaptation probe** (`probe.py`):

```text
proposal: PROPOSED | child keys: ['family','hypothesis_id','id','review_tier','specs','tags']
has comparison_family: False
ledger append refused: LabError TRIAL_FIELDS
```

**Path and ledger probe** (`probe2.py`):

```text
relative escape accepted: ...\outside.json inside base: False
absolute path accepted: ...\outside.json inside base: False
reserved CON mkdir accepted
case collision E01 exists: True
before: [('cfg1','PASS'), ('cfg2','PASS')]
after rewrite: [('cfg1','FAIL'), ('cfg2','FAIL')]
partial blocked: ArtifactError FILE_EXISTS:partial.json
```

**Status and tamper probe** (`lab_v1 demo`, then `status`, `check`, ledger flip):

```text
original status: VERIFIED, plan bb378ff4...
edited minimum_ic 0.01 -> 0.02
check: READY, plan 3d2b8df2...
status of unchanged run: VERIFIED, plan bb378ff4...
flipping 8 EXP-C TEMPER FAIL
status after ledger flip: VERIFIED, configurations 24, records 20
```

The demo is synthetic and is used only as a run fixture. It establishes no scientific result.

## Appendix B — references

- Saltzer, J. H. and Schroeder, M. D. (1975). "The Protection of Information in Computer Systems." *Proceedings of the IEEE* 63(9), 1278–1308. Design principles: least privilege, fail-safe defaults, complete mediation. Class: ESTABLISHED-THEORY.
- NIST (2022). *Secure Software Development Framework (SSDF) Version 1.1*, NIST SP 800-218. Integrity and provenance practices. Class: ENGINEERING-JUDGEMENT.
- OWASP (2025). *Top 10 for Large Language Model Applications*: LLM01 prompt injection, LLM02 insecure output handling, LLM06 excessive agency. Class: ENGINEERING-JUDGEMENT.
- RFC 6962 (2013), *Certificate Transparency*, signed tree heads. Cited only to explain why a transparency log is unnecessary here. Class: ESTABLISHED-THEORY.
- OpenSSH `PROTOCOL.sshsig` (OpenBSD). Detached signatures over arbitrary files. The repository already uses this in `study_readiness_v1/approval.py`. Class: ENGINEERING-JUDGEMENT.
- OpenAI (2026-11-17). "Introducing GPT-6.2 Astra and Sol"; `developers.openai.com/api/docs/models/gpt-6.2-astra`. Used only for the registry-staleness cross-reference; access 2026-12-10. Class: REPORTED.
- Repository records: `S13_security_adversarial.md`, `S12_orchestration.md`, `S01A_scout_generation_architecture.md`, `S04_findings.json`, `S11_findings.json`; `reports/implementation_v001/READINESS.md`.
