# Data access and licensing V001: a practical strategy for the owner

**2026-12-10. RESEARCH AND PLANNING; NO SUBSCRIPTION, CONTRACT OR ACQUISITION.** For a second-year Mathematics student at Loughborough University. Sources were checked on 2026-12-10. Prices and terms change; re-check before paying.

This note separates two different questions:

1. **What is documented as available?** A library page, a vendor page, a published price.
2. **What is the owner actually eligible for?** That is the owner's question. Nothing here confirms it.

A source that is not on a public library list may still be licensed at school level. A source that is listed may exclude undergraduates, exclude bulk export, or forbid redistribution. Treat every institutional route as `UNCONFIRMED` until the owner has a written answer.

---

## 1. What the evidence says

The four biases that break a 100-experiment panel are not fixed by better document custody. They are fixed in the data:

| Risk | Evidence | Consequence for access |
| --- | --- | --- |
| Missing delisting returns | Shumway (1997): missing delisting returns average about −30%; most negative delistings are surprises | A price file without delisted names overstates returns. The dataset must include them or say it does not. |
| Look-ahead through restated fundamentals | Banz and Breen (1986); Lyle, Siano and Yohn (2024): the same firm-period is revised about five times on average; items move by about 9% of total assets; about half of 35 accounting anomalies change inference across vintages | A "latest value" fundamentals file is not point-in-time. The source needs a vintage or as-reported dimension. |
| Link errors | WRDS CRSP–Compustat link: validity runs from `linkdt` to `linkenddt` | Joins need windows, not ticker or CUSIP matching. |
| Tape rewrites | JFQA (2026), "Rewriting CRSP's History": old and new tapes differ through reinvestment, revisions and IPO backfilling | Record the tape or extract version in custody. |

The practical rule: a price source without delisted names and a fundamentals source without a vintage dimension are not campaign-grade, however cheap they are.

---

## 2. Institutional access: documented, not confirmed

### 2.1 Loughborough University Library

Checked: the A–Z database list and the Business and Economics subject guides.

| Listed | Not listed |
| --- | --- |
| FAME (UK and Ireland company financials), Orbis, Orbis Bank Focus, Orbis M&A, FT.com, Statista, ProQuest One Business, EBSCO Business Source Ultimate, Emerald, Nexis UK, IBISWorld, Mintel, World Development Indicators | **LSEG Workspace / Refinitiv Eikon, Datastream / Datastream Web Service, WRDS, Bloomberg, S&P Capital IQ** |

Off-campus access is described as available to registered staff and students through the university VPN with MFA. No business-school-only, postgraduate-only or in-library-only restriction is stated on the pages read.

**What this means.** FAME and Orbis are strong for **UK and European company accounts and ownership**. They are not a US daily price panel and they do not give delisting returns. Their bulk-export and API rights are not stated on the pages read.

**UNVERIFIED.** A school-level trading room or a Business School licence would not necessarily appear on a Library page. Absence from the A–Z is not proof of absence.

### 2.2 WRDS

Loughborough appears on the WRDS registration institution list, which means the university is a WRDS subscriber. That is a *site* fact.

WRDS account policy, as published:

- Individual accounts are offered to faculty, research staff, PhD students, Masters students and undergraduate students at subscriber institutions.
- Masters and undergraduate accounts exist, but access is **disabled during the extended break between semesters**, and student-housing IP ranges are not eligible.
- **Research Assistant** accounts are available to graduate and undergraduate students doing research for a faculty member at the same institution, with a faculty sponsor on the form.
- Class accounts are created by faculty with a class code and defined dates.

**UNVERIFIED.** Which products Loughborough licenses (CRSP, Compustat, IBES), whether undergraduate or RA accounts are granted locally, and who the institutional WRDS representative is.

**WRDS Compustat Point-in-Time (`comp_pit`)**: date range 1980-02-29 to 2026-10-01, quarterly update, schema `comp_pit`. It retains preliminary, original and restated values with effective and through dates. That is the strongest documented PIT fundamentals route.

**WRDS CRSP**: the reference source for delisting returns and point-in-time price history. Access depends on the local licence.

### 2.3 UK public and documentary sources

| Source | What it gives | Cost and limits | Point-in-time |
| --- | --- | --- | --- |
| Companies House API | Incorporation, filing history, accounts metadata | Free with a key; 600 requests per five minutes | As filed (chronological filing history) |
| FCA National Storage Mechanism | Annual and half-year reports, holdings notices, prospectuses for UK listed issuers | Free; CSV export of search results | Document-level as filed |
| Bank of England Database | Rates, yield curves, Bankstats | Free; CSV and XML | Latest vintage only |
| ONS API | UK macro series | Free, no key; 120 requests per 10 seconds; beta | Latest vintage only |
| UK Data Service | UK survey and panel data | Free for non-commercial use; registration for safeguarded data | Not applicable |

---

## 3. Public primary sources

| Source | Coverage | Point-in-time | Delisted | Licence |
| --- | --- | --- | --- | --- |
| SEC EDGAR `data.sec.gov` | Submissions, companyconcept, companyfacts, frames; bulk ZIPs; 1994 onward; full-text search since 2001 | `frames` keeps the **last filed** fact per entity, so it is not point-in-time. Financial Statement Data Sets are explicitly **as filed** | Filing history includes dead firms | US government works; no key; User-Agent required; **10 requests per second** |
| SEC bulk archives | `companyfacts.zip`, `submissions.zip`, quarterly Financial Statement Data Sets | As filed for the data sets; nightly rebuild for the ZIPs | Yes | Public; the ZIPs are far larger than Source Retrieval V001 limits, so they need dataset custody |
| OpenAlex | Literature metadata | Not applicable | Not applicable | CC0 metadata; 10 requests per second, 30 with a free key |
| Crossref | DOI and retraction metadata | Not applicable | Not applicable | Most metadata CC0; some abstracts copyrighted |
| FRED | 800,000+ macro series | Latest vintage | Not applicable | Free key; personal, non-commercial use |
| Eurostat, OECD, World Bank | Macro statistics | Eurostat states it keeps only the latest version; OECD allows 60 downloads per hour and disallows VPN; World Bank is usually CC-BY 4.0 | Not applicable | Free with attribution |

**A warning that matters.** `companyfacts` returns the full fact history with accession and filing metadata, not a single restated value; it is `frames` that keeps only the last-filed fact for a period. Do not build a vintage from `frames`. Build it from the filing-level facts and the submission dates, or use the Financial Statement Data Sets, which are as filed.

---

## 4. Commercial price and fundamental panels

| Vendor | Price | Delisted names | Fundamentals | Licence | Notes |
| --- | --- | --- | --- | --- | --- |
| Sharadar SEP (direct) | $9/$19/$39 per month for 5y/10y/full; **full-history bundle $69 per month or $499 per year** | Yes, about 21,000 active and delisted US tickers from Dec 1997 | Not included in SEP | **Personal use only; not available to legal entities or institutions** | Three price series: unadjusted, split-adjusted, and split + dividend + spinoff adjusted |
| Sharadar SF1 | Bundle pricing | Yes, about 18,000 companies | ARQ/ARY/ART are **as-reported**; MRQ/MRY/MRT are most recent; history from 1998 | Personal use only | The as-reported dimension is the cheapest documented vintage route |
| Norgate US Platinum | **US$630 per year** | Yes from about 1990; delisted coverage essentially complete from late 1992 | Current fundamentals only | Personal use only; no commercial licence offered | Includes index membership history, which helps point-in-time universes |
| EODHD All-World | $19.99 per month, $199 per year | Yes, with a delisted flag; pre-2018 delisted names are end-of-day only | Add-on | Personal; distribution needs a commercial licence | Cheapest API-shaped global route; thin before 2018 |
| Tiingo | Free starter, $30 per month | Yes for non-recycled tickers; verify per ticker | Add-on | **Internal use only** on self-serve plans | Raw and adjusted prices |
| Polygon.io / Massive | Free: five calls per minute, two years; $29 per month | Yes, `active=false` and `delisted_utc` | Reference and corporate actions | Individual plans are personal and non-commercial | Better for reference and actions than long history |
| Stooq | Free | No documented delisted coverage | No | Personal; redistribution forbidden | Not campaign-grade |
| Yahoo / yfinance | Free | No reliable delisted coverage | No | Code is Apache-2.0; **the data is personal use only** per Yahoo | Smoke tests only |

**Facts to keep straight.** A vendor's *code* licence is not a *data* licence. A personal licence permits results to be reported, not the raw panel to be shared or committed. Sharadar and Norgate both forbid institutional use, so a personal subscription cannot be repackaged as a university dataset.

---

## 5. Storage and tooling

| Tool | Verified version | Licence | Verdict for this repository |
| --- | --- | --- | --- |
| DuckDB | 2.0.1 LTS (Nov 2026) | MIT | Useful when a panel outgrows CSV: columnar reads, as-of joins in SQL. Not needed for the 10-experiment pilot. |
| Apache Parquet | Format spec 2026 | Apache-2.0 | The natural columnar file for a large panel; keeps types and compresses well. |
| Qlib | 0.9.8 | MIT | Its PIT support is China-only and its ready-made US data is Yahoo-derived and stale. Not a US PIT route. |
| OpenBB | ODP v5 | Apache-2.0 for v5; AGPL-3.0 for v4 and earlier | An aggregation layer over free providers. No CRSP or Compustat. |

The repository already pins `pyarrow` and `duckdb` in `requirements-offline-ci.txt`. The builder writes CSV because the stage contracts read CSV and a dataset at pilot scale is small. Move to Parquet plus DuckDB only when a real panel makes CSV slow; record the reader version in custody when you do. Do not add a second data registry to get columnar storage.

---

## 6. The strategy

### 6.1 Ten-experiment pilot

**Question class.** Cross-sectional US equity factor studies plus two UK documentary studies. The panel must cover listed and delisted names and as-reported fundamentals.

**Route A — personal budget, recommended if institutional access is not confirmed.**

| Item | Choice | Cost |
| --- | --- | --- |
| US daily prices with delisted names | Sharadar SEP full history | US$499 per year (bundle) |
| As-reported fundamentals | Sharadar SF1 AR dimensions | Included in the bundle tier |
| US filings and identity | SEC EDGAR | Free |
| UK documentary | Companies House, FCA NSM | Free |
| Macro controls | Bank of England, ONS, FRED | Free |
| Storage | CSV now; Parquet and DuckDB if needed | Free |

Total data cost: about **US$499 per year**, personal licence, no redistribution. At the time of checking this was the only documented sub-US$1,000 route that combines survivorship-bias-free prices with as-reported fundamentals.

**Route B — if WRDS access is confirmed.**

| Item | Choice |
| --- | --- |
| Prices and delisting returns | CRSP |
| PIT fundamentals | Compustat Point-in-Time (`comp_pit`) |
| Linking | CRSP–Compustat link with validity windows |

Cost to the student: usually zero. Requirements: the institution licenses the products, the owner is granted an account (undergraduate, RA with a faculty sponsor, or class), and use stays academic and non-commercial. This is the better scientific route. Confirm it in writing before building.

**Route C — free only.** SEC XBRL as-filed facts plus a free price file. No free source with reliable delisted coverage was verified. Route C can support documentary and fundamental work but **cannot** support a survivorship-bias-free return panel. If the owner chooses it, the dataset must declare `delisted_included: false` and the limitations must say that returns are overstated.

**Pilot sequence (10 experiments).**

1. One price panel, one fundamentals panel, one security master, one delisting table, one custody record per version.
2. Build and verify once. Reuse for all ten.
3. Four to six panel hypotheses from declared fields (value, quality, momentum, reversal), two to three documentary hypotheses through the existing Source Retrieval and Quarry path, one cross-check.
4. Each hypothesis gets one investigation handoff and one Lab plan hash.
5. Stop at ten. Compare measured cost per executable investigation with the estimate in section 7.

### 6.2 Hundred-experiment campaign

The incremental cost of experiment 11 to 100 is **build and quality time, not data cost**:

- One licensed panel per asset class, versioned once. A new vendor release is a new dataset version with a new custody record, never an in-place edit.
- One confirmation slice per version, fixed before selection.
- Reuse through the dataset manifest and custody id; the handoff carries both.
- Human records: one custody record per dataset version instead of one claims record per document. A document that supplies the distinctive variable still needs its own claim.
- Budget the owner's time, not subscription cost: expect the first real build to take days, later builds hours.

### 6.3 What to do first

1. Ask the Library and the School of Business and Economics, in writing, whether Loughborough has LSEG Workspace, Datastream, WRDS (and which products) and Bloomberg. Ask whether an undergraduate may have an account, and whether bulk export is permitted.
2. Ask the WRDS representative whether `CRSP` and `comp_pit` are licensed and whether a Research Assistant account with a faculty sponsor is possible.
3. If the answer is no, buy **one** personal Sharadar bundle month and test the extract against this builder before paying for a year.
4. Record the terms URL and the date checked in the custody record. Do not commit vendor rows.
5. Never bypass a paywall, share a login, or scrape a source whose terms forbid it. A blocked source is recorded as blocked, not worked around.

---

## 7. Cost and effort estimates

These are engineering estimates, not measurements.

| Item | Pilot (10) | Campaign (100) |
| --- | --- | --- |
| Data subscription | $0 (WRDS) or about $499 per year (Sharadar) | Same |
| First panel build | 2–5 days | — |
| Panel refresh | 1 day per vendor release | 1 day per release |
| Human review per hypothesis | 1 exploratory review, 3 checks; 1 confirmatory review only if a result matters | Same |
| Human review per dataset version | 1 custody record | 1 custody record |
| Blocked capability | Institutional eligibility | Same |

---

## 8. Externally blocked capabilities

| Capability | Why blocked | What would unblock it |
| --- | --- | --- |
| Real CRSP or Compustat panel | Institutional licence and account not confirmed | Written confirmation from the Library or WRDS representative |
| LSEG Workspace or Datastream extract | Not listed publicly; eligibility unknown | Written confirmation and an export route |
| Vendor bulk transfer through Source Retrieval V001 | 16 MiB per response, redirects refused | Dataset custody, not a new retrieval version: a licensed extract enters as one dataset with a receipt |
| Redistribution of vendor data | Personal or academic licences forbid it | A commercial licence, which the project does not need |
| Publication authentication | No source can prove its own first-public time here | A separate certificate or archival route |

---

## 9. Sources

Every URL was opened on 2026-12-10 unless stated.

**Institutional**

- Loughborough Library databases: https://www.lboro.ac.uk/services/library/databases
- Loughborough Business subject guide: https://www.lboro.ac.uk/services/library/subject-guides/business/
- Loughborough Economics subject guide: https://www.lboro.ac.uk/services/library/subject-guides/economics/
- WRDS terms of use: https://wrds-www.wharton.upenn.edu/users/tou
- WRDS account types: https://wrds-www.wharton.upenn.edu/pages/about/wrds-account-types
- WRDS registration: https://wrds-www.wharton.upenn.edu/register
- WRDS Compustat Point-in-Time: https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/sp-global-market-intelligence
- WRDS CRSP–Compustat linking: https://wrds-www.wharton.upenn.edu/pages/wrds-research/database-linking-matrix/linking-crsp-with-compustat

**Primary and public**

- SEC EDGAR APIs: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- SEC fair access: https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
- SEC Financial Statement Data Sets: https://www.sec.gov/dera/data/financial-statement-data-sets.html
- SEC full-text search FAQ: https://www.sec.gov/edgar/search//efts-faq.html
- Companies House developer guidelines: https://developer.company-information.service.gov.uk/developer-guidelines
- FCA National Storage Mechanism: https://www.fca.org.uk/markets/primary-markets/regulatory-disclosures/national-storage-mechanism
- Bank of England Database: https://www.bankofengland.co.uk/boeapps/database/help.asp
- ONS developer docs: https://developer.ons.gov.uk/
- Eurostat API: https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-introduction
- OECD API practices: https://www.oecd.org/en/data/insights/data-explainers/2024/11/Api-best-practices-and-recommendations.html
- FRED terms: https://fred.stlouisfed.org/legal/terms
- World Bank licences: http://datacatalog.worldbank.org/public-licenses
- OpenAlex authentication: https://help.openalex.org/api/authentication
- Crossref REST API: https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication

**Commercial**

- Sharadar prices: https://sharadar.com/docs/stocks
- Sharadar fundamentals: https://sharadar.com/docs/fundamentals
- Sharadar terms: https://sharadar.com/terms
- Sharadar subscribe: https://sharadar.com/subscribe
- Norgate packages: https://norgatedata.com/stockmarketpackages.php
- Norgate FAQ: https://norgatedata.com/faq.php
- EODHD pricing: https://eodhd.com/pricing
- EODHD delisted names: https://eodhd.com/financial-apis/delisted-stock-companies-data-2
- Tiingo pricing: https://www.tiingo.com/pricing
- Polygon pricing: https://polygon.io/pricing
- Polygon delisted tickers: https://polygon.io/knowledge-base/article/what-does-polygon-do-with-delisted-tickers
- Stooq terms: https://stooq.com/terms.html
- yfinance: https://github.com/ranaroussi/yfinance

**Literature**

- Banz and Breen (1986), Journal of Finance 41(4): https://onlinelibrary.wiley.com/doi/full/10.1111/j.1540-6261.1986.tb04548.x
- Shumway (1997), Journal of Finance: https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1997.tb03818.x
- Ince and Porter (2006), Journal of Financial Research: https://onlinelibrary.wiley.com/doi/10.1111/j.1475-6803.2006.00189.x
- Lyle, Siano and Yohn (2024): https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5107985
- "Rewriting CRSP's History" (2026), JFQA: https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/rewriting-crsps-history-impact-of-altered-monthly-returns-on-asset-pricing/FBA15C0054A0B4A27D983E307A64149F

**Tooling**

- DuckDB releases: https://github.com/duckdb/duckdb/releases
- Parquet format: https://github.com/apache/parquet-format
- Qlib: https://github.com/microsoft/qlib
- Qlib PIT note: https://qlib.readthedocs.io/en/latest/advanced/PIT.html
- OpenBB licence FAQ: https://docs.openbb.co/odp/python/faqs/license
