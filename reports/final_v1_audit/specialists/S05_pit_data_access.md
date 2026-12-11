# S05: Point-in-time data infrastructure and external data access

Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Read-only audit; all diagnostics are in the S05 scratch directory. Evidence labels as in the brief.

## 0. Summary

**Verdict.** The dataset builder is a careful *construction* layer: create-once outputs, byte re-derivation by `pit-verify`, strict refusal of duplicate keys, future availability, clock disorder, price-after-delisting and ambiguous vintages, and honest limitation text. It is **not** yet a sound basis for a survivorship-free, delisting-inclusive return panel, and R-02 (currently PASS) should be downgraded to PARTIAL. Five defects were reproduced by running the code on synthetic CSVs.

Top findings:

1. **S05-F01 (HIGH, P0).** The `delisting_return` column is produced, gated and reported, but nothing consumes it. A held stock that is delisted at -60% shows a minimum daily portfolio return of -1.4% in Temper. The `DELISTING_COVERAGE` gate passes while the Shumway bias it exists to prevent is fully present. `VERIFIED-RUN`.
2. **S05-F02 (HIGH, P0).** As-of fundamentals select the latest *publication* across all fiscal periods, so a restatement of an old period overrides the newer period's value. `VERIFIED-RUN` (signal jumps 0.50 to 999 on the restatement date).
3. **S05-F03 (HIGH, P0).** Provenance is label-only. The same synthetic bytes, relabelled `PUBLIC` / `PUBLIC_MARKET` / "CC0", rebuild into `ELIGIBLE` for `LIVE_PILOT` with `evidence_grade: LIVE`, no custody record needed. The dataset hash that campaigns bind is the panel hash, identical for both labels. `VERIFIED-RUN`.
4. **S05-F05 (HIGH, P0).** `policy.delisting: DECLARED_ABSENT` does not work: attrition still fails `DELISTING_COVERAGE`, the report is `FAIL`, and eligibility refuses it for every purpose. The data-access plan's Sharadar fallback (option 1) therefore cannot build a usable panel. `VERIFIED-RUN`.
5. **S05-F06 (HIGH, P1).** The `MISSINGNESS` gate divides by the global date grid, not each security's listing window, so a genuine survivorship-free panel fails it or forces the limit to zero.

**Single most important recommendation:** make the delisting return part of the forward return/target the panel hands to Whetstone and Temper (S05-WP01), with an explicit, labelled, sensitivity-tested imputation policy when the vendor supplies none (Sharadar and Norgate do not), before any real-data run.

Part 2: the owner's realistic route is sequenced as (a) written query to Loughborough Library about WRDS (the university appears on WRDS's subscriber list; Master's/Undergraduate accounts exist, but eligibility at Loughborough is `UNCONFIRMED`), (b) Sharadar personal bundle as the funded fallback after a written licence question, with delisting returns imputed and stress-tested, (c) free public data (OSAP, Ken French, ALFRED, EDGAR) for non-return work. Several vendor facts remain `UNVERIFIED` (§3.6).

## 1. Purpose, current implementation, consumers

**Purpose.** Turn five declared local CSVs into one analysis panel with four separated clocks, quality gates, a manifest and a custody binding, so that Lab campaigns run on reconstructable data. `VERIFIED-CODE` `lab_v1/pit.py` (`build`, `verify`, `_derive`, `slice_panel`), `lab_v1/quality.py` (`evaluate`), `lab_v1/eligibility.py` (`evaluate`), `lab_v1/dataset.py` (V001/V002 dispatch), `quarry_v1/dataset_custody.py`.

**What the code does.**

- `_derive` (`pit.py:250`) is a pure function of spec and input bytes. It splits prices by dividing pre-ex-date prices by the cumulative ratio (`pit.py:314-321`), computes a price return, a target `adjusted[i+h]/adjusted[i]-1` (blank when the horizon is unclosed, `pit.py:327-335`), joins the newest published fundamental on or before `date - feature_lag_days` (`pit.py:337-344`), requires `row_available <= date` (`pit.py:348`), and attaches a declared delisting return to the last row only (`pit.py:353-355`).
- `verify` (`pit.py:472`) re-derives panel and quality bytes from the retained inputs and re-checks every identity field against the spec.
- `eligibility.evaluate` grades by fixture class and purpose, refusing on quality FAIL, legacy metadata, placeholder licence, custody gaps, declared defects.
- Custody (`dataset_custody.py`) records vendor, licence, coverage, receipt hash and limitations; it certifies nothing (`certifies_vendor_completeness: False`).

**Consumers.** `campaign._validate` verifies the dataset and calls `eligibility.evaluate` for the fixture's own purpose (`campaign.py:105-115`); it accepts only fixtures `SYNTHETIC` and `RETROSPECTIVE` (`campaign.py:101`). Crucible, Whetstone and Temper read `panel.csv` directly via spec-declared column names (`temper_v1/engine.py:29-47`, `whetstone_v1/engine.py:63-85`). Handoffs bind `dataset_sha256`.

**Positive confirmations (`VERIFIED-RUN`).** The 12 defect fixtures of `pit-demo` are refused as stated; split adjustment is continuous across the ex-date (59.09 to 59.21 on a 2:1 split in my panel); a delisted entity's price after `delist_date` is refused; `INGESTED_AT` with a 3-day ingest lag is refused while `AVAILABLE_AT` builds, as `data_access_v002.md` §2.4 states.

## 2. Prior research and its implementation

| Prior item | Implemented? | Faithful? | Challenge |
| --- | --- | --- | --- |
| Point-in-time data plane (`05_evidence_acquisition.md`; R-01) | Yes, `LAB_DATASET_V002` | Mostly: clocks, create-once, re-derivation are real | Delisting return, restatement selection and provenance are not faithful (F01-F03). Not re-read in full; this is my reading of the READINESS table (`RECORDED`) plus code. |
| Delisting bias gate (Shumway) | Gate 9 exists | **No**: the gate measures presence of the column, not use | F01 |
| Quality gates, fifteen | Yes | Five are tautological after the builder's own refusals; one mis-normalises | F06, F10 |
| Custody record per bulk dataset | Yes | Receipt hash is not bound to any input byte | F09 |
| `READINESS.md` R-02 PASS | Claimed | Over-stated | The row itself concedes label rewriting; I add F01, F02, F05 as reproduced correctness defects, so PARTIAL |
| `data_access_v002.md` fallback option 1 (`DECLARED_ABSENT`) | Documented | **Does not run** | F05 |

## 3. Independent research

### 3.1 Delisting returns and the delisting bias

- Shumway (1997), "The Delisting Bias in CRSP Data", *Journal of Finance* 52(1), 327-340: performance-related delistings are surprises with large negative returns that CRSP often leaves missing; omitting them biases returns upward. `ESTABLISHED-THEORY` / `EMPIRICAL`, cited from knowledge, `UNVERIFIED` against the paper text in this session.
- Shumway and Warther (1999), *Journal of Finance* 54(6), 2361-2379: the Nasdaq bias is larger (missing returns for performance delists) and affects the size effect; suggested replacement values of about -30% (NYSE/AMEX) and -55% (Nasdaq) for performance-related delistings with missing returns. `EMPIRICAL`, same caveat.
- Beaver, McNichols and Price (2007), *Journal of Accounting and Economics* 43, on the effect of delisting returns on accounting-based anomalies. `EMPIRICAL`, `UNVERIFIED` details.
- The repository's own custody mapping cites CRSP `DLRET`/`DLRETX` and the CRSP10 guide (`data_access_v002.md` §9).

*Implication.* The convention needs (a) a delisting reason or code, (b) a return, and (c) the return **entering the holding-period return**. The builder has none of (a) and (c). A vendor without a return (Sharadar, Norgate) forces an explicit, flagged imputation; "declared absent" with attrition silently flatters returns.

### 3.2 As-of fundamentals

Standard point-in-time practice keys a fundamental by `(entity, fiscal period)` with publication and revision timestamps, and a decision-date lookup returns, for the **latest fiscal period reported by then**, the **latest vintage published by then**. Compustat `comp_pit`-style tables and Sharadar `AR*` dimensions follow this (`REPORTED` via the repository's own mapping; the vendor documentation was not re-fetched). The builder instead sorts by `(published, vintage)` across periods (`pit.py:339-342`). `ENGINEERING-JUDGEMENT`.

### 3.3 Provenance and attestation

A cryptographic hash binds bytes, not meaning. What a build can honestly establish is: the bytes equal the retained inputs; the bytes satisfy structural rules; the **declarations** match a hashed spec. It cannot establish that bytes came from a vendor, that a timestamp is real, or that a population is complete. The correct design therefore (i) keeps labels outside the "identity" that downstream consumers rely on only if they are also bound, (ii) requires a third-party-checkable anchor where one exists (vendor file hash, terms hash, receipt), and (iii) states which fields are attestations in every artefact. `ENGINEERING-JUDGEMENT`.

### 3.4 Delisting returns for non-CRSP vendors

Sharadar documents delisting dates and reasons but not returns (`data_access_v002.md` §4.2, `RECORDED`; not re-verified). Norgate Platinum includes delisted securities back to 1990 per its package table (`REPORTED`, below) but publishes no delisting return either; the terminal price move is simply the last quoted price. `UNVERIFIED` for the return question: confirm in each vendor's data dictionary after any purchase.

### 3.5 Loughborough and WRDS (accessed 2026-12-10)

- Loughborough Library A-Z lists FAME and Orbis behind university Shibboleth login; "resources are for staff and students registered as University members"; off-campus needs VPN and MFA (https://www.lboro.ac.uk/services/library/databases/). My fetch read only the first 100,000 of 120,867 characters, so WRDS/Datastream/Bloomberg entries on that page are **`UNVERIFIED`** from this source. `REPORTED`.
- A web search result states Loughborough University is among the institutions on the WRDS registration subscriber list (https://wrds-www.wharton.upenn.edu/register/); the page is a snapshot and current status is unconfirmed. `REPORTED`, weak.
- WRDS account types (https://wrds-www.wharton.upenn.edu/pages/about/wrds-account-types/): a **Master's/Undergraduate** account is available to full-time students at a subscribing institution (2-year default), a **Research Assistant** account (sponsored by a faculty member; graduate or undergraduate) and **Class** accounts exist; passwords are personal; no summer access by default. `REPORTED`.
- Institutional subscription is not personal entitlement: even with a WRDS account, access is limited to the products the institution subscribes to (CRSP, Compustat need separate institutional licences), and use is academic/internal. Whether Loughborough licenses CRSP or Compustat is `UNVERIFIED`; only the Library or the WRDS representative can answer in writing. `ENGINEERING-JUDGEMENT`.

### 3.6 Paid and public routes (accessed 2026-12-10; facts are page statements)

| Source | What I could verify | Not verified |
| --- | --- | --- |
| Sharadar bundle | $29/mo or $299/yr (5y), $49/$399 (10y), $69/$499 (full history); "Personal Use License Terms"; commercial users contact the vendor (https://sharadar.com/subscribe). Delisting inclusion and clause text: previously recorded in `data_access_v002.md` §4 (`RECORDED`), the pricing page does not state delisted coverage. | Clause text re-fetched? No. Student eligibility: needs the vendor's written answer. |
| Norgate US stocks | Platinum USD 630/yr, 57.75/month-equivalent at 12 months: delisted securities back to 1990, historical index constituents, fundamentals and extras; Diamond USD 787.50 (back to 1950); Silver and Gold exclude delisted securities (https://norgatedata.com/stockmarketpackages.php). | Licence terms page not read; whether fundamentals are point-in-time (`data_access_v002.md` says current only; `UNVERIFIED`). |
| EODHD | GBP 19.99-99.99/month tiers; fundamentals to 1985 for major US companies; "Personal" vs "Commercial" plans (https://eodhd.com/pricing). | Delisted tickers, point-in-time fundamentals, derived-data terms. |
| Tiingo | Power USD 30/month or 300/yr; licence "Internal Use Only" defined as personal use; price history 30+ years; fundamentals 15+ years (https://www.tiingo.com/about/pricing). | Delisted tickers (page silent), as-reported vintages. |
| Open Source Asset Pricing | 212 predictors as Parquet, CRSP v2 based, data through Dec 2025, download without account (https://www.openassetpricing.com/data/). | Licence text (page defers to the dataset card). Signals are derived from CRSP/Compustat, so they carry no raw prices. |
| Databento | Page exists with student/academic credits and delisted/corporate-action statements, but my fetch returned none of the figures. | **`UNVERIFIED`**: prices, credits, eligibility. |
| FMP | HTTP 403 to automated fetch. | **`UNVERIFIED`** everything. |
| Polygon / Massive | Not fetched (budget). | **`UNVERIFIED`** everything. |
| Ken French library, FRED/ALFRED, EDGAR/XBRL | Not re-fetched. Known from general knowledge: French library gives factor and portfolio returns, FRED/ALFRED gives vintage macro series, EDGAR gives filings with acceptance times. | Treat as `UNVERIFIED` here; all three are free and none supplies a stock-level survivorship-free price panel. |

*Limits.* Page text was summarised by a fetch tool, not read verbatim; prices are page quotes on 2026-12-10, in USD or GBP as stated. No licence clause was independently re-read in this session.

## 4. Findings

### S05-F01: delisting return is never consumed (HIGH, CONFIRMED, P0)

- **Component:** `pit.py`, `quality.py` gate 9, Temper/Whetstone consumers. **Locations:** `pit.py:352-355 _derive`; `quality.py:146-161 evaluate`; `temper_v1/engine.py:62-70 _returns`; `whetstone_v1/engine.py:72-75 _rows`.
- **Behaviour.** The delisting return sits in column `delisting_return` on the entity's last row. The row's `return` and the prior rows' `target` use prices only; the last row's target is blank. Grep shows `delisting_return` is referenced only by `pit.py`, `quality.py` and `evidence_demo.py` (`VERIFIED-CODE`).
- **Evidence (`VERIFIED-RUN`).** Panel from `gen.py` (12 entities, 120 days, E3 delisted on day 80 with `-0.6`). Panel row: `2021-04-23,E3,...,delisting_return=-0.6,target=<blank>`. I forced E3 to the top signal on every row and ran Temper (`temper_v1 run`, long-short, quantile 0.25): minimum daily return `-0.0143` for both price columns; a -60% terminal loss on a held name never appears. Quality status was PASS.
- **Root cause.** The panel treats the delisting return as metadata rather than the terminal leg of a holding period; Temper "refuses a held entity without a next price" only when the price is required, and here the entity simply drops out.
- **References.** Shumway 1997; Shumway and Warther 1999 (§3.1).
- **Alternatives.** (a) Fold into `target`/`ret_fwd` in the panel (recommended); (b) teach Temper and Whetstone about the column (duplicates logic, two owners); (c) refuse any campaign on a panel with delisting rows (too blunt).
- **Recommendation.** S05-WP01.
- **Scientific risk of fix.** An imputed return is a modelling assumption; it must be labelled and stress-tested. **Effort** M. **Verification.** Test below. **Disposition** EXTEND. **Readiness** R-01, R-02.

### S05-F02: restated older period overrides a newer period (HIGH, CONFIRMED, P0)

- **Location:** `pit.py:337-344`. `best` is replaced when `(published, vintage) > (best.published, best.vintage)` regardless of `period_end`.
- **Evidence (`VERIFIED-RUN`).** E0 has periods 2020-09-30 (published 2020-11-14) and 2020-12-31 (published 2021-02-15). A restatement of the **older** period published 2021-03-15 (value 999). Panel signal for E0: `0.504` (from the newer period) through 2021-03-15, `999` from 2021-03-16 on.
- **Impact.** On real as-reported data, any late restatement of an old quarter or a 10-K/A replaces the latest fundamental with a stale one, and sorting by `vintage` text compares labels such as `V2` against `V10` lexicographically.
- **Fix.** S05-WP02: per `(entity, period_end)` pick the latest vintage published on or before the decision date; across periods pick the greatest `period_end`; add `signal_period_end` and `signal_vintage` columns. **Effort** S. **Disposition** OPTIMISE.

### S05-F03: provenance and eligibility are label-only (HIGH, CONFIRMED, P0)

- **Locations:** `pit.py:104-146 _spec`; `eligibility.py:112-301 evaluate`, `_ACCEPTED_FIXTURES`, `_custody`; `campaign.py:106`.
- **Evidence (`VERIFIED-RUN`).** The same seeded synthetic CSVs built with `fixture: PUBLIC`, `source.kind: PUBLIC_MARKET`, `licence: "CC0 public domain"`, `known_defects: []`, `survivorship: POINT_IN_TIME` produced `LIVE_PILOT: ELIGIBLE`, `evidence_grade: LIVE`, `refusals: []`. Its `sha256` equals the original synthetic build's (`dd198accf71a...`). Rewriting only the manifest and spec of an existing build and recomputing `spec_sha256` fails verification (`QUALITY_REDERIVATION_MISMATCH`, because the quality report embeds the licence), so tampering after the fact needs a full rebuild, which is cheap.
- **Gap.** `PUBLIC` and `RETROSPECTIVE` need no custody record (only `LICENSED_VENDOR` does, `pit.py:414`, `eligibility.py:238`). The identity a plan or handoff binds is the panel hash, which excludes labels.
- **What can only be an attestation.** Fixture class, source name and kind, licence text, survivorship declaration, vendor timestamps, `ingested_at`. **What can be checked.** Terms hash, receipt hash against retained inputs, internal consistency, a synthetic-generator marker.
- **Fix.** S05-WP03. **Effort** M. **Disposition** EXTEND. Note: current campaigns accept only `SYNTHETIC`/`RETROSPECTIVE` fixtures, which limits present exposure; the exposure is in eligibility records, handoffs and any future LIVE path.

### S05-F04: fixture taxonomy conflates data age and licence; no LIVE path (MEDIUM, CONFIRMED, P1)

`campaign.py:101` accepts only `SYNTHETIC` and `RETROSPECTIVE`; a vendor extract bought in 2026 can honestly be only `RETROSPECTIVE` (its vintages are vendor snapshots), while `LIVE_PILOT` is reachable only by `PUBLIC`/`LICENSED` fixtures that no campaign accepts. Not a bug, but the owner cannot read from the readiness table what "live-grade" means for bulk data. Specify: `RETROSPECTIVE` + `LICENSED_VENDOR` + custody + `AVAILABLE_AT` is the correct class for a purchased bulk panel; `LIVE_PILOT` is reserved for forward-collected data. **Disposition** CONSOLIDATE (documentation and one eligibility test). Effort S.

### S05-F05: `DECLARED_ABSENT` cannot build a usable panel (HIGH, CONFIRMED, P0)

- **Location:** `quality.py:146-161` (gate 9 never reads `context["delisting_policy"]`); `eligibility.py:157-158`.
- **Evidence (`VERIFIED-RUN`).** Panel where an entity ends early with no delisting record: `REQUIRE_RETURN` and `DECLARED_ABSENT` both give `DELISTING_COVERAGE FAIL (1)`, status FAIL, and eligibility `REFUSED: GATE_FAILED:DELISTING_COVERAGE, QUALITY_FAILED` even for `DEMO`.
- **Impact.** `data_access_v002.md` §4.2 option 1 ("record the panel as RETROSPECTIVE with DECLARED_ABSENT") and §6 rely on this. It would be refused.
- **Fix.** S05-WP04: under `DECLARED_ABSENT` gate 9 returns `WARN` with the count and the list of entities; eligibility refuses it only for `LIVE_PILOT`; the panel carries `terminal_return_status` per exit (`REPORTED`, `IMPUTED`, `ABSENT`). **Effort** S.

### S05-F06: MISSINGNESS gate measured against the global date grid (HIGH, CONFIRMED, P1)

- **Location:** `quality.py:90-98`. Coverage = rows / all dates in the panel, minimum over entities.
- **Impact.** In a survivorship-free panel, entities list and delist across 10+ years; most have coverage far below 1 of the grid. The gate fails at any sensible limit, or the owner sets `minimum_coverage` near 0 and the gate says nothing. It also hides real in-life gaps (halts, missing days) because those are not distinguished from the non-listed period.
- **Fix.** S05-WP04: compute coverage per entity over its own window, `[max(valid_from, first_row), min(valid_to or last_date, last_row or delist_date)]` against a declared trading calendar (an input, `calendar.csv`), report `in_life_missing_days`, and report grid coverage separately. **Effort** M.

### S05-F07: raw `price` and `price_adjusted` both exposed; Temper accepts raw (HIGH, CONFIRMED, P0; owner S08)

Temper uses whichever column `variables.price` names (`temper_v1/engine.py:31-39`). On my 2:1 split panel with E1 forced long: minimum daily return `-0.0862` with `price`, `-0.0164` with `price_adjusted` (`VERIFIED-RUN`). The `pit-demo` Temper spec uses raw `price`, so its tests would not catch the error on a panel with actions. **Fix.** S05-WP05: add one `price_total` contract column and have the Lab driver bind Temper's price to it, refusing a raw price column on a panel that has corporate actions. Cross-reference S08, S12. **Effort** S.

### S05-F08: label "TOTAL_RETURN" over a split-only price return (MEDIUM, CONFIRMED, P1)

`driver.py:550` declares `PERIOD_FORWARD_TOTAL_RETURN_OF_THE_NEXT_PERIOD`; the panel's `return`/`target` adjust for splits only and exclude dividends and spinoffs (`data_access_v002.md` §1.1 says so; the record text in the campaign summary does not). For dividend-heavy cross-sections the omitted income is a systematic, characteristic-correlated bias (value/yield). **Fix.** Add a `dividends.csv` input (cash dividends by ex-date) and a `total_return` mode, or relabel the semantics `PRICE_RETURN_SPLIT_ADJUSTED` until it exists. **Effort** M. **Disposition** EXTEND.

### S05-F09: custody receipt not bound to the retained inputs (MEDIUM, CONFIRMED, P1)

`dataset_custody.py:96-101` records one receipt hash and byte count; `pit.build` only copies the record and checks id, version and licence use (`pit.py:417-426`). The demo accepts a placeholder hash `"0"*63+"1"` (`evidence_demo.py` line near 225). Nothing ties the receipt to the five input files, so custody can describe a different extract than the one used. **Fix.** S05-WP03: builder computes `input_set_sha256` (hash over sorted `name:sha256`); the custody record declares it as `extract_inputs_sha256`; mismatch refuses. This remains an attestation of what the vendor delivered but removes accidental mismatch. **Effort** S.

### S05-F10: tautological and mislabelled gates (MEDIUM, CONFIRMED, P2)

Gates `DUPLICATE_KEYS`, `FUTURE_INFORMATION`, `NO_IMPUTED_PRICE`, `LINK_WINDOW` and `TARGET_CLOCK` can never fail on a built panel because `_derive` has already refused those states; `RESTATEMENT_VINTAGES` is always PASS (`quality.py:194`); `CORPORATE_ACTIONS` reports `observed=declared, limit=undated` (`quality.py:143`), the reverse of the field meaning; `EXTREME_RETURNS` counts against an absolute number, not a rate. A reader sees fifteen PASS lines where about nine measure anything. **Fix.** Mark build-enforced gates `ENFORCED_AT_BUILD`, fix the field order, use a rate limit. Add gates in S05-WP04. **Effort** S.

### S05-F11: timing declarations are unchecked attestations (MEDIUM, PLAUSIBLE, P1)

`available_at`, `ingested_at` and `published_at` are caller-supplied dates (day granularity) and `available_at <= date` is permitted (`pit.py:220`). A vendor that stores `period_end` or a fiscal date as availability passes. No gate looks at the publication lag distribution. **Fix.** Gate `PUBLICATION_LAG`: report min/median/p95 of `published_at - period_end` and `WARN` when more than a declared fraction of facts have lag below a declared floor (for example 20 days for quarterly data; limit declared, never defaulted). Also report the fraction of price rows with `available_at == date` for a clock `AVAILABLE_AT`. This detects, not proves. **Effort** S.

### S05-F12: identifier history and delisting data model are thin (MEDIUM, CONFIRMED, P1)

- Fundamentals are joined by the caller's `entity` label; there is no PERMNO/PERMCO/GVKEY/CCM link type or link dates, so the join to the security is an unverifiable caller step (`pit.py:193-206`).
- Delisting rows carry a return only; no reason code, no distinction between acquisition, liquidation and performance delist, so Shumway-style defaults cannot be applied or audited (`pit.py:44`).
- A delisting record for an entity with no price rows is ignored without a message (`pit.py:297-300`, `_derive` loop), and the gap between last price date and `delist_date` is unchecked.
- Share classes, multiple listings and mergers (acquirer/target mapping, cash vs stock consideration) are not represented.

**Fix.** S05-WP06 (schema V003, new files and columns, old specs unchanged). **Effort** L. This is the largest piece of work and should not precede WP01-WP05.

### S05-F13: positives (INFO)

Create-once writes; full re-derivation in `verify`; slice inherits parent quality and custody and refuses a failed parent; known defects block a LIVE purpose; quality limits must be declared and never defaulted; `data_access_v002.md` documents the bulk-extract clock rule correctly. Preserve all.

## 5. Readiness criteria assessment

| Criterion | Stated | My status | Engineering | Internal math/verification | Synthetic ops | External |
| --- | --- | --- | --- | --- | --- | --- |
| R-01 PIT dataset | PARTIAL | **PARTIAL** (agree) | Four clocks, as-of join, re-derivation exist | Defects F01, F02 are reproduced | pit-demo runs; 12 refusal fixtures pass | No licensed panel exists |
| R-02 builder correctness | PASS | **PARTIAL** (downgrade) | Structural refusals sound | Delisting never reaches returns; vintage selection wrong; `DECLARED_ABSENT` dead; raw price footgun | Demo does not exercise split/restatement/delisting jointly | none |
| R-03 licence clarity | EXTERNALLY_BLOCKED | **EXTERNALLY_BLOCKED** (agree) | Custody schema fine; receipt unbound (F09) | n/a | Demo custody uses placeholder hash | Written answers from Library/WRDS rep/vendor |

**Internally resolvable now:** F01-F03, F05-F11 and WP01-WP05; **closure for R-02** is: the four regression tests below fail before and pass after; a joint synthetic panel (split, restatement of an old period, delisting with return, listing gap) is rebuilt and its expected panel recomputed by an independent script (the one in scratch); `pit-demo` includes it. **Closure for R-01:** a licensed, custody-bound panel passes eligibility for RETROSPECTIVE_PILOT. **Closure for R-03:** the owner holds a written terms answer and a custody record exists.

## 6. Proposed work packages

### S05-WP01: delisting-aware forward return (new panel columns, schema V003)

- **Objective.** The terminal return enters the holding-period return that Whetstone and Temper use.
- **Design.** Panel V003 adds `ret_fwd` (h-row forward return) and `ret_fwd_status` in {`PRICE`, `DELIST_REPORTED`, `DELIST_IMPUTED`, `UNCLOSED`, `DELIST_ABSENT`}. For row `i` of entity with last row `L` and delisting return `r_d` (or imputed): if `i+h <= L`, `ret_fwd = A_{i+h}/A_i - 1` (as now); if `i < L < i+h` or `i == L`, `ret_fwd = (A_L/A_i) * (1 + r_d) - 1`, realised at `max(delist_date, available_at_L)`. Where no return exists: blank, status `DELIST_ABSENT`, counted by a gate; under `REQUIRE_RETURN` the build refuses. `target` stays as defined in V002 for compatibility; consumers move to `ret_fwd` by declared column name.
- **Imputation (provisional).** `delistings.csv` gains optional `reason` (`ACQUISITION`, `LIQUIDATION_PERFORMANCE`, `OTHER`, `UNKNOWN`) and `return_source` (`REPORTED`, `IMPUTED`). `policy.delisting_imputation` is an explicit owner-declared map from reason to return (for example the Shumway-Warther -0.30 / -0.55 values for performance reasons), recorded in the spec hash. An imputed value is carried as `DELIST_IMPUTED`; eligibility for `LIVE_PILOT` refuses imputation. `UNKNOWN` reason refuses imputation.
- **Stress.** The campaign summary reports a delisting stress: same selection and the final candidate re-evaluated with terminal returns at the declared value and at -100% for the performance class. Deciding whether stress changes the candidate classification is an empirical question; ship as a descriptive row first (`EXPERIMENTALLY_COMPARE`).
- **Files.** `lab_v1/pit.py`, `quality.py`, `eligibility.py`, driver binding (S12), Temper spec variable (S08), tests.
- **Tests.** `test_pit_delisting_terminal_return`: held name delisted at -60% has a portfolio day of about -60% times weight in Temper; `test_target_blank_without_return_refuses`; `test_imputed_refused_for_live`; negative control: a panel with no delistings is byte-identical in `ret_fwd` to `target`.
- **Acceptance.** Temper/Whetstone hand-computed results match on the joint fixture; old V002 manifests still verify unchanged; V003 is a new schema name.
- **Non-goals.** No claim that a Shumway constant is correct for any period; no vendor call.
- **Effort** M-L. **Priority** P0.

### S05-WP02: as-of fundamentals by period then vintage

Algorithm: for decision date `d`, let `V(d)` = facts with `published <= d - lag`. For each `period_end`, keep the fact with the greatest `(published, vintage_ordinal)` in `V(d)` where `vintage_ordinal` is a declared integer column (new optional column `vintage_seq`; fall back to published order only). Among periods choose the greatest `period_end`. Emit `signal_period_end`, `signal_vintage`. Test `test_old_period_restatement_does_not_override_newer`; negative control: a restatement of the *latest* period does update the signal; a restatement published after `d` is invisible. Effort S. P0.

### S05-WP03: provenance binding

(1) Manifest gains `identity_sha256 = sha256(canonical({panel_sha, fixture, source, licence, universe, policy, known_defects, custody_record_sha}))`; campaign, handoff and eligibility bind it instead of (or beside) `sha256`; old manifests keep `sha256` and are marked `IDENTITY_UNBOUND`. (2) Any `fixture != SYNTHETIC` requires a custody record; `PUBLIC_MARKET` and `PUBLIC_DOCUMENT` use the same record with `access: PUBLIC_*`. (3) Builder computes `input_set_sha256`; custody declares `extract_inputs_sha256`; mismatch refuses (F09). (4) A synthetic marker: licence `SYNTHETIC_ONLY` or source kind `SYNTHETIC_FIXTURE` force `fixture: SYNTHETIC` (so relabelling must also change the licence string; still a declaration, now visible in two places). (5) Eligibility output lists `attestations` (the fields it could not check). Tests: relabelled synthetic fails without custody; identity changes when label changes. Non-goal: authenticating a vendor. Effort M. P0.

### S05-WP04: gate repair and additions

Per-listing-window coverage (F06) with an input trading calendar; `DECLARED_ABSENT` gate WARN (F05); `ENFORCED_AT_BUILD` markers; fix `CORPORATE_ACTIONS` field order; rate-based extremes; new gates `PUBLICATION_LAG` (F11), `SPLIT_PLAUSIBILITY` (overnight raw price ratio within 5% of a small-integer ratio with no declared action is reported), `TERMINAL_RETURN_SOURCE` (counts by `ret_fwd_status`). All limits declared, none defaulted. Tests as named in each; compare quality report bytes for V002 inputs unchanged under the old schema. Effort M. P0 for F05, P1 for the rest.

### S05-WP05: single return contract

Panel column `price_total` (split-adjusted now, dividend-adjusted when WP07 exists) is the only price the driver binds to Temper; refuse raw `price` when `corporate_actions` is non-empty; relabel `target_semantics` until dividends exist. Test `test_temper_binding_rejects_raw_price_with_split`. Effort S. P0. Coordinate with S08 and S12.

### S05-WP06: identifier and event schema V003 (P2)

Optional `link_type`, `permco`-style group id, `share_class`; delisting `reason`; a `mergers.csv` with consideration type; refuse a delisting without prices. Only after WP01-WP05.

### S05-WP07: dividends and total return (P1)

`dividends.csv` (`entity, ex_date, cash_per_share`), reinvested at the ex-date close; `total_return` mode; tests against hand computation.

### S05-WP08: data-access V003 (documentation only)

Correct fallback option 1, add the vendors verified here, state each as verified/unverified, add the decision list in §7.

## 7. External dependencies and the owner's route

**Coverage required.** The 10-experiment pilot needs the §2.2-2.3 specification of the V002 plan (about 10 years, 500 entities, delisted names, as-reported fundamentals); a 100-experiment programme with a disjoint confirmation period needs a further holdout of, at minimum, the confirmation window sized for 24 IC periods (S06/S09 set the exact minimum). I recommend at least 15 years total so selection and confirmation each have a meaningful span; `ENGINEERING-JUDGEMENT`.

**Order of action (owner acts, none performed by repository code):**

1. Written question to the Loughborough Library (academic librarian for Business/Economics): is WRDS subscribed, which products (CRSP, Compustat, Compustat Point-in-Time, TAQ, IBES), may a full-time undergraduate hold a Master's/Undergraduate account or be sponsored as a Research Assistant by a named faculty supervisor, and are results/derived panels reusable beyond the dissertation. Keep the answer. `UNCONFIRMED` until then.
2. If WRDS with CRSP/Compustat is open: this is the only route that gives reported delisting returns (`DLRET`) and PIT fundamentals; custody `licence.users: INSTITUTION`, `use: RESEARCH_NON_COMMERCIAL`; retention follows the WRDS terms; do not commit extracts (the repository is public).
3. If refused or no answer: Sharadar personal bundle, with the licence question to the vendor first (see `data_access_v002.md` §4). Panel class `RETROSPECTIVE`; delisting returns imputed under WP01 with stress. Annual bundle US$499 per the vendor page on 2026-12-10.
4. Free parallel work: Open Source Asset Pricing signals and portfolios, Ken French factors, ALFRED vintage macro series, EDGAR filings; none gives a survivorship-free stock panel.
5. Only after answers: record the terms in a custody record; no subscription or acceptance by the audit.

**Exact owner decisions.** Which route; whether imputed delisting returns are acceptable for the pilot (and which declared values); the retention period; whether a personal subscription fits the intended use. **Closure of R-03** is the written terms answer plus a custody record.

## 8. Preserve

Create-once outputs; re-derivation in `verify`; declared-not-defaulted limits; slices that inherit failure; the four-clock vocabulary; honest limitation strings; the INGESTED_AT bulk-extract warning in the V002 plan; `authorises: []` everywhere.

## 9. Cross-component notes

- **S08/S12:** Temper accepts a raw price column (F07); the driver should bind a single return column. Temper also silently drops a held entity with no next price rather than applying a terminal return (F01).
- **S07:** Whetstone refuses blank targets (`MISSING_ROW`), so the last `h` rows must be filtered upstream; I did not trace where the driver does it. A late delisting target is exactly where filtering becomes survivorship. Needs S07 confirmation.
- **S09:** deflated Sharpe and PBO inherit any delisting bias; the stress row in WP01 should feed the confirmation report.
- **S04:** the eligibility `evidence_grade: LIVE` for relabelled data affects handoff readiness wording.
- **S13:** `ROW`-level path handling in `pit.build` resolves inputs relative to the spec with `Path.resolve()` and does not confine them to the spec directory (`pit.py:396-404`); a spec path such as `../x` reads any local file into the retained inputs. Not exploited by me; flag for the security specialist.

## Appendix A: diagnostics

Scratch directory `.../scratchpad/S05/`: `gen.py` (synthetic panel generator: 12 entities, 120 weekdays, one 2:1 split, one delisting, fundamentals with an optional old-period restatement), `temper.py` (Temper spec writer), `diag.py` (tests A-E below). Commands: `python -s -m src.research.lab_v1 pit-demo --out <scratch>`; `pit-build`; `python -s -m src.research.temper_v1 run`.

| Test | Result |
| --- | --- |
| pit-demo | `DEMO_COMPLETE`; 12 defects refused as expected |
| Delisting never used | Panel row `delisting_return=-0.6`, `target` blank; Temper E3-forced-long min daily -0.0143 (both price columns) |
| Split in raw `price` | E1-forced-long min daily -0.0862 (raw) vs -0.0164 (adjusted) |
| Old-period restatement | E0 signal 0.504 -> 999 on 2021-03-16 |
| Relabel synthetic as PUBLIC | LIVE_PILOT ELIGIBLE, grade LIVE; panel sha identical |
| INGESTED_AT, 3-day lag | `ROW_AVAILABLE_AFTER_DECISION`; `AVAILABLE_AT` builds |
| `DECLARED_ABSENT` attrition | FAIL; eligibility REFUSED (even DEMO) |
| Post-hoc spec/manifest rewrite | `QUALITY_REDERIVATION_MISMATCH` (good) |

No tracked file was modified. No provider call, acquisition or credential access.

## Appendix B: references

- Shumway, T. (1997). The Delisting Bias in CRSP Data. *Journal of Finance* 52(1), 327-340. From knowledge; not re-opened.
- Shumway, T., Warther, V. (1999). The Delisting Bias in CRSP's Nasdaq Data and Its Implications for the Size Effect. *Journal of Finance* 54(6), 2361-2379. From knowledge; not re-opened.
- Beaver, W., McNichols, M., Price, R. (2007). Delisting returns and their effect on accounting-based market anomalies. *Journal of Accounting and Economics* 43, 341-368. From knowledge; not re-opened.
- Loughborough Library databases, https://www.lboro.ac.uk/services/library/databases/ (accessed 2026-12-10, first 100,000 of 120,867 characters).
- WRDS account types, https://wrds-www.wharton.upenn.edu/pages/about/wrds-account-types/ (accessed 2026-12-10).
- WRDS registration, https://wrds-www.wharton.upenn.edu/register/ (search result only, accessed 2026-12-10).
- Sharadar pricing, https://sharadar.com/subscribe (accessed 2026-12-10).
- Norgate US stock packages, https://norgatedata.com/stockmarketpackages.php (accessed 2026-12-10).
- EODHD pricing, https://eodhd.com/pricing (accessed 2026-12-10).
- Tiingo pricing, https://www.tiingo.com/about/pricing (accessed 2026-12-10).
- Open Source Asset Pricing data, https://www.openassetpricing.com/data/ (accessed 2026-12-10).
- Databento pricing, https://databento.com/pricing (fetch returned no figures); FMP pricing (HTTP 403).
