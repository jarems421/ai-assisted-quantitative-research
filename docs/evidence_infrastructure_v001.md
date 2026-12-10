# Evidence infrastructure V001: point-in-time datasets, custody, handoff

**2026-12-10. IMPLEMENTED OFFLINE; NO LIVE DATA, VENDOR CALL, PROVIDER CALL OR STUDY.** Scope: the evidence and investigation-preparation layer — Quarry, Source Retrieval, Source Custody, Discovery Lab, Measurement Gate M, Anvil, study readiness and the point-in-time data plane. Branch `development/evidence-infrastructure`.

This document describes what the code does, the commands that run it, and the limits that survive. It does not claim a market result. Every dataset in this document is synthetic.

Repository rule: run the smallest check that covers a change. The commands below are the whole surface for this layer.

---

## 1. The problem this layer answers

The 2026-12-09 review found that the strongest controls protected document identity and transfer, while the biases that break panel research had no code: no as-of join, no vintage column, no delisting return, no link window, no dataset quality gate, no machine-readable handoff from a hypothesis to an experiment. A 100-hypothesis campaign could not be built on a per-document custody record for every row.

The answer here is dataset-first, document-second:

1. One point-in-time panel per dataset version, built deterministically from retained inputs.
2. One dataset-level custody record for a licensed or public bulk source version.
3. One machine-readable handoff from hypothesis to Lab plan.
4. The document path (Source Retrieval → Custody → Quarry) stays for the one original document that makes a claim distinctive.

---

## 2. What is implemented

| Object | Code | Command |
| --- | --- | --- |
| Point-in-time panel builder, V002 | `lab_v1/pit.py` | `python -m src.research.lab_v1 pit-build --spec S --out D` |
| Dataset verification by re-derivation | `lab_v1/pit.py` | `pit-verify --manifest M` |
| Date slice under the parent hash | `lab_v1/pit.py`, `lab_v1/dataset.py` | `pit-slice --manifest M --start A --end B --out D` |
| Quality gates and defect report | `lab_v1/quality.py` | written by `pit-build` as `quality.json` |
| Dataset-level custody | `quarry_v1/dataset_custody.py` | `python -m src.research.quarry_v1.dataset_custody record --spec S --out F` |
| Investigation handoff and review tier | `lab_v1/investigation.py` | `python -m src.research.lab_v1 investigation --request R --out D` |
| Offline source planning | `lab_v1/evidence_plan.py`, `config/evidence_sources_v001.json` | `python -m src.research.lab_v1 evidence-plan --request R --catalogue C --out F` |
| Tiered Level A review | `study_readiness_v1/gate.py`, `approval.py` | `python -m src.research.study_readiness_v1 verify ... --mode EXPLORATORY` |
| Evidence-to-experiment demonstration | `lab_v1/evidence_demo.py` | `python -m src.research.lab_v1 pit-demo --out D` |

`lab_v1/dataset.py` keeps the V001 builder and dispatches `verify` and `slice_panel` to the V002 owner when the manifest says `LAB_DATASET_V002`. There is one registry, not two.

---

## 3. The point-in-time panel

### 3.1 Inputs

Five explicit local CSV files. Nothing is fetched.

| Input | Columns | Required |
| --- | --- | --- |
| Prices | `date, entity, sec_id, price, available_at, ingested_at` | Yes |
| Security master | `entity, sec_id, symbol, valid_from, valid_to` | Yes |
| Corporate actions | `entity, ex_date, split_ratio` | No |
| Delistings | `entity, delist_date, delisting_return` | No |
| Fundamentals | `entity, period_end, published_at, vintage, value` | No |

Column names are declared in the spec (`columns`), so a vendor rename is caught as a missing column rather than read as a different quantity.

### 3.2 The four clocks

| Clock | Column | Meaning |
| --- | --- | --- |
| Observation | `date` | The market date the price belongs to |
| Availability | `available_at` | When the price became usable |
| Ingestion | `ingested_at` | When this repository received it |
| Feature publication | `signal_available_at` | The publication date of the vintage used |
| Target realisation | `target_realised_at` | The date the outcome is known |

The row's `available_at` is the later of the price clock and the feature publication. The builder refuses `available_at > date`, refuses `ingested_at < available_at`, and refuses a row whose combined availability is later than its decision date. A target is blank where its horizon has not closed. These are the four separate times the review asked for; a realised future outcome is never treated as an input.

### 3.3 As-of rule

A feature at decision date `D` is the latest fundamental vintage with `published_at <= D - feature_lag_days`. The default lag is one day, so a value published on the decision date is not used. A later restatement therefore cannot appear at an earlier decision date, and two vintages published on the same day for the same period are refused as ambiguous rather than resolved by a hidden tie-break.

### 3.4 Link windows and delistings

- Every price row must fall inside a `(entity, sec_id)` validity window. Outside is a refusal, not a flag.
- Two overlapping windows for one entity or one security are a quality `FAIL` (identifier reuse).
- A price after a declared delisting date is a refusal: that is a different security.
- An entity that stops before the panel end needs a declared delisting record with a return. Without one, `DELISTING_COVERAGE` is `FAIL`. A declared return is written on the final row. A still-listed entity and an unexplained disappearance leave `delisting_return` blank: filling `0` would recreate the bias the gate reports.

### 3.5 Corporate actions

Adjusted prices use the standard convention: a split divides the prices before its ex-date and leaves later prices unchanged. `price` is the raw traded price; `price_adjusted` is continuous across the ex-date. `return` and `target` are computed on `price_adjusted`. A declared ex-date inside the panel with no price row is a `CORPORATE_ACTIONS` `FAIL`, because the action cannot be applied.

### 3.6 Determinism and reconstruction

`pit-build` copies every input byte-for-byte into `inputs/`, writes the resolved `spec.json`, the panel and the quality report once, and seals the manifest with their hashes. `pit-verify` re-derives the panel and the quality report from the retained inputs and refuses any byte difference. Two builds in different directories produce the same panel and quality hashes. A changed input is `INPUT_CHANGED`; a changed panel is `PANEL_HASH_MISMATCH`.

A slice copies the parent's inputs, filters dates, records the parent panel hash and a portable relative path, and re-derives from the parent on verification. A slice has no quality report of its own: `quality.json` is `NOT_COMPUTED` with the parent hash, because a slice is not a new panel.

---

## 4. Quality gates

Fifteen gates. Each reports `PASS`, `WARN`, `FAIL` or `NOT_COMPUTED` with the observed value and the declared limit. Nothing is repaired.

| Gate | What it measures |
| --- | --- |
| `DUPLICATE_KEYS` | One row per date and entity |
| `FUTURE_INFORMATION` | `available_at` later than the row date |
| `NO_IMPUTED_PRICE` | Rows with no supplied price |
| `MISSINGNESS` | Weakest entity coverage against the declared minimum |
| `ENTITY_COVERAGE` | Entities with enough observations |
| `PERIOD_COVERAGE` | Share of dates with at least two entities |
| `EXTREME_RETURNS` | Returns beyond the declared bound, counted and kept |
| `CORPORATE_ACTIONS` | Declared ex-dates with no price row |
| `DELISTING_COVERAGE` | Missing delisting returns and unexplained disappearances |
| `LINK_WINDOW` | Rows outside a security-master window |
| `IDENTIFIER_REUSE` | Overlapping windows for one entity or security |
| `RESTATEMENT_VINTAGES` | Periods with more than one vintage |
| `RIGHTS_RECORD` | Declared licence, and a custody record for a licensed panel |
| `FEATURE_AVAILABILITY` | Blank features, reported never backfilled |
| `TARGET_CLOCK` | A realised target with a realisation date before the row |

A dataset with a `FAIL` is still written: the defect is a fact about the data, and hiding it would be worse. The investigation handoff refuses to mark such a dataset ready for Lab.

---

## 5. Dataset-level custody

`QUARRY_DATASET_CUSTODY_V001` records one vendor or public source version:

- vendor, product and delivery method;
- licence name, access route, permitted use, redistribution, users, terms URL and the date the terms were checked, with an optional hash of a retained terms copy;
- coverage: start, end, frequency, entity count, delisted inclusion, point-in-time class and revision policy;
- the extract receipt: received time, bytes, SHA-256 and extract name;
- limitations and `authorises: []`.

`usable` is `false` when the licence says `NOT_PERMITTED`. A prohibition is recorded, not hidden. The record is canonical JSON, written once, and the dataset manifest binds its hash: changing the record after a build is `CUSTODY_RECORD_CHANGED`. The record does not certify vendor population completeness.

This is the review's REC-EVID-4. A hand-read original keeps `QUARRY_RETRIEVAL_CLAIMS_V001`.

---

## 6. Investigation handoff

`INVESTIGATION_HANDOFF_V001` carries the identity chain in one file:

hypothesis fingerprint → claim and claim hash → measurement definitions → evidence requirements and their status → dataset id, panel hash, quality status and custody id → review tier and required checks → the three stage-spec hashes → a `lab_plan_seed`.

Rules:

- The record is sealed with `handoff_sha256` over its whole body. `investigation-verify` recomputes that seal, the claim hash, and the readiness and blockers from the verified dataset and the evidence table. An edited field is refused, not read back as truth.
- Every stage spec must declare the same dataset hash, or the handoff is refused. An unbound spec is refused too: a stage that does not name its data is not bound to it.
- A `FAIL` quality dataset, a fixture mismatch, a licensed dataset without custody, or a `MISSING`/`BLOCKED` evidence requirement makes readiness `BLOCKED` with a named blocker.
- `READY_FOR_LAB` means the Lab runner can consume it. It is not a finding, an M pass or authority.
- `investigation-verify` re-verifies the dataset and re-hashes every copied spec.

### Review tiers

| Tier | Checks |
| --- | --- |
| `EXPLORATORY` | `source_meaning`, `historical_join`, `selection_history` |
| `CONFIRMATORY` | All eight Level A checks plus external trust |

The tier is declared before results. `study_readiness_v1 approve --mode EXPLORATORY` accepts a three-check signed review for an exploratory packet and still refuses a confirmatory packet with three checks. The default remains the eight-check profile, so no existing approval is silently weakened.

### Measurement review tiering

| Claim type | Requirement | Distinctive predictor | Human review |
| --- | --- | --- | --- |
| `REGISTERED_PANEL` | `PANEL_MEASUREMENT_SCREEN` | No | No (screen only) |
| `DOCUMENTARY`, `REFORMULATED` | `MEASUREMENT_GATE_M_FULL` | Yes | Yes, all six |

A panel screen is not an M review. It checks that units, outcome, join, timing and materiality are declared. It never marks a requirement `PASSED`; the status is `SCREEN_ONLY`. A documentary claim keeps all six requirements at `NOT_REVIEWED` until a named human reviews them. No assistant writes that review.

---

## 7. Offline source planning

`evidence-plan` matches one declared requirement (features, geography, start, frequency, delisted requirement, point-in-time requirement, maximum access) to `config/evidence_sources_v001.json`. It returns candidates ranked by fit, with flags:

- `ELIGIBILITY_UNCONFIRMED` — the route is documented at the institution but the owner's access is not;
- `POINT_IN_TIME_UNVERIFIED` — the source is not a vintage archive;
- `RAW_PUBLICATION_NOT_PERMITTED` — results may be reported, raw data may not be shared.

A requirement with no matching route is `NO_KNOWN_SOURCE`. A candidate is not evidence and grants no rights. No request is made.

The planner is a matcher over a documented catalogue, not a search engine. A live search needs an owner scope and a new Source Retrieval version, because a search result that no one has read is a candidate, not custody.

### Measured cost

`pit-demo` reports a `measured` block: wall time for the whole demonstration, rows, entities, vintages, defect fixtures, stage specs bound to one dataset version, confirmation runs and whether the measurement profile needs a human. One run on one machine is not a benchmark. It is the count you can compare with the next run.

---

## 8. Preparing the first real dataset

Do not start with the whole market. Start with one panel that can answer one question.

1. **Confirm access.** Read `docs/data_access_v001.md` and the library's database list. Do not assume a university database is available to you. Ask the library and the School of Business and Economics in writing.
2. **Choose one route and record its terms.** Write one `custody` specification with the exact terms URL and the date you checked it. Do not promise redistribution you do not have.
3. **Export the five inputs** with the columns in section 3.1. Keep `available_at` and `ingested_at` as separate columns. If the vendor gives only one date, set `ingested_at` to your extract date, not to the price date.
4. **Declare the security master.** One row per `(entity, sec_id)` validity window. If the security changed identifier, add a second window; do not reuse one identifier for two securities.
5. **Declare delistings.** One row per delisted entity, with the best documented delisting return. If the vendor has no delisting return, derive it from the last trade and the delisting distribution, and say so in `known_defects`. An unexplained disappearance is a `FAIL`.
6. **Write the spec** with explicit quality limits. Start strict: `minimum_entities`, `minimum_history_days`, `minimum_coverage`, `max_abs_daily_return`.
7. **Build and verify.** `pit-build`, then `pit-verify`. Fix the inputs, not the panel.
8. **Read the quality report.** Every `WARN` and `FAIL` needs a sentence in `known_defects`. Never delete a gate to make a dataset pass.
9. **Slice selection and confirmation.** The confirmation slice must start after the selection end. Lab enforces this independently.
10. **Write the investigation request**, build the handoff, and run `campaign check` before any campaign run.

---

## 9. What this layer does not establish

- No vendor population is certified complete. A missing company is not a delisting; the gate reports what it sees.
- No publication authenticity is certified. Timestamps are supplied, not authenticated.
- No point-in-time claim survives a vendor that overwrites its own history. The custody record names the vintage policy; only the vendor can honour it.
- The quality gates check declared limits. A gate can be met by a bad panel that declares weak limits.
- No economic meaning, no causal claim, no M pass and no authority follows from any record here.
- The synthetic demonstration is a test of mechanics, not evidence about markets.

---

## 10. Checks

```sh
python -m unittest tests.test_pit_dataset_v1 tests.test_dataset_custody_v1 \
  tests.test_evidence_plan_v1 tests.test_study_readiness_tiers \
  tests.test_investigation_handoff_v1
python -m unittest tests.test_lab_v1 tests.test_quarry_v1
PYTHONPATH=tests python -m unittest tests.test_study_readiness tests.test_study_readiness_signature
python -m src.research.lab_v1 pit-demo --out <temp>/evidence-demo
python -m src.research.docs_index build
python -m src.research.offline_checks --inventory
```

`tests/offline_inventory.json` needs a reviewed entry for every new test module. This change adds five and refreshes two stale entries (`test_lab_v1`, `test_whetstone_v1`) that the previous commit left behind.

## Integration corrections (2026-12-10)

The operational integration audit found four gaps in this layer. They are closed in `development/operational-v1`:

- `pit-verify` now re-derives the manifest identity. `dataset_id`, `fixture`, `source`, `licence`, `universe`, `policy`, `known_defects` and `version` must equal the hashed spec. A synthetic panel renamed `PUBLIC` is refused.
- The `decision_clock` is enforced. Under `INGESTED_AT`, a row is available only when both its availability and ingestion clocks precede the decision date. `target_realised_at` is no earlier than the target price's selected availability clock. Previously the default clock was read but ignored.
- A slice copies the parent's custody record, rebinds its spec hash and verifies the record. It also inherits the parent's quality: a `FAIL` parent now blocks the handoff with `DATASET_QUALITY_PARENT_FAILED` instead of a `NOT_COMPUTED` warning.
- A duplicate corporate action on one ex-date is refused unless the ratios are identical. Two opposite actions can no longer cancel silently.

`tests/test_operational_integration_v1.py` covers a manifest whose fixture no longer matches its hashed spec. This is identity, not provenance: a caller who rewrites the manifest and the spec together and recomputes the spec hash can still change the label. The ingestion clock and the target realisation rule limit when a row may be used, but they do not authenticate a vendor. Real data must bind the source and licence in custody. The remaining corrections are covered by the focused evidence suites and by inspection of the derived panel.
