# Evidence-layer reconciliation: review to implementation

**2026-12-10. Baseline `accc25d` plus this branch. The 2026-12-09 review predates Lab V001, the dataset registry and the trial ledger. This table reclassifies each recommendation that touches the evidence layer.**

Status values: `IMPLEMENTED`, `PARTIAL`, `OUTSTANDING`, `EXTERNALLY BLOCKED`, `DEFERRED`, `SUPERSEDED`.

## 1. Evidence recommendations (REC-EVID)

| ID | Recommendation | Status | Evidence | What remains |
| --- | --- | --- | --- | --- |
| 1 | Dataset registry and manifest | **IMPLEMENTED** | `lab_v1/pit.py` writes `LAB_DATASET_V002`; `lab_v1/dataset.py` verifies both schema versions through one registry | A real panel is still blocked (2, 3) |
| 2 | One licensed point-in-time panel | **EXTERNALLY BLOCKED** | `docs/data_access_v001.md` names two viable routes and their exact licence terms | Owner must confirm institutional access or accept a personal licence |
| 3 | Dataset builder first | **IMPLEMENTED** | `pit.py`: as-of join, vintages, link windows, delisting returns, split adjustment, realised target clock, deterministic re-derivation | Not yet run on a vendor extract |
| 4 | Dataset-level custody for bulk data | **IMPLEMENTED** | `quarry_v1/dataset_custody.py`, `QUARRY_DATASET_CUSTODY_V001` | Only a synthetic record exists |
| 5 | Event-driven stop attestation | **OUTSTANDING** | Unchanged `source_v1/stops.py` | Needs a new stop-snapshot version; not edited here because Source Retrieval stops are frozen by version |
| 6 | Authorised search route | **PARTIAL** | `lab_v1/evidence_plan.py` and `config/evidence_sources_v001.json` give deterministic candidate matching and feasibility | No live dispatcher. A live search needs an owner scope and a new Source Retrieval version; search results stay candidates |
| 7 | Automatic quality gates | **IMPLEMENTED** | `lab_v1/quality.py`: 15 gates; every defect in the required matrix is seeded and detected | Gate limits are declared by the builder, so a weak limit can pass a bad panel |
| 8 | Cap the document path at one primary source | **PARTIAL** | The handoff and this document make the dataset path the default; the document path is narrowed to the distinctive variable | No enforced per-hypothesis document counter |
| 9 | Tier the Level A review | **IMPLEMENTED** | `study_readiness_v1/gate.py` `REVIEW_TIERS`; `approval.verify(..., mode=)` | Only the tier rule is unit-tested with a fake packet; no real exploratory packet exists |
| 10 | M as a novelty screen | **IMPLEMENTED** | `lab_v1/investigation.py` `m_profile`: `PANEL_MEASUREMENT_SCREEN` versus `MEASUREMENT_GATE_M_FULL` | A panel screen is not an M pass and says so |
| 11 | Fold `source_search_v1` into Quarry or retire it | **DEFERRED** | No change | The public suite and historical tests reference it; consolidation is cheaper after the first real campaign |
| 12 | Rights and licence register | **IMPLEMENTED** | `dataset_custody.licence` fields, `rights()` and `usable`; the Lab builder refuses a licensed dataset without a record and refuses a non-research use | Terms can change; the record stores the check date |
| 13 | Portable provenance export (PROV/RO-Crate) | **DEFERRED** | No change | JSON records remain readable only by this code |

## 2. Disposition register items in this scope

| ID | Item | Status | Note |
| --- | --- | --- | --- |
| D-09 | Discovery Lab ledgers and claims | **KEEP, unchanged** | The handoff consumes a claim hash; it does not rewrite a ledger |
| D-10 | M as a universal gate | **IMPLEMENTED tiering** | Panel claims use a screen; documentary claims keep six requirements |
| D-11 | Discovery Lab → Crucible claim hash | **PARTIAL** | The claim hash travels in `INVESTIGATION_HANDOFF_V001`; the Crucible spec schema is owned elsewhere and is not edited. Integration requirement: add `claim_sha256` to the Crucible spec and result |
| D-12 | Quarry contracts and custody | **KEEP** | Unchanged; dataset custody is additive |
| D-13 | Per-document claims and inspection records | **IMPLEMENTED for bulk** | One record per dataset version; per-document claims remain for hand-read originals |
| D-14 | Source Retrieval V001 | **KEEP** | Caps unchanged; a licensed extract enters as a dataset, not as 100,000 requests |
| D-15 | Source Search V001 | **DEFERRED** | See REC-EVID-11 |
| D-16 | Study Readiness / Anvil | **KEEP + tiered** | Default eight checks unchanged |
| D-21 | Armoury typed memory | **PARTIAL** | `lab_v1/memory.py` is the read interface; the handoff's fingerprint is the join key. This change does not edit Armoury |

## 3. Campaign backlog items in this scope

| ID | Item | Status | Note |
| --- | --- | --- | --- |
| B-01 | Licensed PIT panel with vintages and delistings | **PARTIAL** | All builder capability exists; the panel is blocked on access |
| B-02 | Deterministic builder with quality gates and manifest hash | **IMPLEMENTED** | Rebuild twice gives identical panel and quality hashes; every seeded defect is refused or reported |
| B-20 | Tier Measurement Gate M | **IMPLEMENTED** | Declared at the handoff, before results |
| B-21 | Dataset-level custody | **IMPLEMENTED** | `QUARRY_DATASET_CUSTODY_V001` |
| B-28 | Licensed bulk route via dataset registry | **PARTIAL** | The custody record and builder accept one dataset version; the 16 MiB transfer cap is unchanged and documented |

## 4. Items deliberately not done here

| Item | Why |
| --- | --- |
| Live source search dispatcher | Needs an owner scope and a new Source Retrieval version. Building it offline without a transport would add a route with no provenance |
| Crucible `claim_sha256` field | Crucible is owned by the scientific-engine workstream. The handoff supplies the hash; the field is an integration request, not an edit |
| Parquet/DuckDB rewrite of the panel | No measured need at pilot scale. CSV keeps the stage contracts unchanged. The dependency is already pinned |
| Retiring `source_search_v1` | Changes the public suite and historical tests; defer until the first campaign shows the cost |
| PROV/RO-Crate export | P3, and a second format to keep correct |

## 5. New capability, not in the review

The review asked for a machine-readable hypothesis-to-investigation handoff and automated dataset defects. Neither existed as a contract. This change adds:

- `INVESTIGATION_HANDOFF_V001` with the full identity chain and a `lab_plan_seed`;
- `LAB_QUALITY_REPORT_V001` with per-gate status and no clock;
- `EVIDENCE_SOURCE_PLAN_V001` for documented candidates;
- a reproducible synthetic demonstration that exercises twelve seeded defects and one full evidence-to-experiment chain.
