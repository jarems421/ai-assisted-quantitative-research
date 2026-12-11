# Security audit

**No confirmed real secret was found in tracked content or history. No external service was attacked. No credential was read. The two committed EC keys are explicitly fictional loopback TLS fixtures.**

## 1. Threat model

Research OS is a single-owner local research system. The realistic threats are:

1. **A mistaken or compromised agent** writes a result, a spec or a memory record that is wrong or self-serving.
2. **A malicious document or web page** injects instructions into a prompt or a stored record.
3. **A malicious or compromised dependency** executes with the owner's rights.
4. **A caller error** sends licensed data to a provider, or spends beyond a ceiling.
5. **A race or a partial write** corrupts a ledger or a result.
6. **A re-run** hides a failed attempt or reuses a confirmation panel.
7. **A provider alias** serves a different model from the one authorised.

The threat model does **not** assume a remote multi-tenant attacker, a hostile OS administrator or a network service. It does assume that a research agent can make mistakes and that a writer with local access can be wrong.

Severity is judged against this model. A finding that requires a malicious local writer with full filesystem access is still material if the system claims tamper evidence; it is not a remote vulnerability.

## 2. Trust boundaries

| Boundary | Trusted side | Untrusted side | Current control | Gap |
| --- | --- | --- | --- | --- |
| Owner → provider | Owner, budget | Vendor, network | Authorisation record, ceiling | No transport, no identity check, retry under-reserve |
| Document → prompt | Code, schema | Web page, PDF, memory | Delimiters? | No uniform untrusted wrapper |
| Model → code | Schema | Model text | JSON parse | A path from a model is not treated as an identifier |
| Agent → artifacts | Code | Agent | Hash chain, create-once | Unkeyed; status checks count not outcomes |
| Campaign → programme | Conductor | Caller | Plan hash | No programme registry; handoff outside plan |
| Dataset → claim | Builder | Caller declaration | Hash, eligibility | Provenance is a label |
| Review → campaign | Human | Typed name | `reviewer_kind` | SOFTWARE records accepted for M; no signature |
| Provider → audit | Code | Vendor | Metadata only | A billed invalid reply leaves no record |
| CI → repo | Workflow | PR | Tests | Actions not SHA-pinned; permissions broad |

## 3. Confirmed findings

### CRITICAL

**S13-F01 — Unkeyed hash chains.** Every artifact is an unkeyed SHA-256 chain. A writer can rewrite a result and recompute every hash. `status` still reports `VERIFIED`. The chain proves internal consistency, not authorship. **Fix:** WP-02, one owner-signed root manifest outside the tree; `UNANCHORED` when no key.

**S13-F02 — No cross-campaign registry.** A new output directory resets the trial count; a confirmation panel can be reused; a failed attempt can disappear. **Fix:** WP-01, append-only programme with a plan and confirmation one-use.

**C3-F01 — Status verifies the count, not the outcomes.** A flipped `TEMPER FAIL` to `PASS`, with a recomputed chain, returned `VERIFIED`. This is the most direct scientific-integrity defect. **Fix:** WP-03, re-derive every outcome from the result body.

### HIGH

- **S13-F03 / C3:** the retry loop reserves one call and can dispatch three. Probe: `attempts=3 reserved=1.280008 ceiling=1.344008 possible=3.840024`. A spend ceiling can be exceeded by a factor of three. **Fix:** WP-10, reserve `(1+retries) × worst`.
- **S13-F04 / C3:** a caller-supplied transport, no returned-model check, `role=None` bypass. A reply naming `a-different-model` was accepted and not recorded. **Fix:** WP-09, closed transports, required role, identity check.
- **S13-F06:** no data-classification or disclosure gate. Licensed data could reach a vendor without a licence check. **Fix:** WP-22.
- **S13-F09:** unignored local agent config and `AGENTS.md` as a supply chain. The 144 KB file is truncated by tools; a rule can be hidden after the truncation point. **Fix:** WP-23, split the file, ignore local config.
- **S02-F02–F05:** no vendor transport; one role cannot serve two; ceilings per object; threads overshoot. **Fix:** WP-09/10.
- **S04-F02:** M requirements accepted from `SOFTWARE` reviewers. **Fix:** WP-17.
- **S10-F01:** the Battle bridge trusts a self-declared hash. **Fix:** WP-18.

### MEDIUM

- **S13-F07 / C3-F03:** `_spec_path` accepts `../outside.json` and an absolute path; `E01` collides with `e01` on Windows. **Fix:** WP-21.
- **S13-F05:** any environment variable can be named as a provider credential. **Fix:** WP-09 allowlist.
- **S13-F08:** review records and handoff seals are unauthenticated. **Fix:** WP-17 optional signature; state it is attestation.
- **S13-F11:** `write_once` is not crash-atomic. **Fix:** WP-21.
- **S13-F14:** dependencies version-pinned but not hash-pinned. **Fix:** WP-23.
- **S02-F08/F15:** a billed invalid reply leaves no record; replay `None` matches any prompt. **Fix:** WP-10.
- **S11-F06:** stored lessons enter the prompt as instructions. **Fix:** WP-22.

## 4. What is already good

- The source-retrieval transport refuses redirects, non-public addresses, unframed bodies and unexpected encodings. It pins the address. It records `authenticity: UNKNOWN`.
- The CI permissions are read-only for the main workflows; no `pull_request_target` was found.
- No real secret was found in tracked content or history.
- The offline guard blocks network access in the reviewed test modules. It is a guard, not a sandbox; the code says so in the tests, and the docs should say so.
- Create-once writes and hash chains make accidental edits visible. The gap is deliberate tamper evidence, not accident detection.
- The Level A signature design keeps trust outside the checkout. It is the right shape; it is not wired to a study.

## 5. Severity and proportionality

A malicious local writer with full filesystem access can always rewrite the code. The anchor does not stop that; it makes a rewrite visible to a verifier who holds the public key. That is the right scope.

Do not build a transparency log, a remote attestation service or per-artifact signatures for V1. Do build:

1. one anchor per run;
2. outcome re-derivation;
3. a programme registry;
4. required role and model identity;
5. `(1+retries)` reservation and a cross-process ledger;
6. a disclosure gate;
7. path hardening;
8. SHA-pinned CI.

## 6. Residual risk after the programme

- A writer who controls the signing key can still forge an anchor. The key is the trust root; keep it offline.
- A model can still produce a plausible but false interpretation. Jev is advisory; the deterministic record is authoritative.
- A licensed data leak cannot be undone. The disclosure gate reduces the chance; it does not erase a leak.
- A dependency compromise is not fully prevented by pinning. It is detected late, not never.
- The guard is not a sandbox. Do not run untrusted code under it.

## 7. What the audit did not do

- No penetration test of an external service.
- No live credential, endpoint or CLI.
- No exploit of a real data store.
- No claim that a fixed finding makes the system secure. It removes a known defect.

## 8. Finding map

| Finding | Severity | Work package |
| --- | --- | --- |
| S13-F01 | CRITICAL | WP-02 |
| S13-F02 | CRITICAL | WP-01 |
| C3-F01 | CRITICAL | WP-03 |
| S13-F03 | HIGH | WP-10 |
| S13-F04, C3-F02 | HIGH | WP-09 |
| S13-F06 | HIGH | WP-22 |
| S13-F09 | HIGH | WP-23 |
| S13-F07, C3-F03 | MEDIUM | WP-21 |
| S13-F11 | MEDIUM | WP-19/21 |
| S13-F14 | MEDIUM | WP-23 |
| S02-F08/F15 | MEDIUM | WP-10 |
| S11-F06 | MEDIUM | WP-22 |
