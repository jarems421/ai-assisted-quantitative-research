# Live surface

**Scope.** Every Python module entry point in the repository and every `lab_v1`
verb. `LIVE` means a supported current entry point. `HISTORICAL` means a
completed or superseded path kept for replay. `FROZEN` means a fixed record or
contract that must not gain behaviour.

A classification is not an authority claim. No entry point here places an
order, calls a provider without a credential, or grants a research conclusion.

## Module entry points

There are 34 `__main__.py` modules. A test scans this set and fails if one is
missing from the table.

| Module entry point | Status | Note |
| --- | --- | --- |
| `src/research/__main__.py` | LIVE | Package dispatcher. |
| `src/research/armoury_v1/__main__.py` | LIVE | Read-only research memory. |
| `src/research/battle_v1/__main__.py` | LIVE | Paper observation and export boundary. |
| `src/research/campaign_connected_v1/__main__.py` | HISTORICAL | Connected-campaign rehearsal. |
| `src/research/campaign_evidence_v1/__main__.py` | HISTORICAL | Evidence-campaign rehearsal. |
| `src/research/campaign_v1/__main__.py` | HISTORICAL | Legacy campaign runner. |
| `src/research/crucible_v1/__main__.py` | LIVE | Economic investigation stage. |
| `src/research/discovery/__main__.py` | LIVE | Discovery ledger. |
| `src/research/graph/__main__.py` | LIVE | Research-memory projection. |
| `src/research/intelligence_v1/__main__.py` | LIVE | Advisory intelligence layer. |
| `src/research/jev_navigation_integration_v1/__main__.py` | HISTORICAL | Superseded integration path. |
| `src/research/jev_navigation_v1/__main__.py` | LIVE | Bounded advisory navigation. |
| `src/research/lab_v1/__main__.py` | LIVE | The only campaign conductor. |
| `src/research/loop_v1/__main__.py` | HISTORICAL | Feedback-loop demonstration. |
| `src/research/operator/__main__.py` | LIVE | Owner operation view. |
| `src/research/opportunity_scout/__main__.py` | LIVE | Scout proposal lane. |
| `src/research/opportunity_scout/automation_v001/__main__.py` | LIVE | Scout automation fixture. |
| `src/research/opportunity_scout/critic_v1/__main__.py` | LIVE | Anchored critic lane. |
| `src/research/opportunity_scout/exploratory_v001/__main__.py` | LIVE | Exploratory generation lane. |
| `src/research/opportunity_scout/post_generation/__main__.py` | LIVE | Post-generation checks. |
| `src/research/opportunity_scout/scan_v001/__main__.py` | LIVE | Opportunity scan. |
| `src/research/phase3d/__main__.py` | HISTORICAL | Execution-boundary study. |
| `src/research/phase3d/closure/__main__.py` | FROZEN | Closure evidence record. |
| `src/research/phase3e/__main__.py` | HISTORICAL | Feasibility study. |
| `src/research/phase3er/__main__.py` | HISTORICAL | Design study. |
| `src/research/pipeline_v1/__main__.py` | HISTORICAL | Legacy pipeline. |
| `src/research/quarry_v1/__main__.py` | LIVE | Source and custody intake. |
| `src/research/search_v1/__main__.py` | LIVE | Search campaign. |
| `src/research/sec_pilot/__main__.py` | HISTORICAL | Completed SEC pilot. |
| `src/research/source_custody_v1/__main__.py` | LIVE | Source custody records. |
| `src/research/source_v1/__main__.py` | LIVE | Source retrieval. |
| `src/research/study_readiness_v1/__main__.py` | LIVE | Review tiers and readiness. |
| `src/research/temper_v1/__main__.py` | LIVE | Portfolio evaluation stage. |
| `src/research/whetstone_v1/__main__.py` | LIVE | Predictive evaluation stage. |
| `src/research/workstation/__main__.py` | LIVE | Forgehall local workstation (loopback HTTP, synthetic Lab runs). |

## Lab verbs

A test scans the `lab_v1` parser and fails if a verb is missing here.

- **LIVE:** `init`, `objective`, `scout`, `interpret`, `progress`, `next`,
  `programme`, `check`, `run`, `status`, `report`, `index`, `locks`, `recover`,
  `resources`, `diagnose`, `dataset-build`, `dataset-verify`, `dataset-slice`,
  `dataset-custody`, `pit-build`, `pit-verify`, `pit-eligibility`, `pit-slice`,
  `reproduce`, `repro-record`, `repro-verify`, `ledger`, `memory`, `tiers`,
  `doctor`, `battle-strategy`, `battle-strategy-verify`, `battle-lifecycle`,
  `handoff-v2`, `adaptive-compile`, `adaptive-execute`.
- **LIVE** source planning and custody include `source-catalogue`, `source-coverage`,
  `acquire-plan`, `acquire` and `acquire-verify`. Acquisition requires its own
  source, access and execution approvals. Listing a source grants none.
- **LIVE** local preparation includes `derive`, `derive-verify`, `feature-build`,
  `feature-verify`, `population-build` and `population-verify`.
- **HISTORICAL:** `demo`, `battle-demo`, `pit-demo`, `reproduce-demo`,
  `evidence-plan`, `investigation`, `investigation-verify`,
  `campaign-from-handoff`.

## Rules

- A new entry point is added here in the same change that adds it.
- `HISTORICAL` does not mean deleted. It may replay its frozen inputs.
- `FROZEN` gains no new behaviour and no new authority.
- The front door calls one validated function per verb. It does not add logic.
