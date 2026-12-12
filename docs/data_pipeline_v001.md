# Real data pipeline V001: acquisition, derivation, features and population

**2026-12-12. IMPLEMENTED OFFLINE; SYNTHETIC VERIFICATION ONLY. No live
acquisition, licensed extract, provider call or market claim was made in this
branch.** The source research is in
[data_sources_research_v001.md](data_sources_research_v001.md). This document is
the operating reference for the code that turns an authorised file into a
verified, point-in-time research panel.

## 1. What this adds

The Lab lifecycle already had a point-in-time builder (`lab_v1/pit.py`), a
dataset verifier and slicer (`lab_v1/dataset.py`), eligibility (`eligibility.py`)
and adaptive children (`adaptive.py`). It had no bounded way to acquire a file,
no deterministic adapter from a real provider format, no multi-source feature
join and no compiled population.

This V001 adds one canonical route for each:

| Stage | Module | What it proves | What it does not prove |
| --- | --- | --- | --- |
| Catalogue | `lab_v1/sources.py` | The route, host, access state, clocks and capabilities that engineering will rely on | That a licence exists or a price is current |
| Acquisition | `lab_v1/acquire.py` | Exactly which bytes arrived, from which allowlisted host, with which status and hash | That the bytes are correct, licensed or point-in-time |
| Derivation | `lab_v1/ingest.py` | The tables are a deterministic function of the retained body and declared options | That the provider's field means what the adapter calls it |
| Features | `lab_v1/features.py` | Every value was public at the decision time under a declared clock and identity rule | That the feature predicts anything |
| Population | `lab_v1/population.py` | Every selected row passed a time-safe rule; exclusions and survivorship are accounted | That the selected population is economically interesting |
| Diagnosis | `intelligence_v1/diagnosis.py` | A failure label is supported by the recorded probe, design and quality evidence | That a mechanism is true |

The existing `pit.py` remains the only builder of the base price/return panel.
The new modules do not replace it, do not write a second panel format and do not
create a second campaign lifecycle.

## 2. Source catalogue

`DATA_SOURCE_CATALOGUE_V001` covers 17 routes. Each entry names its hosts,
access state, capabilities, coverage, clocks, delisting evidence, licence note
and evidence state. `sources.require` refuses an unknown, stopped or excluded
route. `sources.coverage_report` names the routes that can satisfy a set of
required capabilities, and the routes that cannot.

The catalogue's `usable` view contains 15 routes. `STOOQ` is `STOPPED` after a
JavaScript challenge on 2026-12-12; no adapter and no bypass exist. `YAHOO_CHART`
is `EXCLUDED_UNLICENSED`: no official API, and the terms forbid automated
collection and redistribution.

The short scientific position, with claim-level evidence in the research note:

- No free route supplies a survivorship-free daily price panel with delisting
  returns.
- SEC EDGAR and the SEC Financial Statement Data Sets supply as-filed facts and
  filing clocks. They do not supply prices, actions or delisting returns.
- Sharadar plus SEC is the cheapest credible pair for a **retrospective** US
  panel. Sharadar has delisted names and a delisting reason but no delisting
  return, so it cannot support `LIVE_PILOT` without an additional source.
- CRSP plus Compustat PIT through WRDS is the strongest route when an
  institutional seat exists. It supplies `DLRET` and true vintages.
- FRED/ALFRED supplies vintages, but its 2024 terms prohibit storing or archiving
  the content. A retained macro panel needs the original publisher or a licence
  that permits storage.

## 3. Acquisition

Every fetch is one HTTPS `GET` to a host declared by the catalogue entry:

```bash
python -m src.research.lab_v1 source-catalogue
python -m src.research.lab_v1 source-coverage --require PRICES --require DELISTINGS
python -m src.research.lab_v1 acquire --source SEC_EDGAR_API \
  --url "https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/AccountsPayableCurrent.json" \
  --out data/raw/aapl_ap
```

`acquire` refuses, before a socket is opened:

- a stopped or excluded source;
- a non-HTTPS URL, a URL with user info, or a host the entry does not declare;
- an SEC request with no `RESEARCH_OS_CONTACT`;
- a missing credential variable when the route needs one;
- a secret in the query unless `--secret-query` names it and the value comes
  from `--credential-env`.

It then refuses a redirect rather than following it, refuses a 200 response with
no bytes, reads at most the declared byte ceiling, and writes:

```text
data/raw/aapl_ap/
  body.bin       exact received bytes
  receipt.json   DATA_ACQUISITION_RECEIPT_V001
```

The receipt binds the source, redacted URL, status, content type, byte count,
SHA-256, requested and received clocks and the reader's identity. A secret query
value is stored as `REDACTED`; an `Authorization` or API-key header is never
recorded. `acquire-verify` re-hashes the body and refuses a changed or missing
file.

A receipt is custody evidence, not a scientific verdict. It does not grant a
licence and does not make a retrospective file point-in-time.

## 4. Derivation

An adapter is a pure function from the retained body and declared options to
CSV tables. It never fetches, repairs or guesses a clock. Each derivation writes
`tables/*.csv` and `derivation.json`, binding the acquisition receipt SHA-256,
adapter version, options, table hashes, row counts, refusals and limitations.
`derive-verify` re-derives every table and refuses a changed receipt, changed
options or changed output.

| Adapter | Input | Tables | Clock |
| --- | --- | --- | --- |
| `SEC_COMPANYCONCEPT_FUNDAMENTALS` | one XBRL concept JSON | `fundamentals` | `filed` date + 1 day; restatements are separate vintages |
| `SEC_FSDS_FUNDAMENTALS` | one quarterly FSDS ZIP | `fundamentals`, `filings` | `accepted` date + 1 day, with declared `qtrs` and `coreg` filters |
| `SEC_SUBMISSIONS_FILINGS` | one submissions JSON | `filings` | `filingDate` and `acceptanceDateTime` |
| `ALPHA_VANTAGE_DAILY` | one daily adjusted JSON | `prices`, `corporate_actions`, `distributions`, `security_master` | retrieval date; raw close plus split/dividend events |
| `FRED_SERIES` | one observations JSON | `features` | declared publication lag or ALFRED realtime + 1 day |

A date-only public clock is moved one day forward. A filing dated D may have
become public at any time on D, so a decision dated D cannot safely use it. The
manifest records `NEXT_DAY_AFTER_FILED`, `NEXT_DAY_AFTER_ACCEPTANCE` or
`clock_adjustment_days: 1`. The original date remains in the filings table where
it is available.

`SEC_COMPANYCONCEPT_FUNDAMENTALS` requires `entity` and `unit`; the entity must
be the response CIK (`CIK0000320193` or `320193`) and a supplied `tag` or
`taxonomy` must match the response. Optional `forms` narrows the facts.
`SEC_FSDS_FUNDAMENTALS` requires `tag`, `unit` and `qtrs` (`0`, `1` or `4`);
optional `coreg`, `forms` and `cik` narrow the archive. The `coreg` filter is
empty by default, so a co-registrant value is not silently treated as the
consolidated value. `FRED_SERIES` requires `series_id`; optional
`publication_lag_days` declares a lag when the response is not ALFRED realtime.

The Alpha Vantage adapter deliberately labels the result:

- the adjusted close is recomputed from raw close and later events; it is not a
  historical view;
- the raw close is the price column, with splits and cash dividends separate;
- a ticker is a temporary identity with one open window;
- there is no delisting date or delisting return, so the panel cannot support a
  `LIVE_PILOT` return claim.

The SEC adapters carry no price or delisting fields. That is a source limit, not
a missing adapter.

## 5. Feature panel

`feature-build` reads a verified base panel (the PIT builder's output or a
verified feature/population panel) and one or more declared sources. It writes a
new panel, a spec copy and a manifest. `feature-verify` re-derives every byte.

Each source declares:

```json
{
  "name": "fund",
  "kind": "TABLE",
  "path": "fundamentals.csv",
  "sha256": "…64 hex…",
  "entity": {"column": "cik", "align": "SECURITY_MASTER"},
  "time": {"column": "filed", "mode": "PUBLICATION", "max_lag_days": 0},
  "values": {"value": "book_value"},
  "revision": "LATEST_AS_OF",
  "missing": "NULL",
  "minimum_coverage": 0.8,
  "required": true
}
```

Rules the builder enforces:

- **Clock.** A value is used only when `published_at <= decision_date -
  max_lag_days`. `OBSERVATION` mode also needs an `observation_column` and a
  declared `max_age_days`; there is no unbounded forward fill.
- **Revision.** A source that declares an `observation_column` is selected
  period-first: the latest eligible economic period, then the declared vintage.
  `LATEST_AS_OF` takes that period's latest publication. `FIRST_AS_OF` takes
  that period's earliest retained publication and needs a declared
  `history_complete_from` date; before it, the value is missing, not filled.
  The selected period is written to `feature__period` and the publication to
  `feature__at`. A source without a period key uses publication time only; a
  `FIRST_AS_OF` claim without a period key is refused. An ambiguous tie with
  different values is refused, not averaged. The earliest retained vendor row
  is not certified as the genuine first release.
- **Identity.** `DIRECT` joins on the source key. `SECURITY_MASTER` resolves the
  base row's `sec_id` through the base master's `valid_from`/`valid_to` windows
  at the decision date. An ambiguous window is refused; a missing one is
  missing, not guessed.
- **Missingness.** A missing value is an empty field with an empty `__at`
  companion. Every source reports matched, missing, future-excluded and refused
  rows, its any-feature coverage and its per-feature coverage.
- **Coverage.** A required source refuses the build if any one of its features
  is below `minimum_coverage`. `minimum_sources` is row-wise: a row must have
  at least that many sources to count. `minimum_rows_fraction` applies to both
  the any-feature and the row-wise counts.
- **Malformed rows.** `policy.maximum_refused_fraction` (default `0`) bounds the
  share of source rows that failed parsing. A corrupt tail is refused, not
  silently dropped.
- **Cross-checks.** Two features can be compared with a relative tolerance and
  a maximum mismatch fraction. A computed mismatch above the maximum refuses
  the build; an uncomputed check is recorded as `NOT_COMPUTED`, not passed.
- **Provenance.** The feature manifest inherits the base's fixture, source,
  licence, universe, quality report and point-in-time policy. `feature-verify`
  re-derives and compares every inherited field, so a derived panel cannot
  relabel a synthetic base as public.
- **Columns.** The manifest's `columns` map includes every new feature name and
  refuses a collision with a base name or a `feature__at` companion, so a
  campaign can check that a predictor and outcome exist.
- **Slices.** `dataset.slice-panel` dispatches to the feature slicer; a slice
  verifies against its parent and carries no independent quality claim.

A feature panel is not a new dataset class for eligibility: it is a derived
dataset with a verified base, and it inherits the base's limitations. It cannot
upgrade a retrospective base to a live claim.

## 6. Population

`population-build` compiles one declared selection over a verified parent. It
does not choose a policy. Every rule names a column, an operator, a value, a
reason and either an `as_of` clock or a declared static justification.

```json
{
  "schema": "LAB_POPULATION_SPEC_V001",
  "dataset_id": "POP-LIQUID-US-001",
  "parent": {"manifest": "/abs/path/manifest.json", "sha256": "…"},
  "rules": [
    {"column": "dollar_volume", "op": "GE", "value": 1000000,
     "as_of": "dollar_volume_at", "reason": "Tradable at the decision date."}
  ],
  "policy": {"minimum_rows": 5000, "minimum_entities": 300,
             "maximum_excluded_fraction": 0.6},
  "known_defects": []
}
```

Controls:

- A rule whose `as_of` is empty, unparsable or later than the row date cannot
  select the row. It is counted as `missing_excluded`, not treated as zero.
- `on_missing: "KEEP"` is allowed only as an explicit choice and is counted as
  `missing_kept`.
- A static rule needs a written entry in `policy.static_columns`; the compiler
  refuses an undeclared static filter.
- The total excluded fraction must be at or below
  `maximum_excluded_fraction`, which must be below 1.
- `minimum_rows` and `minimum_entities` are checked after selection.
- A `protected` dataset (the confirmation sample) may not share one
  `(date, entity)` key with the selected rows. The whole build is refused.
- A parent that does not declare `POINT_IN_TIME` survivorship produces
  `INHERITED_UNKNOWN` and a listed defect. `require_point_in_time` refuses it.
- Every rule, every entity and every missing value has a count in the manifest.
- `population-verify` re-derives the selection and compares the parent,
  rules, exclusions, survivorship, protected record and inherited provenance.

A compiled population is a dataset. `dataset.verify`, `eligibility.evaluate`,
`adaptive.prepare_specs` and the campaign engine consume it through the same
paths as any other verified dataset. An adaptive `POPULATION` child additionally
checks that its parent hash is the failed parent, that the declared filters are
the compiled filters, and that survivorship is declared point-in-time or
explicitly inherited as unknown.

## 7. Dataset lifecycle integration

- `dataset.verify` recognises `LAB_FEATURE_DATASET_V001` and
  `LAB_POPULATION_DATASET_V001` and delegates to the owning verifier.
- `dataset.slice_panel` delegates to the matching slicer.
- `eligibility.evaluate` treats a derived panel as metadata-bound, requires a
  `derived_base`, inherits custody from the base and refuses a base whose hash
  changed.
- `adaptive.prepare_specs` checks a population child's parent, filters and
  survivorship before it can execute.
- `init.build` and `campaign.check` are unchanged. A real campaign uses the same
  plan, stage specs, trial ledger, budget and confirmation boundary as a
  synthetic one.

## 8. Failure diagnosis

`intelligence_v1/diagnosis.py` separates six outcomes:

1. `OPERATIONAL_FAILURE`
2. `SOURCE_UNAVAILABLE`
3. `MEASUREMENT_FAILURE`
4. `INSUFFICIENT_STATISTICAL_EVIDENCE`
5. `DIRECTION_CONTRADICTED`
6. `MECHANISM_FALSIFIED`

The classifier consumes the recorded stage result plus optional measurement
probe, eligibility record, design verdict and quality report. It refuses
`MECHANISM_FALSIFIED` unless the measurement probe passed and the design is
valid. A failed probe, failed quality gate or refused eligibility becomes the
primary explanation before a scientific label. A refused label is kept with its
reason, so a report can show what was tempting and why it was not used.

`python -m src.research.intelligence_v1 failure --record result.json --probe
probe.json --design design.json --quality quality.json` prints the diagnosis.
The existing `jev.diagnose` and stage taxonomy remain unchanged; this module is
the evidence-gated layer above them.

## 9. First genuine campaign

The code cannot buy a licence, accept terms or supply a credential. The owner
must make these decisions first:

1. Choose the price/identity route. For a US retrospective pilot, Sharadar plus
   SEC is the lowest-cost credible pair. For a live point-in-time claim, use
   CRSP/Compustat PIT or add a delisting-return source.
2. Confirm that the licence permits retained storage and derived output for the
   intended publication.
3. Set `RESEARCH_OS_CONTACT` to a real name and address for SEC requests.
4. Put provider keys in environment variables, never in a file or a command
   line. The workstation stores only the variable name.
5. Approve a spend and call ceiling.

Then, from the repository root:

```bash
# 1. Confirm the route and its limits.
python -m src.research.lab_v1 source-coverage --require PRICES --require DELISTINGS

# 2. Acquire one declared file. Repeat for each file; each out directory is
#    one receipt and one body. This SEC URL is real and needs no key.
export RESEARCH_OS_CONTACT="Your Name <you@example.org>"
python -m src.research.lab_v1 acquire --source SEC_EDGAR_API \
  --url "https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/AccountsPayableCurrent.json" \
  --out data/raw/aapl_ap

# 3. Derive the declared tables. The adapter must match the source.
python -m src.research.lab_v1 derive --receipt data/raw/aapl_ap/receipt.json \
  --adapter SEC_COMPANYCONCEPT_FUNDAMENTALS \
  --options '{"entity":"0000320193","unit":"USD"}' --out data/derived/aapl_ap

# 4. Build the base point-in-time panel with the existing PIT spec. The spec
#    names the price, action, delisting and fundamental inputs.
python -m src.research.lab_v1 pit-build --spec specs/pit_us.json --out data/pit/us

# 5. Join the as-filed fundamentals.
python -m src.research.lab_v1 feature-build --spec specs/features_us.json \
  --out data/features/us
python -m src.research.lab_v1 feature-verify --manifest data/features/us/manifest.json

# 6. Compile the declared population.
python -m src.research.lab_v1 population-build --spec specs/population_us.json \
  --out data/populations/us
python -m src.research.lab_v1 population-verify --manifest data/populations/us/manifest.json

# 7. Check eligibility for the intended purpose before any campaign.
python -m src.research.lab_v1 pit-eligibility \
  --manifest data/populations/us/manifest.json --purpose RETROSPECTIVE_PILOT
```

A Sharadar bulk extract has no adapter: it enters `pit-build` as the documented
CSV inputs, because its schema is already a declared table. Do not call
`acquire` with a guessed URL. The SEC example above is a connectivity and
adapter demonstration; one concept for one company is not a research panel.

Forge Hall then uses the verified dataset:

```bash
python -m src.research.workstation --root .research/forgehall --port 8765
```

1. Open the workstation and set the provider adapter, model, reasoning and
   credential **variable name**. The key stays in the engine process. A custom
   endpoint is allowed only on that vendor's host (`api.anthropic.com` or
   `api.openai.com`); a public look-alike host is refused.
2. Register the verified manifest at `data/populations/us/manifest.json`.
3. Run a live Scout with the approved call ceiling.
4. Review the cards. The Scout's output is a proposal, not a result.
5. Choose a dataset, confirm or replace the suggested folds, and build the
   campaign. `create_build` writes the plan, writes the exact review into the
   build as `review.json`, and refuses an unknown feature, a fold outside the
   verified range or a plan that `campaign.check` refuses. `check_build` and
   `seal_build` re-read that bound review.
6. Run the campaign through the existing `run` path. The same stage specs,
   reservation, ledger and confirmation rules apply.

The first campaign should be labelled `RETROSPECTIVE_PILOT` unless a delisting
return source is present. A retrospective panel can support a bounded,
reproducible investigation; it cannot support a claim that the result would have
been knowable in real time. Preserve the confirmation sample; do not use it for
feature selection, population tuning or repeated looks.

## 10. Limits and non-goals

- No live acquisition or provider call is part of this branch's verification.
- No licence, subscription or spend is authorised by the code or this note.
- No delisting-return source is integrated. A Sharadar-only panel remains
  retrospective.
- The Alpha Vantage route has no documented delisted universe and a 25-request
  daily free limit; it is a connectivity demonstration, not a panel source.
- Feature construction supports declared tables, not arbitrary SQL, joins or
  vendor schemas. Adding a source means adding one adapter and one catalogue
  entry, not a general data platform.
- Population rules are declared by the owner or the plan. The compiler does not
  search for a policy or optimise a cutoff.
- The diagnosis layer classifies what the record proves. It does not create a
  falsification to make an adaptive path run.
- No execution, order, capital or market route was added. A custom provider
  gateway is refused unless its host is a vendor host; an owner who needs a
  gateway must add the host deliberately, not through the settings page.
- The separate empirical-evaluation programme owns the research questions,
  comparisons and evidence requirements. This branch supplies the infrastructure
  it needs and does not pre-empt its findings.

## 11. Verification

Offline tests cover the catalogue, acquisition refusals and receipts, all five
adapters, feature clocks/revisions/identity/coverage/cross-checks, population
time safety/exclusions/overlap, diagnosis gates, dataset delegation and the
Forge Hall provider/dataset path. The tests use synthetic bodies, fake openers
and temporary directories. They do not prove a provider's schema or a licence.

`tests/offline_inventory.json` registers the new suites under the restricted
`additional` runner. The five reviewed modules pass that guard (84 tests, zero
forbidden operations) and the public documentation check passes. The full
additional suite is not clean in this environment because unrelated modules read
system package metadata; that existing runner limit is recorded in the
acceptance report rather than hidden.
