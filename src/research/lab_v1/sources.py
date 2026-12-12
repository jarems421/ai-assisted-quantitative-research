"""The one catalogue of real data sources this system may read.

A source entry is an engineering claim about an external product, not a licence
grant. It records the access route, the exact host a request may reach, the
capabilities the product can supply, the clocks it can prove, its delisting and
corporate-action coverage, its price and its evidence state.

The catalogue is deliberately narrow. A large market-data platform is not built
here; a small set of routes is described precisely enough that the acquisition,
ingestion and eligibility code can refuse anything else. A stopped route stays
listed as stopped so a later reader can see why it is not used.

No network call, credential or purchase happens in this module.
"""
from __future__ import annotations

from copy import deepcopy

from . import LabError, need

SCHEMA = "DATA_SOURCE_CATALOGUE_V001"
CHECKED_AT = "2026-12-12"

ACCESS = (
    "PUBLIC_NO_KEY",       # free, no credential, a declared operator identity
    "PUBLIC_KEY",          # free or paid, one credential in an environment variable
    "PERSONAL_PAID",       # paid personal licence, credential or bulk file
    "INSTITUTIONAL",       # an institution must grant the seat or licence
    "OWNER_EXTRACT",       # the owner supplies a file under custody
    "STOPPED",             # refused or inaccessible; never called
    "EXCLUDED_UNLICENSED", # no lawful retained dataset
)
CAPABILITIES = (
    "PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS", "DELISTINGS",
    "DELISTING_RETURNS", "FUNDAMENTALS", "FUNDAMENTAL_VINTAGES",
    "FILING_METADATA", "LISTINGS", "INDEX_MEMBERSHIP", "IDENTIFIERS", "MACRO",
)
CLOCKS = ("PUBLICATION_DATE", "ACCEPTANCE_DATETIME", "OBSERVATION_DATE",
          "RETRIEVAL_DATE", "NONE")
REVISIONS = ("AS_FILED_VINTAGES", "ALFRED_VINTAGES", "LATEST_ONLY", "UNKNOWN")
EVIDENCE = ("VERIFIED_LIVE", "VERIFIED_DOCS", "UNCONFIRMED")

_FIELDS = {"id", "name", "provider", "product", "access", "licence", "terms_url",
           "cost", "coverage", "clocks", "revisions", "delistings",
           "delisting_returns", "corporate_actions", "identifiers", "capabilities",
           "hosts", "adapter", "evidence", "limitations", "notes"}


def _source(value):
    need(isinstance(value, dict), "SOURCE_ENTRY")
    need(set(value) == _FIELDS, f"SOURCE_FIELDS:{value.get('id')}")
    need(value["access"] in ACCESS, f"SOURCE_ACCESS:{value['id']}")
    need(value["evidence"] in EVIDENCE, f"SOURCE_EVIDENCE:{value['id']}")
    need(value["revisions"] in REVISIONS, f"SOURCE_REVISIONS:{value['id']}")
    need(isinstance(value["capabilities"], list) and value["capabilities"],
         f"SOURCE_CAPABILITY:{value['id']}")
    need(set(value["capabilities"]) <= set(CAPABILITIES),
         f"SOURCE_CAPABILITY:{value['id']}")
    need(isinstance(value["hosts"], list), f"SOURCE_HOSTS:{value['id']}")
    need(all(isinstance(host, str) and host and "/" not in host
             for host in value["hosts"]), f"SOURCE_HOSTS:{value['id']}")
    need(set(value["clocks"]) <= set(CLOCKS), f"SOURCE_CLOCKS:{value['id']}")
    coverage = value["coverage"]
    need(isinstance(coverage, dict) and set(coverage) ==
         {"start", "end", "frequency", "geography"}, f"SOURCE_COVERAGE:{value['id']}")
    for key in ("start", "end", "frequency", "geography"):
        need(isinstance(coverage[key], str) and coverage[key],
             f"SOURCE_COVERAGE:{value['id']}")
    need(isinstance(value["limitations"], list)
         and all(isinstance(item, str) and item for item in value["limitations"]),
         f"SOURCE_LIMITATIONS:{value['id']}")
    if value["access"] == "STOPPED" and value["adapter"] is not None:
        raise LabError(f"SOURCE_STOPPED_ADAPTER:{value['id']}")
    if value["access"] == "EXCLUDED_UNLICENSED" and value["adapter"] is not None:
        raise LabError(f"SOURCE_EXCLUDED_ADAPTER:{value['id']}")
    return value


_RAW = [
    {
        "id": "SEC_EDGAR_API",
        "name": "SEC EDGAR structured disclosure APIs",
        "provider": "U.S. Securities and Exchange Commission",
        "product": "submissions, companyconcept, companyfacts",
        "access": "PUBLIC_NO_KEY",
        "licence": "US government work; SEC site policy governs automated access",
        "terms_url": "https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
        "cost": "Free",
        "coverage": {"start": "2009", "end": "PRESENT", "frequency": "FILING",
                     "geography": "US_SEC_FILERS"},
        "clocks": ["PUBLICATION_DATE"],
        "revisions": "AS_FILED_VINTAGES",
        "delistings": False,
        "delisting_returns": False,
        "corporate_actions": [],
        "identifiers": ["CIK"],
        "capabilities": ["FUNDAMENTALS", "FUNDAMENTAL_VINTAGES",
                         "FILING_METADATA", "IDENTIFIERS"],
        "hosts": ["data.sec.gov", "www.sec.gov"],
        "adapter": "SEC_COMPANYCONCEPT_FUNDAMENTALS",
        "evidence": "VERIFIED_LIVE",
        "limitations": [
            "XBRL facts start in 2009; a pre-2009 fundamental is absent.",
            "A current filing may omit a value that an earlier accession disclosed.",
            "No price, split, dividend, delisting return or historical ticker map.",
            "CIK identifies a filer, not always one tradable security.",
            "A generic User-Agent is refused; a contact is required.",
        ],
        "notes": "Requires RESEARCH_OS_CONTACT. 10 requests per second across all machines.",
    },
    {
        "id": "SEC_FINANCIAL_STATEMENT_DATASETS",
        "name": "SEC Financial Statement Data Sets",
        "provider": "U.S. Securities and Exchange Commission, DERA",
        "product": "quarterly as-filed XBRL numeric data",
        "access": "PUBLIC_NO_KEY",
        "licence": "US government work; SEC site policy governs automated access",
        "terms_url": "https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets",
        "cost": "Free",
        "coverage": {"start": "2009Q1", "end": "PRESENT", "frequency": "QUARTERLY_ZIP",
                     "geography": "US_SEC_FILERS"},
        "clocks": ["PUBLICATION_DATE", "ACCEPTANCE_DATETIME"],
        "revisions": "AS_FILED_VINTAGES",
        "delistings": False,
        "delisting_returns": False,
        "corporate_actions": [],
        "identifiers": ["CIK", "ACCESSION"],
        "capabilities": ["FUNDAMENTALS", "FUNDAMENTAL_VINTAGES", "FILING_METADATA"],
        "hosts": ["www.sec.gov"],
        "adapter": "SEC_FSDS_FUNDAMENTALS",
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "Face statements only; note disclosures are a separate product.",
            "Taxonomy tags vary by filer; the SEC does not normalise line items.",
            "A quarterly archive contains the filings filed in that quarter, not a company snapshot.",
            "No prices, corporate actions and no delisting returns.",
        ],
        "notes": "One ZIP per quarter. sub.txt carries accepted and filed; num.txt carries tag and value.",
    },
    {
        "id": "FRED_ALFRED",
        "name": "FRED and ALFRED economic series",
        "provider": "Federal Reserve Bank of St. Louis",
        "product": "fred/series/observations with realtime_start",
        "access": "PUBLIC_KEY",
        "licence": "FRED terms; the 2024 terms prohibit caching, archiving or a database copy",
        "terms_url": "https://fred.stlouisfed.org/legal",
        "cost": "Free with an API key",
        "coverage": {"start": "SERIES_DEPENDENT", "end": "PRESENT", "frequency": "SERIES_DEPENDENT",
                     "geography": "US_AND_GLOBAL"},
        "clocks": ["PUBLICATION_DATE", "OBSERVATION_DATE"],
        "revisions": "ALFRED_VINTAGES",
        "delistings": False,
        "delisting_returns": False,
        "corporate_actions": [],
        "identifiers": ["SERIES_ID"],
        "capabilities": ["MACRO"],
        "hosts": ["api.stlouisfed.org", "fred.stlouisfed.org"],
        "adapter": "FRED_SERIES",
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "The 2024 terms bar storing or archiving FRED content; a retained panel needs the original publisher or a written permission.",
            "Some series require pre-approval and some carry third-party copyright.",
            "FRED CSV without realtime is latest-vintage, not point-in-time.",
            "No security-level prices, fundamentals or delistings.",
        ],
        "notes": "Use realtime_start for a vintage. Do not build a local FRED archive under the current terms.",
    },
    {
        "id": "NASDAQ_TRADER_SYMBOL_DIR",
        "name": "Nasdaq Trader symbol directory",
        "provider": "Nasdaq",
        "product": "nasdaqlisted.txt and otherlisted.txt",
        "access": "PUBLIC_NO_KEY",
        "licence": "Nasdaq site terms; personal and non-commercial; redistribution needs consent",
        "terms_url": "https://www.nasdaqtrader.com/Trader.aspx?id=SymbolDirDefs",
        "cost": "Free",
        "coverage": {"start": "CURRENT_SNAPSHOT", "end": "PRESENT", "frequency": "INTRADAY_FILE",
                     "geography": "US_LISTED"},
        "clocks": ["RETRIEVAL_DATE"],
        "revisions": "LATEST_ONLY",
        "delistings": False,
        "delisting_returns": False,
        "corporate_actions": [],
        "identifiers": ["TICKER"],
        "capabilities": ["LISTINGS"],
        "hosts": ["www.nasdaqtrader.com"],
        "adapter": None,
        "evidence": "VERIFIED_LIVE",
        "limitations": [
            "Current listings only; a deleted symbol disappears with no history.",
            "No price, corporate action or identifier history.",
            "Cannot define a historical universe or a survivorship-free sample.",
        ],
        "notes": "Only a current cross-check. The licensed Daily List is a different product.",
    },
    {
        "id": "STOOQ",
        "name": "Stooq daily and bulk files",
        "provider": "Stooq",
        "product": "q/d/l CSV and bulk database",
        "access": "STOPPED",
        "licence": "Personal use only; commercial use prohibited; redistribution needs consent",
        "terms_url": "https://stooq.com/terms.html",
        "cost": "Free",
        "coverage": {"start": "UNKNOWN", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "US_UK_JP_HK_PL_HU"},
        "clocks": ["OBSERVATION_DATE"],
        "revisions": "UNKNOWN",
        "delistings": None,
        "delisting_returns": False,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["STOOQ_TICKER"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS"],
        "hosts": ["stooq.com"],
        "adapter": None,
        "evidence": "VERIFIED_LIVE",
        "limitations": [
            "A CSV request on 2026-12-12 returned an HTTP 200 JavaScript challenge. No bypass is permitted.",
            "No publication clock, revision history or documented delisting coverage.",
            "Personal use only; no retained research dataset.",
        ],
        "notes": "Stopped after the observed challenge. Do not add an adapter or rotate hosts.",
    },
    {
        "id": "YAHOO_FINANCE_CHART",
        "name": "Yahoo Finance chart endpoint",
        "provider": "Yahoo",
        "product": "unofficial v8 chart JSON",
        "access": "EXCLUDED_UNLICENSED",
        "licence": "Yahoo terms bar automated collection and redistribution; no official finance API",
        "terms_url": "https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html",
        "cost": "Free, unlicensed",
        "coverage": {"start": "SYMBOL_DEPENDENT", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "GLOBAL"},
        "clocks": ["OBSERVATION_DATE"],
        "revisions": "LATEST_ONLY",
        "delistings": None,
        "delisting_returns": False,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["TICKER"],
        "capabilities": ["PRICES"],
        "hosts": ["query1.finance.yahoo.com"],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "No official API, no documented limits and no licence for a retained dataset.",
            "Adjusted close is recomputed for later actions, so it is not what was visible historically.",
            "Delisted coverage is partial and undocumented.",
        ],
        "notes": "Excluded. Do not use for a research panel, even for convenience.",
    },
    {
        "id": "ALPHA_VANTAGE",
        "name": "Alpha Vantage daily adjusted prices",
        "provider": "Alpha Vantage",
        "product": "TIME_SERIES_DAILY_ADJUSTED",
        "access": "PUBLIC_KEY",
        "licence": "Personal and non-commercial by default; commercial use needs a written agreement",
        "terms_url": "https://www.alphavantage.co/terms_of_service",
        "cost": "Free 25 requests/day; premium US$49.99 to US$249.99/month",
        "coverage": {"start": "SYMBOL_DEPENDENT", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "US_AND_GLOBAL"},
        "clocks": ["OBSERVATION_DATE", "RETRIEVAL_DATE"],
        "revisions": "LATEST_ONLY",
        "delistings": None,
        "delisting_returns": False,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["TICKER"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS"],
        "hosts": ["www.alphavantage.co"],
        "adapter": "ALPHA_VANTAGE_DAILY",
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "No as-reported fundamentals and no documented delisted universe.",
            "The adjusted series is recomputed; the adapter keeps raw close and split/dividend events.",
            "A bulk cross-section is impractical on 25 requests per day.",
            "A ticker is not a durable identity.",
        ],
        "notes": "Useful for a small bounded check, not for a survivorship-free panel.",
    },
    {
        "id": "TIINGO",
        "name": "Tiingo end-of-day prices and as-reported fundamentals",
        "provider": "Tiingo",
        "product": "EOD prices, fundamentals with asReported=true",
        "access": "PUBLIC_KEY",
        "licence": "Self-serve plans are internal use only; redistribution is a separate licence",
        "terms_url": "https://www.tiingo.com/about/pricing",
        "cost": "Power US$30/month or US$300/year; Commercial US$50/month or US$499/year",
        "coverage": {"start": "1990S", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "US"},
        "clocks": ["PUBLICATION_DATE", "OBSERVATION_DATE"],
        "revisions": "AS_FILED_VINTAGES",
        "delistings": True,
        "delisting_returns": False,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["PERMATICKER", "ISIN", "OPENFIGI"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS", "DELISTINGS",
                         "FUNDAMENTALS", "FUNDAMENTAL_VINTAGES", "IDENTIFIERS"],
        "hosts": ["api.tiingo.com"],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "A delisted name is present, but a delisting return is not supplied.",
            "Redistribution needs a separate US$250 to US$500 per month licence.",
            "US depth is stronger than non-US depth.",
        ],
        "notes": "A credible paid alternative to Sharadar. No adapter is included in V1.",
    },
    {
        "id": "EODHD",
        "name": "EODHD end-of-day and fundamentals",
        "provider": "EOD Historical Data",
        "product": "EOD API and fundamentals",
        "access": "PUBLIC_KEY",
        "licence": "Personal plans for personal use; commercial use needs a commercial plan",
        "terms_url": "https://eodhd.com/pricing",
        "cost": "Free 20 calls/day; EOD US$19.99/month; All-in-One US$99.99/month",
        "coverage": {"start": "US_1970S", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "GLOBAL"},
        "clocks": ["PUBLICATION_DATE", "OBSERVATION_DATE"],
        "revisions": "LATEST_ONLY",
        "delistings": True,
        "delisting_returns": False,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["TICKER_EXCHANGE", "CIK", "LEI"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS", "DELISTINGS",
                         "FUNDAMENTALS", "IDENTIFIERS"],
        "hosts": ["eodhd.com"],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "No documented as-reported vintage dimension; fundamentals are current-restated.",
            "A delisting return is not supplied.",
            "No adapter is included in V1.",
        ],
        "notes": "A broad, cheap price route. Its PIT fundamentals claim is unconfirmed.",
    },
    {
        "id": "POLYGON",
        "name": "Polygon (Massive) US stocks",
        "provider": "Polygon.io",
        "product": "aggregates, reference data, splits and dividends",
        "access": "PUBLIC_KEY",
        "licence": "Individual plans; business plans for commercial use",
        "terms_url": "https://polygon.io/products",
        "cost": "Free 5 calls/min and 2 years; US$29 to US$199/month",
        "coverage": {"start": "2004", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "US"},
        "clocks": ["OBSERVATION_DATE", "RETRIEVAL_DATE"],
        "revisions": "LATEST_ONLY",
        "delistings": True,
        "delisting_returns": False,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["TICKER", "CIK", "FIGI"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS", "DELISTINGS",
                         "IDENTIFIERS"],
        "hosts": ["api.polygon.io"],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "US only; the free tier has two years of history.",
            "No as-reported fundamentals at any individual tier.",
            "A delisting return is not supplied.",
        ],
        "notes": "Delisted tickers are reachable with active=false on paid tiers.",
    },
    {
        "id": "SHARADAR",
        "name": "Sharadar Bundle",
        "provider": "Nasdaq Data Link / Sharadar",
        "product": "SEP prices, SF1 fundamentals, actions and tickers",
        "access": "PERSONAL_PAID",
        "licence": "Personal use licence; institutional use needs a separate agreement",
        "terms_url": "https://sharadar.com/terms",
        "cost": "US$69/month or US$499/year for the full-history bundle",
        "coverage": {"start": "1997-12", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "US"},
        "clocks": ["PUBLICATION_DATE", "OBSERVATION_DATE"],
        "revisions": "AS_FILED_VINTAGES",
        "delistings": True,
        "delisting_returns": False,
        "corporate_actions": ["SPLITS", "DIVIDENDS", "SPINOFFS", "TICKER_CHANGES"],
        "identifiers": ["TICKER", "PERMANENT_TICKER"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS", "DELISTINGS",
                         "FUNDAMENTALS", "FUNDAMENTAL_VINTAGES", "IDENTIFIERS"],
        "hosts": ["data.nasdaq.com", "api.nasdaq.com", "sharadar.com"],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "No delisting return. A Sharadar-only panel is retrospective, not LIVE_PILOT.",
            "Vendor states 99% survivorship coverage, not 100%.",
            "Personal licence; no UK or global equities.",
            "No adapter is included in V1; an owner extract is ingested through the PIT builder.",
        ],
        "notes": "The lowest-cost credible price route. Ask Sharadar in writing whether personal student research is permitted.",
    },
    {
        "id": "NORGATE",
        "name": "Norgate US Platinum",
        "provider": "Norgate Data",
        "product": "Norgate Data Updater, US equities and index constituents",
        "access": "PERSONAL_PAID",
        "licence": "Personal licence; commercial use unavailable",
        "terms_url": "https://norgatedata.com/stockmarketpackages.php",
        "cost": "US$630/year for US Platinum",
        "coverage": {"start": "1990", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "US_AU_CA"},
        "clocks": ["OBSERVATION_DATE"],
        "revisions": "LATEST_ONLY",
        "delistings": True,
        "delisting_returns": False,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["NORGATE_CODE", "EXCHANGE_CODE"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DELISTINGS",
                         "INDEX_MEMBERSHIP"],
        "hosts": [],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "No API; a Windows updater writes a local database.",
            "Fundamentals are current only, with no vintage history.",
            "No delisting return; no UK equities.",
        ],
        "notes": "The unique capability is historical index membership.",
    },
    {
        "id": "CRSP_WRDS",
        "name": "CRSP US Stock Databases through WRDS",
        "provider": "CRSP / Wharton Research Data Services",
        "product": "daily and monthly stock files, delisting returns",
        "access": "INSTITUTIONAL",
        "licence": "Institutional subscription and WRDS terms",
        "terms_url": "https://www.crsp.org/research/crsp-us-stock-databases",
        "cost": "Institutional; no public price",
        "coverage": {"start": "1925-12", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "US"},
        "clocks": ["PUBLICATION_DATE", "OBSERVATION_DATE"],
        "revisions": "LATEST_ONLY",
        "delistings": True,
        "delisting_returns": True,
        "corporate_actions": ["SPLITS", "DIVIDENDS", "DELISTING"],
        "identifiers": ["PERMNO", "PERMCO"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS", "DELISTINGS",
                         "DELISTING_RETURNS", "IDENTIFIERS", "INDEX_MEMBERSHIP"],
        "hosts": [],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "An institution must grant a WRDS account; an undergraduate account may be refused.",
            "The delivered file is re-released monthly; it is not a per-vintage archive.",
            "US only.",
        ],
        "notes": "The reference price and delisting source. DLRETX is the price-return delisting field.",
    },
    {
        "id": "COMPUSTAT_PIT_WRDS",
        "name": "Compustat Point-in-Time through WRDS",
        "provider": "S&P Global / Wharton Research Data Services",
        "product": "comp_pit snapshots and CRSP/Compustat merged link",
        "access": "INSTITUTIONAL",
        "licence": "Institutional subscription and WRDS terms",
        "terms_url": "https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/sp-global-market-intelligence",
        "cost": "Institutional; no public price",
        "coverage": {"start": "1980-02", "end": "PRESENT", "frequency": "QUARTERLY_UPDATE",
                     "geography": "NORTH_AMERICA"},
        "clocks": ["PUBLICATION_DATE"],
        "revisions": "AS_FILED_VINTAGES",
        "delistings": False,
        "delisting_returns": False,
        "corporate_actions": [],
        "identifiers": ["GVKEY", "PERMNO_LINK"],
        "capabilities": ["FUNDAMENTALS", "FUNDAMENTAL_VINTAGES", "IDENTIFIERS"],
        "hosts": [],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "Institutional access only; the PIT file updates quarterly.",
            "No prices or delisting returns; join to CRSP for those.",
            "Link history needs ccmxpf_lnkhist with linkdt and linkenddt.",
        ],
        "notes": "The strongest true PIT fundamental route if the owner has a seat.",
    },
    {
        "id": "LSEG_DATASTREAM",
        "name": "LSEG Workspace with Datastream",
        "provider": "LSEG",
        "product": "Workspace desktop, API and bulk feed",
        "access": "INSTITUTIONAL",
        "licence": "Institutional academic licence; individual use and limited derived output",
        "terms_url": "https://www.lseg.com/en/data-analytics/datastream-and-macroeconomics",
        "cost": "Institutional; no public price",
        "coverage": {"start": "1900S", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "GLOBAL"},
        "clocks": ["PUBLICATION_DATE", "OBSERVATION_DATE"],
        "revisions": "UNKNOWN",
        "delistings": True,
        "delisting_returns": None,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["DATASTREAM_CODE", "ISIN"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS", "DELISTINGS",
                         "FUNDAMENTALS", "IDENTIFIERS", "MACRO"],
        "hosts": [],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "An academic licence caps downloads at 10 million data points per user per month.",
            "Bulk extraction and retention need a written local confirmation.",
            "No self-serve individual plan.",
        ],
        "notes": "Ask the Library for the exact local clause before any extract.",
    },
    {
        "id": "BLOOMBERG",
        "name": "Bloomberg Terminal and Data License",
        "provider": "Bloomberg",
        "product": "Terminal, Bloomberg Anywhere, Data License",
        "access": "INSTITUTIONAL",
        "licence": "Per-seat display licence; storage and programmatic use need Data License",
        "terms_url": "https://www.bloomberg.com/notices/terms-of-service-education",
        "cost": "Terminal contract; no public price",
        "coverage": {"start": "DEPENDENT", "end": "PRESENT", "frequency": "DAILY",
                     "geography": "GLOBAL"},
        "clocks": ["PUBLICATION_DATE", "OBSERVATION_DATE"],
        "revisions": "UNKNOWN",
        "delistings": True,
        "delisting_returns": None,
        "corporate_actions": ["SPLITS", "DIVIDENDS"],
        "identifiers": ["FIGI", "TICKER"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DELISTINGS", "FUNDAMENTALS",
                         "IDENTIFIERS"],
        "hosts": [],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "Terminal exports must stay on the terminal under common education terms.",
            "Data License is required for a stored database.",
            "No self-serve individual API.",
        ],
        "notes": "Suitable for a hand-read check, not for an automated panel.",
    },
    {
        "id": "OWNER_VENDOR_EXTRACT",
        "name": "Owner-supplied vendor extract under custody",
        "provider": "The owner, from any licensed product",
        "product": "CSV tables declared in a LAB_PIT_SPEC_V003",
        "access": "OWNER_EXTRACT",
        "licence": "The licence the owner records in the custody record",
        "terms_url": "docs/data_access_v002.md",
        "cost": "Owner decision",
        "coverage": {"start": "DECLARED", "end": "DECLARED", "frequency": "DECLARED",
                     "geography": "DECLARED"},
        "clocks": ["PUBLICATION_DATE", "OBSERVATION_DATE", "RETRIEVAL_DATE"],
        "revisions": "AS_FILED_VINTAGES",
        "delistings": True,
        "delisting_returns": True,
        "corporate_actions": ["SPLITS", "DIVIDENDS", "SPINOFFS"],
        "identifiers": ["DECLARED"],
        "capabilities": ["PRICES", "CORPORATE_ACTIONS", "DISTRIBUTIONS", "DELISTINGS",
                         "DELISTING_RETURNS", "FUNDAMENTALS", "FUNDAMENTAL_VINTAGES",
                         "FILING_METADATA", "IDENTIFIERS", "MACRO"],
        "hosts": [],
        "adapter": None,
        "evidence": "VERIFIED_DOCS",
        "limitations": [
            "Every property is declared by the owner and bound by the custody record.",
            "The repository never fetches this route.",
        ],
        "notes": "The primary practical route until a vendor credential is authorised.",
    },
]

SOURCES = {entry["id"]: _source(entry) for entry in _RAW}
need(len(SOURCES) == len(_RAW), "SOURCE_DUPLICATE_ID")


def catalogue():
    """Return the whole catalogue in a stable order. Read-only."""
    matrix = {capability: [ident for ident, entry in sorted(SOURCES.items())
                           if capability in entry["capabilities"]]
              for capability in CAPABILITIES}
    usable = {ident: entry["access"] for ident, entry in sorted(SOURCES.items())
              if entry["access"] not in ("STOPPED", "EXCLUDED_UNLICENSED")}
    return {"schema": SCHEMA, "checked_at": CHECKED_AT,
            "note": "A catalogue entry is an engineering claim, not a licence grant. "
                    "A stopped or excluded route is never called.",
            "access_states": list(ACCESS), "capabilities": list(CAPABILITIES),
            "usable": usable, "matrix": matrix,
            "sources": [deepcopy(entry) for _, entry in sorted(SOURCES.items())],
            "authorises": []}


def get(source_id):
    need(isinstance(source_id, str) and source_id in SOURCES, f"SOURCE_UNKNOWN:{source_id}")
    return deepcopy(SOURCES[source_id])


def require(source_id, capability=None):
    """Return one usable source, or refuse with a stable code."""
    entry = get(source_id)
    if entry["access"] == "STOPPED":
        raise LabError(f"SOURCE_STOPPED:{source_id}")
    if entry["access"] == "EXCLUDED_UNLICENSED":
        raise LabError(f"SOURCE_EXCLUDED_UNLICENSED:{source_id}")
    if capability is not None:
        need(capability in CAPABILITIES, f"SOURCE_CAPABILITY_UNKNOWN:{capability}")
        need(capability in entry["capabilities"],
             f"SOURCE_CAPABILITY_MISSING:{source_id}:{capability}")
    return entry


def hosts(source_id):
    return list(require(source_id)["hosts"])


def adapters():
    """Every adapter declared by a usable source, in a stable order."""
    return {ident: entry["adapter"] for ident, entry in sorted(SOURCES.items())
            if entry["adapter"]}


def coverage_report(required):
    """Say which usable routes can supply each required capability.

    ``required`` is a list of capability names. The result is not a licence and
    not a purchase; it is the smallest set of routes an operator could approach.
    """
    need(isinstance(required, (list, tuple)) and required, "SOURCE_REQUIRED")
    rows = {}
    for capability in required:
        need(capability in CAPABILITIES, f"SOURCE_CAPABILITY_UNKNOWN:{capability}")
        routes = []
        for ident, entry in sorted(SOURCES.items()):
            if entry["access"] in ("STOPPED", "EXCLUDED_UNLICENSED"):
                continue
            if capability in entry["capabilities"]:
                routes.append({"source_id": ident, "access": entry["access"],
                               "cost": entry["cost"]})
        rows[capability] = routes
    missing = [capability for capability, routes in rows.items() if not routes]
    return {"schema": "DATA_SOURCE_COVERAGE_V001", "required": list(required),
            "routes": rows, "uncovered": missing,
            "complete": not missing, "authorises": []}
