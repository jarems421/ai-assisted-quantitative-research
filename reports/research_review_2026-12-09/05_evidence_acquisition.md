# Evidence acquisition and investigation preparation: research review

**2026-12-09. RESEARCH REVIEW; READ-ONLY. NO ACQUISITION, MODEL CALL OR STUDY.** Scope: Quarry, Source Retrieval V001, Source Custody V001, Source Search V001, Discovery Lab, Measurement Gate M, the Anvil handoff and the Level A readiness gate. Weight about 10%.

Baseline: `d5228607da0ae7f410a7440422db62aa6b680ef7` (2026-12-09). The working tree also holds uncommitted changes by the parallel engineering agent in `whetstone_v1`, `temper_v1`, `crucible_v1`, `loop_v1` and `artifact_v1/runtime.py`. Those files are outside this report. No production file was changed.

---

## 1. Scope and evidence

Read in full or in part:

- Docs: `docs/quarry_v001.md`, `docs/source_retrieval_v001.md`, `docs/source_custody_v001.md`, `docs/strategy/discovery_lab_design.md`, `docs/strategy/measurement_gate_m.md`, `docs/strategy/measurement_gate_campaign_report.md`, `docs/open_source_landscape_v001.md`.
- Code: `quarry_v1/{contracts,acquisition,evidence,io}.py`, `source_v1/{contracts,retrieve,stops,store,transport}.py`, `source_custody_v1/custody.py`, `discovery/review.py`, `study_readiness_v1/{gate,approval}.py`.
- Tests: the seven focused suites for these modules.

The parallel agent's work on leakage, tuning and recovery does not overlap this review. I did not re-audit the historical EXP004/EXP006/EXP007 reports line by line; I use their recorded opening verdicts and the repository summaries. Section 9 restates that limit.

The seven modules hold about 6,600 lines of Python and about 3,700 lines of focused tests:

| Module | Lines |
| --- | ---: |
| `source_v1` | 1,400 |
| `quarry_v1` | 671 |
| `source_custody_v1` | 230 |
| `discovery` | 1,997 |
| `study_readiness_v1` | 543 |
| `source_search_v1` | 466 |
| `sec_pilot` | 1,282 |

This is real engineering. The question is whether it buys research throughput.

---

## 2. Verified current state

### 2.1 What the components do

| Component | Verified behaviour | Verified limit |
| --- | --- | --- |
| Source Retrieval V001 | One exact-URL HTTPS GET per request, DNS pinning, no redirects, identity encoding only, receipt per response, immutable derived result. | Tested offline and on a loopback TLS server only. No owner scope, stop attestation or live attempt exists. |
| Quarry V001 | Create-only custody of an explicitly supplied local file; exports a text inspection record and the Jev input. | `import-file` refuses `QUARRY_SUPPLY_V002`. No acquisition dispatcher. |
| Source Custody V001 | Turns one verified receipt into one Quarry package, with a named human's claims record. | Synthetic fixtures only. No real custody exists. |
| Source Search V001 | Inspects bytes that are already supplied. | No dispatcher, HTTP client, subprocess or writer. It is not a search engine. |
| Discovery Lab | Append-only hash-chained ledgers; a mechanical M checklist that reports blockers and never passes; append-only dispositions. | No live campaign. The SH09 control was built with knowledge of the answer. |
| Study Readiness V001 | Builds a review request with eight `PENDING` checks; `verify` needs an SSH signature and trust file outside the checkout. | Emits no readiness. A real review needs a human who inspected the exact study. |
| `sec_pilot` | Accession-specific SEC ingestion and replay from the earlier phase. | Source-specific allowlists. Historical, not a general route. |

### 2.2 Hard limits in the contracts

- `MAX_BYTES = 16 * 1024 * 1024` per response; at most 8 attempts, 256 requests and 128 MiB per scope; at most 32 exact URLs per request.
- Redirects and non-identity encodings are refused.
- The stop snapshot must be `COMPLETE` and fresh. A new `*stop*.json` in a scanned directory makes it stale until a human rebuilds and re-attests it.

The SEC `companyfacts.zip` archive and a Compustat extract are far larger than 16 MiB, and vendor CDNs often redirect. The component cannot fetch the cheapest primary-source panels even if an owner wanted it to.

### 2.3 The chain from a public URL to a usable dataset does not exist

I traced every hop. The chain stops before a dataset:

1. **Source Retrieval** fetches one document and verifies the transfer.
2. **Source Custody** turns the receipt into a Quarry package, with a human claims record.
3. **Quarry export** extracts quoted byte ranges for human inspection and Jev.
4. **Discovery Lab** records an observation only if a human supplies the value, units, entity, period and four clocks. The Level A packet accepts a value by `JSON_POINTER` from UTF-8, or by `HUMAN_PASSAGE`.
5. **Search, Pipeline and Loop** take a caller-supplied dataset file and a declared SHA-256. `pipeline_v1/runner.py` only checks that the file exists and matches the hash.

No component parses a filing into a numeric panel, joins it to prices, or writes a research dataset. That work is manual and outside the repository. For about 100 experiments, this is the binding constraint, not the number of gates.

### 2.4 Human-authored records in the path

The custody path holds six human records. Two are per document; the rest are per scope or snapshot:

| # | Record | Author | Frequency |
| --- | --- | --- | --- |
| 1 | Quarry route registry | Owner | Scope |
| 2 | Quarry acquisition scope | Owner | Scope |
| 3 | Source Retrieval owner scope | Named human | Scope |
| 4 | Stop attestation | Named human | Snapshot (re-attested when stops change) |
| 5 | Quarry retrieval claims | Named human | Per receipt (per document) |
| 6 | Human inspection record | Named human | Per handoff |
| 7 | M review (six judgments) and `M_PASSED` disposition | Named human | Per candidate version |
| 8 | Level A review: eight signed checks plus external trust | Named human | Per packet |

A campaign of 100 hypotheses that each needs one primary document therefore needs about 200 per-document records, four scope-level records, 100 M reviews and a Level A review for any study that proceeds. That is not a 100-experiment system. It is a 10-document system with a 100-document ambition.

Some of this is deliberate and good: a named human must attest identity claims, and a human must judge M. The problem is the ratio of records to scientific decisions, and the fact that most records concern transfer and identity, not the economic object.

### 2.5 Where the controls do not reach

The controls are strongest on transfer provenance and weakest on the biases that break panel research:

- No dataset builder, so no as-of join, vintage column or delisting-return handling in code.
- No link-table validity check across a panel. Level A checks one join path for one study.
- No revision or restatement history. A value is "verified" against one source version.
- No automated coverage or missingness report over a panel.

These are the failure modes that Shumway (1997), Banz and Breen (1986) and Lyle, Siano and Yohn (2024) document. The design spends most of its effort on the document and little on the panel.

---

## 3. Why past investigations stopped

The repository preserves the reasons. They cluster into three groups.

| Record | Recorded stop | Group |
| --- | --- | --- |
| EXP004 (price momentum) | 26 execution gaps; exact-date provider-class/session-opening bars not certified; no no-fill policy | Execution and identity |
| EXP006 (SEC Item 2.02) | Historical population, acceptance-date provenance and cover-page identity failed | Population and identity |
| EXP007 (congressional purchases) | House-only original-source gate failed | Source coverage |
| SH09 (offshore predecessor cleanup) | Lease, excluded-asset and financial-support schedules omitted; two 403 denials; original motion not acquired | Document availability |
| F19 (assessment credits) | No same-state/cohort predictor–outcome join; annual, long-duration economics | Measurement join |
| Measurement campaign (8 families) | 0 of 8 original claims passed M; EF06 v2 passed only as a different, gross-book reformulation and was rejected for investment priority | Distinctive predictor |

The source and execution gates did their job: they stopped unsupported claims. The deeper pattern is that each hypothesis was investigated as a single documentary object, from a standing start, with no reusable panel behind it. Four of eight families could not produce one original field. The bottleneck is upstream evidence supply, not the strictness of the final gate.

The measurement campaign's own table makes this explicit: 19 original-source starts, 17 browser searches, 9.44 MiB downloaded, 0 full M passes, and a recommendation of zero further acquisition. That is honest. It also shows that the acquisition method cannot reach the research object at an acceptable rate.

---

## 4. Gap to the product vision

The vision is a system that conducts about 100 controlled experiments and accumulates knowledge. The current evidence layer is built for a smaller, different task: proving that one unusual document is what it claims to be.

| Vision need | Current state |
| --- | --- |
| Many hypotheses per unit time | One exact URL per attempt; 16 MiB cap; six human records |
| Reusable panel | No dataset builder, panel registry or vintage handling |
| Search for evidence | `source_search_v1` inspects supplied bytes only; no search dispatcher |
| Cheap primary source route | SEC APIs and bulk files exist but exceed transfer limits and are not wired |
| Licensed data | No licensing register; no route for WRDS, Sharadar or similar |
| Automated quality checks | None over datasets; manual review per document |
| Reproducible dataset versions | Pipeline hashes a supplied file; nothing builds or versions it |

Two governing assumptions are in tension. Measurement Gate M assumes a *distinctive documentary predictor*: one unusual field that makes the claim different. That is right for novelty hypotheses such as F19 or SH09. It is a poor fit for a factor study whose predictor is a known accounting or price field. Applying M to every hypothesis turns a novelty screen into a universal tax.

The second tension is between custody and science. Source Custody protects identity and transfer. It cannot tell you whether the number is right for the period, whether the security existed, or whether the field was later restated. Those are the questions a 100-experiment campaign asks.

---

## 5. External research

All sources were opened on 2026-12-09. Evidence type: **empirical**, **official** or **standard**.

| Source | Finding | Relevance and limitation | Type |
| --- | --- | --- | --- |
| [SEC EDGAR APIs](https://www.sec.gov/edgar/sec-api-documentation) (2025-04-08) | No key; submissions and XBRL JSON; nightly bulk ZIPs; typically under a minute behind filings. | Cheapest primary route. `frames` aligns facts to calendar periods; the SEC warns that reporting dates differ. Not point-in-time. | Official |
| [SEC fair access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) (2021-03-23) | Max 10 requests/second; declared User-Agent; unclassified bots refused. | Sets a safe ingestion limit. Does not license redistribution. | Official |
| [Banz and Breen (1986)](https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1986.tb04548.x) | Standard Compustat adds look-ahead and ex-post-selection bias; portfolio returns differ from an unbiased database. | Supports point-in-time data. US sample; mechanism still applies. | Empirical |
| [Shumway (1997)](https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1997.tb03818.x) | Missing delisting returns average about −30%; most negative delists are surprises. | A panel without them overstates returns. CRSP-specific. | Empirical |
| [Elton, Gruber and Blake (1996)](https://academic.oup.com/rfs/article-abstract/9/4/1097/1580100) | Funds that disappear do so after poor performance; survivorship bias is measurable. | Same logic for any universe that drops failures. Mutual funds, not equities. | Empirical |
| [Ince and Porter (2006)](https://onlinelibrary.wiley.com/doi/10.1111/j.1475-6803.2006.00189.x) | Naive Datastream use changes inferences; explicit screens restore CRSP-like results. | Cleaning rules must be explicit and versioned. International focus. | Empirical |
| [Lyle, Siano and Yohn (2024)](https://business.columbia.edu/sites/default/files-efs/imce-uploads/ADP/Fall%202024/Lyle%20Siano%20Yohn%202024.pdf) | Compustat re-standardisation adds look-ahead bias; variability about 100–144% of the prior figure; earnings sign flips about 14%. | Strongest recent case for vintage-aware fundamentals. Working paper. | Empirical |
| [Rewriting CRSP's History](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/rewriting-crsps-history-impact-of-altered-monthly-returns-on-asset-pricing/FBA15C0054A0B4A27D983E307A64149F) (2026-11) | Old and new CRSP tapes differ through reinvestment, revisions and IPO backfilling; unconditional premia barely move. | Record the tape version. Monthly returns. | Empirical |
| [WRDS Compustat Point in Time](https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/sp-global-market-intelligence) (2026-12-05) | `comp_pit` covers 1980-02 to 2026-11, updated quarterly. | Ready PIT fundamentals if access exists. Subscription; not verified here. | Official |
| [WRDS CRSP–Compustat link](https://wrds-www.wharton.upenn.edu/pages/wrds-research/database-linking-matrix/linking-crsp-with-compustat) | CCM is a separate product; link validity runs from `linkdt` to `linkenddt`. | Linking needs validity windows, not CUSIP matching. Subscription. | Official |
| [Sharadar terms](https://sharadar.com/terms) | Personal-use licence only; professional and institutional use are not permitted. | Cheap delisted-inclusive prices may not be usable. Terms change. | Official |
| [Sharadar prices](https://sharadar.com/prices) | 21,000 stocks and 10,000 funds, listed and delisted, from 1997; $9–$69 per month. | Possible low-cost panel. Not PIT fundamentals; licence restriction. | Official |
| [Alpha Vantage](https://www.alphavantage.co/support) | Free tier 25 requests/day; full history premium. | Too small for a campaign panel. | Official |
| [yfinance](https://github.com/ranaroussi/yfinance) | Unofficial; not affiliated with Yahoo; Yahoo's API is for personal use only. | Smoke tests only. No PIT guarantee; adjusted prices change. | Official |
| [OpenAlex API](https://help.openalex.org/api/authentication) (2026-11-29) | No key; free key gives 10× budget; 10/s keyless, 30/s with key; CC0 metadata. | Practical literature discovery. Imperfect coverage labels. | Official |
| [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication) | No signup; polite pool; 10 DOI lookups/s and 3 queries/s; most metadata CC0. | Reliable DOI and retraction metadata. Some abstracts copyrighted. | Official |
| [W3C PROV-O](https://www.w3.org/TR/prov-o/) (2013-04-30) | Standard vocabulary for entities, activities and agents. | Portable provenance shape; needs a profile. | Standard |
| [RO-Crate 1.3.0](https://zenodo.org/records/20720080) (2026-06-22) | JSON-LD packaging of data, code, context and reuse terms. | Inspectable outside this repository; heavier than JSON. | Standard |
| [FAIR principles](https://pmc.ncbi.nlm.nih.gov/articles/PMC4792175) (2016-03-15) | Findable, accessible, interoperable, reusable data with provenance and licences. | A checklist, not an implementation. | Standard |
| [Peng (2011)](https://www.science.org/doi/10.1126/science.1213847) | Reproducibility means data and code are available for re-analysis. | Dataset and build script belong in the artifact. Short perspective. | Empirical |

### What the evidence says together

For 100 experiments, the largest scientific risks are:

1. **Delisting and survivorship.** A panel that drops failed firms overstates returns (Shumway; Elton et al.).
2. **Look-ahead through restated fundamentals.** The value you see today was not public then, at sign-flip magnitude for some items (Lyle et al.; Banz and Breen).
3. **Link errors.** CUSIP reuse and link windows break joins silently (WRDS CCM).
4. **Tape and revision differences.** Results move when a vendor rewrites its own history (JFQA 2026).

None of the four is fixed by a better document custody record. All four are fixed in a dataset builder with vintages, delisting returns, link windows and versioned tapes. That is the central finding of this review.

---

## 6. Alternatives

| | A. Current document custody | B. Dataset-first, document-second | C. Automated crawler |
| --- | --- | --- | --- |
| Scientific validity | High on identity; low on panel bias | High on both if the builder checks vintages and delistings | Low without controls; silent errors likely |
| Cost per experiment | High: six records, manual extraction | Low: one build, reused | Low per page; high maintenance and legal risk |
| Time to 100 experiments | Not reachable | Reachable | Reachable but unsafe |
| Reproducibility | Strong per document | Strong per dataset version | Weak without extra work |
| Fit to vision | Poor | Good | Poor |

**Recommendation: B.** Keep the document path for the distinctive variable. Put the panel underneath it.

---

## 7. Recommendations

Priorities: P0 before the first campaign, P1 before or during initial validation, P2 after first results, P3 later.

**REC-EVID-1 — Dataset registry and manifest. EXTEND. P0.**
One `DATASET_MANIFEST_V001` per version: schema, row count, keys, as-of rule, source, retrieval date, licence, known gaps, build-script hash, file hashes. One owner approval binds the manifest, not each URL. The pipeline already binds a dataset by hash but records nothing about it. Benefit: one approval covers thousands of rows. Cost: about 200 lines and one schema. Risk: a weak manifest can launder a bad dataset. Validation: rebuild twice and require identical hashes; a deleted row must be refused.

**REC-EVID-2 — One licensed point-in-time panel. EXTEND. P0.**
Use CRSP/Compustat via WRDS if institutional access exists; otherwise SEC XBRL plus a licensed price source. Record the licence. Do not use yfinance or the Alpha Vantage free tier for campaign data. Benefit: removes the per-hypothesis acquisition start. Cost: subscription and setup; access unknown. Risk: terms may forbid redistribution, so data stays private. Validation: for 20 random firm-quarters, compare the stored value with the filing as of that date.

**REC-EVID-3 — Build the dataset builder first. EXTEND. P0.**
A deterministic builder for link windows, as-of joins, delisting returns, share adjustments and vintage selection, with a build report on coverage, missingness and exclusions. This is where the measured biases live. Benefit: the highest validity gain per line of code. Cost: 500–1,000 lines and a test panel. Risk: subtle join bugs. Validation: inject a delisting and a restatement; the builder must show the delisting return and the old value on the old date.

**REC-EVID-4 — Dataset-level custody for bulk data. SIMPLIFY. P1.**
Keep `QUARRY_RETRIEVAL_CLAIMS_V001` for a hand-read document. For a licensed panel, accept one dataset-level record with vendor, version and licence. A vendor panel's identity is not in doubt; its version is. Benefit: removes hundreds of records. Cost: one schema variant. Risk: less per-document scrutiny. Validation: a changed vendor version must be refused.

**REC-EVID-5 — Event-driven stop attestation. SIMPLIFY. P1.**
Attest the stop inputs once per scope and re-attest only when a new stop record appears. Keep software stops additive and never removable by software. The current rule re-attests when any new `*stop*.json` appears, even when unrelated, which turns a safety rule into a recurring tax. Benefit: fewer interruptions. Cost: a small change in `stops.py`. Risk: a stale snapshot. Validation: an unrelated stop file must not block; an affected host must still refuse.

**REC-EVID-6 — Add an authorised search route. EXTEND. P1.**
A bounded search over EDGAR full text (since 2001), OpenAlex and Crossref, with a query budget and recorded results. Search results are candidates, not evidence. Scout and Discovery cannot find sources today; `source_search_v1` only inspects supplied bytes, so every past campaign used browser search outside the system. Benefit: cheaper discovery and a real audit trail. Cost: moderate. Risk: drift and rate limits. Validation: replay a fixed query set and require the same candidates.

**REC-EVID-7 — Automatic dataset quality gates. EXTEND. P1.**
Checks on every version: schema, duplicate keys, coverage by period, missingness, restatement count, delisting coverage, link-window violations. Human review of documents does not scale; mechanical checks do. Benefit: catches expensive errors early. Cost: low to moderate. Risk: false confidence if checks are shallow. Validation: seed each defect in a fixture; every one must fail.

**REC-EVID-8 — Cap the document path at one primary source per hypothesis. OPTIMISE. P1.**
Use Source Retrieval and Quarry for the distinctive variable only, with a per-hypothesis document budget. The path is good at what it does but too expensive to be general. Benefit: keeps the strongest control where it matters. Cost: none. Risk: a claim may need two documents. Validation: track documents per completed experiment.

**REC-EVID-9 — Tier the Level A review by mode. SIMPLIFY. P2.**
`EXPLORATORY` studies need three signed checks: source meaning, historical join, selection history. `CONFIRMATORY` studies keep all eight plus external trust. Eight checks are proportionate for a result treated as evidence, not for a labelled exploratory association that cannot authorise anything. Benefit: makes the first campaign possible without weakening confirmatory standards. Cost: a small gate change. Risk: over-reading exploratory output; the label and `authorises: []` already guard this. Validation: three checks verify an exploratory packet and refuse a confirmatory one.

**REC-EVID-10 — M as a novelty screen, not a universal gate. OPTIMISE. P2.**
Exempt hypotheses on a registered panel with known fields from the distinctive-predictor requirement. Keep all six for documentary and reformulated claims. M was created for unusual economic objects. Benefit: removes a false blocker. Cost: a rules version and a test. Risk: a weak hypothesis could pass as "standard". Validation: a panel claim must still pass units, outcome, join, timing and materiality.

**REC-EVID-11 — Fold `source_search_v1` into Quarry, or retire it. CONSOLIDATE or REMOVE. P2.**
Its only capability is inspecting supplied bytes, which Quarry export also does with stricter provenance. Two paths invite drift. Benefit: less code. Cost: low. Risk: historical tests change. Validation: the public suite passes with one path.

**REC-EVID-12 — Rights and licence register. EXTEND. P2.**
Record access, use and redistribution rights per source, with the exact terms and date checked. Sharadar excludes professional use; WRDS restricts redistribution; SEC content is public but not a blanket licence. Benefit: avoids a legal problem after the science. Cost: low. Risk: terms change. Validation: the builder refuses a dataset without a rights record.

**REC-EVID-13 — Portable provenance export. EXTEND. P3.**
Add a PROV/RO-Crate-compatible export next to the JSON. The current records are excellent but readable only by this code. Benefit: easier external audit. Cost: moderate. Risk: a second format to keep correct. Validation: an external RO-Crate validator accepts a synthetic package.

---

## 8. The smallest credible evidence pipeline for 100 experiments

**Answer.** Four components, in this order:

1. **Dataset registry and builder.** One licensed panel, one manifest, one deterministic build, automatic quality checks, a rights record. Built once, reused by every experiment.
2. **Experiment binder.** Each hypothesis binds a dataset version, as-of rule, predictor, outcome, baseline and falsifier. Crucible, Whetstone and Temper already do this. No new gate is needed.
3. **Primary-document path.** Source Retrieval, Custody and Quarry, used once per hypothesis where a distinctive variable needs an original. One claims record, one inspection.
4. **Tiered review.** Mechanical checks plus M for documentary claims; three signed checks for exploratory studies; eight plus trust for confirmatory studies.

Everything else is optional for the first campaign.

**Keep unchanged.** Named-human claims for hand-read documents. Software stops that are additive and never removed by software. The hash-chained ledger. The refusal to fabricate missing values. The separation of `PASS`, `FAIL` and `NOT_COMPUTED`.

**Simplify or remove.**

| Control | Verdict | Reason |
| --- | --- | --- |
| Per-receipt claims for bulk licensed data | Simplify | Identity is a vendor question |
| Stop attestation per snapshot | Simplify | Event-driven attestation gives the same protection |
| 16 MiB and 32-request limits for dataset transfer | Replace | They fit single documents, not panels |
| Redirect refusal for vendor downloads | Review | Legitimate CDNs redirect; handle allowlisted hosts |
| M as a universal gate | Optimise | It is a novelty screen |
| Eight signed checks for exploratory work | Tier | Proportionate only for confirmatory results |
| `source_search_v1` | Consolidate or remove | Duplicates Quarry inspection without adding search |

**Must not be removed.** The ban on fabricating missing outcomes; the distinction between missing data and a falsified mechanism; human authority over M and dispositions; the refusal to let an assistant sign.

---

## 9. Uncertainties

- **No live retrieval has run.** The transport is tested on a loopback TLS server. Real DNS, CDNs, rate limits and robots.txt behaviour are unverified.
- **Access is unknown.** I cannot tell whether the owner has WRDS, CRSP or Compustat access. REC-EVID-2 depends on it.
- **Licence terms change.** Sharadar's terms and prices were read on 2026-12-09. They may differ later.
- **Historical reports were read in summary.** The EXP004 26-gap detail, EXP006 provenance chain and EXP007 House gate were not re-audited line by line. Their verdicts classify the stop type; they do not re-open it.
- **No throughput measurement exists.** The record count is derived from the contracts and documented flow, not a timed live run. The 100-experiment estimate assumes one document per hypothesis.
- **The dataset-first design is untested here.** Its validity claim rests on the cited empirical work and on where the biases occur. It needs the PIT audit in REC-EVID-2 and the defect tests in REC-EVID-3 and REC-EVID-7.

**Bottom line.** The evidence controls are well built and honestly documented. They protect the wrong layer for a 100-experiment campaign. Move the scientific safeguards to the dataset: vintages, delisting returns, link windows, versioned builds and mechanical quality checks. Keep the document path for the one unusual field that makes a hypothesis different. That change, not another gate, is what makes the campaign possible.
