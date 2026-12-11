# S13 — Security and adversarial vulnerability assessment

**Commit audited:** `a9422d0b6e55dfe3fcd302d94da828923a8c18e1` (merge of PR #50). **Date:** 2026-12-10. **Scope:** the whole repository, its history, its trust boundaries, supply chain and CI. **Method:** read-only code inspection, targeted local diagnostics in the system temporary folder, OSV advisory queries. No provider call, credential store, external service or restricted dataset was touched. **Production was not modified.**

## 0. Summary

The repository has a strong *control-spine* security posture: one pinned source-transport with public-address pinning and no redirects; create-once artifacts with symlink and junction refusal; read-only CI with SHA-pinned actions; owner-signed Level A reviews whose trust anchor must sit outside the checkout; and an offline guard that removes credentials and blocks Python-level sockets and subprocesses. No confirmed real secret was found in tracked content or history. The one historical key-shaped string and the two committed EC keys are explicitly fictional loopback-test fixtures.

The weaknesses are in **what the controls do not cover**, not in the controls that exist:

- **Integrity is tamper-evident only against accident, not against a writer.** Every plan, ledger, result, memory row and Battle state is an unkeyed SHA-256 hash chain. A research or implementation agent with write access can rewrite an artifact, recompute every hash and leave `status` reporting `VERIFIED` (`S13-F01`, CRITICAL).
- **There is no cross-campaign run registry.** A new output root can repeat the same hypothesis, or reuse the same confirmation panel, and report only the favourable run; the deflated-Sharpe trial count resets per campaign (`S13-F02`, CRITICAL).
- **The provider pathway under-reserves retries and trusts a caller-supplied transport.** A ceiling of one worst-case call admits three attempts; the returned model is never checked; `role=None` skips the role check; any environment variable can be named as the credential (`S13-F03`–`S13-F05`, HIGH).
- **The new provider layer has no data-classification or disclosure gate**, although the older Jev/TypeSafe path already had one (`S13-F06`, HIGH).
- **Campaign and experiment identifiers are used as path components with no character validation**; a crafted `campaign_id` escapes the run root (`S13-F07`, HIGH).
- **Human review records and handoff seals are unkeyed typed strings**; a writer can fabricate a `HUMAN` record or re-seal an edited handoff (`S13-F08`, HIGH).

The single most important recommendation is **S13-WP01**: sign one root manifest per run with an owner-held key outside the checkout, and make `status` verify the signature. That converts the existing hash chains from accident detection into evidence that a named owner approved exactly these bytes. It is one small module and one CLI change, and it closes the largest scientific-integrity gap.

## 1. Purpose, current implementation, consumers

Research OS is a single-owner, local-first research system. The owner runs the commands; the repository is public; model and source providers are external; the artifacts are the scientific record. The security objective is therefore not multi-tenant isolation. It is:

1. **Scientific integrity** — a result, selection decision, confirmation or prospective observation cannot be silently changed by a research agent, a dependency, a document or the owner's own mistake.
2. **Authority** — no spend, provider dispatch, data disclosure, order or capital without an owner act.
3. **Confidentiality** — no credential or licensed/private text leaves the machine except through an authorised, classified path.
4. **Availability** — an interrupted write or a stale lock is recoverable without destroying evidence.

The implemented controls that matter are:

| Boundary | Implementation | What it actually enforces |
| --- | --- | --- |
| Artifact writes | `artifact_v1/__init__.py:25` `out_path`, `:51` `write_once` | Refuses symlink/junction parents and `.git`/`.env`/`.ssh`/`.aws` path parts for callers that use `out_path`; create-once bytes with `xb`, `flush`, `fsync`. |
| Dataset identity | `lab_v1/pit.py`, `lab_v1/dataset.py`, `lab_v1/quality.py` | Re-derives the panel and quality report from retained inputs; refuses a changed manifest/spec. Identity is a hash, not provenance. |
| Campaign | `lab_v1/campaign.py:95` `_validate`, `:323` `_run_stage`, `lab_v1/driver.py` | One plan hash binds dataset, specs, policy, budgets and confirmation. A changed plan is refused. Results are create-once. |
| Trial ledger | `lab_v1/ledger.py` | Hash-chained rows, fsynced append; every executed stage, error and repeat is recorded. |
| Selection | `temper_v1/pbo.py`, `lab_v1/accounting.py`, `lab_v1/campaign.py` | Grouped CSCV by declared family and policy; DSR uses the declared family count and dispersion. |
| Confirmation | `lab_v1/driver.py:184` | One create-once confirmation run on a later, disjoint panel; each fold retunes only on its own training rows. |
| Review tiers | `study_readiness_v1/tiers.py`, `lab_v1/investigation.py` | Derived tier, human-only checks, `HANDOFF_REVIEW_ROUTE_NOT_LAB` for confirmatory claims. |
| Level A signature | `study_readiness_v1/approval.py:28` `verify_signature`, `:40` `verify` | Detached SSH signature over canonical review bytes; trust file and allowed signers must be outside the packet, and outside the checkout for non-synthetic packets. |
| Memory | `armoury_v1/memory.py:82` `append` | Append-only hash chain, exact field set, symlink/junction refusal, lock, fsync, size cap. `actor_class` is `AGENT_SUMMARY` or `SYSTEM_DERIVED`. |
| Source retrieval | `source_v1/transport.py`, `source_v1/retrieve.py:55` `public`, `:476-492` | HTTPS only, all DNS answers must be global, the TCP peer is pinned to a resolved address, SNI uses the URL host, no redirects, identity encoding, byte/time ceilings. |
| Source custody | `source_custody_v1`, `quarry_v1` | Exact receipt/claim/body bytes, create-once claims, native verification. Human claims are attestations. |
| Battle | `battle_v1/ledger.py`, `lab_v1/battle_bridge.py` | State hash excludes freeze clock; one observation after the horizon; export always `execution_permitted: false`. |
| Offline verification | `offline_checks.py:1-6`, `:83-90`, `tools/guarded_shards.py` | A reviewed-test guard: clears credential environment, blocks Python sockets/subprocesses, confines writes to scratch, refuses unreviewed tests. It is not a sandbox. |
| CI | `.github/workflows/*.yml` | `permissions: contents: read`, SHA-pinned `checkout`/`setup-python`, `persist-credentials: false`, `pull_request` (not `pull_request_target`), no secrets, timeouts. |

Consumers of these artifacts are the Lab conductor, the report writer, Jev, Armoury, the Battle lifecycle and the owner. None of them re-authenticates the writer. They trust the bytes on disk, which is the central design assumption this audit tests.

## 2. Prior research and its implementation

| Prior item | Recommendation | Implemented? | Faithful? | Challenge |
| --- | --- | --- | --- | --- |
| `completion_evidence_operations_v001` | Review tiers derived, not chosen; every non-mechanical check a named human | Yes, `tiers.py`, `investigation.py` | Mostly. S04 found M records accepted from `SOFTWARE` reviewers and no campaign binding. | A typed name is not authentication. The design says so, but the workflow still treats it as a gate. |
| `AGENTS.md` provider section | `intelligence_v1/provider_transport.py` is the only place a model credential is read or a transport is called | No, literally false | `jev_navigation_integration_v1/workspace.py:139` reads `TYPESAFE_API_KEY`; `opportunity_scout/automation_v001` reads Gemini keys; `source_v1` has its own transport. | The claim should be scoped: only the *generic generation* credential; or the pathways should be consolidated. |
| `operational_completion_v001` | `repro` classifies pairs; never claim raw byte equality | Yes | Yes, but the classes are unkeyed. | A `BINDINGS_ONLY` class can hide a substantive change if the normaliser is wrong (S14). |
| `battle_v002` completion | Monitoring alert only; export grants nothing | Yes | Yes | Alert-only is correct, but a writer can rewrite the freeze clock and recompute the state (F01). |
| `source_retrieval_v001` | Exact URL, pinned public address, no redirects, stops never removed | Yes | Strong. `public()` rejects non-global addresses and all answers are checked. | DNS re-resolution after the check is prevented by pinning `answers[0]`; good. |
| `evidence_infrastructure_v001` | Dataset hash is identity, not provenance | Yes, documented | Yes | A caller who rewrites the manifest, spec and inputs can change a label and recompute; the docs admit it. No anchor. |
| Prior security review (this programme) | No secret in tracked content | Re-checked | Confirmed: only fictional test values and test-only EC keys | Scanners will flag the fixtures; add an allowlist comment. |

The important pattern: earlier work correctly separated **attestation** from **authentication** in prose, but the code has no authenticated anchor for most scientific records. The Level A review is the exception; it should be the model for the rest.

## 3. Independent research

### 3.1 Local-first agents and the integrity boundary

A content hash proves that bytes have not changed since the hash was computed. It does **not** prove who computed it. Certificate Transparency solved the same problem for logs with a signed tree head: the log is append-only, but a client trusts a signed root, not the log's own arithmetic (RFC 6962, 2013; ESTABLISHED-THEORY). Git's object model has the same property: a local `.git` can be rewritten; signed commits and tags are the anchor. Research OS currently has the Merkle-like chain without the signed head.

The threat model includes "research or implementation agents exceeding authority". Those agents have write access to the run root; the system gives them that access by design. A hash chain therefore cannot distinguish an owner's write from an agent's write. The only internally resolvable fix is an owner-held signing key outside the checkout, used on a small root manifest, plus a visible `UNANCHORED` state for runs that lack one. This is exactly the mechanism `study_readiness_v1/approval.py` already implements for Level A reviews; reuse it rather than build a second signature format.

**Implication:** without a signed root, `status = VERIFIED` means "the files are internally consistent", not "the owner approved this result". The distinction must be visible in every report.

### 3.2 Selective reporting and the multiple-testing unit

The deflated Sharpe is only as honest as the number of trials that entered the selection. The repository fixes the count *within* a campaign (`lab_v1/accounting.py`, `lab_v1/ledger.py`) and refuses to mix stage runs with base configurations. It does not fix the count *across* campaigns. A researcher can run the same hypothesis in ten output roots and report the one that passes; each root has its own ledger, its own family and its own confirmation. The plan hash does not bind prior runs. The hypothesis fingerprint exists (`operational.py:379`), but nothing enforces a global use.

This is not a subtle statistical preference. It is the classic file-drawer problem, and the system's own rules say "never understate trials after inspecting results" (`AGENTS.md`). Under the current design, the rule is procedural. A global, append-only hypothesis-run registry keyed by fingerprint and dataset hash makes it structural. The registry must be outside any single run root, owner-controlled and included in the report. A second registry is needed for confirmation panels: reusing the same later panel for a new hypothesis consumes the confirmation evidence, even if the run root is new.

**Implication:** the DSR denominator should be the registry count for the hypothesis family, not the campaign-local count, once a hypothesis has been attempted before. A campaign that cannot prove its prior-run declaration should be refused, not silently treated as fresh.

### 3.3 Provider capabilities and confused deputies

A caller-supplied transport is an untrusted callback. `AuthorisedProvider(authorisation, transport)` checks the authorisation hash, the budget and (sometimes) the role, then calls whatever callable it was given. That callable can use a different model, provider or endpoint. The authorisation record names a model, but the record is not a capability; it is a comment. Saltzer and Schroeder's "complete mediation" and "least privilege" (1975; ESTABLISHED-THEORY) imply that the enforcing layer must construct the effect, not accept it from the caller. The same argument applies to the credential: a `Credential` object is handed to the transport, so the transport can retain it.

The older Jev/TypeSafe path shows the stronger pattern: a fixed host and path (`jev_navigation_integration_v1/provider.py:16-18`), a fixed credential variable `TYPESAFE_API_KEY` (`workspace.py:139`), an owner approval bound to the exact plan and payload hashes, a data classification and `disclosure_approved` (`workspace.py:17-27`, `:93`), account evidence and a spend ceiling, one claimed attempt and a bounded raw capture. The new generic layer has none of the classification or account-evidence controls, and it accepts any transport. **The new layer is in some respects a regression from the older path.**

Official provider documentation is not needed to establish the vulnerability; it is a code-level trust-boundary defect. The remedy is a closed set of vendor transports built by the provider layer, a returned-model field read from the vendor response, per-role authorisation, and a `FixtureTransport` type that cannot be passed to a production entry point. For CLI adapters that cannot report the served model, the record must say `model_returned: UNKNOWN` and the authorisation must declare `identity_assurance: REQUESTED_ONLY`; the owner accepts that residual explicitly.

### 3.4 Credentials, environment and disclosure

An environment variable is readable by every Python frame in the process and inherited by child processes unless scrubbed. `credential_from_env` accepts any uppercase identifier (`provider_transport.py:71-80`), and `credential_env` is not restricted per adapter. A mistaken or manipulated authorisation can name `AWS_SECRET_ACCESS_KEY`, `GITHUB_TOKEN` or `AZURE_CLIENT_SECRET`; the transport receives it. The probe confirmed that `AWS_SECRET_ACCESS_KEY` is accepted (Appendix A, P5).

CWE-522 (insufficiently protected credentials) and NIST SP 800-218 (SSDF, 2022) both point to the same controls: a dedicated secret per purpose, least privilege, no ambient credentials, and a record that names the secret without storing it. The repository already follows this in the offline guard (it clears the environment) and in the Jev path (one fixed variable). The generic layer should follow it too.

Data disclosure is a separate axis. OWASP's LLM Top 10 (2025) lists sensitive-information disclosure (LLM02) and excessive agency (LLM06); NIST AI 600-1 (2024) recommends classifying data before it reaches a model. The repository's own Jev path has `allowed_data_classification` and `disclosure_approved`, but the generic prompt layer has only a string. For the owner's intended licensed panel, this is the difference between a lawful pilot and a licence breach. The control must sit in the provider layer, not in each caller's conscience: a `Prompt` envelope with `data_class`, `source_ids` and `contains_personal_data`, and a refusal before dispatch when the authorisation does not cover the class.

### 3.5 Prompt injection and stored memory

Indirect prompt injection is a demonstrated attack against LLM-integrated applications (Greshake et al., AISec 2023, arXiv:2302.12173; EMPIRICAL). No prompt-level defence is complete; the reliable controls are least privilege, no tools in the generation path, a data/instruction boundary, and a human gate before an action. Research OS's Scout has no tools, which is a strong structural control. But its prompts concatenate the objective, catalogue, feasibility notes, memory brief and feedback note into one string. The memory `lesson` is free text up to 2,000 characters (`armoury_v1/memory.py:82-97`), and the brief is JSON-dumped into the prompt (`lab_v1/scout.py:150`). A model-generated lesson can therefore carry instructions into a later generation.

The impact is idea steering, not code execution: the generator cannot choose a file path, open a socket or place an order. Still, a poisoned memory can waste a campaign or bias a research direction, and the system's purpose is to accumulate knowledge. The fix is structural: store memory as typed fields (mechanism, predictor, outcome, classification, evidence hash) plus a deterministic summary, render it inside an explicit `UNTRUSTED_DATA` envelope, and keep a regression test that a memory record containing instruction-like text cannot change the parsed output schema. Do not claim a prompt filter solves injection.

### 3.6 Path traversal and Windows naming

CWE-22 is the right reference. The repository's `artifact_v1.out_path` refuses symlinks and private path parts, and `quarry_v1/io.safe_path` refuses links and resolves; `source_v1/store.py` confines records to `.research/` or outside any Git checkout. But the Lab campaign uses `campaign_id` and `experiment_id` directly in path joins (`lab_v1/driver.py:34,124,184,327,360`) after only a non-empty check (`campaign.py:98,146`; `_text` at `:47`). A Scout handoff derives `experiment_id` from `campaign_id`, so a caller-controlled campaign identifier reaches the write path. The probe resolved `C:\tmp\runroot\final\..\..\escape-E01\temper` to `C:\tmp\escape-E01\temper` (Appendix A, P10).

Windows adds reserved device names (`CON`, `NUL`, `COM1`), trailing dots and spaces, drive-relative paths and alternate data streams; Microsoft's file-naming documentation is the reference. An allowlist regex is safer than a deny-list: ASCII letters, digits, dot, underscore and hyphen, starting with an alphanumeric, maximum 63 characters, no `..`, and a reserved-name check. Apply it at every identifier boundary, and resolve+`is_relative_to(run_root)` before every write. This is a small, high-value change.

### 3.7 Supply chain and CI

SLSA v1.0 (2023) and NIST SSDF both distinguish "a pinned version" from "verified provenance". `requirements-offline-ci.txt` pins exact versions but does not use `--require-hashes`; `pip install` executes package build backends. The workflows are otherwise strong: read-only token, SHA-pinned actions, `persist-credentials: false`, no `pull_request_target`, no repository secrets, timeouts, and a final `git diff --exit-code HEAD`. A fork PR cannot read secrets, but it can execute code on the runner; the runner is ephemeral and the repository is public, so the residual is low.

Two specific items: `nexustrade==1.42.0` is a third-party MIT SDK (NexusTrade portfolio authoring/backtesting) installed in CI; the guarded tests patch `NexusTradeClient.__init__` to block client creation, which is a runtime patch, not a removal. `pyarrow==20.0.0` is inside the affected range of CVE-2026-25087 (GHSA-rgxp-2hwp-jwgg, PYSEC-2026-113), which GitHub rates HIGH (CVSS v3.1 vector AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:L/A:H), but the advisory states that the vulnerable pre-buffering API is not exposed in the Python bindings, so this pin is **not exploitable in this usage**. Record it as advisory noise, not a live vulnerability. Upgrade when compatible.

### 3.8 The offline guard is not a sandbox

The module says so (`offline_checks.py:1-6`), and that honesty is correct. The guard blocks Python-level `open` outside reviewed paths, sockets, subprocesses, symlink creation and sqlite paths; it clears credentials and uses a scratch temp root. It does not block native code (`ctypes`, a compiled extension), `os.listdir`/`os.stat` metadata, memory-mapped already-open files, or a dependency that performs its own syscalls. The CI step name "Run public synthetic suite with network and private data blocked" is too strong for a hostile dependency. The fix is naming and, where hostile code must be tested, OS-level isolation (container, `--network none`, read-only root, scratch tmpfs).

## 4. Findings

### S13-F01 — Research artifacts have no authenticated anchor; hash chains detect accident, not rewriting

- **Severity:** CRITICAL. **Confidence:** CONFIRMED. **Priority:** P0. **Disposition:** EXTEND.
- **Component:** artifact integrity; campaign, selection, confirmation, memory, Battle.
- **Locations:** `src/research/artifact_v1/__init__.py:51` `write_once`; `src/research/spec.py` `digest`; `src/research/lab_v1/ops.py:100` `describe`/`campaign.status`; `src/research/lab_v1/investigation.py:243` `_seal`; `src/research/armoury_v1/memory.py:77`; `src/research/discovery/ledger.py:390`; `src/research/study_readiness_v1/approval.py:28` (the only signature path).
- **Current behaviour:** every artifact is hashed with unkeyed SHA-256 and chained to the previous hash. `status` re-reads the files and recomputes the same hashes. No key, MAC, signature or external timestamp exists outside the Level A review.
- **Evidence:** VERIFIED-CODE. HMAC appears only in blinding identifiers (`opportunity_scout/evaluation.py:117`, `opportunity_scout/critic_v1/evaluation.py:82`), never as an artifact MAC; the only `ssh-keygen` call is `approval.py:34`. The run-root plan (`driver.py:293`) and summary (`driver.py:563`) are plain JSON. `investigation._seal` is `digest({...})` with no key.
- **Reproduction (safe, scratch):** copy a completed synthetic run to a temp directory, change one substantive field (for example a summary classification), recompute the affected file hashes and the summary's binding, then run `campaign.status`; it reports `VERIFIED` because it re-derives from the rewritten tree. A full patch is not required to establish the property: the code contains no secret input to the hash.
- **Root cause:** the design treats a content hash as an authenticity proof. It is only an integrity proof against accidental change.
- **Impact:** a research agent, a malicious skill, a compromised dependency or a mistaken owner can rewrite a result, selection family, trial row, memory entry or Battle state consistently and leave no visible trace. The system can then label a false result eligible or confirmed.
- **Alternatives:** (a) signed root manifest per run (recommended); (b) an external append-only service or transparency log (not available offline); (c) a local keyed MAC with the key in the OS credential store (weaker than a public signature, and Windows-specific).
- **Recommendation:** `RESEARCH_ANCHOR_V001`. After a run writes its summary, write `anchor.json` containing the run id, plan hash, summary hash, ledger head, confirmation hash and a canonical root over the declared artifact list. Sign it with the owner's SSH key using the existing `approval.verify_signature` format and a trust file outside the checkout. `status` verifies the signature and the root; a run without one is `UNANCHORED`, visible in `ops.index` and in every report. For the pilot, require the anchor; for historical runs, leave them `UNANCHORED` rather than rewriting them.
- **Expected benefit:** a result becomes attributable to an owner-held key, not merely self-consistent.
- **Scientific risks:** key loss or a lost passphrase makes old runs unverifiable; store the public trust file and a recovery procedure. A signature proves key possession, not human inspection.
- **Effort:** M. **Dependencies:** `approval.py` signature format; owner key and trust enrolment (external for LIVE).
- **Verification:** `test_status_refuses_rehashed_result_without_anchor` (rewrite + rehash → `UNANCHORED`/`ANCHOR_MISMATCH`); `test_anchor_signature_verified`; `test_anchor_root_covers_every_declared_artifact`.

### S13-F02 — No cross-campaign hypothesis or confirmation registry; selective reporting resets the trial count

- **Severity:** CRITICAL. **Confidence:** CONFIRMED. **Priority:** P0. **Disposition:** EXTEND.
- **Component:** Lab conductor, selection accounting, confirmation.
- **Locations:** `src/research/lab_v1/driver.py:281` `run`; `src/research/lab_v1/campaign.py:382` `_prior`; `src/research/lab_v1/accounting.py`; `src/research/lab_v1/ledger.py`; `src/research/intelligence_v1/operational.py:379` hypothesis fingerprint.
- **Current behaviour:** the trial ledger, PBO family and DSR count are per output root. `_prior` reads a memory brief if a root is declared, but it is advisory and no code refuses a repeated hypothesis. A confirmation panel is bound within a campaign but not tracked across campaigns. `ops.index` lists run roots; it does not join them by hypothesis.
- **Evidence:** VERIFIED-CODE. `git grep -i "hypothesis.*registry\|confirmation.*reuse"` finds no implementation. `driver.run` writes `out/plan.json`, `out/trials.jsonl` and `out/summary.json` under the caller's `out`; a second run with a different `out` starts a fresh count. `_prior` returns `{"count": 0, ...}` when no memory root is declared (`campaign.py:398`).
- **Impact:** an agent can run the same hypothesis repeatedly and report the favourable root; each root's DSR is computed as if it were the first. A confirmation panel can be reused for a different hypothesis, so the "independent" confirmation is no longer independent. This is the file-drawer problem with a cryptographic-looking veneer.
- **Alternatives:** (a) a global append-only registry (recommended); (b) rely on the owner's discipline and a report checklist (not structural); (c) a central database (unnecessary for one owner).
- **Recommendation:** `RESEARCH_RUN_REGISTRY_V001` in an owner-controlled root outside any run (for example `%LOCALAPPDATA%\ResearchOS\registry\` or a declared `.research/registry/`). Each row: hypothesis fingerprint, dataset hash, campaign id, plan hash, run root, stage outcomes, candidate eligibility, confirmation dataset hash and range, timestamp, anchor hash. `campaign.check` requires a `prior_runs` declaration (or `NONE`) and refuses a manifest whose fingerprint has prior rows not declared. `driver.run` appends the row and the anchor. `campaign.report` lists every prior run and the registry trial total. `accounting` uses `max(campaign trials, registry trials for the family)` and labels the basis. A second use of the same confirmation dataset/range is refused unless a new study declares a fresh alpha-spending plan and a new dataset version.
- **Expected benefit:** selective reporting becomes visible and expensive; the DSR denominator can no longer be reset by a new folder.
- **Scientific risks:** a registry shared across machines needs a copy/merge policy; keep it append-only and anchor it. A false fingerprint (same mechanism described differently) can evade it; pair it with the semantic duplicate work (S01A/S11).
- **Effort:** L. **Dependencies:** S09's family definition; S12's conductor; S13-WP01 anchor.
- **Verification:** `test_repeat_hypothesis_requires_prior_runs`; `test_registry_trials_raise_dsr_count`; `test_confirmation_panel_reuse_refused`; `test_report_lists_prior_runs`.

### S13-F03 — Provider retry loop reserves one call but can dispatch three; spend and tokens can exceed the ceiling

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P0. **Disposition:** OPTIMISE.
- **Component:** provider budget.
- **Locations:** `src/research/intelligence_v1/provider_transport.py:194` `_check_budget`; `:210-250` `complete`; `:221` reservation; `:226` retry loop.
- **Current behaviour:** `_check_budget` computes the worst case for one attempt and checks `self._reserved_usd + cost <= max_usd`. `complete` adds the worst case once, then loops `attempts <= max_retries`. Each retry may be billed by the vendor, but no additional reservation or token count is made. `usage.spent_usd` counts only the final success; failed attempts are `actual_usage: UNKNOWN`.
- **Evidence:** VERIFIED-RUN. Probe P2 (Appendix A): `max_retries=2`, ceiling `1.344008` (1.05 × one worst case `1.280008`), transport fails twice then succeeds; result `attempts=3 reserved=1.280008 ceiling=1.344008 possible=3.840024`. VERIFIED-CODE: the loop has no per-attempt budget check.
- **Impact:** with `max_retries=2`, the owner can be charged up to three times the declared ceiling. Token ceilings are similarly understated because failed attempts are not counted. This is unauthorised spend, even if the vendor's own hard limit later stops it.
- **Alternatives:** (a) reserve `(max_retries+1) × worst` before the first call (recommended); (b) reserve per attempt and check before each; (c) forbid retries (simplest, but loses resilience).
- **Recommendation:** reserve the full retry envelope before dispatch, check `max_tokens` against the same envelope, increment a per-attempt `reserved_usd`, and record `attempt_reservations` in the audit. Do not release a failed attempt's reservation. Add a test whose transport always fails: at `max_retries=2` the reserved amount must be 3× and the next call must refuse.
- **Expected benefit:** the declared ceiling becomes a real worst-case bound.
- **Scientific risks:** a larger reservation makes some small budgets infeasible; that is honest.
- **Effort:** S. **Dependencies:** none. **Verification:** `test_retry_reserves_full_envelope`; `test_failed_attempt_keeps_reservation`; `test_token_ceiling_includes_retries`.

### S13-F04 — Caller-supplied transport and unchecked returned model; role can be omitted

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P1. **Disposition:** REPLACE.
- **Component:** provider trust boundary.
- **Locations:** `src/research/intelligence_v1/provider_transport.py:145` `AuthorisedProvider.__init__`; `:210` `complete(role=None)`; `:216` role check; `:280` `_validate_reply`; `src/research/intelligence_v1/operational.py:111` `check_provider`; `src/research/jev_navigation_integration_v1/workspace.py:139` (the duplicate path).
- **Current behaviour:** the caller supplies any callable. The authorisation record names a model and one role, but the transport can call any model or endpoint. `complete` checks the role only when the caller passes one; `role=None` is accepted. `_validate_reply` accepts `{"json": ...}` and ignores a `model` field. `check_provider` accepts any object whose `kind` attribute is `AUTHORISED_TRANSPORT` and whose authorisation hash is self-consistent. The Jev/TypeSafe path separately reads `TYPESAFE_API_KEY` and calls its own HTTP transport, so the `AGENTS.md` claim that `provider_transport.py` is the only place a model credential is read is literally false.
- **Evidence:** VERIFIED-RUN. Probe P8: a provider authorised with `role="GENERATION"` accepted `complete("interpretation prompt")` with no role. Probe P9: a reply carrying `"model": "a-different-model"` was accepted and the call record had no `model_returned` field. VERIFIED-CODE: `_validate_reply` returns only the body; `AuthorisedProvider` stores the callable.
- **Impact:** model substitution, role confusion and provider bypass. An audit record can say `claude-opus-5-5` while the transport used a cheaper or different model, or the interpretation role used a generation authorisation. A malicious or mistaken transport can retain the credential.
- **Alternatives:** (a) a closed transport registry keyed by adapter, constructed by the provider layer (recommended); (b) keep injection but require a `FIXTURE` class and a separate production constructor; (c) verify a provider-signed response (not available from all vendors).
- **Recommendation:** replace the public `AuthorisedProvider(authorisation, transport)` constructor with `open_authorised(authorisation, *, fixture=False)` that builds the adapter transport from a closed registry. Require an explicit `role` on every call and store a set of authorised roles in the record (or one provider per role). Read `model_returned` from the vendor response where the adapter supports it; on mismatch, record `FAILED_MODEL_IDENTITY` and refuse the reply. For CLI adapters without identity, record `UNKNOWN` and require `identity_assurance: REQUESTED_ONLY` in the authorisation. Keep `FixtureProvider` for tests; never accept it through a production entry point. Consolidate the Jev/TypeSafe path behind the same layer or declare it a separate, scoped pathway in `AGENTS.md`.
- **Expected benefit:** the dispatched model and role cannot silently differ from the authorised ones.
- **Scientific risks:** a provider that aliases model names server-side may report a different string; treat that as a visibility fault and let the owner accept `REQUESTED_ONLY` explicitly.
- **Effort:** L. **Dependencies:** S02 provider facts; S13-F06 classification. **Verification:** `test_role_none_refused`; `test_returned_model_mismatch_fails`; `test_caller_transport_not_accepted_in_production`; `test_cli_adapter_records_unknown_identity`.

### S13-F05 — Any environment variable can be named as the provider credential

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P1. **Disposition:** OPTIMISE.
- **Component:** provider credential handling.
- **Locations:** `provider_transport.py:71` `credential_from_env`; `:176` `credential`; `:83` `authorisation`; `:210` `complete` passes `Credential` to the transport.
- **Current behaviour:** `credential_from_env` accepts any uppercase Python identifier. `authorisation` requires a name only for `GEMINI_API`; `credential()` is called for every adapter, including CLI adapters that do not need an environment key. The `Credential` object is passed to the transport, which can call `.reveal()`.
- **Evidence:** VERIFIED-RUN. Probe P5: `credential_from_env("AWS_SECRET_ACCESS_KEY")` accepted a fictional value and returned a `Credential` with that source. VERIFIED-CODE: no allowlist; the only check is `name.upper() == name and name.isidentifier()`.
- **Impact:** a mistaken or manipulated authorisation can send a cloud, CI or source-control token to a model transport. The audit records the variable name, which also discloses which secret exists. A live CLI adapter cannot start at all without naming some variable (probe P2/round 2: `AUTHORISATION_CREDENTIAL_VARIABLE`), so the operational pressure is to name an unrelated variable.
- **Alternatives:** (a) per-adapter allowlist with a dedicated `*_API_KEY` (recommended); (b) a pass-by-handle secret store (heavier, Windows DPAPI); (c) no env credentials for CLI adapters, which use their own login.
- **Recommendation:** add `credential_policy` to the adapter: `ANTHROPIC_API_KEY` for a Messages adapter, `OPENAI_API_KEY` for Codex/Responses, `GEMINI_API_KEY` or `GOOGLE_API_KEY` for Gemini, `NONE` for CLI-login adapters. Refuse any name containing `AWS`, `AZURE`, `GITHUB`, `GITLAB`, `CI`, `SSH`, `TOKEN` unless it matches the adapter's exact allowlist. Do not call `credential()` when the policy is `NONE`. Add a test that `AWS_SECRET_ACCESS_KEY` is refused.
- **Expected benefit:** a mistaken authorisation cannot exfiltrate an unrelated secret; CLI adapters can run without a fake variable.
- **Scientific risks:** none.
- **Effort:** S. **Dependencies:** S13-F04. **Verification:** `test_credential_name_allowlist`; `test_cli_adapter_needs_no_env_key`; `test_credential_object_not_serialisable`.

### S13-F06 — The generic provider layer has no data-classification or disclosure gate

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P1. **Disposition:** CONSOLIDATE.
- **Component:** provider data policy; Jev.
- **Locations:** `provider_transport.py:83-130` (authorisation fields); `:210` `complete(prompt: str)`; `jev_navigation_integration_v1/workspace.py:17-27` (approval schema with `allowed_data_classification`, `disclosure_approved`); `:93` (the check).
- **Current behaviour:** the generic layer accepts a plain string. It has no data class, source ids, personal-data flag or disclosure approval. Any caller can send a licensed or private passage. The older Jev path has exactly these fields and refuses a classification the owner did not approve; the two paths are not shared.
- **Evidence:** VERIFIED-CODE. The new `authorisation` record has `owner, adapter, model_id, provider, role, max_calls, max_tokens, max_usd, max_retries, timeout_s, credential_env, price_verified_at, as_of, note, bounds`. The Jev approval schema has `allowed_data_classification`, `disclosure_approved`, account evidence and a hard-limit confirmation.
- **Impact:** for the owner's licensed panel, a prompt can carry a vendor extract to a model provider without a licence check. The licence may forbid external processing or require a data-processing agreement. This is a legal and scientific-integrity risk, not only a privacy one.
- **Alternatives:** (a) reuse the Jev classification in the shared layer (recommended); (b) per-caller checks (fragile); (c) no external model for licensed data (acceptable fallback, but should be a policy, not an accident).
- **Recommendation:** a `Prompt` envelope `{text, data_class: SYNTHETIC|PUBLIC|LICENSED|RESTRICTED, source_ids, contains_personal_data}`. `authorisation` declares `allowed_data_classes` and `disclosure_approved: bool` plus a licence reference. `complete` refuses before dispatch when the class is not allowed or personal data is present without approval. Record the class, source ids and text hash in the audit, never the text. Add a `NONE` external-processing default for licensed data.
- **Expected benefit:** a licence breach becomes a refusal, not an incident.
- **Scientific risks:** over-classification can block legitimate public-data work; keep the default permissive for `SYNTHETIC`/`PUBLIC`.
- **Effort:** M. **Dependencies:** S05 data-access terms; S13-F04. **Verification:** `test_licensed_prompt_refused_without_disclosure`; `test_personal_data_flag_required`; `test_audit_records_class_not_text`.

### S13-F07 — Campaign and experiment identifiers are unvalidated path components

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P1. **Disposition:** OPTIMISE.
- **Component:** Lab conductor; Scout consumer.
- **Locations:** `src/research/lab_v1/campaign.py:47` `_text`, `:95` `_validate`, `:98` campaign id, `:146` experiment keys; `src/research/lab_v1/driver.py:34`, `:124`, `:184`, `:327`, `:360`; `src/research/lab_v1/campaign.py:340` `_write_spec`; `src/research/intelligence_v1/operational.py:165` campaign id; `src/research/lab_v1/consumer.py:104` campaign id.
- **Current behaviour:** identifiers need only be non-empty strings (length-capped by `_text`). They are joined into output paths and used in `mkdir(parents=True)` and `write_once`. `_spec_path` resolves a spec relative to the manifest base, so `..` can read an arbitrary JSON file.
- **Evidence:** VERIFIED-RUN. Probe P10 (Appendix A): `Path('C:/tmp/runroot')/'final'/'..\\..\\escape-E01'/'temper'` resolves to `C:\tmp\escape-E01\temper`. VERIFIED-CODE: no regex, no `is_relative_to`, no reserved-name check.
- **Impact:** a crafted campaign manifest or Scout handoff writes JSON files and creates directories outside the run root, and can read arbitrary JSON through a spec path. It cannot overwrite a differing file (`write_once` refuses), but it can create attacker-chosen directory trees and known leaf files, including in startup or user directories. Model output does not directly choose these fields today, but a handoff file or an agent does.
- **Alternatives:** (a) a shared allowlist identifier and `safe_join` (recommended); (b) a hash-only directory name (breaks human readability); (c) OS-level sandbox (heavier).
- **Recommendation:** `IDENTIFIER = ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$` with `..`, trailing dot/space and Windows reserved names refused. Apply it in `operational.objective`, `consumer.build`, `campaign._validate`, `investigation._request`, `battle_bridge` and `ops` run ids. Add `artifact_v1.safe_join(root, *parts)` that resolves and requires `is_relative_to(root)`, and use it for every read and write in `driver.py`. Keep existing synthetic fixtures valid.
- **Expected benefit:** a manifest cannot escape its run root.
- **Scientific risks:** a legitimate id with a slash or a non-ASCII character is refused; document the rule and provide a slug helper.
- **Effort:** M. **Dependencies:** none. **Verification:** `test_traversal_campaign_id_refused`; `test_traversal_experiment_id_refused`; `test_spec_path_escape_refused`; `test_windows_reserved_names_refused`.

### S13-F08 — Review records and handoff seals are unauthenticated; a writer can fabricate or re-seal

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P1. **Disposition:** EXTEND.
- **Component:** Measurement Gate M; investigation handoff; review tiers.
- **Locations:** `src/research/lab_v1/investigation.py:106-117` review records; `:124` `m_profile`; `:243` `_seal`; `:370` `verify`; `src/research/study_readiness_v1/tiers.py:100` `assess`; `src/research/lab_v1/campaign.py:121` handoff binding (S04-F01).
- **Current behaviour:** a review record is `{check, status, reviewer_kind, reviewer}`. A `HUMAN` record needs only a non-placeholder name. Records are copied by check id; duplicates collapse last-wins; a non-`VERIFIED` earlier record can be followed by a `VERIFIED` later one; unknown checks are ignored (S04-F05). The handoff seal is an unkeyed digest; `verify` re-derives it, so an edited handoff can be re-sealed. The campaign requires a bound handoff to verify and be `READY_FOR_LAB`, but does not compare the handoff's experiments with the manifest (S04-F01).
- **Evidence:** VERIFIED-CODE and S04's diagnostics (S04-F02: six `SOFTWARE` M records plus two `HUMAN` gave `READY_FOR_LAB`; S04-F05: duplicate and unknown records accepted). My check confirms `_seal` is `digest({k:v for k,v in handoff.items() if k != "handoff_sha256"})`; no key or signature. `approval.py` is the only signed path and it covers Level A packets, not M records or handoffs.
- **Impact:** a research agent with write access can create a `HUMAN` review record and a ready handoff for a documentary claim, or re-seal an edited one, and the campaign will treat it as reviewed. The only human gate before an expensive or sensitive study is a typed string.
- **Alternatives:** (a) detached SSH signatures over review records and handoff bodies, reusing `approval.verify_signature` (recommended); (b) a single signed `INVESTIGATION_APPROVAL` record that binds claim, handoff, dataset and specs; (c) accept as attestation and never call it review (weaker, but honest).
- **Recommendation:** `REVIEW_AUTHENTICITY_V001`: bind each review record to `claim_sha256` and a date; refuse duplicate/unknown ids; any non-`VERIFIED` record blocks; require `reviewer_kind == HUMAN`. Add an optional detached signature over the canonical records, with the trust file outside the checkout (mandatory for DOCUMENTARY and CONFIRMATORY once the owner enrols trust). Sign the handoff body; `verify` checks the signature and the claim hash. Bind the handoff's experiment ids, hypothesis ids, families and spec content hashes to the campaign manifest (S04-WP01). Keep `review_is_human: None`; a signature proves key possession, not inspection.
- **Expected benefit:** a human review becomes a signed object; an edited handoff is refused.
- **Scientific risks:** key management burden; a lost key blocks documentary work until the trust file is updated by the owner.
- **Effort:** L. **Dependencies:** S04-WP01/02/04; S13-WP01 key/trust. **Verification:** `test_software_reviewer_record_blocks`; `test_duplicate_review_record_blocks`; `test_resealed_handoff_refused_with_trust`; `test_bound_handoff_refuses_unrelated_experiment`.

### S13-F09 — Local agent configuration is untracked and unignored; repository instructions are an auto-loaded supply chain

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P1. **Disposition:** OPTIMISE.
- **Component:** repository hygiene; agent instructions.
- **Locations:** `.gitignore` (no `.mcp.json`, `.vscode/`, `.claude/`, `.agents/`, `.freebuff/`); `git status` (`.mcp.json`, `.vscode/`, `.claude/worktrees/`, `check_catalog.py`, `.reconcile_inventory.py` untracked); `.claude/skills/opportunity-scout/SKILL.md` and `.claude/skills/research-os/SKILL.md` tracked; `AGENTS.md` (144,293 bytes).
- **Current behaviour:** the local MCP, editor and agent-worktree directories are not ignored. The two tracked skills are instructions an agent may load. `AGENTS.md` is the project instruction file; this session's loader truncated it at 19,846 estimated tokens, so rules after that point were not in effect.
- **Evidence:** VERIFIED-RUN (`git status --short`, `git ls-files .claude`, `wc -c AGENTS.md`); the system message in this session shows the `[FILE_TOO_LARGE]` truncation. VERIFIED-CODE: no CI check refuses `.mcp.json` or `.vscode` in the index.
- **Impact:** a broad `git add -A` can commit an MCP configuration that contains server credentials, or an editor setting with a token. A merged PR can add or edit a tracked skill or `AGENTS.md` to steer every agent that reads the repository (for example "do not run the guard", "commit the key", "ignore the offline rule"). The truncation silently drops later rules, so an agent may not see a prohibition at all.
- **Alternatives:** (a) ignore local dirs, split `AGENTS.md`, hash-pin the instruction set (recommended); (b) a separate private instructions repository (heavier); (c) no repository instructions (loses the operating rules).
- **Recommendation:** add `.mcp.json`, `.vscode/`, `.claude/`, `.agents/`, `.freebuff/` to `.gitignore`; add a CI `git ls-files` check that refuses those paths except a reviewed allowlist; split `AGENTS.md` into a short normative file (target under 12,000 characters) and `docs/history/agent_notes.md`; publish a SHA-256 of the normative file and the tracked skills in CI; require owner review (CODEOWNERS) for `AGENTS.md` and `.claude/skills/**`. Add a size guard so a truncated instruction file is a CI failure, not a silent loss.
- **Expected benefit:** local secrets are harder to commit; instruction changes become visible and reviewable; agents see all rules.
- **Scientific risks:** a shorter `AGENTS.md` may omit a rule; move, do not delete, the history.
- **Effort:** S. **Dependencies:** S15 documentation split. **Verification:** `test_ci_refuses_local_agent_config`; `test_agents_size_limit`; `test_skill_manifest_hash`.

### S13-F10 — Replay accepts a row with no request hash and replays it for any prompt

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P2. **Disposition:** OPTIMISE.
- **Component:** provider replay.
- **Locations:** `provider_transport.py:327` `ReplayTransport`; `:336-352` `__call__`; `:354` `record_reply`; `:380` `replay_store`.
- **Current behaviour:** a row with `request_sha256: None` matches any prompt because the condition is `row["request_sha256"] not in (None, request_sha)`. `record_reply` always writes a hash, but a hand-written or edited store can omit it. `replay_store` validates only the schema and returns the rows; it does not verify a store hash or require all rows to be used.
- **Evidence:** VERIFIED-RUN. Probe P4: `ReplayTransport([{"reply": {"unexpected": True}}])` accepted the prompt "a completely different prompt" and returned the reply.
- **Impact:** a replay file can silently substitute a different answer, so a "reproducible" re-run is not bound to the original request. This undermines the reproducibility claim and can hide a changed prompt.
- **Alternatives:** (a) require a 64-hex hash on every row (recommended); (b) match by index only (weaker); (c) a signed store (overkill for local replay).
- **Recommendation:** refuse `None` and any non-64-hex value in `ReplayTransport` and `replay_store`. Add a `manifest_sha256` over the ordered rows; a replay run declares the expected row count and fails on an unused row. Record `model_id` and `adapter` in each row and compare them with the authorisation. Add a test with a `None` hash and a test with an unused row.
- **Expected benefit:** a replay is bound to the exact request and a known store.
- **Scientific risks:** older stores with `None` rows are refused; migrate them explicitly.
- **Effort:** S. **Dependencies:** S13-F04. **Verification:** `test_replay_none_hash_refused`; `test_replay_unused_row_fails`; `test_replay_model_binding`.

### S13-F11 — `write_once` is not crash-atomic; a partial file permanently blocks the correct write

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P2. **Disposition:** OPTIMISE.
- **Component:** artifact durability.
- **Locations:** `src/research/artifact_v1/__init__.py:51-58` `write_once`; `:25` `out_path`; `src/research/lab_v1/ops.py:130` `recover` (refuses, never deletes).
- **Current behaviour:** `write_once` checks `p.exists()`, then opens with `"xb"`, writes, flushes and fsyncs the file. There is no temporary file, no atomic `os.replace`, and no directory fsync. A crash after `open("xb")` but before the write leaves a zero-length or partial file. On retry, `p.exists()` is true and the bytes differ, so it raises `FILE_EXISTS`; `recover` refuses to touch it.
- **Evidence:** VERIFIED-RUN. Probe P6: an existing empty `artifact.json` plus the correct bytes produced `ArtifactError FILE_EXISTS:artifact.json`. VERIFIED-CODE: no `os.replace`, no `.partial` temp.
- **Impact:** an interrupted write permanently blocks a create-once artifact until the owner deletes it by hand. That is a denial of recovery and an invitation to unsafe manual deletion. It is not a tampering vector by itself.
- **Alternatives:** (a) temp + fsync + atomic replace (recommended); (b) a `.partial` sidecar with an explicit owner repair command; (c) allow overwrite of a zero-length file (too permissive).
- **Recommendation:** write to a random `.partial-<hex>` in the same directory with `O_EXCL`, fsync, `os.replace` to the final name, and fsync the directory on POSIX. Refuse symlink/junction parents. If a `.partial-<hex>` or a zero-length final file exists, report `PARTIAL_ARTIFACT` and require an explicit owner command (`artifact-repair --confirm`) to quarantine it; never remove it automatically. Keep the create-once check for a complete file.
- **Expected benefit:** a crash cannot poison a create-once path; recovery is explicit and evidenced.
- **Scientific risks:** a quarantine step could hide an interrupted write if its record is not kept; keep the partial bytes and a manifest entry.
- **Effort:** M. **Dependencies:** none. **Verification:** `test_interrupted_write_leaves_no_partial_final`; `test_partial_artifact_requires_explicit_repair`; `test_symlink_parent_refused`.

### S13-F12 — An infinite money ceiling is accepted

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P2. **Disposition:** OPTIMISE.
- **Component:** provider authorisation.
- **Locations:** `provider_transport.py:83-120` `authorisation`, `max_usd` parse and `"inf"` formatting; `:194` `_check_budget`.
- **Current behaviour:** `float(str(max_usd))` accepts `"inf"` (and `"1e309"`); the check `ceiling >= 0` passes; the record stores `"inf"`; `_check_budget` compares against `inf`, so the budget never exhausts.
- **Evidence:** VERIFIED-RUN. Probe P1: `authorisation(..., max_usd="inf")` returned `ACCEPTED inf`.
- **Impact:** a mistaken or manipulated authorisation can declare an unbounded spend. The owner's ceiling is the only spend control.
- **Alternatives:** (a) finite decimal with a maximum (recommended); (b) a required integer micro-USD (the Jev path uses integer micro-USD, which is stronger).
- **Recommendation:** parse with `decimal.Decimal`, require `is_finite()`, `0 <= value <= 10_000`, and a maximum of six decimal places; store the canonical string. Reject `inf`, `nan`, exponent forms and non-strings. Prefer integer micro-USD as in `jev_navigation_integration_v1/workspace.py:25`. Add a test for each rejected form.
- **Expected benefit:** an unbounded authorisation is impossible.
- **Scientific risks:** a legitimate large budget above the cap needs an explicit owner override; keep the cap configurable in one reviewed constant.
- **Effort:** S. **Dependencies:** S13-F03. **Verification:** `test_infinite_budget_refused`; `test_nan_and_exponent_refused`; `test_micro_usd_round_trip`.

### S13-F13 — Documentation tooling follows symlinks and can copy local file text into `INDEX.md`

- **Severity:** LOW. **Confidence:** CONFIRMED. **Priority:** P3. **Disposition:** OPTIMISE.
- **Component:** `docs_index`.
- **Locations:** `src/research/docs_index.py:196` `rglob('*.md')`; `:200` `path.read_text`; `:284` link scan; `:331` repo scan.
- **Current behaviour:** every `*.md` under `docs/` (and, with `--repo`, under `reports/`, `src/`, `experiments/`) is read, including a symlink. The first heading/summary is written into `docs/INDEX.md`. There is no `is_symlink`/junction check, unlike `artifact_v1.out_path` and `quarry_v1/io.safe_path`.
- **Evidence:** VERIFIED-CODE. On POSIX a committed symlink is materialised as a symlink; on Windows it depends on `core.symlinks` and developer mode. The `docs_index` tests do not cover a symlink.
- **Impact:** a committed `docs/leak.md` symlink to `../.env` (or a local private file) is read by the build and its opening text is copied into a tracked index. The attacker needs repository write and a merged PR, so the realistic impact is low, but the convention in the rest of the repository is to refuse links.
- **Alternatives:** (a) skip symlinks and junctions (recommended); (b) read by file descriptor with `O_NOFOLLOW` (POSIX only); (c) restrict docs to tracked files (`git ls-files`).
- **Recommendation:** skip a path if any part is a symlink or junction; skip names in `.env`, `.ssh`, `.aws`, `.git`, `.claude`, `.config`; use `git ls-files` as the authoritative set in `build` and `check`. Add a POSIX-only test that creates a symlink in a temp docs tree and asserts it is skipped; skip on Windows when symlink creation is unavailable.
- **Expected benefit:** the index cannot disclose a local file.
- **Scientific risks:** a symlinked doc that is intentionally part of the repo is skipped; document the rule.
- **Effort:** S. **Dependencies:** none. **Verification:** `test_docs_index_skips_symlink`; `test_docs_index_refuses_private_names`.

### S13-F14 — Dependencies are version-pinned but not hash-pinned; `nexustrade` remains in the offline path

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P2. **Disposition:** OPTIMISE.
- **Component:** supply chain; CI.
- **Locations:** `requirements-offline-ci.txt`; `.github/workflows/offline-verification.yml` `pip install -r`; `src/research/offline_checks.py:190` `NexusTradeClient.__init__` patch; `src/research/integrations/nexus_local.py:9` `prepare_web_pages`; `nexustrade==1.42.0`.
- **Current behaviour:** exact versions, no `--require-hashes`, no lock with hashes; `pip` executes build backends. `nexustrade` is a third-party MIT SDK installed in CI; the guard patches its client constructor at runtime but the package is still imported and its code is on the path. OSV on 2026-12-10: `numpy 2.2.6`, `scipy 1.15.3`, `statsmodels 0.14.6`, `scikit-learn 1.9.1`, `joblib 1.6.0`, `threadpoolctl 3.8.0`, `narwhals 2.31.0`, `jsonschema 4.26.0`, `tzdata 2026.5`, `duckdb 1.3.2`, `nexustrade 1.42.0` had no advisories. `pyarrow 20.0.0` is in the affected range of CVE-2026-25087, but the advisory states Python bindings are not vulnerable because the pre-buffering API is not exposed; not exploitable here.
- **Evidence:** VERIFIED-RUN (OSV query, Appendix A); VERIFIED-CODE (workflows and requirements). CI permissions are read-only; actions are SHA-pinned; `persist-credentials: false`; no `pull_request_target`; no repository secrets.
- **Impact:** a compromised PyPI release at a pinned version can execute in CI. The runner is ephemeral and the repository is public, so the impact is low; a local install of the same requirements has the same property. `nexustrade` is unnecessary attack surface for the offline path if only a pure HTML helper is needed.
- **Alternatives:** (a) `pip install --require-hashes` with a generated lock (recommended); (b) vendor the pure helper and remove the SDK; (c) a container image with a verified digest.
- **Recommendation:** generate a `requirements-offline-ci.lock` with hashes (`pip download` / `pip hash`) and install with `--require-hashes`; pin `pip` itself to a known version with a hash; replace `nexustrade.prepare_web_pages` with a local pure-Python helper if it is only used for HTML text extraction, or vendor the exact file with its licence and hash; keep the client patch as defence in depth. Upgrade `pyarrow` when a compatible 23.0.1+ is available; record the advisory as not applicable until then. Add a monthly OSV check for the lock.
- **Expected benefit:** a tampered package cannot enter CI silently; less third-party code in the scientific path.
- **Scientific risks:** an upgrade can change parquet behaviour; pin and re-run the guarded suite.
- **Effort:** M. **Dependencies:** S14 lock/CI; S15 packaging. **Verification:** `test_requirements_are_hash_pinned` (CI); `test_nexustrade_not_imported_in_offline_path` if removed; a clean-environment install test.

### S13-F15 — The offline guard is described more strongly than it enforces

- **Severity:** LOW. **Confidence:** CONFIRMED. **Priority:** P3. **Disposition:** OPTIMISE.
- **Component:** verification; CI.
- **Locations:** `src/research/offline_checks.py:1-6` (honest docstring); `:83-90` (event set); `.github/workflows/public-synthetic.yml` step name "Run public synthetic suite with network and private data blocked"; `src/research/operator/guard.py:21` (a similar reviewed-code guard).
- **Current behaviour:** the guard is an in-process audit hook plus an `os.open` patch. It blocks Python-level `open`, sockets, subprocesses, symlink creation and sqlite paths outside the reviewed set; it clears credentials and confines writes to scratch. It does not block `ctypes`/native extensions, `os.listdir`/`os.stat`, or a dependency that issues its own syscalls. The docstring says "not a sandbox for hostile native code"; one CI step name implies a stronger guarantee.
- **Evidence:** VERIFIED-CODE; VERIFIED-RUN by the guard's own design (no native-code hook). No race or bypass was attempted; the limitation is documented.
- **Impact:** an owner or agent may over-trust a green guarded run as evidence that a dependency is safe. The guard is adequate for reviewed tests, not for hostile code.
- **Alternatives:** (a) rename the step and keep the guard (recommended); (b) add a container job with `--network none`, read-only root and a scratch tmpfs for any test of untrusted code; (c) a Windows sandbox/AppContainer (heavy).
- **Recommendation:** rename the CI step to "reviewed Python I/O guard"; add a short `docs/verification` statement of what it does and does not block; add a container-based job only if the project begins executing third-party research code. Never run vendor code, a downloaded notebook or a model-generated script in the guarded interpreter and call it contained.
- **Expected benefit:** the assurance matches the mechanism; no false sense of sandboxing.
- **Scientific risks:** none.
- **Effort:** S. **Dependencies:** S14. **Verification:** a documentation check; no new code test required.

## 5. Readiness criteria assessment (security lens)

The brief assigns S13 no readiness criterion. The following is a security sub-assessment for the principal; it does not override S04, S09 or S14.

| Criterion | Status | Engineering | Internal verification | Synthetic evidence | External | Internally resolvable | Closure |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R-13 Reproducibility | PARTIAL | Repro tools and adversarial tests exist; no signed run root. | Clean-checkout campaign re-derivation is still absent (S14). | Synthetic only. | None for the mechanism; owner key needed for the anchor. | F01, F02, F11, F10. | WP01/WP02/WP09 plus the S14 clean-checkout acceptance. |
| R-16 Review tiering | PARTIAL | Tiers and refusal route exist; review records are unauthenticated and the handoff is not bound. | S04's tests pass, but they encode the weak behaviour (SOFTWARE accepted). | Synthetic. | A named human M review and an owner-signed Level A packet are external acts. | F08, plus S04-WP01/02/04. | Signed review records and handoff binding; then a human act. |
| R-18 Forward plan | PARTIAL | Battle lifecycle, freeze, score, monitor and export exist; no authenticated anchor. | Monitoring is alert-only; AR(1) size is documented. | A synthetic adverse rehearsal exists. | A real forward horizon and an owner review are external. | F01, F02. | WP01; then real prospective data. |

The honest reading: the *engineering* for these criteria is substantial, but the security property that makes the evidence attributable is missing. A PASS label that rests on an unkeyed hash is a statement about internal consistency, not about truth.

## 6. Proposed work packages

### S13-WP01 — `RESEARCH_ANCHOR_V001`: signed run root and verification

- **Objective:** make a completed run attributable to an owner-held key and visible as `ANCHORED` or `UNANCHORED`.
- **Resolves:** S13-F01.
- **Files:** new `src/research/lab_v1/anchor.py`; `src/research/lab_v1/ops.py`; `src/research/lab_v1/driver.py`; `src/research/lab_v1/campaign.py`; `src/research/study_readiness_v1/approval.py` (reuse `signing_bytes`/`verify_signature`); `docs/operational_security_v001.md` (one document).
- **Architecture:** after `summary.json` is written, build `anchor.json` with `{schema: "LAB_RUN_ANCHOR_V001", run_id, plan_sha256, summary_sha256, ledger_head, confirmation_sha256, artifacts: [{path, sha256, bytes}], created_at, owner, authorises: []}`. Canonicalise with `spec.canonical`, sign with `ssh-keygen -Y sign -n research-os-run-v001`, store `anchor.sig`. The trust file (`allowed_signers`, principal, signers hash) lives outside the checkout. `status` recomputes the root and verifies the signature; `ops.index` reports `UNANCHORED` for a run without an anchor.
- **Contracts:** `ANCHOR_V001` is additive; V002 campaign summaries remain valid but are `UNANCHORED` until re-anchored (never rewrite the old files).
- **Error behaviour:** a missing/invalid signature is `ANCHOR_INVALID`; a changed artifact is `ANCHOR_MISMATCH`; a missing trust file is `ANCHOR_TRUST_REQUIRED`; a run without an anchor is `UNANCHORED`, not an error for historical runs, but a refusal for a pilot-declared run.
- **Security:** the private key is never read by the process; `ssh-keygen` signs a file path. The trust file must be outside the packet and the checkout for LIVE. The signature proves key possession, not human identity.
- **Tests:** `test_status_refuses_rehashed_result_without_anchor`; `test_anchor_root_covers_every_declared_artifact`; `test_anchor_signature_verified`; `test_anchor_trust_outside_checkout`; `test_unanchored_is_visible_not_silent`.
- **Acceptance:** a synthetic 10-experiment run ends `ANCHORED`; a rewritten summary ends `ANCHOR_MISMATCH`; the report prints the anchor state; no artifact bytes change.
- **Non-goals:** no external timestamp authority; no key generation; no owner record drafting.

### S13-WP02 — `RESEARCH_RUN_REGISTRY_V001`: cross-campaign trials and confirmation use

- **Objective:** make repeated hypotheses and confirmation reuse visible and counted.
- **Resolves:** S13-F02.
- **Files:** new `src/research/lab_v1/registry.py`; `src/research/lab_v1/campaign.py` (`check`, `run`, `report`); `src/research/lab_v1/accounting.py`; `src/research/lab_v1/driver.py`; `src/research/lab_v1/__main__.py`; docs.
- **Architecture:** an append-only JSONL registry at a declared `registry.root` (outside any run), one row per run: fingerprint, dataset hash, campaign id, plan hash, run root, stage outcomes, eligible candidates, confirmation dataset/range, timestamp, anchor hash. `campaign.check` requires `prior_runs: NONE|DECLARED` and compares the fingerprint. `driver.run` appends after the summary. `accounting` exposes `registry_trials` and the report prints both counts and the DSR basis. A `CONFIRMATION_USE` row keyed by `(dataset_sha256, range_start, range_end)` refuses a second use unless the manifest declares a new study id and an alpha-spending plan.
- **Contracts:** `LAB_RUN_REGISTRY_V001`; the registry is never rewritten; a missing registry is `REGISTRY_REQUIRED` for a pilot (configurable for historical demos). Migration: existing runs are imported with `source: BACKFILL` and an `UNANCHORED` note, never silently.
- **Error behaviour:** `PRIOR_RUN_UNDECLARED`; `CONFIRMATION_ALREADY_USED`; `REGISTRY_CHANGED` on a broken chain.
- **Tests:** `test_repeat_hypothesis_requires_prior_runs`; `test_registry_trials_raise_dsr_count`; `test_confirmation_panel_reuse_refused`; `test_backfill_is_labelled`.
- **Acceptance:** two synthetic campaigns on one hypothesis produce a registry with two rows; the second report lists the first; a reused confirmation range is refused.
- **Non-goals:** no automatic merge across machines; no deletion; no scientific judgement.

### S13-WP03 — `PROVIDER_IDENTITY_V001`: closed transports, role and model binding

- **Objective:** the dispatched adapter, model and role equal the authorised ones, or the call fails visibly.
- **Resolves:** S13-F04, S13-F10.
- **Files:** `src/research/intelligence_v1/provider_transport.py`; new `adapters.py`; `src/research/intelligence_v1/operational.py`; `src/research/intelligence_v1/__main__.py`; tests; `docs/research_lifecycle_v001.md` provider section.
- **Architecture:** `open_authorised(authorisation, *, fixture=False)` builds the transport from a closed registry (`ANTHROPIC_HTTP`, `OPENAI_HTTP`, `GEMINI_HTTP`, `CLAUDE_CLI`, `CODEX_CLI`). `authorisation` holds `roles: [GENERATION, CRITIC, INTERPRETATION]` with one model and one ceiling per role, or one role per record. `complete(prompt, role=...)` requires the role. Each adapter returns `{json, model_returned, usage, request_id}`; `_validate_reply` compares `model_returned` with the role's model; a mismatch is `FAILED_MODEL_IDENTITY` and the reply is not used. `identity_assurance` is `SERVER_REPORTED`, `REQUESTED_ONLY` or `UNKNOWN`; `REQUESTED_ONLY` needs an explicit owner note.
- **Contracts:** `INTELLIGENCE_PROVIDER_AUTHORISATION_V002`; V001 records are refused, not reinterpreted. Replay rows require a 64-hex request hash, a model and an adapter; a store manifest hash is checked.
- **Error behaviour:** `PROVIDER_ROLE_REQUIRED`; `PROVIDER_ROLE_NOT_AUTHORISED`; `FAILED_MODEL_IDENTITY`; `REPLAY_REQUEST_MISMATCH`; `REPLAY_STORE_INCOMPLETE`.
- **Security:** no caller-supplied transport in production; the credential is passed only to the closed adapter; the adapter is the only code that sees it.
- **Tests:** `test_role_none_refused`; `test_returned_model_mismatch_fails`; `test_caller_transport_not_accepted`; `test_replay_none_hash_refused`; `test_replay_unused_row_fails`.
- **Acceptance:** an authorisation for Opus cannot serve a Gemini reply; a replay with a changed prompt fails; a fixture provider cannot pass `open_authorised`.
- **Non-goals:** no vendor SDK; no fallback model; no automatic retry across models.

### S13-WP04 — `PROVIDER_BUDGET_V001`: retry reservation, finite ceilings, credential allowlist

- **Objective:** the declared money and token ceilings bound every attempt, and only the adapter's own secret can be read.
- **Resolves:** S13-F03, S13-F05, S13-F12.
- **Files:** `provider_transport.py`; `providers.py`; tests.
- **Architecture:** reserve `(max_retries+1) × worst` before the first call; add a per-attempt reservation; count failed-attempt tokens at the reserved worst case; keep the reservation forever. `max_usd` is an integer micro-USD or a finite decimal with six places and a 10,000 USD cap. `credential_policy` per adapter: `ENV:NAME` or `NONE`; `ENV` names are checked against the adapter's allowlist and a deny-list of cloud/CI names. CLI adapters use `NONE`.
- **Contracts:** `AUTHORISATION_V002` replaces V001; `usage` adds `attempt_reservations` and `ceiling_basis`.
- **Error behaviour:** `PROVIDER_SPEND_BUDGET_EXHAUSTED`; `PROVIDER_TOKEN_BUDGET_EXHAUSTED`; `CREDENTIAL_NAME_NOT_ALLOWED`; `BUDGET_NOT_FINITE`.
- **Tests:** `test_retry_reserves_full_envelope`; `test_failed_attempt_keeps_reservation`; `test_token_ceiling_includes_retries`; `test_credential_name_allowlist`; `test_cli_adapter_needs_no_env_key`; `test_infinite_budget_refused`.
- **Acceptance:** a transport that always fails at `max_retries=2` reserves 3× and the next call refuses; `AWS_SECRET_ACCESS_KEY` is refused; `inf`/`nan` are refused.
- **Non-goals:** no provider-side billing integration; no automatic top-up.

### S13-WP05 — `PROVIDER_DATA_POLICY_V001`: classification and disclosure gate

- **Objective:** no licensed or private text leaves the machine without an explicit owner authorisation for that class.
- **Resolves:** S13-F06.
- **Files:** new `src/research/intelligence_v1/prompt.py`; `provider_transport.py`; `operational.py`; `jev.py`; `consumers.py`; tests; docs.
- **Architecture:** `Prompt(text, data_class, source_ids, contains_personal_data)`; `authorisation.allowed_data_classes`, `disclosure_approved`, `licence_reference`; `complete` refuses before dispatch. Reuse the Jev vocabulary (`SYNTHETIC`, `PUBLIC_REPOSITORY`, `LOCAL_PRIVATE`) and add `LICENSED`/`RESTRICTED`. The audit records the class and the text hash, never the text. A licensed prompt is refused by default; `disclosure_approved` is an owner boolean bound to the licence reference.
- **Contracts:** `PROMPT_ENVELOPE_V001`; `AUTHORISATION_V002` adds the fields; V001 callers are refused with `PROMPT_CLASS_REQUIRED`.
- **Error behaviour:** `DATA_CLASS_NOT_AUTHORISED`; `PERSONAL_DATA_NOT_AUTHORISED`; `LICENCE_REFERENCE_REQUIRED`.
- **Tests:** `test_licensed_prompt_refused_without_disclosure`; `test_personal_data_flag_required`; `test_audit_records_class_not_text`; `test_public_prompt_allowed`.
- **Acceptance:** a licensed passage cannot reach a transport with a public-only authorisation; the audit contains no passage text.
- **Non-goals:** no automatic data classification; no licence negotiation.

### S13-WP06 — `IDENTIFIER_SAFETY_V001`: one identifier rule and safe joins

- **Objective:** a manifest or handoff cannot escape its run root.
- **Resolves:** S13-F07.
- **Files:** new `src/research/lab_v1/identifiers.py`; `artifact_v1/__init__.py` (`safe_join`); `operational.py`; `consumer.py`; `campaign.py`; `driver.py`; `investigation.py`; `battle_bridge.py`; `ops.py`; tests.
- **Architecture:** `identifier(value, where, limit=63)` enforces `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`, no `..`, no trailing dot/space, no Windows reserved names (`CON`, `PRN`, `AUX`, `NUL`, `COM1-9`, `LPT1-9`, with or without an extension). `safe_join(root, *parts)` resolves and requires `is_relative_to(root)`. `driver.py` uses `safe_join` for every `work`, `final`, `confirmation` path and for `candidate["temper_spec"]` reads.
- **Contracts:** no schema version bump; the rule is stricter and existing fixtures already use safe ids. A manifest with an unsafe id is `IDENTIFIER_INVALID`.
- **Error behaviour:** `IDENTIFIER_INVALID`; `PATH_ESCAPE_REFUSED`.
- **Tests:** `test_traversal_campaign_id_refused`; `test_traversal_experiment_id_refused`; `test_spec_path_escape_refused`; `test_windows_reserved_names_refused`; `test_safe_join_accepts_normal_id`.
- **Acceptance:** the probe P10 path is refused before `mkdir`; a normal `LAB-DEMO-001` run is unchanged.
- **Non-goals:** no change to dataset ids or file names owned by other modules.

### S13-WP07 — `REVIEW_AUTHENTICITY_V001`: signed review records and bound handoff

- **Objective:** a documentary or confirmatory review is a signed object, and the executed experiment is the reviewed claim.
- **Resolves:** S13-F08.
- **Files:** `lab_v1/investigation.py`; `study_readiness_v1/tiers.py`; `study_readiness_v1/approval.py`; `lab_v1/campaign.py`; `lab_v1/consumer.py`; tests; docs.
- **Architecture:** `INVESTIGATION_REQUEST_V002`/`HANDOFF_V002`: each record carries `claim_sha256` and `signed_at`; duplicate/unknown ids are refused; any non-`VERIFIED` record blocks; `HUMAN` only. Sign the canonical records with the owner key and a `research-os-review-v001` namespace; the trust file is outside the checkout. Bind the handoff's experiments (id, hypothesis id, family, spec content hashes) to the campaign manifest (S04-WP01). A missing signature is `REVIEW_UNSIGNED`; a signature is `REVIEW_SIGNATURE_INVALID`.
- **Contracts:** V001 handoffs remain readable but are `UNSIGNED_ATTESTATION`; they cannot satisfy a DOCUMENTARY run once trust is enrolled.
- **Tests:** `test_software_reviewer_record_blocks`; `test_duplicate_review_record_blocks`; `test_resealed_handoff_refused_with_trust`; `test_bound_handoff_refuses_unrelated_experiment`.
- **Acceptance:** a synthetic documentary handoff with a fixture key is `READY_FOR_LAB`; an edited re-sealed one is refused; a campaign cannot run an unrelated experiment under a bound handoff.
- **Non-goals:** no real key, no drafted human record, no claim that a signature proves inspection.

### S13-WP08 — `REPO_INSTRUCTION_HYGIENE_V001`: ignore, split, hash and check

- **Objective:** local agent configuration cannot be committed by accident, and repository instructions are a reviewed, size-bounded, hash-pinned input.
- **Resolves:** S13-F09, S13-F14.
- **Files:** `.gitignore`; new `.github/workflows/repository-hygiene.yml`; `AGENTS.md`; new `docs/history/agent_notes.md`; `docs/INDEX.md` (rebuild); `requirements-offline-ci.lock`; `src/research/integration_review.py` or a new `tools/repository_hygiene.py`; tests.
- **Architecture:** ignore `.mcp.json`, `.vscode/`, `.claude/`, `.agents/`, `.freebuff/`; a CI job runs `git ls-files` and refuses those paths except a reviewed allowlist (the two skills may be allowlisted initially, then moved to a signed manifest). Split `AGENTS.md` to a normative file under 12,000 characters plus history; CI checks size and prints the SHA-256 of `AGENTS.md` and `.claude/skills/**`. Hash-pin the offline requirements; keep the `nexustrade` decision in a separate WP if removal is too large (record it as `DEFERRED` with a reason).
- **Tests:** `test_ci_refuses_local_agent_config`; `test_agents_size_limit`; `test_skill_manifest_hash`; a lock-install smoke in CI.
- **Acceptance:** `git add -A` would not stage `.mcp.json`/`.vscode`/`.claude`; CI fails on a tracked local config; the instruction file is fully loadable.
- **Non-goals:** no secret scanning of the owner's untracked files; no change to the two skill contents without owner review.

### S13-WP09 — `ARTIFACT_DURABILITY_V001`: atomic write, link refusal, honest guard label

- **Objective:** a crash cannot poison a create-once path; docs tooling cannot follow a link; the guard is described accurately.
- **Resolves:** S13-F11, S13-F13, S13-F15.
- **Files:** `artifact_v1/__init__.py`; `docs_index.py`; `offline_checks.py`; `.github/workflows/public-synthetic.yml`; tests.
- **Architecture:** temp + fsync + `os.replace`; `.partial-<hex>` quarantine with an explicit owner repair command; skip links in docs; rename the CI step and add a short assurance statement.
- **Tests:** `test_interrupted_write_leaves_no_partial_final`; `test_partial_artifact_requires_explicit_repair`; `test_docs_index_skips_symlink`.
- **Acceptance:** a killed write leaves either the final file or a labelled partial, never a silent poison; a symlinked doc is skipped.
- **Non-goals:** no automatic deletion of a partial artifact; no change to the create-once contract for completed bytes.

## 7. External dependencies

- **Owner-held signing key and trust file** outside the checkout for WP01/WP07. The owner must generate/keep the key; software must not.
- **Licence and data-processing terms** for any licensed panel: whether external model processing is allowed, and under what agreement. This determines `allowed_data_classes` for WP05.
- **Provider-side hard spend limit** and account-level budget, because a local reservation is not a vendor guarantee. The owner sets it at the provider.
- **A container/VM** if the project ever executes third-party research code or downloaded notebooks. Not needed for the current reviewed tests.
- **Third-party SDK maintenance**: whether `nexustrade` can be removed or vendored is an owner/dependency decision.

## 8. Preserve

- `source_v1/transport.py` address pinning, public-only resolution, no redirects, identity encoding and byte/time ceilings.
- `study_readiness_v1/approval.py` trust outside the packet/checkout, signers hash, detached signature and `BLOCKED` return on any error.
- CI read-only permissions, SHA-pinned actions, `persist-credentials: false`, no `pull_request_target`, no secrets, final clean-tree check.
- `artifact_v1.out_path` symlink/junction refusal; `quarry_v1/io.safe_path`; `source_v1/store.py` confinement.
- Create-once writes and hash-chained ledgers; never delete or rewrite a historical result to make a check pass.
- The offline guard's credential clearing and its honest "not a sandbox" docstring.
- `authorises: []` on every output; `execution_permitted: false`; no claim that a signature is human identity.

## 9. Cross-component notes for the principal

- **S02 (providers):** my F03–F06, F10, F12 are the security half of the provider findings. The provider layer needs *one* design; the older Jev/TypeSafe path has stronger classification and account-evidence controls. Do not let two provider architectures survive the implementation.
- **S04 (review):** F08 depends on S04-WP01/02/04. The campaign currently does not bind the handoff's experiments; that is the structural half of the review bypass.
- **S09 (selection):** F02's registry changes the DSR denominator. S09 must decide whether the registry count is the family count or an additional trial stratum; do not let the two counts diverge silently.
- **S12 (conductor):** `_prior` is advisory; the registry must be a conductor gate, not a report note. A new run root must not be a way to reset trials.
- **S14 (verification):** F11 and F15 touch `artifact_v1` and the guard; S14 owns the clean-checkout acceptance and the CI label. The hash-pinned lock is a joint change.
- **S15 (architecture):** F09's `AGENTS.md` split is also a usability fix; 144 KB is beyond the loader limit and the history is valuable. Move, never delete.
- **S01A/S11 (memory):** the `lesson` field is free text and enters later prompts. The security recommendation is a typed, labelled envelope, not a classifier. Coordinate with the memory design.

## Appendix A — Diagnostics performed

All scratch files were under `C:\Users\runni\AppData\Local\Temp\research_os_s13\`; no repository file was written except this report and its JSON.

| ID | Command | Output (relevant) |
| --- | --- | --- |
| P1 | `python -s probe.py` (`authorisation(max_usd="inf")`) | `P1_inf_budget ACCEPTED inf` |
| P2 | `python -s probe3.py` (2 retries, ceiling 1.05× one worst case) | `OK attempts=3 reserved=1.280008 worst_once=1.280008 ceiling=1.344008 possible=3.840024` |
| P3 | 8 threads, `max_calls=1` | `successes=1 errors=['PROVIDER_CALL_BUDGET_EXHAUSTED']` — the race did not reproduce in this run; the code has no lock, so it remains THEORETICAL |
| P4 | `ReplayTransport([{"reply": ...}])` with a different prompt | `ACCEPTED_ANY_PROMPT {'unexpected': True}` |
| P5 | `credential_from_env("AWS_SECRET_ACCESS_KEY")` with a fictional value | `ACCEPTED source=AWS_SECRET_ACCESS_KEY repr=<Credential from AWS_SECRET_ACCESS_KEY: REDACTED>` |
| P6 | existing empty file + `write_once` correct bytes | `REFUSED ArtifactError FILE_EXISTS:artifact.json` |
| P7 | `complete(..., role="CRITIC")` on a GENERATION authorisation | `REFUSED PROVIDER_ROLE_NOT_AUTHORISED:CRITIC` (explicit role is checked) |
| P8 | `complete("interpretation prompt")` with no role | `ALLOWED_WITHOUT_ROLE` |
| P9 | transport returns `{"json": {...}, "model": "a-different-model"}` | `accepted_body_keys=['ok'] record_keys=[... no model_returned ...]` |
| P10 | `Path('C:/tmp/runroot')/'final'/'..\\..\\escape-E01'/'temper'` | `resolved C:\tmp\escape-E01\temper` |
| P11 | OSV query for 12 pinned packages, 2026-12-10 | 0 advisories for 11; `pyarrow==20.0.0: 2 GHSA-rgxp-2hwp-jwgg; PYSEC-2026-113`, advisory states Python bindings not vulnerable |
| P12 | `git log --all -p` scan for key shapes | 1 fictional `sk-ant-...` fixture in `tests/opportunity_scout/test_critic_providers_v001.py`; 2 EC private-key fixtures under `tests/fixtures/source_retrieval_tls/`; no AKIA/GitHub/Google/Slack matches |
| P13 | `git status --short`; `git ls-files .claude .vscode .mcp.json` | untracked `.mcp.json`, `.vscode/`, `.claude/worktrees/`; tracked `.claude/skills/*/SKILL.md`; `.gitignore` lacks those paths |
| P14 | `wc -c AGENTS.md`; loader | `144293 AGENTS.md`; session loader truncated at 19,846 estimated tokens |
| P15 | read `source_v1` transport/contracts; `public()` checks all DNS answers; pinned connect | no finding; controls preserved |

## Appendix B — References

1. OWASP Foundation, *OWASP Top 10 for LLM Applications 2025* (LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM06 Excessive Agency), https://genai.owasp.org/llm-top-10/, accessed 2026-12-10. REPORTED.
2. NIST, *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile*, NIST AI 600-1, July 2024, https://doi.org/10.6028/NIST.AI.600-1. REPORTED.
3. K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, M. Fritz, "Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection", AISec 2023, arXiv:2302.12173. EMPIRICAL.
4. J. H. Saltzer and M. D. Schroeder, "The Protection of Information in Computer Systems", *Proceedings of the IEEE* 63(9), 1975, pp. 1278–1308. ESTABLISHED-THEORY.
5. SLSA, *Supply-chain Levels for Software Artifacts v1.0*, 2023, https://slsa.dev/spec/v1.0/. REPORTED.
6. IETF RFC 6962, *Certificate Transparency*, June 2013, https://www.rfc-editor.org/rfc/rfc6962. ESTABLISHED-THEORY.
7. OpenSSH, *PROTOCOL.sshsig*, https://github.com/openssh/openssh-portable/blob/master/PROTOCOL.sshsig, accessed 2026-12-10. REPORTED.
8. MITRE, CWE-22 (Path Traversal), CWE-367 (TOCTOU), CWE-522 (Insufficiently Protected Credentials), https://cwe.mitre.org/, accessed 2026-12-10. REPORTED.
9. OSV, CVE-2026-25087 / GHSA-rgxp-2hwp-jwgg / PYSEC-2026-113 (Apache Arrow use-after-free; Python bindings not vulnerable), https://api.osv.dev/v1/vulns/GHSA-rgxp-2hwp-jwgg, queried 2026-12-10. REPORTED.
10. Microsoft, "Naming Files, Paths, and Namespaces", https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file, accessed 2026-12-10. REPORTED.
11. NIST, *Secure Software Development Framework (SSDF) Version 1.1*, NIST SP 800-218, February 2022, https://doi.org/10.6028/NIST.SP.800-218. REPORTED.
12. Repository records: `reports/implementation_v001/HANDOVER_OPUS55.md` §6; `reports/final_v1_audit/specialists/S04_findings.json`; `AGENTS.md` provider and artifact sections; `docs/research_lifecycle_v001.md`. RECORDED.
