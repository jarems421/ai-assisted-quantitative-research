# Real-data foundations V001: acceptance report

**Branch:** `development/real-data-foundations-v1` (from `main` at `53c2668`).
**Date:** 2026-12-12.
**Status:** implementation complete for review; no merge, no live acquisition, no
licensed extract and no scientific claim.

This report distinguishes four things that are easy to confuse:

1. **Implemented and verified offline.** The code exists, its tests pass and its
   refusals were exercised with synthetic bodies.
2. **Implemented but not exercised against a live provider.** The SEC, Alpha
   Vantage and FRED adapters have not received a real response in this branch.
3. **Blocked on an owner decision or a licence.** A real price panel, a
   delisting-return source, a paid vendor extract and any live model call.
4. **Deliberately not built.** A general data platform, speculative factor
   library, execution model or empirical-evaluation programme.

## 1. What was implemented

### 1.1 Source catalogue

`src/research/lab_v1/sources.py` defines `DATA_SOURCE_CATALOGUE_V001` with 17
routes. Each entry records:

- identity, provider and product;
- access state (`PUBLIC_NO_KEY`, `PUBLIC_KEY`, `PERSONAL_PAID`,
  `INSTITUTIONAL`, `OWNER_EXTRACT`, `STOPPED`, `EXCLUDED_UNLICENSED`);
- licence note and terms URL;
- cost, coverage, frequency and geography;
- clocks, revision behaviour, delisting and delisting-return support;
- corporate-action and identifier support;
- hosts, adapter name, evidence state and limitations.

`sources.require` refuses an unknown, stopped or excluded route.
`sources.coverage_report` answers which routes can supply a required set of
capabilities and which cannot. The catalogue is an engineering claim, not a
licence grant.

### 1.2 Bounded acquisition

`src/research/lab_v1/acquire.py` performs one HTTPS `GET` for one declared file.
It refuses:

- a stopped or excluded source;
- a non-HTTPS URL, a URL with embedded user info, a host not declared by the
  entry, a non-443 port, a fragment or an empty path;
- an SEC request without `RESEARCH_OS_CONTACT`;
- a missing credential variable;
- a header credential combined with a query secret;
- a redirect (the handler returns `None`; the redirect is recorded, not
  followed);
- a body over the byte ceiling, a non-200 response, a changed body on verify.

It writes the exact bytes and `DATA_ACQUISITION_RECEIPT_V001`, binds the body
SHA-256, redacts secret query values and never stores a credential. The
transport is injectable, so every test runs without a socket.

### 1.3 Deterministic adapters

`src/research/lab_v1/ingest.py` contains five adapters:

| Adapter | Output | Key behaviour |
| --- | --- | --- |
| `SEC_COMPANYCONCEPT_FUNDAMENTALS` | `fundamentals` | one XBRL concept, one row per filed fact, restatements as separate vintages; the date-only filing clock moves to the next day |
| `SEC_FSDS_FUNDAMENTALS` | `fundamentals`, `filings` | one quarterly as-filed archive, `sub.txt`/`num.txt`, declared `qtrs`, empty `coreg`, acceptance date + 1 day |
| `SEC_SUBMISSIONS_FILINGS` | `filings` | recent filings with filing and acceptance timestamps |
| `ALPHA_VANTAGE_DAILY` | `prices`, `corporate_actions`, `distributions`, `security_master` | raw close, split coefficient and cash dividend; adjusted close recomputed, not treated as historical |
| `FRED_SERIES` | `features` | declared publication lag or ALFRED realtime selection |

Each derivation writes `DATA_DERIVATION_RECEIPT_V001`, binds the acquisition
receipt SHA-256, adapter version, options, table hashes, row counts, refusals and
limitations. `derive-verify` re-derives every table from the retained bytes and
refuses a changed output.

### 1.4 Multi-source feature construction

`src/research/lab_v1/features.py` builds one panel from a verified base plus
declared sources. It supports:

- `PUBLICATION` and `OBSERVATION` clocks, with `max_lag_days` and
  `max_age_days`;
- `LATEST_AS_OF` and `FIRST_AS_OF` revisions, refusing an ambiguous tie with
  different values;
- `DIRECT` and `SECURITY_MASTER` identity alignment using the base master's
  `valid_from`/`valid_to` windows at the decision date;
- missing values as empty fields with empty `__at` companions, never imputed;
- per-source coverage, matched, missing, future-excluded and refused counts;
- required-source coverage floors, minimum supplied sources and minimum rows;
- cross-source checks with a relative tolerance and maximum mismatch fraction;
- inherited fixture, source, licence, universe, provenance, return basis,
  vintages, quality and point-in-time policy;
- re-derivation and comparison of every inherited field in `verify`;
- slices through the existing `dataset.slice_panel` dispatch.

The feature manifest lists every new feature in `columns`, so a campaign can
check that a predictor and outcome exist.

### 1.5 Population compiler

`src/research/lab_v1/population.py` compiles one declared selection. It provides:

- `as_of` clocks per rule, a static-rule path with a required written
  justification, and `on_missing` `EXCLUDE`/`KEEP`;
- numeric/string equality, set membership and ordered comparisons;
- per-rule, per-entity and total exclusion accounting;
- a maximum excluded fraction strictly below 1;
- minimum rows and entities;
- a protected confirmation dataset with a full `(date, entity)` overlap
  refusal;
- survivorship inheritance: `DECLARED_POINT_IN_TIME` or
  `INHERITED_UNKNOWN` plus a listed defect;
- a required point-in-time option that refuses a non-live fixture or unknown
  survivorship;
- re-derivation and comparison of the parent, rules, exclusions, survivorship,
  protected record and inherited provenance in `verify`;
- slices that point at the population as their immediate parent.

### 1.6 Failure diagnosis

`src/research/intelligence_v1/diagnosis.py` separates operational failure,
source unavailability, measurement failure, insufficient evidence, contradicted
direction and falsified mechanism. It consumes a recorded stage result and
optional measurement probe, eligibility record, design verdict and quality
report.

`MECHANISM_FALSIFIED` requires a passing measurement probe, adequate recorded
power, clean quality and a valid design. A failed probe, failed quality gate,
low power or refused eligibility becomes the primary explanation before a
scientific label. Refused labels keep their reason. `verify` re-checks the
falsification gate, including power and design.

### 1.7 Lifecycle and Forge Hall integration

- `dataset.verify` and `dataset.slice_panel` dispatch on the feature and
  population schemas.
- `eligibility.evaluate` treats a derived panel as metadata-bound, requires a
  `derived_base`, inherits custody from the base and refuses a changed base.
- `adaptive.prepare_specs` checks a population child's parent hash, declared
  filters and survivorship.
- `intelligence_v1 failure` is the CLI for the diagnosis layer.
- Forge Hall has a provider settings surface (credential variable name only), a
  verified dataset registry, live Scout over the existing `ProviderSet`, dataset
  fold suggestions, and campaign assembly from reviewed cards on a verified
  dataset. The existing pixel-art shell and scripted Scout path are preserved.

### 1.8 Forge Hall live boundaries

- Only an environment variable **name** is stored in `provider.json`. The value
  is read at dispatch by `http_transport`; it is never returned to the browser,
  written to the workspace or included in an error.
- The live Scout uses the existing `provider_registry_v2.ProviderSet`, its spend
  ledger, routing, retry count, reply parser and audit record. It does not create
  a second budget or conductor.
- A custom endpoint is accepted only on the vendor's own host
  (`api.anthropic.com` or `api.openai.com`). A public look-alike host is refused,
  so a saved setting cannot exfiltrate the key.
- A live review cannot be built into a campaign without a verified dataset.
- `compile_campaign` refuses an unknown feature, a fold outside the verified
  range, an overlapping fold or a plan that `init`/`campaign.check` refuses.
- A live Scout proposal is a proposal, not a result, approval or market claim.

## 2. Existing functionality reused

| Existing component | Use |
| --- | --- |
| `lab_v1/pit.py` | the only base price/return panel builder; four clocks, delisting handling, quality gates |
| `lab_v1/dataset.py` | verify, slice, legacy manifest handling |
| `lab_v1/eligibility.py` | purpose-specific eligibility, custody and quality inheritance |
| `lab_v1/adaptive.py` | declared adaptive dimensions and child binding |
| `lab_v1/init.py` | three-stage plan, specs and campaign check |
| `lab_v1/campaign.py` | conductor, stage execution, confirmation boundary |
| `lab_v1/programme.py` | programme and trial ledger |
| `intelligence_v1/provider_registry_v2.py` | model registry, routing, `ProviderSet`, spend ledger, reply parsing, audit |
| `intelligence_v1/provider_transport.py` | authorised provider boundary |
| `intelligence_v1/operational.py` | Scout objective, lanes, criticism, handoff |
| `intelligence_v1/provider_budget_v2.py` | spend ledger |
| `workstation/` store, server, pixel-art web shell | Forge Hall |
| `quarry_v1/dataset_custody.py` | custody record verification |

No second PIT builder, campaign conductor, provider router, budget or memory
store was added.

## 3. Sources investigated and suitability

The claim-level evidence is in
[`docs/data_sources_research_v001.md`](../../docs/data_sources_research_v001.md).
Summary:

| Route | Access and cost | Delistings | PIT clocks | Suitability |
| --- | --- | --- | --- | --- |
| SEC EDGAR APIs | Free, no key, contact required | No | `filed`, `acceptanceDateTime` | as-filed fundamentals and filing metadata; no prices |
| SEC Financial Statement Data Sets | Free | No | quarterly archive + `accepted` | as-filed fundamental vintages from 2009 |
| FRED/ALFRED | Free key | No | `realtime_start`/`vintage_dates` | macro controls; terms bar storage/caching |
| Alpha Vantage | Free 25/day; paid tiers | No documented delisted universe | retrieval clock | connectivity demonstration, not a panel |
| Sharadar Bundle | US$69/month or US$499/year | Yes, no delisting return | as-reported filing date | cheapest credible retrospective US price route |
| Tiingo Power | US$30/month | Yes | as-reported fundamentals | similar, better identifier, redistribution extra |
| EODHD | US$19.99–99.99/month | 26,000+ delisted from 2000 | filing dates, no as-reported vintage | no PIT fundamentals |
| Polygon | Free 5/min; US$29–199/month | Yes via `active=false` | adjusted aggregates | no as-reported fundamentals |
| Norgate Platinum | US$630/year | Yes | current fundamentals only | no API, no PIT fundamentals |
| CRSP via WRDS | Institutional | Yes, with `DLRET` | survivor-bias-free record | strongest if available |
| Compustat PIT via WRDS | Institutional | via CRSP link | true PIT snapshots | strongest fundamentals if available |
| LSEG Datastream | Institutional | Yes | PIT advertised | licence restricts bulk; 10m point monthly cap |
| Bloomberg | Terminal/Data License | Yes | as-reported and restated | terminal export restrictions |
| Nasdaq Trader symbol directory | Free | No | current only | listing cross-check only |
| Companies House | Free key | No | filing dates | UK filing metadata; no prices |
| FCA NSM | No API | No | documents from 2008 | no permitted direct programmatic access |
| Stooq | Free, personal | Unknown | none documented | `STOPPED` after a challenge; no bypass |
| Yahoo chart | No official API | Partial | adjusted close | `EXCLUDED_UNLICENSED` |

**Conclusion:** no free route can support a survivorship-free return panel with
delisting returns. Sharadar + SEC is the lowest-cost credible **retrospective**
route; CRSP/Compustat PIT is the strongest **live** route when an institutional
seat exists.

## 4. Supported acquisition and integration pathways

### Implemented and tested with synthetic bodies

1. ONE HTTPS GET -> retained body + receipt -> adapter tables -> derivation
   receipt -> verified tables.
2. Verified PIT base + declared table/derivation sources -> as-of feature panel
   -> verified feature manifest.
3. Verified parent + declared rules -> population panel -> verified population
   manifest -> eligibility -> adaptive/campaign consumption.
4. Recorded stage result + probe/design/quality/eligibility -> evidence-gated
   diagnosis.
5. Verified dataset -> Forge Hall registry -> fold suggestion -> reviewed-card
   campaign -> existing plan check.

### Implemented but not exercised live

- SEC `companyconcept`, FSDS, submissions.
- Alpha Vantage daily prices.
- FRED/ALFRED.
- OpenAI/Anthropic HTTP transport through Forge Hall.
- Sharadar/Tiingo/EODHD owner extracts (no adapter; enter the PIT builder as
  documented CSVs).

### Not implemented

- A CRSP/Compustat adapter (institutional access and schema authorisation are
  owner decisions).
- A delisting-return source.
- A general vendor-schema mapper.
- Automatic licence acceptance or purchase.
- Empirical evaluation programme logic (owned by the parallel workstream).

## 5. External dependencies, costs and owner decisions

| Decision | Why it cannot be resolved in code |
| --- | --- |
| Licensee identity | Sharadar direct and Norgate sell personal licences; institutional use needs a separate agreement |
| Retention period | A personal licence may not permit keeping extracted rows |
| Derived-output publication | Redistribution rights are separate from research use |
| US-only vs UK | A UK price route is a separate paid source |
| Spend ceiling | The repository records an approval; it cannot grant one |
| CRSP/WRDS seat | Institutional entitlement and a supervised account |
| Provider model and key | The owner must hold the key and approve the call ceiling |
| First campaign question and sample | Scientific choice, not an infrastructure default |

Costs are re-check before spending. No subscription, purchase, download or
acquisition is performed by this branch.

## 6. Independent audit findings

The independent audit was run against `d885773`. It found substantive gaps. Each
one was corrected and the focused suites were rerun:

| # | Finding | Correction |
| --- | --- | --- |
| 1 | A live Forge Hall build reached `READY`, then `check_build` failed because `review.json` was never written; `seal_build` therefore could not start. | `create_build` writes the exact review into the build, binds `review_sha256`, and `check_build` gives `SCOUT_REVIEW_MISSING` for a missing file. The live test builds and checks; `seal_build` calls the same check before it starts. |
| 2 | Falsification could be produced with no power record; a low-power contradiction was labelled `DIRECTION_CONTRADICTED`; `verify` did not re-check design or power. | Falsification now requires recorded adequate power, a passing probe, clean quality and a valid design. Low power makes the direction unsupported and the primary `INSUFFICIENT_STATISTICAL_EVIDENCE`. `verify` checks power and design. |
| 3 | A malformed probe row could pass; an unknown eligibility refusal fell through to insufficient evidence. | Probe rows require a dict, a non-empty check and a status in `PASS`/`FAIL`/`NOT_COMPUTED`. Every eligibility refusal is source/gate evidence, not a measurement result. |
| 4 | SEC/FRED date-only clocks could be used on the same day, and FSDS ignored `qtrs`/`coreg`. | SEC filed/accepted and FRED realtime clocks move to the next day; the fact records the adjustment. FSDS requires `qtrs` and filters `coreg`; a quarterly flow is not mixed with an annual one. |
| 5 | A custom provider endpoint could send the key to any public HTTPS host. | Custom endpoints are limited to `api.anthropic.com` or `api.openai.com`; an unknown public host is refused. |
| 6 | Coverage was per source, `minimum_sources` was panel-wide, and a feature-on-feature base could not find the master. | Coverage is per feature; `minimum_sources` is row-wise; the master lookup walks the `derived_base` chain. Refused rows are bounded by `maximum_refused_fraction`. |
| 7 | Later population rules counted rows already excluded by an earlier rule. | Evaluation stops at the first failing rule, so each rule's `passed`/`excluded` counts are conditional. |
| 8 | An empty 200 body wrote a dead receipt; `verify` did not re-check the host or body path. | An empty 200 is `ACQUISITION_EMPTY_BODY`; `verify` re-runs the host check and requires a simple body filename. |
| 9 | SEC adapters trusted the caller's entity label and did not bind the response tag/taxonomy. | The entity must match the response CIK; a supplied tag/taxonomy must match the response. |
| 10 | Stale claims said Forge Hall had no provider route; `run_detail` hardcoded `synthetic: true`; a `feature__at` collision was unchecked; `_unique` was dead. | The workstation doc, README, docstrings and boundary cards now describe the live route. `synthetic` is derived from the build fixture. `__at` collisions are refused. `_unique` was removed. |

Residual limits after the fixes:

- The full restricted additional suite is not clean in this environment because
  unrelated modules import system package metadata and hit the IO guard. The five
  reviewed modules pass the same guard (84 tests, zero forbidden operations).
- A custom provider gateway needs a deliberate host addition; the settings page
  no longer accepts one.
- The date-only clock is conservative, not an intraday timestamp. A provider
  that exposes an acceptance time can preserve it in a future adapter.
- The audit did not run a live provider, a real market extract or a sealed
  campaign to completion. The live test reaches `READY`; the process suite covers
  the conductor start, but not a live-data run.

## 7. Test and integration evidence

Commands run on 2026-12-12 (Python 3.13.15, Git Bash on Windows):

```text
python -m unittest tests.test_sources_acquire_v1 tests.test_ingest_v1 \
  tests.test_features_population_v1 tests.test_diagnosis_v1 \
  tests.test_workstation_live_v1
  -> 84 tests OK

python -m unittest tests.test_sources_acquire_v1 tests.test_ingest_v1 \
  tests.test_features_population_v1 tests.test_diagnosis_v1 \
  tests.test_workstation_live_v1 tests.test_pit_eligibility_v1 \
  tests.test_adaptive_v1 tests.test_adaptive_dimensions_v1
  -> 128 tests OK

python -m unittest tests.test_pit_dataset_v1 tests.test_pit_eligibility_v1 \
  tests.test_adaptive_v1 tests.test_adaptive_dimensions_v1 tests.test_lab_v1
  -> 117 tests OK

python -m unittest tests.test_workstation_v1
  -> 7 tests OK

python -m src.research.offline_checks \
  --modules tests/test_sources_acquire_v1.py,tests/test_ingest_v1.py,\
  tests/test_features_population_v1.py,tests/test_diagnosis_v1.py,\
  tests/test_workstation_live_v1.py
  -> 84 run, 0 failures, 0 forbidden operations

python -m src.research.docs_index build
  -> 304 documents
python -m src.research.docs_index check
  -> OK (304 documents)
python -m src.research.offline_checks --inventory
  -> OK
```

The full `python -m src.research.offline_checks` (all additional modules) was
attempted and did not complete in this environment: unrelated modules import
system package metadata and hit the restricted IO guard. That is an existing
runner/environment limit, not a result of the five reviewed modules, which pass
the same guard in isolation. The PIT, eligibility, adaptive and Lab suites were
run separately.

The tests use synthetic bodies, fake openers, injected transports and temporary
directories. No test contacts a live host. Passing tests prove refusal and
determinism, not provider-schema correctness or a licence.

### What remains unverified

- Every live provider response and every licence term.
- A real Sharadar/Tiingo/EODHD extract through `pit-build`.
- A real CRSP/Compustat PIT extract and `DLRET`.
- A live model call through Forge Hall.
- A campaign on real data.
- Any claim that a feature predicts returns or that a mechanism is true.

## 8. Remaining limitations

- Sharadar has delisted names but no delisting return. A Sharadar-only panel is
  `RETROSPECTIVE_PILOT`, not `LIVE_PILOT`.
- Alpha Vantage has no documented delisted universe and a 25-request daily free
  limit. It establishes connectivity, not a survivorship-free panel.
- FRED's 2024 terms prohibit storing or archiving the content. A retained macro
  panel needs the original publisher or a licence that permits storage.
- The feature builder supports declared tables, not arbitrary SQL or vendor
  schemas. A new source needs an adapter, a catalogue entry and a test.
- A cross-check that cannot be computed is recorded as `NOT_COMPUTED`, not
  passed; there is no implicit requirement that every declared check must
  compute.
- SEC and FRED public clocks are date-only. They are moved to the next day, which
  is conservative but loses intraday availability. FSDS users must declare
  `qtrs` and cannot silently mix a consolidated value with a co-registrant one.
- The population compiler does not choose rules, cutoffs or materiality. Those
  are scientific choices for the campaign.
- The diagnosis layer classifies the evidence in the record. It does not prove a
  mechanism false merely because a direction was contradicted.
- Forge Hall's live Scout depends on a provider key and an approved ceiling. A
  Scout card is a proposal, not a result.
- No execution, order, capital or market route was added.

## 9. Exact steps to begin the first genuine campaign

1. **Choose the route.** For a US retrospective pilot: Sharadar + SEC. For a
   live PIT claim: CRSP/Compustat PIT or another source with `DLRET`.
2. **Confirm the licence in writing.** Retention, derived output and publication
   rights; record the answer in the owner decision log.
3. **Set the environment.** `RESEARCH_OS_CONTACT` for SEC; the vendor key in an
   environment variable. Do not put a key in a file, URL or shell history.
4. **Acquire one declared file** with `acquire`; keep `body.bin` and
   `receipt.json`. Verify with `acquire-verify`.
5. **Derive** with the matching adapter; keep `derivation.json`; verify with
   `derive-verify`. For a Sharadar bulk file, skip `derive` and use the
   documented PIT CSV inputs.
6. **Build the base panel** with `pit-build`; check with `pit-verify` and
   `pit-eligibility --purpose RETROSPECTIVE_PILOT` (or `LIVE_PILOT` only with a
   delisting-return source).
7. **Build features** with `feature-build`; verify with `feature-verify`. Confirm
   coverage and every source clock in the manifest.
8. **Compile the population** with `population-build`; verify with
   `population-verify`. Keep the confirmation dataset protected; never use it
   for selection.
9. **Evaluate eligibility** for the intended purpose. A refusal is a stop, not a
   warning to suppress.
10. **Configure Forge Hall** with the provider variable name and a bounded call
    ceiling. Run one live Scout; review the cards and the critique.
11. **Build the campaign** from reviewed cards on the verified dataset. Confirm
    or replace the suggested folds. `create_build` must reach `READY`.
12. **Run one bounded campaign** through `run`. Preserve the trial ledger, the
    confirmation boundary and every null or negative result.
13. **Diagnose the result** with the evidence-gated `failure` command before
    choosing any adaptive child. Do not label a failure falsified without a
    passing probe and a valid design.
14. **Publish the evidence** with the data source, licence, clocks, exclusions,
    quality gates, confirmation sample and limitations. A retrospective result
    must say so.

## 10. Files changed

New:

- `src/research/lab_v1/sources.py`
- `src/research/lab_v1/acquire.py`
- `src/research/lab_v1/ingest.py`
- `src/research/lab_v1/features.py`
- `src/research/lab_v1/population.py`
- `src/research/intelligence_v1/diagnosis.py`
- `src/research/intelligence_v1/http_transport.py`
- `src/research/workstation/live.py`
- `tests/test_sources_acquire_v1.py`
- `tests/test_ingest_v1.py`
- `tests/test_features_population_v1.py`
- `tests/test_diagnosis_v1.py`
- `tests/test_workstation_live_v1.py`
- `docs/data_sources_research_v001.md`
- `docs/data_pipeline_v001.md`
- `reports/real_data_foundations_v1/ACCEPTANCE.md`

Modified:

- `src/research/lab_v1/dataset.py`
- `src/research/lab_v1/eligibility.py`
- `src/research/lab_v1/adaptive.py`
- `src/research/lab_v1/__main__.py`
- `src/research/intelligence_v1/__main__.py`
- `src/research/workstation/store.py`
- `src/research/workstation/server.py`
- `src/research/workstation/web/app.js`
- `src/research/workstation/web/app.css`
- `src/research/workstation/web/index.html`
- `tests/offline_inventory.json`
- `src/presentation/README.template.md`
- `README.md`
- `docs/INDEX.md`
