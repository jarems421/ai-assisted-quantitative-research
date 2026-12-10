# Data access and licensing V002: the exact owner action plan

**2026-12-10. RESEARCH AND PLANNING ONLY. NO SUBSCRIPTION, CONTRACT, DOWNLOAD OR ACQUISITION HAPPENS IN THIS REPOSITORY.** For a second-year Mathematics undergraduate at Loughborough University. Every URL in this note was opened on 2026-12-10 unless it says otherwise.

This note replaces the strategy in `docs/data_access_v001.md` with an exact plan. It answers four questions:

1. What must a real panel contain to pass the builder?
2. Who must the owner ask, and what exactly must the owner ask?
3. What does each answer unlock in the readiness table?
4. What happens if the answer is no?

Every institutional route is `UNCONFIRMED` until a named person gives a written answer. This note does not confirm access. It does not assume a licence. It does not name a contact person, because a role can change and a person cannot be verified from a public page.

---

## 1. What the builder needs, exactly

The builder is `src/research/lab_v1/pit.py`. It reads five local CSV files and one JSON spec. It fetches nothing.

### 1.1 The five input files

Column names in `security_master`, `corporate_actions`, `delistings` and `fundamentals` are fixed. Only `prices` uses the names declared in `spec.columns`.

| File | Required | Required columns | Supplied by |
| --- | --- | --- | --- |
| `prices.csv` | Yes | `date, entity, sec_id, price, available_at, ingested_at` (or the names declared in `columns`) | Vendor price extract |
| `security_master.csv` | Yes | `entity, sec_id, symbol, valid_from, valid_to` | Vendor identifier history, or the owner |
| `corporate_actions.csv` | No | `entity, ex_date, split_ratio` | Vendor actions table |
| `delistings.csv` | No | `entity, delist_date, delisting_return` | Vendor delisting table |
| `fundamentals.csv` | No | `entity, period_end, published_at, vintage, value` | Vendor as-reported fundamentals |

Rules that the builder enforces on these files:

- One row per `(date, entity)` in prices. A duplicate is refused. An identical duplicate is refused with `DUPLICATE_KEY`. A conflicting duplicate is refused with `CONFLICTING_DUPLICATE_KEY`.
- `price` must be positive and finite.
- `available_at` must not be later than `date`.
- `ingested_at` must not be earlier than `available_at`.
- Every price row must sit inside a `(entity, sec_id)` window in the security master.
- No price may fall after a declared `delist_date` for that entity.
- `published_at` must not be earlier than `period_end` in fundamentals.
- Two fundamentals rows for one `(entity, period_end, published_at)` are refused as `AMBIGUOUS_VINTAGE`.
- A split ratio of exactly 1.0 is refused. Two different ratios on one `ex_date` are refused.
- A `value` of one fundamentals file is one signal. Extra columns are ignored and reported in `ignored_columns`. A second fundamental metric needs a second dataset version.
- `price_adjusted` and `return` adjust for splits only. They do not adjust for cash dividends or spinoffs.
- The target is blank until its horizon closes. `target_realised_at` uses the realisation clock.
- A licensed panel needs a custody record. The spec is refused without one.

### 1.2 The spec fields

| Field | Allowed values | Who supplies it |
| --- | --- | --- |
| `schema` | `LAB_PIT_SPEC_V001` | Owner |
| `dataset_id` | Text | Owner |
| `version` | Text, default `001` | Owner |
| `fixture` | `SYNTHETIC`, `PUBLIC`, `LICENSED`, `RETROSPECTIVE` | Owner |
| `source.kind` | `SYNTHETIC_FIXTURE`, `PUBLIC_DOCUMENT`, `PUBLIC_MARKET`, `LICENSED_VENDOR`, `UNKNOWN` | Owner |
| `source.name` | Text, the exact product name and version | Owner |
| `source.licence` | Text, the exact licence name. A licensed vendor needs a value other than `UNKNOWN` | Owner |
| `source.received_at` | Text, up to 40 characters. The builder does not parse it as a date | Owner |
| `source.custody` | `record`, `custody_id`, `record_sha256` | Owner, from dataset custody |
| `columns.date`, `.entity`, `.price`, `.available_at` | Column names in `prices.csv` | Owner |
| `columns.sec_id`, `.ingested_at` | Optional column names. The defaults are `sec_id` and `ingested_at` | Owner |
| `universe.description` | Text | Owner |
| `universe.survivorship` | `POINT_IN_TIME` or `UNKNOWN` | Owner |
| `inputs.prices`, `.security_master` | Relative paths | Owner |
| `inputs.corporate_actions`, `.delistings`, `.fundamentals` | Relative path or `null` | Owner |
| `policy.schema` | `LAB_PIT_POLICY_V001` | Owner |
| `policy.decision_clock` | `AVAILABLE_AT` or `INGESTED_AT` | Owner. See §2.4 |
| `policy.delisting` | `REQUIRE_RETURN` or `DECLARED_ABSENT` | Owner |
| `policy.feature_lag_days` | Integer 0 to 30. Default 1 | Owner |
| `policy.target_horizon_rows` | Integer 1 to 60. Default 1 | Owner |
| `policy.adjust_prices` | Boolean. Default true | Owner |
| `policy.minimum_entities` | Integer, at least 2 | Owner |
| `policy.minimum_history_days` | Integer, at least 2 | Owner |
| `policy.minimum_period_fraction` | Number 0 to 1 | Owner |
| `policy.minimum_coverage` | Number 0 to 1 | Owner |
| `policy.max_abs_daily_return` | Positive number | Owner |
| `policy.maximum_extreme_returns` | Integer, at least 0 | Owner |
| `known_defects` | List of strings, each up to 500 characters | Owner |

The builder refuses a spec that omits any quality limit. It does not supply a default limit. A weak declared limit passes a weak panel. The limit is a declaration, not a scientific certification.

---

## 2. The minimum data specification

### 2.1 Fields by research question class

| Requirement | Cross-sectional panel study | UK documentary study | Confirmatory extension |
| --- | --- | --- | --- |
| Unadjusted daily close | Yes | No | Yes |
| Split-adjusted series | Derived from `corporate_actions` | No | Derived |
| Cash dividends | Not modelled. Declare the limitation | No | Not modelled |
| Delisting date | Yes | No | Yes |
| Delisting return | Yes, or the deliverable is retrospective only | No | Yes |
| Security master with `valid_from` and `valid_to` | Yes | Optional | Yes |
| As-reported fundamentals with a publication date | Yes | Not needed | Yes |
| One value column per dataset version | Yes | Not applicable | Yes |
| Public filing date for each fundamental | Yes, `published_at` | Not applicable | Yes |

### 2.2 Minimum date range

Use at least ten years of daily prices, about 2,520 trading rows per entity. Use at least eight years of as-reported fundamentals.

Reason: each Whetstone fold needs a training window, a purge for the target horizon, and a test window. The confirmation period must start after the selection period ends. A shorter panel cannot give both periods enough rows.

These figures are an engineering recommendation. The builder does not enforce them. The declared quality limits and the fold minimum decide what runs.

### 2.3 Minimum entity count

The builder requires `minimum_entities` to be at least 2. That is a structural floor, not a scientific one.

For a cross-sectional quantile study, declare at least 500 entities with at least 250 daily observations each. Fifty names per decile is the smallest cross-section that a decile sort can use.

The `PERIOD_COVERAGE` gate needs at least two entities on the declared share of dates. The default recommendation is 0.95.

### 2.4 The decision clock, and why a bulk extract must not use `INGESTED_AT`

The builder computes each row's usable time as the latest of three times: `available_at`, the decision-clock value, and the fundamental's `published_at`. Then it refuses the row if that time is later than the trade date.

A bulk extract downloaded in 2026 was not ingested on the historical trade date. Under `decision_clock: INGESTED_AT` every historical row is refused with `ROW_AVAILABLE_AFTER_DECISION`.

So a retrospective bulk extract must declare `decision_clock: AVAILABLE_AT`. That setting says: trust the vendor's availability timestamp. It does not prove the timestamp is true. Record that trust in `known_defects` and in the custody record.

Only a live feed can honestly use `INGESTED_AT`.

### 2.5 A price file without delisted names fails

The `DELISTING_COVERAGE` gate fails in two cases:

- An entity stops before the panel ends and has no delisting record. The gate counts it as an unlisted death.
- An entity has a delisting record but its final row has a blank `delisting_return`.

A failing gate makes the quality report `FAIL`. A `FAIL` panel is refused for a pilot. The reason is not bookkeeping. Shumway (1997) documents that delists for bankruptcy and other negative reasons are generally surprises, that correct delisting returns are missing for most negative delistings since 1962, and that the omitted returns are large. A panel that drops those names therefore overstates returns.

The builder never fills a zero. A declared zero would recreate the bias that the gate reports.

### 2.6 Vendor field mapping

| Builder field | CRSP | Sharadar | Note |
| --- | --- | --- | --- |
| `price` | `PRC` (absolute value) | `closeunadj` | Must be the raw traded price |
| `price_adjusted` | Derived | Derived | The builder divides pre-ex-date prices by the split |
| `return` | Derived | Derived | A price return, not a total return |
| `date` | `date` | `date` | |
| `available_at` | `date` | `date` | A close price is available at the close of its own date |
| `ingested_at` | Extract date | Extract date | Must be at or after `available_at` |
| `entity`, `sec_id` | `PERMNO` | `ticker` | PERMNO is never recycled. A Sharadar delisted ticker gets a numeric suffix |
| `valid_from`, `valid_to` | CRSP header begin and end dates | Sharadar `actions` listing and delisting dates | |
| `ex_date`, `split_ratio` | CRSP distributions, split codes | Sharadar `actions`, split rows | |
| `delist_date` | `DLSTDT` | Sharadar `actions`, delisting rows | |
| `delisting_return` | `DLRETX` | **Not supplied** | Use `DLRETX` because it excludes dividends, which matches the price-return convention. Sharadar gives delisting dates and reasons, not returns |
| `period_end` | `datadate` | `reportperiod` | |
| `published_at` | The filing date if the product supplies one. `comp_pit` also supplies effective and through dates | `date` for AR dimensions | Sharadar states that AR dates are the SEC filing date. Confirm the exact Compustat variables after login |
| `vintage` | Preliminary, original or restated label | `dimension` (`ARQ`, `ARY`, `ART`) | One dimension per file |
| `value` | One Compustat item | One SF1 item | One value column per dataset version |

Do not put a fully adjusted vendor close into `price`. Sharadar `close` is split-adjusted. `closeadj` also adjusts for dividends and spinoffs. Both would be adjusted twice.

---

## 3. The exact request list, in order

Send request 1 first. It decides whether requests 2 to 4 are needed.

### 3.1 Request 1: the Library, for the Academic Librarian of Loughborough Business School

| Item | Detail |
| --- | --- |
| Who | The Academic Librarian for Loughborough Business School. The Library staff directory lists this role. Send to `Library@lboro.ac.uk` and ask for that role by name. |
| Route | Email. The Library also offers an appointment booking link on the Business subject guide. |
| Products to name | LSEG Workspace for Students and LSEG Workspace for Academia – Campus; Datastream and Datastream Web Service; WRDS, with the products CRSP US Stock Databases, Compustat Point-in-Time (`comp_pit`) and CRSP/Compustat Merged; Bloomberg Terminal for Education; S&P Capital IQ. |
| Question 1 | Which of these products does the University license today? |
| Question 2 | May an undergraduate student hold an individual named account? |
| Question 3 | Does the licence permit a bulk extract or an API extract? |
| Question 4 | May extracted rows be retained on a personal machine after the project ends? |
| Question 5 | Is off-campus access available through the University VPN with multi-factor authentication? |
| Question 6 | Does the licence permit use in independent research, or only in teaching and coursework? |
| Question 7 | May derived results be published? May raw rows be published? |
| Evidence to keep | The reply email, saved as a file in the git-ignored `.research/data-access/` folder. Record the sender's role, the date, and the exact product names. |
| Turnaround | One to five working days. No service level is published. |
| Status | `UNCONFIRMED` |

The Library's databases page states that digital resources are reachable from any device, and that off-campus access uses the Cisco AnyConnect VPN with multi-factor authentication. That is a statement about access method, not about a specific product licence.

### 3.2 Request 2: the WRDS institutional representative

| Item | Detail |
| --- | --- |
| Who | The WRDS Representative for Loughborough University. No name or address is published. |
| Route | Submit the WRDS registration form and choose Subscriber `Loughborough University`. The request goes to the local Representative for approval. If the Representative is unknown, ask the Library or the Business School research office to identify the role. |
| Products to name | CRSP US Stock Databases; Compustat Point-in-Time (`comp_pit`); CRSP/Compustat Merged; Compustat Unrestated Quarterly (`comp_urq`). |
| Question 1 | Is CRSP licensed at Loughborough? |
| Question 2 | Is `comp_pit` licensed at Loughborough? |
| Question 3 | Will you approve a `Students (Masters / Undergrad)` account for this owner? |
| Question 4 | If not, will you approve a `Research Assistant (Supervised students only)` account with a faculty sponsor? |
| Question 5 | Does the local subscription agreement permit a bulk extract and local retention? |
| Question 6 | Which citation must appear in any output? |
| Evidence to keep | The approval or refusal email. Save it with the date and the account type. |
| Turnaround | A few business days. WRDS publishes no service level for approval. |
| Status | `UNCONFIRMED` |

Two published facts matter here. Loughborough University appears on the WRDS registration subscriber list. That proves the University is a WRDS subscriber. It does not prove that CRSP or `comp_pit` is licensed.

WRDS publishes that undergraduate and Masters accounts are disabled during the extended break between semesters. WRDS also publishes that IP ranges which include student housing are not eligible. Plan the work inside term time.

### 3.3 Request 3: LSEG, for Workspace and Datastream

| Item | Detail |
| --- | --- |
| Who | The Library, as the purchasing route. LSEG Academia sales is the vendor route. |
| Route | Ask request 1 first. If the University has no licence, use the LSEG Academia contact form or the Europe sales line. A student cannot buy an individual academic licence. |
| Products to name | LSEG Workspace for Students, with the Datastream add-on; LSEG Workspace for Academia – Campus; full Workspace with Datastream; Datastream Web Service. |
| Question 1 | Is any Workspace product licensed at Loughborough? |
| Question 2 | Which product is licensed? Workspace for Students offers Datastream as an add-on. Workspace for Academia – Campus excludes Datastream completely. |
| Question 3 | How many named users does the licence allow? |
| Question 4 | Is an API or bulk extract included? |
| Question 5 | Is off-campus use allowed? |
| Question 6 | What are the redistribution and retention terms? |
| Question 7 | Is the Datastream monthly data-point ceiling raised above the student default? |
| Evidence to keep | The written licence confirmation, or the LSEG service description section that applies. |
| Turnaround | Weeks, if a new purchase is needed. Same week if a licence already exists. |
| Status | `UNCONFIRMED` |

Published limits to check in any answer:

- LSEG states that Workspace for Academia – Campus does not offer add-ons such as Datastream, SDC Platinum or AMR. Its exclusion list names DataStream explicitly.
- LSEG states that Workspace for Students offers Datastream as an add-on.
- LSEG publishes a Datastream ceiling for students of **10 million data points per calendar month**. The professor and researcher ceiling is unlimited. One university library states that the student ceiling has no possible extension.
- LSEG states that Datastream content can be accessed through APIs. A particular university licence can still withhold API access. One university library states that its Workspace licences include Datastream but that no Datastream API is available. Treat API rights as local, not global.
- LSEG states that Workspace is "an individual information service for the use of the licensed user only".
- One university library publishes its Workspace limits as individual use, derived data for individual use, and distribution of insubstantial portions in a non-systematic manner. It defines non-systematic as not machine-generated and not regularly created. If Loughborough's licence has the same wording, an automated bulk panel extract is not permitted.

**What the ceiling means in practice.** A 500-entity, ten-year daily panel has about 1.26 million rows. Five price points per row is about 6.3 million data points. That is one build under the student ceiling, with little room for a second metric or a re-download. A 1,000-entity panel would exceed it. This is arithmetic on the panel design, not a vendor statement.

**The extraction route matters.** One university library states that Datastream has no API, that student licences run for 7 days and cannot be renewed or reserved, and that the only route is the desktop Excel add-in. If Loughborough has the same terms, the extract is a manual Excel export. That is not fatal, because `pit-build` retains the exact input bytes and `pit-verify` re-derives from them. But record the extraction route in `known_defects`, and save the exact CSV that enters custody. A manual export cannot be re-run by this repository.

### 3.4 Request 4: Bloomberg

| Item | Detail |
| --- | --- |
| Who | The Library or the Business School trading room, for terminal access. Bloomberg for Education is the vendor route. |
| Route | Ask the Library whether Bloomberg terminals exist on campus. |
| Products to name | Bloomberg Terminal for Education. |
| Question 1 | Are Bloomberg terminals available to undergraduates? |
| Question 2 | Is remote access allowed? |
| Question 3 | Is any data export permitted? |
| Question 4 | May exported rows be stored in a local database? |
| Evidence to keep | The licence addendum text, or the Library's written answer. |
| Turnaround | Same day, if terminals exist. |
| Status | `UNCONFIRMED`, and probably `NOT_SUITABLE` |

Expect a refusal for the panel. Two published examples show why. Imperial College London states that it cannot offer remote access under its licence, and that its Bloomberg data addendum requires exported data to be used on the station where it was exported, and forbids further distribution into a third-party application on the user's own device. Harvard Business School states that exported data must be used only on the terminal from which it was downloaded, and that no data, raw or derived, may be disseminated from the terminal.

Bloomberg for Education terms also prohibit storing Data in a database.

So Bloomberg can support a hand-read check. It cannot supply a daily panel to the builder.

---

## 4. The fallback route, exactly

Use this route only after request 1 and request 2 return a refusal or no answer.

| Item | Detail |
| --- | --- |
| Product | Sharadar Bundle, full history |
| Price | US$69 per month or US$499 per year, checked 2026-12-10 |
| Tables included | `stocks` (SEP), `fundamentals` (SF1), `actions`, `tickers`, and the other tables in the bundle |
| Delivery | HTTPS API with a personal key, or a bulk CSV download |
| History | Prices to December 1997. Fundamentals to January 1998 |
| Delisted names | Included. About 21,000 tickers |
| As-reported fundamentals | Yes. `ARQ`, `ARY` and `ART` exclude restatements and are time-indexed to the SEC filing date |
| Licence | Personal Use License Terms |

The exact clauses that limit use:

- "This License is granted solely to natural persons for personal use."
- "You may not use the Services or the Services Data (or any derivation of the Services Data) for professional, commercial, institutional, or organizational purposes of any kind."
- "This License is not available to legal entities or institutions. You may not accept these License Terms on behalf of a company, partnership, trust, fund, educational institution, non-profit, government body, or any other organization."
- "Accounts and subscriptions are personal and non-transferable."
- "You may not publish, distribute, share, sell, rent or license the Services Data, any part of it, or any derived data from which part of it can be reconstructed", except limited display with the attribution "Data from Sharadar.com".
- "Rebased, rescaled, reformatted or otherwise simply transformed copies of the Services Data remain Services Data."
- On termination, delete all copies within thirty days. A paid annual period or twelve monthly periods allows a Retained Copy under the same terms.

**One open question the owner must ask Sharadar in writing.** The licence forbids institutional purposes and use "by or within" an educational institution. A personal research project by an enrolled student is not obviously either. Ask `connect@sharadar.com` this exact question: "May an individual student use a personal subscription for an independent, unpublished, non-commercial research project while enrolled at a university?" Keep the answer. Do not assume a yes.

### 4.1 What must never be committed

- Never commit vendor rows to git. The repository is public.
- Never commit the API key. Keep it in an environment variable or the DPAPI store.
- Never commit the custody record with a terms hash that contains vendor text.
- Keep the extract in a git-ignored folder. Keep the retained copy only while the licence allows it.

### 4.2 What the fallback route cannot supply

Sharadar supplies delisting dates and delist reasons. It does not supply a delisting return.

`delistings.csv` needs `delisting_return`. Without it, the final row of each delisted entity stays blank and `DELISTING_COVERAGE` fails.

Three honest options remain:

1. Record the panel as `RETROSPECTIVE` with `policy.delisting: DECLARED_ABSENT`. It cannot pass `LIVE_PILOT`. It can support a labelled retrospective study.
2. Estimate a delisting return from the last traded price and a declared assumption. Put the assumption in `known_defects`, word for word. Do not call it a measured return. Expect the eligibility check to refuse it for `LIVE_PILOT`.
3. Get a delisting-return source. CRSP `DLRETX` or `DLRET` is the reference. That needs request 2 to succeed.

---

## 5. What each answer unlocks

| Answer | Readiness effect | Next command |
| --- | --- | --- |
| Library confirms no licence for any product | R-03 stays `EXTERNALLY BLOCKED`. E-06 stays `FAIL` | Go to §4 |
| Library confirms a Workspace or Datastream licence with extract rights | R-03 becomes `PARTIAL` with a written record. E-06 still `FAIL` until an extract is built | Record custody, then build |
| WRDS confirms CRSP and `comp_pit`, and approves an account | R-03 becomes `PARTIAL`. The best scientific route is open | Record custody, then build |
| WRDS refuses an undergraduate or RA account | R-03 stays blocked. Ask whether a class account under a module is possible | Go to §4 or §6 |
| Sharadar purchase, and Sharadar confirms personal student research is permitted | R-03 becomes `PARTIAL` with a personal-licence record. E-06 still `FAIL` until a panel is built | Record custody, then build |
| Any extract exists and the panel builds and verifies | E-06 moves from `FAIL` to `PARTIAL` for that dataset version. R-01 gains its first real panel | Run eligibility, then the handoff |

R-03 and E-06 are defined in `reports/evidence_infrastructure_v001/READINESS.md`.

### 5.1 The exact command sequence after a licensed extract exists

Run these from the repository root, inside the worktree. None of them downloads anything.

1. Write a custody specification. It needs `dataset_id`, `version`, `vendor.name`, `vendor.product`, `vendor.delivery`, the `licence` block, the `coverage` block, the `receipt` block with the extract hash and byte count, and at least one limitation.

2. Record custody, create-once:

```sh
python -m src.research.lab_v1 dataset-custody --spec custody-spec.json --out custody.json
```

The command calls `dataset_custody.build(spec_path, out)` and adds nothing. The function remains the only implementation. A second run against the same output path is refused with `CUSTODY_EXISTS`.

3. Write the panel spec, then build:

```sh
python -m src.research.lab_v1 pit-build --spec data/panel/spec.json --out data/panel/v001
```

4. Re-derive the panel and the quality report from the retained inputs:

```sh
python -m src.research.lab_v1 pit-verify --manifest data/panel/v001/manifest.json
```

5. Check eligibility for the intended purpose:

```sh
python -m src.research.lab_v1 pit-eligibility --manifest data/panel/v001/manifest.json --purpose LIVE_PILOT
```

The purpose labels are `DEMO`, `RETROSPECTIVE_PILOT` and `LIVE_PILOT`. The eligibility check is new on this branch. If the branch names a purpose differently, run the command's own help first.

6. Build the investigation handoff, which now carries the eligibility result:

```sh
python -m src.research.lab_v1 investigation --request request.json --out handoff
python -m src.research.lab_v1 investigation-verify --handoff handoff/handoff.json
```

No purchase, contract or download happens in this repository at any step. The owner obtains the extract outside the repository. The repository only records what the owner obtained, hashes it, and refuses a mismatch.

---

## 6. Credible alternatives if WRDS is refused

| Alternative | What it supplies | Required field it does not supply | Refusal it triggers |
| --- | --- | --- | --- |
| FAME (Library) | UK and Ireland company accounts, ownership | Daily prices; delisting returns; a publication date per restatement | `DELISTING_COVERAGE` fails. The panel has no return series, so it supports a documentary claim only |
| Orbis (Library) | Global private and listed company financials, ownership | Daily prices; delisting returns | Same as FAME. It is a company-accounts source, not a return panel |
| SEC Financial Statement Data Sets | As-filed US financial statements from January 2009, with filing metadata | Daily prices; delisting returns; a security master with validity windows | `DELISTING_COVERAGE` and `ENTITY_COVERAGE` fail. It supplies the fundamentals column only |
| SEC `companyfacts` | Filing-level facts with accession and filing dates | Daily prices; delisting returns | Same. Build a vintage from filing dates, never from `frames` |
| Sharadar personal bundle | Prices with delisted tickers, splits, delisting dates, as-reported fundamentals | `delisting_return` | `DELISTING_COVERAGE` fails unless the return is measured or the panel is declared retrospective |
| Norgate US Platinum | Prices with delisted names and index membership history | As-reported fundamentals; delisting returns | `RIGHTS_RECORD` or `DELISTING_COVERAGE` fails. Its licence is personal and its fundamentals are current only |

A free-only route cannot support a survivorship-bias-free return panel. State that plainly in any plan that uses one. Do not call such a panel `LIVE_PILOT`.

One practical fallback for the documentary workstream: use Companies House and the FCA National Storage Mechanism for UK filings. Those are free and as filed. They support a documentary claim with a named human review. They do not support a cross-sectional return panel.

---

## 7. The checklist

Work top to bottom. Do not start a later step before the earlier answer is in writing.

- [ ] **Day 1.** Save a folder `.research/data-access/`. Confirm it is git-ignored. Record today's date in a `log.md`.
- [ ] **Day 1.** Send request 1 to `Library@lboro.ac.uk`, addressed to the Academic Librarian for Loughborough Business School. Use the seven questions in §3.1.
- [ ] **Day 1.** Ask the Business School research office, in the same email or a second one, whether a faculty sponsor is available for a WRDS Research Assistant account.
- [ ] **Day 1.** Check the Library A–Z listing for FAME, Orbis and Orbis M&A. Record the result. Do not record a product as absent unless the listing was read in full.
- [ ] **Day 2 to 5.** Save the Library reply. Record each answer as `YES`, `NO` or `UNCONFIRMED`.
- [ ] **After the Library reply, if WRDS is plausible.** Submit the WRDS registration form with Subscriber `Loughborough University` and user type `Students (Masters / Undergrad)`. Ask the four product questions in §3.2 in the same email to the Representative.
- [ ] **After the WRDS reply.** If approved, log in and confirm that `crsp` and `comp_pit` schemas are visible. Record the schema names and the date.
- [ ] **If WRDS is refused.** Send request 3 to the Library, then to LSEG Academia sales if needed. Ask whether the licence includes Datastream and an extract right.
- [ ] **If a Workspace licence exists.** Ask for the exact clause on bulk export, retention and redistribution. Save it.
- [ ] **Day 1 to 3, in parallel.** Ask the Library about Bloomberg terminals. Expect in-person only and no export. Record the answer.
- [ ] **If requests 1 to 3 all fail.** Email `connect@sharadar.com` with the student-permission question in §4. Do not buy first.
- [ ] **If Sharadar says yes.** Buy one month of the full-history bundle. Test one extract against the builder before paying for a year.
- [ ] **After any extract.** Write the custody specification and run `python -m src.research.lab_v1 dataset-custody --spec custody-spec.json --out custody.json`. Save the record.
- [ ] **After custody.** Write the panel spec. Set `decision_clock: AVAILABLE_AT` for a bulk extract. Declare all six quality limits.
- [ ] **After the spec.** Run `pit-build`, then `pit-verify`. Save both outputs.
- [ ] **After verification.** Run `pit-eligibility` for `LIVE_PILOT`, or for `RETROSPECTIVE_PILOT` if the delisting return is declared absent.
- [ ] **After eligibility.** Update the R-03 and E-06 rows with the record hash and the date. Do not mark either criterion `PASS` without a written answer and a verified panel.
- [ ] **Before publishing anything.** Re-read the licence clause on redistribution. A personal licence does not permit sharing raw rows.

---

## 8. Corrections to V001

| V001 statement | Correction | Evidence |
| --- | --- | --- |
| "the School of Business and Economics" | The Library staff directory calls it **Loughborough Business School**. Use that name in the request. | Library staff contacts page |
| LSEG Workspace and Datastream treated as one product | LSEG sells them separately. Workspace for Academia – Campus excludes Datastream as an add-on. | LSEG service description, Appendix 1 |
| "There is no Datastream API available" (implied as a product fact) | LSEG states that Datastream content can be accessed through APIs. One university reports no API under its own licence. API rights are local. | LSEG Academia page; Warwick library guide |
| "missing delisting returns average about −30%" | Not confirmed on the publisher page read here. The abstract states that negative delists are generally surprises, that correct returns are missing for most negative delistings since 1962, and that the omitted returns are large. Quote the abstract, not a number. | Wiley DOI page for Shumway (1997) |
| `python -m src.research.quarry_v1.dataset_custody record --spec ...` | No such command exists. The route is `dataset_custody.build(spec_path, out)`, reached from the Lab CLI as `python -m src.research.lab_v1 dataset-custody --spec ... --out ...`. | `src/research/quarry_v1/dataset_custody.py`; `src/research/lab_v1/__main__.py` |
| "the dataset must declare `delisted_included: false`" | That field belongs to the custody record's `coverage` block, not the panel spec. The panel-spec equivalent is `policy.delisting: DECLARED_ABSENT` plus a `known_defects` entry. | `pit.py`, `dataset_custody.py` |
| Sharadar prices listed as monthly only | Annual prices are also published: US$99 for 5 years, US$199 for 10 years, US$299 for full history on the Prices table. The Bundle is US$499 per year for full history. | Sharadar pricing page |
| V001 does not mention the split-only adjustment | The builder adjusts for splits only. Dividends and spinoffs are not modelled, so `return` is a price return. Declare it. | `pit.py` |
| V001 does not mention the decision clock | A bulk extract must use `decision_clock: AVAILABLE_AT`. Under `INGESTED_AT` every historical row is refused. | `pit.py` |
| V001 does not mention the LSEG student limits | Student Datastream access has a 10 million data-point monthly ceiling, and one university assigns 7-day licences that cannot be renewed. Plan a build inside one assignment, not across a term. | LSEG service description, Appendix 8; Warwick library guide |
| WRDS student-housing restriction attributed to the account-types page | It is in the WRDS Terms of Use, not the account-types page. The rule is the same. | WRDS Terms of Use |

---

## 9. Sources

All pages were opened on 2026-12-10.

**Loughborough**

- Library databases A–Z: https://www.lboro.ac.uk/services/library/databases/
- Library staff contacts: https://www.lboro.ac.uk/services/library/topics/staff-contacts
- Library contact page: https://www.lboro.ac.uk/services/library/contact
- Business subject guide: https://www.lboro.ac.uk/services/library/subject-guides/business
- Economics subject guide: https://www.lboro.ac.uk/services/library/subject-guides/economics
- Researcher quickstart, research data management contact: https://www.lboro.ac.uk/services/library/topics/quickstart-researchers

**WRDS and CRSP**

- WRDS registration and subscriber list: https://wrds-www.wharton.upenn.edu/register/
- WRDS account types: https://wrds-www.wharton.upenn.edu/pages/about/wrds-account-types/
- WRDS Terms of Use: https://wrds-www.wharton.upenn.edu/users/tou/
- WRDS S&P Global products, including `comp_pit`: https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/sp-global-market-intelligence/
- CRSP US Stock Databases: https://www.crsp.org/products/research-products/crsp-us-stock-databases
- CRSP 10-Year US Stock Database guide, `DLRET` and delisting flags: https://www.crsp.org/wp-content/uploads/2023/08/CRSP10-User-Guide.pdf

**LSEG**

- LSEG Academia: https://www.lseg.com/en/solutions/academia
- LSEG Workspace for students: https://www.lseg.com/en/data-analytics/products/workspace/workspace-for-students
- LSEG Workspace service description, Appendix 1: https://www.lseg.com/content/dam/data-analytics/en_us/documents/support/workspace/service-description.pdf
- Warwick library guide to Workspace and Datastream: https://warwick.libguides.com/Business/lseg-workspace
- City St George's library note on Workspace licence limits: https://libanswers.citystgeorges.ac.uk/faq/281947

**Bloomberg**

- Bloomberg Terminal for education: https://www.bloomberg.com/professional/products/bloomberg-terminal/education
- Bloomberg for Education terms of service: https://www.bloomberg.com/notices/terms-of-service-education
- Imperial College London Bloomberg access: https://www.imperial.ac.uk/admin-services/library/subject-support/business/bloomberg
- Harvard Business School Bloomberg access and export rule: https://www.library.hbs.edu/databases-cases-and-more/databases/bloomberg

**Vendors and public data**

- Sharadar terms: https://sharadar.com/terms
- Sharadar pricing: https://sharadar.com/subscribe
- Sharadar stock prices (SEP): https://sharadar.com/docs/stocks
- Sharadar fundamentals (SF1): https://sharadar.com/docs/fundamentals
- Sharadar corporate actions: https://sharadar.com/docs/actions
- SEC Financial Statement Data Sets: https://www.sec.gov/dera/data/financial-statement-data-sets.html

**Literature**

- Shumway (1997), "The Delisting Bias in CRSP Data", Journal of Finance 52(1): https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1997.tb03818.x
