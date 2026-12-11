# Data acquisition plan

**The owner is a second-year Mathematics undergraduate at Loughborough University. This plan separates documented availability from personal eligibility. A university subscription is not a personal licence.**

## 1. What the research needs

The pilot and the 100-experiment campaign need a survivorship-free, delisting-inclusive, point-in-time daily panel of US common stocks, with fundamentals that carry a publication date and a vintage.

### Minimum fields

| Group | Field | Why |
| --- | --- | --- |
| Identity | permanent entity id, ticker history, exchange, share class | Joins and identifier changes |
| Price | date, open, high, low, close, adjusted close, volume | Return, spread proxies, participation |
| Corporate actions | split factor, dividend, total-return factor | Total return, not price return |
| Universe | listing date, delisting date, delisting reason, delisting return | Survivorship and delisting bias |
| Size | shares outstanding, market capitalisation | Cross-sectional controls |
| Fundamentals | fiscal period, publication date, vintage, total assets, book equity, earnings, revenue, accruals | Point-in-time features |
| Membership | index or universe membership as of the date | Historical population |
| Identifier map | PERMNO/PERMCO/GVKEY/ISIN where licensed | Joins across sources |

### Coverage

- Selection: at least 20 years of daily data, US common stocks, all listed names including later delistings.
- Confirmation: a disjoint later period of at least 3 years, fixed before selection.
- The 100 campaign: the same panel, with families of at least 20 comparable configurations.
- A panel that starts after 2005 cannot support a 20-year selection and a 3-year confirmation. Check the dates before you buy.

### What the panel must not be

- A current-index constituent list. That is survivorship bias by construction.
- A price-only series. A split is not a return.
- A restated fundamentals file with no publication date. That is look-ahead.
- A vendor extract with no licence that permits local storage and derived research.

## 2. Routes, in order

### Route 1 — Loughborough University and WRDS

**What is documented.** WRDS is a subscription service used by many universities. It hosts CRSP, Compustat and other databases. Access is normally through an institutional account, often with a faculty sponsor. The repository's own access note records that Loughborough appears on a WRDS subscriber list, but **personal eligibility is UNCONFIRMED**.

**What to ask.** Send one short email to the library and one to your department:

1. Is Loughborough a current WRDS subscriber?
2. Can an undergraduate have a WRDS account? If yes, who must sponsor it?
3. Does the university's CRSP/Compustat licence permit a student to store a derived panel locally for a dissertation or personal research?
4. Does it permit the use of the data in a research system that is not a university system?
5. Is LSEG Workspace or Datastream available, and does the licence permit bulk download or only terminal use?

**What not to assume.** A campus login, a terminal in the library, or a course dataset does not establish a personal licence for a derived panel. Do not download until the answer is in writing.

**Why first.** If WRDS is available, it is the best route: CRSP gives delisting returns and PERMNO history; Compustat gives point-in-time fundamentals; the licence is institutional.

### Route 2 — a paid personal panel

If Route 1 fails, the realistic options are:

| Provider | What it generally offers | What to verify |
| --- | --- | --- |
| Sharadar (Nasdaq Data Link) | US equities, fundamentals, some delisted names | Delisting returns, point-in-time fundamentals, personal licence, derived-data storage |
| Norgate Data Platinum | Survivorship-free equities with delisted names | Delisting returns, US coverage, personal licence, export limits |
| EODHD / Tiingo / Polygon | Prices, some fundamentals, cheaper | Survivorship, delisting, point-in-time, licence for derived research |
| Databento | High-quality market data | Cost, history, licence, fundamentals absent |
| LSEG Workspace / Datastream | Broad data via a terminal | Bulk export rights, derived storage, cost |

**No price is stated here.** Prices change and a copied figure would be false. Read the vendor's current page and ask for a written quote. Record the date and the URL.

**The delisting question is decisive.** CRSP supplies a delisting return (`DLRET`). Sharadar and Norgate may supply a delisting date and reason but not a return. If the return is absent, the system must impute it with a declared policy (`MARKET`, `ZERO` or `DECLARED`) and stress-test it. The audit's S05 and S08 findings show that an unconsumed `delisting_return` flatters the result.

### Route 3 — free public sources

Use these for non-return work, not for the main panel:

- SEC EDGAR and XBRL company facts and frames: filings, financial statements, publication dates.
- FRED and ALFRED: macro series and vintages.
- Ken French Data Library: factor returns for a descriptive attribution.
- Open Source Asset Pricing: a public factor catalogue for novelty checks, not for returns.

Free sources do not solve survivorship, delisting returns or historical universe membership. Do not present them as a return panel.

## 3. Licensing, storage and retention

Before you accept a licence, answer these in writing:

1. May you store the raw extract locally? For how long?
2. May you store a derived panel? May you publish it, or only results?
3. May you use the data in a system that calls a model provider? If yes, may the provider receive the data, or only metadata?
4. May you retain the data after the programme ends?
5. Must you delete the raw files on request?
6. Is the licence personal or institutional? Does it cover a collaborator or a rater?

Record the answers as a licence record with a hash. The dataset custody record binds the extract hash, the vendor, the licence reference and the limitations. A hash proves identity, not permission.

**Never send licensed data to a provider without a recorded disclosure decision.** The audit found no disclosure gate in the provider layer. WP-22 adds one. Until it is merged, assume the answer is no.

## 4. Acquisition steps

1. Send the two emails (library, department). Keep the replies.
2. If WRDS is available, request an account and a sponsor. Ask which CRSP and Compustat products you may use.
3. If not, request written quotes from two paid vendors. Ask the delisting and point-in-time questions.
4. Choose one route. Record the decision, the date and the reason.
5. Download the exact extract. Do not transform it yet.
6. Compute the SHA-256 of every raw file. Write the custody record.
7. Build `LAB_DATASET_V003` with the provenance fields.
8. Run `pit-verify` and the quality gates. Read every `WARN` and `FAIL`.
9. If a gate fails, do not lower the limit. Fix the input or record the defect.
10. Freeze the confirmation period. Register the dataset in the programme.

## 5. What the first extract should contain

- Daily prices and adjusted prices for US common stocks, 20+ years.
- Delisting date, reason and return where available.
- Shares outstanding and market capitalisation.
- Fundamentals with fiscal period, publication date and vintage.
- A universe rule that is reproducible from the data, not from today's index.
- A stable entity id and a ticker history.

If a field is missing, record it as missing. Do not synthesise it silently.

## 6. External decisions

| Decision | Owner | Evidence |
| --- | --- | --- |
| Institutional route available? | Library/department | Written reply |
| Licence permits local derived panel? | Licence holder | Licence clause |
| Spend approved? | Owner | Recorded budget |
| Delisting policy? | Owner + specification | Declared in the plan |
| Confirmation period? | Owner + protocol | Fixed before selection |
| Disclosure to a provider? | Owner + licence | Written decision |

## 7. Honest limitations

- A paid personal panel may not have CRSP-quality delisting returns. The result must say so.
- A free source cannot support a survivorship-free return study.
- A university subscription may permit analysis but not bulk local storage. Read the clause.
- The audit cannot obtain the licence, confirm eligibility or approve the spend. That is your act.
