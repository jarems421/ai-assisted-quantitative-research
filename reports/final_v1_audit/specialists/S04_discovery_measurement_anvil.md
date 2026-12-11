# S04. Discovery Lab, Measurement Gate M, Anvil and review tiers

Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Read-only audit; diagnostics in scratch only (Appendix A). Evidence labels per brief §4.

## 0. Summary

**Verdict: R-16 is PARTIAL, not PASS.** The three-tier vocabulary exists and is derived rather than chosen, the handoff seal and re-derivation are sound, and a confirmatory handoff can never be `READY_FOR_LAB`. But the protection the tiers are meant to provide is, in practice, a gate on one file that nothing else is bound to.

Top findings (all reproduced, `VERIFIED-RUN`):

- **S04-F01 (HIGH).** A `READY_FOR_LAB` investigation handoff bound into a campaign is checked only for validity, dataset hash and route. The campaign's experiments are never compared with it. A campaign bound to a handoff for claim X passed `check` with a different experiment id, hypothesis and mechanism. `lab_plan_seed` is written and never read. Binding the handoff is also optional.
- **S04-F02 (HIGH).** The six M requirements are accepted from records with `reviewer_kind: SOFTWARE` and reviewer name `"x"`. `m_profile` never reads `reviewer_kind`.
- **S04-F03 (HIGH).** The tier is derived from `claim.type`, which the requester declares. A claim resting on a document, declared `REGISTERED_PANEL`, got `EXPLORATORY_PANEL`, no M review and `READY_FOR_LAB`. The same request declared `DOCUMENTARY` was `BLOCKED`.
- **S04-F04 (HIGH).** The claim hash does not travel (D-11 not implemented). No stage spec, result, ledger row or summary carries `claim_sha256`, and the declared predictor/outcome fields are never compared with the stage specs.
- **S04-F05 (MEDIUM).** Review records: duplicates collapse last-wins (a HUMAN `FAIL` is overridden by a later `VERIFIED`), unknown check names are ignored, names need only be non-placeholder text.

Single most important recommendation: **make the campaign consume the handoff** (WP01): the experiment set, specs and claim hash must equal the handoff's, and a bound handoff must be mandatory for any non-synthetic fixture. Without that, the tier machinery has no consumer.

The Level A packet verifier is a deliberate dead end (no execution path, not bound to any handoff). That is a defensible boundary for V1; F09 specifies the missing route and defers it.

## 1. Purpose, current implementation, consumers

**Discovery Lab** (`discovery/`, 1,997 lines): append-only hash-chained ledgers of claims, observations, M reviews and dispositions, with a mechanical M checklist that reports blockers and never passes (`discovery/review.py`). `RECORDED` as the best measurement record (D-09). Importers: `graph/*`, `campaign_evidence_v1/checkpoint.py` and `study_readiness_v1/gate.py` (gate.py:15-16). `lab_v1` imports nothing from `discovery` (`VERIFIED-RUN`, grep over `src`). The lifecycle path (Scout, handoff, campaign) never touches a Discovery ledger; M reviews reach the Lab only as typed records in a request JSON.

**Level A packet** (`study_readiness_v1/gate.py`, `approval.py`): an exact study packet plus a separate owner review signed by an SSH key enrolled outside the checkout. `approval.verify` ends with `ready: True`, `authorises: []`, `human_identity_authenticated: False` (approval.py:40-79, docstring "No execution path"). Importers: `lab_v1/investigation.py` (tier vocabulary only) and the CLI. The packet carries no reference to an `INVESTIGATION_HANDOFF_V001`, a claim hash or a Lab plan hash (`VERIFIED-CODE`; no `handoff` or `claim_sha256` in gate.py or approval.py).

**Tiers** (`study_readiness_v1/tiers.py`): `EXPLORATORY_PANEL` (3 checks), `DOCUMENTARY` (5), `CONFIRMATORY` (8). `tier_for(claim_type, mode)` (tiers.py:75) is the only mapping. `assess` (tiers.py:100) treats `MECHANICAL = (historical_join, selection_history, forge_mapping)` as deferred from the handoff, requires `reviewer_kind == HUMAN` for every other check, and always returns `ready: False`.

**Investigation handoff** (`lab_v1/investigation.py`, 410 lines): `build` (:248) validates a request (`_request`, :61), verifies the dataset, derives the tier, builds the M profile (`m_profile`, :124), computes blockers in `_assess` (:167), binds each of the crucible/whetstone/temper specs to the dataset hash only (`_spec_binding`, :155), and seals the record. `verify` (:370) recomputes seal, claim hash, M profile, blockers, eligibility, assessment, readiness and spec hashes. Consumers: `campaign._validate` (campaign.py:121-137) for an optional `handoff` field, and the CLI.

**Two handoffs.** `SCOUT_TO_LAB_HANDOFF_V001` (via `lab_v1/consumer.py`) fills `LAB_CAMPAIGN_V002.experiments` and contains no claim, falsifier, M or evidence requirement. `INVESTIGATION_HANDOFF_V001` is an optional second record. The campaign needs neither to run an experiment (experiments validated at campaign.py:139-160 with no handoff requirement). An experiment can therefore reach a campaign through the Scout route and skip every investigation requirement, and it can reach it with an investigation handoff attached but unrelated (F01).

**Three tier vocabularies in the code.**

| Where | Vocabulary | Effect |
| --- | --- | --- |
| `lab_v1/campaign.py:38,153` per experiment | `STANDARD`/`HIGH`, default `STANDARD` | Label only. Copied to the ledger and report (campaign.py:249,625; driver.py:314,546); gates nothing. |
| `study_readiness_v1/gate.py:26` and request `review.mode` | `EXPLORATORY`/`CONFIRMATORY` | Declared mode; selects the check set; input to `tier_for`. |
| `tiers.py` | `EXPLORATORY_PANEL`/`DOCUMENTARY`/`CONFIRMATORY` | Derived tier; the only one with consequences, and only inside the handoff. |

Answer to the brief's question: the code enforces the derived three-tier vocabulary, inside `investigation.build/verify` only. The `HIGH`/`STANDARD` of `docs/pilot_10_experiment_v001.md:29` ("declared before results") is an inert label. `docs/research_lifecycle_v001.md:182-184` says "`HIGH` routes a confirmatory claim to a Level A packet"; that is true only of the `lab_plan_seed` label emitted by the handoff (investigation.py:312), which nothing reads. The enforcing mechanism is the handoff's `REVIEW_ROUTE_NOT_LAB_CAMPAIGN` blocker plus the campaign's `HANDOFF_REVIEW_ROUTE_NOT_LAB`, and neither fires for an experiment that is not bound to a handoff.

## 2. Prior research and its implementation

| Item | Recommendation | Implemented? | Faithful? / challenge |
| --- | --- | --- | --- |
| D-09 | KEEP Discovery ledgers | Yes, untouched | Yes. But disconnected from the lifecycle (F10). |
| D-10 | Tier the M review; a factor study should not need a distinctive predictor | Yes: `PANEL_MEASUREMENT_SCREEN` vs `MEASUREMENT_GATE_M_FULL` | Tiering faithful and right in principle. The panel "screen" computes nothing (F08). |
| D-11 | Claim hash in the Crucible spec and result so the frozen claim travels | **No.** `claim_sha256` stays in the handoff only | Open P0 from the prior review; still open (F04). |
| D-16 | KEEP Level A packet, not default for exploratory work | Yes | Faithful; but the packet is unbound to any handoff and has no consumer (F09). |
| `completion_evidence_operations_v001` | Tier derivation, `assess`, `deferred_checks` | Yes | Sound given a truthful claim type; the claim type is the unprotected input (F03). |
| READINESS R-16 | PASS: three tiers, route refusal | Partly | The route boundary holds only for handoff-bound experiments. PARTIAL. |

## 3. Independent research

Scope is internal workflow design, so no external sources were fetched. Three established points shape the recommendations.

- **Registered, machine-checkable analysis plans.** `ESTABLISHED-THEORY`: the value of a pre-registered falsifier is that the analysis run can be compared with the analysis declared. A falsifier stored as free text (any non-placeholder string, investigation.py:55-59) protects nothing; it needs a statistic, comparator and threshold comparable with the campaign's own decision rule (F07).
- **Minimum detectable effect for rank correlation.** `ESTABLISHED-THEORY`: the null standard error of a rank correlation over n effectively independent periods is about `1/sqrt(n-1)`. A declared `minimum_effect` and `expected_n` give a crude screen `minimum_effect >= 1.96/sqrt(n_eff-1)` that rejects plainly unpowered claims. It is a screen, not a power analysis; serial dependence shrinks n_eff, which S06 owns.
- **Trust anchor.** The Level A design already uses `ssh-keygen -Y verify` against a trust file outside the checkout (approval.py:28-60). That proves key possession, not human identity, and the code says so. `ENGINEERING-JUDGEMENT`: reusing the same verifier for DOCUMENTARY M records adds possession of an out-of-checkout key at small cost; no stronger anchor is available without an external identity service.

## 4. Findings

### S04-F01 Bound handoff is a gate, not a binding; handoff itself is optional
HIGH; CONFIRMED; P0; Lab campaign / investigation handoff.
- Locations: `lab_v1/campaign.py:121-137` `_validate` (handoff block), `:139-160` (experiments; no comparison), `:283-285`; `lab_v1/investigation.py:307-317` (`lab_plan_seed`, never read).
- Behaviour: the bound handoff must verify, be `READY_FOR_LAB`, route `LAB_CAMPAIGN` and match the dataset hash. Nothing compares `manifest.experiments` with the handoff's experiment, specs, hypothesis or claim. `lab_plan_seed` appears only in its producer and one test asserting its dataset hash (`VERIFIED-RUN`, grep over `src` and `tests`).
- Evidence (`VERIFIED-RUN`, `diag.py` T6): took the pit-demo campaign, added `handoff: {path}` for the READY handoff of `INV-EVID-001`, renamed the experiment `UNRELATED-X` with an unrelated hypothesis; `campaign.check` returned a plan hash. `handoff` is optional (`manifest.get("handoff")`); pit-demo's own campaign omits it.
- Root cause: the handoff was built as a readiness certificate and the campaign requires it only as a precondition; the "seed" was never wired in.
- Recommendation (WP01): with `handoff` present, require the experiment list to equal the handoff's (id, hypothesis_id, hypothesis, family, spec content hashes equal to `specs.*.sha256`), refuse extras, and carry `handoff_sha256` and `claim_sha256` into each experiment's plan record. Require a bound handoff per experiment for any non-`SYNTHETIC` fixture (today `RETROSPECTIVE`).
- Alternatives: let the handoff generate the campaign manifest (strongest; larger change, S12's call); count check only (weak).
- Benefit: reviewed claim and executed experiment become the same object. Scientific risk: none. Effort M. Dependencies: S12.
- Verification: `test_bound_handoff_refuses_unrelated_experiment` fails now (T6 passes), passes after. Disposition EXTEND. Criteria R-16, R-12.

### S04-F02 M requirements accepted from a SOFTWARE reviewer
HIGH; CONFIRMED; P0. `lab_v1/investigation.py:124-152` `m_profile` (`supplied` dict at :131; status copied from the record).
- Behaviour: for `DOCUMENTARY` and `REFORMULATED` claims the six M statuses come from `records` keyed by check, with no test of `reviewer_kind` or reviewer name. `human_review_required` goes false once all six read `VERIFIED`.
- Evidence (`VERIFIED-RUN`, T2 `doc_sw_M`): six M records with `reviewer_kind: SOFTWARE`, reviewer `"x"`, plus two HUMAN records named `"a"` for `source_meaning` and `m_reaffirmation`, gave `DOCUMENTARY READY_FOR_LAB`, `human_review_required: False`. `tiers.assess` enforces HUMAN only for the tier's own checks; the six M checks (`M_FULL_SIX`) are a different list.
- Root cause: two parallel check lists with the human-only rule on one. The repository's stated rule, documentary claims keep six M requirements and need a named human, is unenforced for the six.
- Recommendation (WP02): accept an M record only if `reviewer_kind == HUMAN` and the name passes the F05 test; otherwise `NOT_REVIEWED` plus blocker `M_RECORD_NOT_HUMAN:<check>`. Fold the six into the DOCUMENTARY/CONFIRMATORY `human_checks` so `assess` owns one rule.
- Effort S. Verification: add a SOFTWARE-reviewer case to `tests/test_investigation_handoff_v1.py` that must be `BLOCKED`. Disposition OPTIMISE.

### S04-F03 Tier is derived from a self-declared claim type
HIGH; CONFIRMED; P0. `study_readiness_v1/tiers.py:75-95` `tier_for`; `investigation.py:61-85` `_request`, `:248-266` `build`.
- Behaviour: `claim.type` and `review.mode` are request fields. `REGISTERED_PANEL` selects the lightest tier and replaces the M review with a five-row screen. Nothing checks the type against the evidence list or the panel.
- Evidence (`VERIFIED-RUN`, T1): the pit-demo request with `evidence[0].kind = DOCUMENT` (source "one original 10-K note, quoted by an LLM summary") and type left `REGISTERED_PANEL` was `EXPLORATORY_PANEL READY_FOR_LAB` with no human review. With type `DOCUMENTARY` it was `BLOCKED` (`MEASUREMENT_REVIEW_INCOMPLETE`, `HUMAN_REVIEW_REQUIRED:m_reaffirmation`, `:source_meaning`). Mode is declarable the same way: a study the owner means to act on can be labelled `EXPLORATORY`.
- Root cause: derivation is only as honest as its inputs; no cross-check exists between declared type and machine-readable facts.
- Recommendation (WP02): refuse (not silently re-tier) a `REGISTERED_PANEL` claim unless every PREDICTOR and OUTCOME evidence item is `kind: DATASET`, `measurement.predictor.field` and `.outcome.field` are columns of the verified panel, and the whetstone spec's features contain the predictor field. Anything else must be declared `DOCUMENTARY`. Have the derived tier travel into every downstream report (F04).
- Alternative: a human-signed claim-type attestation per card (poor for 100 experiments).
- Effort M. Verification: `test_panel_claim_with_document_evidence_refused` fails now. Disposition OPTIMISE.

### S04-F04 The claim does not travel; predictor and outcome are not bound to the specs (D-11 open)
HIGH; CONFIRMED; P0. `investigation.py:155-165` `_spec_binding`, `:283` (`measurement` copied only); no `claim_sha256` in `crucible_v1`, `campaign.py`, `driver.py` (`VERIFIED-RUN` grep).
- Behaviour: stage specs are bound to the dataset hash only. `measurement.predictor.field`, `outcome.field`, `expected_n` and `falsifier` are never compared with the Whetstone feature list, the Temper variables or any threshold. A handoff can describe predictor A while the specs test predictor B on the same panel, and a reader of a result cannot tell which claim, falsifier or M review it ran under.
- Recommendation (WP01): (a) optional `claim_sha256`, `handoff_sha256` per experiment in `LAB_CAMPAIGN_V003` (V002 untouched), included in the plan hash and copied to ledger rows and `summary.experiments[]`; (b) a mechanical `measurement_bound` check: predictor field in the whetstone features and panel, outcome field equals the Whetstone target; mismatch blocks with `MEASUREMENT_NOT_BOUND_TO_SPEC`. Do not edit the frozen Crucible schema; keep the claim hash at Lab record level and defer any versioned Crucible `context` echo.
- Effort M. Verification: `test_result_rows_carry_claim_hash`, `test_measurement_field_mismatch_blocks`. Disposition EXTEND (D-11).

### S04-F05 Review records have no integrity rules
MEDIUM; CONFIRMED; P1. `investigation.py:100-119` (record parse), `:131` dict collapse; `tiers.py:100-153`.
- Evidence (`VERIFIED-RUN`): T3 `dup`: a HUMAN `FAIL` for `distinctive_predictor` followed by the six-VERIFIED set was `READY_FOR_LAB` (last wins; the FAIL disappears). T4 `bogus`: an unknown check name was accepted and ignored. A reviewer name needs only to be non-placeholder text (`"a"`). Records carry no date and no claim or dataset hash, so a record is not tied to what it reviewed.
- Recommendation (WP02): refuse duplicate and unknown `check` ids; any non-`VERIFIED` record for a required check blocks regardless of other rows; records carry `claim_sha256` equal to the handoff claim hash and a reviewed-at date not later than build time; reviewer string of at least two tokens. State in `limitations` that this remains attestation.
- Effort S. Disposition OPTIMISE.

### S04-F06 Three tier vocabularies; campaign `HIGH`/`STANDARD` is inert and documented as routing
MEDIUM; CONFIRMED; P1. `campaign.py:38,153,249`; `investigation.py:312`; `docs/research_lifecycle_v001.md:182-184`; `docs/pilot_10_experiment_v001.md:29`.
- An experiment may be authored `review_tier: HIGH` and runs as an ordinary Lab experiment with no review. The axis predates the three-tier model and the campaign never reads it.
- Recommendation (WP02): derive the reported `review_tier` from the bound handoff; accept `STANDARD|HIGH` for V002 manifests; refuse `HIGH` without a handoff on a non-synthetic fixture; correct the two documents. This also settles the pilot document's "declared before results": the tier is derived from claim and mode before any campaign result exists.
- Effort S. Disposition CONSOLIDATE.

### S04-F07 Burdens without protection; missing requirements
MEDIUM; PLAUSIBLE; P1. `investigation.py:55-85` `_declared`, `_request`.
- `falsifier`, `population`, `join`, `timing`, `units`, `statement` need only be strings outside a short placeholder list (`"x"` passes). `expected_n` is an int of at least 10. There is no declared minimum detectable effect, no machine-comparable falsifier, and no survivorship treatment beyond free text (S05's quality gates cover delistings in the panel, not the claim's population).
- Missing and cheap: (1) structured `falsifier = {stage, metric, comparator, threshold}` whose threshold is not looser than the campaign's own gate; (2) `minimum_effect` plus the §3 screen, labelled `SCREEN_NOT_POWER_ANALYSIS`; (3) a survivorship treatment enum taken from the dataset's quality report, not from the requester.
- Decision changed in the first 100 experiments: (1) and (3) change which cards are ready; (2) removes unpowered cards. Effort M. Dependencies S06 (effective n), S09 (thresholds). Disposition EXTEND.

### S04-F08 `PANEL_MEASUREMENT_SCREEN` is a label
MEDIUM; CONFIRMED; P1. `investigation.py:42,131-139`.
- The screen returns five rows, status `SCREEN_ONLY` (meaning_and_units, separate_outcome, valid_join, timing, materiality); nothing evaluates them. The only real checks for a panel claim are dataset eligibility and quality status.
- Recommendation (WP03): evaluate mechanically what the panel shows: (i) predictor and outcome fields exist; (ii) predictor `available_at` not later than the decision clock (S05's clocks); (iii) the outcome field is the realised-target column and differs from the predictor; (iv) declared units equal the panel schema's if present; (v) `materiality` stays `NOT_COMPUTED`. Each reports `PASS|FAIL|NOT_COMPUTED` with the observed value.
- Effort M. Disposition EXTEND.

### S04-F09 No route from a signed confirmatory packet to an executed study
MEDIUM; CONFIRMED (design fact); P2; DEFER. `approval.py:40-79`; `investigation.py` blocker `REVIEW_ROUTE_NOT_LAB_CAMPAIGN`; `campaign.py:132`.
- `verify` returns readiness with no execution path and no binding to a handoff, claim hash or plan hash; a CONFIRMATORY handoff is always `BLOCKED` (T5). There is no way to obtain a verified signed packet and then run the study. Per the owner boundary this is the intended edge for V1, not a defect, because no real study is authorised.
- Decision changed in the first 100 experiments: none (all exploratory). Specify now (WP05) so the packet is built bound: the packet names `handoff_sha256`, `claim_sha256`, dataset hash and three spec hashes; a campaign `mode: CONFIRMATORY` accepts only a verified packet whose values equal the manifest's, requires a sealed untouched confirmation dataset, forbids tuning after the packet date, and labels results by the packet's fixture class. The signature proves key possession only. Effort L.

### S04-F10 Discovery Lab does not feed the lifecycle
MEDIUM; CONFIRMED; P2. `lab_v1` has no `discovery` import.
- A documentary M review is a typed request record rather than a replay-verified Discovery event. Two claim representations exist (Discovery's frozen claim and the handoff's `claim`).
- Recommendation (WP04): a DOCUMENTARY handoff may reference `{ledger, claim_id, m_review_event_sha256}`; `build` replays the ledger (`discovery.ledger.Ledger`), requires a human M review event with zero mechanical blockers (`review.checklist`) and copies the claim hash. Inline records stay legal for exploratory work. Effort M. Disposition EXTEND.

### S04-F11 Handoff seal and records are unkeyed attestations
LOW; CONFIRMED; P2. `investigation.py` `_seal`.
- A re-sealed edited handoff passes `verify`, which re-derives everything but takes records as supplied. This is by design and labelled (`review_is_human: None`). Optional improvement: detached SSH signatures over DOCUMENTARY review records via `approval.verify_signature` (WP04). Effort S after WP04.

### S04-F12 Positives and notes (INFO)
- `VERIFIED-RUN` `python -s -m unittest tests.test_investigation_handoff_v1 tests.test_study_readiness_tiers`: 27 tests OK in 2.7 s.
- `verify` re-derives claim hash, M profile, blockers, eligibility, assessment, readiness and spec/dataset binding (investigation.py:370-410). A CONFIRMATORY request is never `READY_FOR_LAB`, even with complete records (T5).
- `NOT_COMPUTED` quality is a warning on a non-slice panel; slices follow the parent. S05 owns whether that is adequate.
- Level A `approval.verify` defaults to the eight-check profile when `mode` is None, so a weaker tier is never selected silently (approval.py:57).

## 5. Readiness criteria assessment

**R-16 Review tiering: PARTIAL** (READINESS.md says PASS).
- Engineering capability: three tiers, derived mapping, `assess`, route refusal and verified handoff exist.
- Internal mathematical verification: only hash re-derivation applies; it passes.
- Synthetic operational evidence: pit-demo builds a `READY_FOR_LAB` exploratory handoff. DOCUMENTARY and CONFIRMATORY paths run only in unit tests with hand-written records; no campaign ran under a DOCUMENTARY handoff.
- External empirical evidence: none needed for the logic; a real named M review is external by definition.
- Internally resolvable: F01-F06, F08, each is code.
- Required changes: WP01, WP02, WP03.
- Internal acceptance evidence: the named tests failing before and passing after; a pit-demo variant with a bound handoff whose summary rows carry `claim_sha256`.
- Legitimate closure: PASS when WP01-WP03 are accepted. WP04/WP05 are enhancements. A real human M review is a separate external act and does not block PASS of the engineering criterion.

## 6. Proposed work packages

### S04-WP01 Bind the handoff to the campaign and carry the claim
Objective: an executed experiment is provably the reviewed claim. Resolves F01, F04.
Files: `lab_v1/campaign.py` (`_validate`, plan record, `status` re-derivation), `lab_v1/driver.py` (ledger and summary rows), `lab_v1/investigation.py` (measurement binding), `lab_v1/consumer.py` (field set; keep the test that re-derives it).
Contracts: new `LAB_CAMPAIGN_V003` (V002 unchanged and accepted); experiment gains optional `handoff_sha256`, `claim_sha256`, both in the plan hash; summary rows gain `claim_sha256`, `review_tier`, `handoff_sha256`.
Rules: (1) with `handoff` present, experiment ids equal the handoff's; for each, `hypothesis_id`, `hypothesis`, `family` match and `digest(read_json(spec)) == handoff.specs[stage].sha256` (content, not path). (2) `fixture != SYNTHETIC` requires a handoff per experiment. (3) `measurement_bound` per F04. (4) `status` re-derives (1)-(3) and refuses a changed handoff.
Errors: `HANDOFF_EXPERIMENT_MISMATCH:<field>`, `HANDOFF_REQUIRED_FOR_FIXTURE`, `MEASUREMENT_NOT_BOUND_TO_SPEC`.
Tests: `test_bound_handoff_refuses_unrelated_experiment`; `test_bound_handoff_refuses_changed_spec_content`; `test_retrospective_requires_handoff`; `test_result_rows_carry_claim_hash`; `test_measurement_field_mismatch_blocks`; `test_v002_manifest_still_runs`.
Acceptance: pit-demo with a bound handoff passes; summary `claim_sha256` equals the handoff's; tests green; offline inventory updated with reasons.
Non-goals: no change to the frozen Crucible spec; no manifest generation from the handoff (S12's decision).
Effort M. P0. Depends on S12, S01A.

### S04-WP02 Record integrity, evidence-consistent claim type, one vocabulary
Resolves F02, F03, F05, F06.
Files: `investigation.py`, `study_readiness_v1/tiers.py`, `campaign.py:38,153`, `docs/research_lifecycle_v001.md`, `docs/pilot_10_experiment_v001.md`.
Rules: (1) records: unique known `check`, `claim_sha256` equal, reviewed-at date; a HUMAN `FAIL`/`NOT_REVIEWED` blocks whatever other rows exist. (2) M six join `human_checks` of DOCUMENTARY/CONFIRMATORY; accepted only from `reviewer_kind: HUMAN`. (3) claim-type consistency per F03, refusal with `CLAIM_TYPE_INCONSISTENT_WITH_EVIDENCE`. (4) campaign `review_tier` derived from the handoff; `STANDARD|HIGH` still accepted for V002; `HIGH` without a handoff on non-synthetic fixtures refused.
Schemas: `INVESTIGATION_REQUEST_V002`, `INVESTIGATION_HANDOFF_V002`; V001 stays loadable but is refused as a campaign handoff.
Tests: `test_software_reviewer_m_record_blocks`; `test_duplicate_record_blocks`; `test_unknown_check_refused`; `test_panel_claim_with_document_evidence_refused`; `test_high_without_handoff_refused_for_retrospective`.
Acceptance: diagnostics T1-T5 in Appendix A reverse; existing 27 tests green or re-baselined with reasons.
Non-goals: no drafted records; no identity authentication claim. Effort M. P0.

### S04-WP03 Compute the panel screen; bind falsifier and effect size
Resolves F07, F08. Files: `investigation.py` (`m_profile`, `_request`), `evidence_plan.py`; `eligibility.py` read-only (S05).
Design: `claim.falsifier = {stage, metric, comparator, threshold}` required in V002 requests, blocker `FALSIFIER_LOOSER_THAN_GATE` when weaker than the stage gate in specs or rules; `claim.minimum_effect` with units, screen `minimum_effect >= 1.96/sqrt(n_eff - 1)` with `n_eff = expected_n / max(1, horizon_rows)` (a crude overlap haircut S06 may replace), output labelled `SCREEN_NOT_POWER_ANALYSIS`; panel screen rows computed per F08; `materiality` always `NOT_COMPUTED`.
Tests: `test_unstructured_falsifier_refused`; `test_falsifier_looser_than_gate_blocks`; `test_unpowered_claim_flagged`; `test_screen_fails_when_predictor_available_after_decision_clock`.
Acceptance: each screen row carries an observed value; no row is `PASS` without computation. Non-goals: not a power analysis or effect forecast. Effort M. P1. Depends on S05, S06, S09.

### S04-WP04 Discovery-ledger-backed M review; optional signature
Resolves F10, F11. Files: `investigation.py`, `discovery/ledger.py` (read), `study_readiness_v1/approval.py` (reuse `verify_signature`). Tests: `test_documentary_handoff_replays_discovery_ledger`; `test_m_review_event_with_blockers_refused`; `test_signed_review_records_required_when_trust_enrolled`. Acceptance: a DOCUMENTARY handoff from a synthetic Discovery campaign is `READY_FOR_LAB`; an edited ledger is refused. Non-goals: no real trust enrolment, no drafted events. Effort M. P2.

### S04-WP05 Confirmatory route (specification, DEFER)
As F09. Files: `study_readiness_v1/gate.py` (packet fields), `campaign.py` (`mode: CONFIRMATORY`). Tests: `test_confirmatory_campaign_refused_without_bound_packet`; `test_packet_bound_hash_mismatch_refused`; `test_no_tuning_after_packet_date`. Acceptance: a packet signed with a synthetic fixture key (as in existing tests) runs one confirmation. Non-goals: no real packet, no drafted owner review. Effort L. P2.

## 7. External dependencies

- A named human completes an M review (and, for confirmatory work, the owner's signed Level A packet with trust enrolled outside the checkout). Nothing in the repository can supply either.
- A real Discovery campaign needs a separate owner instruction; none exists.

## 8. Preserve

- Derived tier mapping; a tier label alone is `TIER_LABEL_ONLY`; `ready: False` from `assess`.
- Deferred mechanical checks named, never passed.
- Handoff `verify` re-derivation (claim hash, M profile, blockers, eligibility, spec binding).
- `review_is_human: None`, `authorises: []`, and the campaign's refusal of the confirmatory route.
- Level A signature design with trust outside the checkout and preserved fixture class.
- Discovery's append-only replay and the `M_PASSED` rule requiring a human.

## 9. Cross-component notes for the principal

- S12: the Scout route (`consumer.py`) and the investigation route are two independent doors into `LAB_CAMPAIGN_V002`. WP01 assumes the handoff becomes the source of experiments; that is a conductor-design decision for S12 and the principal.
- S01A: a Scout card has no claim, falsifier or M profile. A compiler from card to `INVESTIGATION_REQUEST_V002` (human fields left empty, never drafted) is the missing link.
- S05: F08 depends on the V002 panel schema, units and clocks; `NOT_COMPUTED` quality being only a warning should be reviewed against eligibility.
- S06/S09: structured falsifier thresholds (F07) must match the real IC and DSR/PBO decision rules.
- S14: new tests in WP01-WP04 need inventory updates with real reasons.

## Appendix A. Diagnostics

- `python -s -m src.research.lab_v1 pit-demo --out <scratch>/S04/demo` (6.5 s) built the fixture pipeline.
- `<scratch>/S04/diag.py` (scratch only; not production code) builds handoffs under `<scratch>/S04/work` from the demo request through `investigation.build`, and runs `campaign.check` on a temporary modified campaign file that it deletes afterwards. Output:

```
base EXPLORATORY_PANEL READY_FOR_LAB []
relabel_panel EXPLORATORY_PANEL READY_FOR_LAB []
documentary_noreview DOCUMENTARY BLOCKED [MEASUREMENT_REVIEW_INCOMPLETE, HUMAN_REVIEW_REQUIRED:m_reaffirmation, :source_meaning, REVIEW_TIER_INCOMPLETE:TIER_LABEL_ONLY]
doc_sw_M DOCUMENTARY READY_FOR_LAB []   (six M records reviewer_kind SOFTWARE)
dup DOCUMENTARY READY_FOR_LAB []        (HUMAN FAIL then VERIFIED; last wins)
bogus DOCUMENTARY READY_FOR_LAB []      (unknown check ignored)
confirm CONFIRMATORY BLOCKED [..., REVIEW_ROUTE_NOT_LAB_CAMPAIGN, ...]
T6 check OK; handoff bound: True        (unrelated experiment accepted)
```
- `python -s -m unittest tests.test_investigation_handoff_v1 tests.test_study_readiness_tiers`: 27 OK.
- Greps: `claim_sha256` outside Scout/intelligence and investigation; `lab_plan_seed` consumers; `research.discovery` imports from `lab_v1`.
- The script wrote a temporary `req-*.json` and `campaign_bound.json` inside the scratch demo directory and removed them. No repository file was changed.

## Appendix B. References

No external sources were used. Internal: `reports/research_review_2026-12-09/05_evidence_acquisition.md`, `09_disposition_register.md` (D-09, D-10, D-11, D-16), `reports/implementation_v001/READINESS.md` (R-16), `docs/strategy/measurement_gate_m.md`, `docs/pilot_10_experiment_v001.md`, `docs/research_lifecycle_v001.md`. Theory used: null standard error of a rank correlation approximately 1/sqrt(n-1) (standard result, not re-derived).
