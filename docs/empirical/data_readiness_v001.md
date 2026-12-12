# Real-data readiness, V001

Status: **investigation only.** No subscription, account, credential or provider
call was used or created. This page records what exists in the repository, what
is unverified and the exact owner action for each route.

Date: 2026-12-12. Baseline: `main` at `b6b05ed`.

## Minimum dataset for the intended pilot

A route is suitable only if all of these are true:

- Daily prices with splits and cash distributions, so a total return exists.
- Historical index membership, including securities that later left.
- Delisting dates and delisting returns.
- A point-in-time identity map, so a ticker change does not merge two firms.
- As-reported fundamentals with publication timestamps and revision history.
- A publication clock that supports a decision before the first tradable close.
- A licence that permits research use and derived publication.
- Custody and retention terms that the repository can honour.

A route that connects but lacks one of these is not a pilot dataset.

## Current routes

| Route | Repository state | Verified now | Owner action | Verdict |
|---|---|---|---|---|
| SEC EDGAR companyconcept, submissions and Financial Statement Data Sets | Adapters and receipt checks exist | Schema and parsing on synthetic or saved fixtures; no live request in this pass | Approve the exact payload and user-agent for a bounded acquisition | Implemented, live unverified |
| FRED and ALFRED | FRED adapter exists; ALFRED realtime vintages are described | Publication-lag modelling and vintage parsing on fixtures; no key or live call | Provide a key and approve a bounded series list | Partially verified |
| Alpha Vantage | Adapter exists | Daily bars and split/dividend fields on fixtures | None for the pilot: the route has no delisting return or historical membership | Unsuitable for the pilot |
| Loughborough University institutional access | No repository artefact | None | Ask the library which WRDS, CRSP, Compustat or Datastream packages the account includes, and the licence terms for derived output | Unknown, externally blocked |
| WRDS, CRSP, Compustat | No account or credentials | None | Obtain a licence quote and confirm custody, retention and derived-publication terms | Unknown, externally blocked |
| Other licensed vendor | Not investigated | None | Name the vendor and the exact product before review | Unresolved |

## What must be checked before a first pilot

1. Legal use: the licence names research use, derived results and retention.
2. Coverage: the declared universe and period are complete, including exits.
3. Clocks: every feature has a publication time and a vendor availability time.
4. Revisions: the vendor keeps enough history to select a first release or a
   latest vintage.
5. Returns: a total-return series reconciles to an independent calculation.
6. Identity: a point-in-time map resolves each row to one security.
7. Terminal outcomes: delisting and suspension rules are explicit.
8. Reproduction: a frozen extract rebuilds the same panel and hash.

## Honest limits

- Adapter code is not evidence of provider access.
- A successful request is not evidence of scientific suitability.
- A free price feed is not a substitute for a point-in-time market panel.
- Public availability of a filing is not the same as vendor availability at a
  decision time.
- No cost estimate is recorded here because no quote was obtained.

## Next owner decision

Choose one route for a bounded access review, or state that institutional access
is unavailable. Until then the real-data workstream stays externally blocked and
offline calibration continues on synthetic worlds.
