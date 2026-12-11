# S03: Quarry and source acquisition

Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Read-only. No retrieval, provider call or credential access was performed. Seven web pages were read for documentation (access dates 2026-12-10, Appendix B).

## 0. Summary

**Verdict.** The document-custody path (`source_v1` → `source_custody_v1` → `quarry_v1`) is carefully built, honest about what it does not establish, and entirely disconnected from the research engine. It has never run live. Nothing in `lab_v1`, `intelligence_v1` or Scout reads a Quarry package, a retrieval result, a stop snapshot or a stop register. The only acquisition-related input the engine consumes is a catalogue that the caller types into `operational.objective`, and that catalogue is self-declared. The first-hundred-experiments evidence plane is the panel path (S05), so the disconnection is acceptable for V1 provided the catalogue stops overstating what it knows.

**Top findings.**
- S03-F01 (HIGH, P0): `ACCESSIBLE` in the Scout catalogue is an unverified caller claim, and the only guard ("a STOPPED route cannot be ACCESSIBLE") is a lowercase string comparison. Verified run: a trailing slash, a scheme-less form, or the apex host defeat it. No code feeds real stop records into `objective`.
- S03-F02 (HIGH, P0 before any live retrieval): the retrieval transport hard-codes `ResearchOS-SourceRetrieval/1` with no contact. SEC fair access asks for a declared company name and contact email.
- S03-F03 (MEDIUM, P1): there is no single evidence-state record. Five schemas carry fragments, and the V001 Quarry import accepts any owner-typed claims (verified run: forged bytes with matching claims give `usable: true`, `identity_flags: []`; the receipt still says `authenticity: UNKNOWN`).
- S03-F04 (MEDIUM, P1): the document path has no consumer; stops are not read by Scout or memory.
- S03-F05 (LOW, P2): `source_search_v1` (466 lines, tests only) was recommended for removal (D-15) and is still present; URL and "named human" validators are duplicated.

**Single most important recommendation.** Replace the free-text catalogue `access` with an evidence-bound field: a source may be shown to Scout as `VERIFIED_ACCESSIBLE` only if it carries a hash of a stop snapshot that does not stop it and a retrieval receipt or dataset-custody record; everything else is `DECLARED_ACCESSIBLE (unverified)`. Canonicalise stop matching with the dispatch-key logic that already exists (S03-WP01). Do not build discovery clients or extraction tooling for V1 (S03-WP05 is a deferral with an offline candidate register only).

## 1. Purpose, current implementation, consumers

### 1.1 Components (VERIFIED-CODE unless stated)

| Component | What it does | Consumers |
| --- | --- | --- |
| `quarry_v1/evidence.py` | Create-only package of one owner-supplied file or one custody-bridged retrieved file; `export` writes exact-byte-range excerpts and a Jev `EVIDENCE_PROSPECTOR` input and `human-inspection.json` (`evidence.py:15-42, 193-236`). | `operator/delegate.py:27` (import-file, status, export, validate-export); `jev_navigation_integration_v1/quarry.py`. No Lab/Scout consumer. |
| `quarry_v1/contracts.py` | Schemas `QUARRY_ROUTE_REGISTRY_V001`, `QUARRY_SUPPLY_V001`, `QUARRY_SUPPLY_V002` (system-retrieved), claims record, retained-record consistency check (`contracts.py:11-19, 35-155`). | as above |
| `quarry_v1/acquisition.py` | Design-only plan; ceilings of 32 requests and 16 MiB (`acquisition.py:5-16`). | `source_v1.retrieve.authorise` |
| `quarry_v1/dataset_custody.py` | One create-only record per licensed or public bulk version (S05 owns). | `lab_v1/pit.py`, `eligibility.py` |
| `source_v1` | One exact-URL HTTPS GET per request with pinned address, robots check, no redirects, identity encoding, receipts, hash-chained journal, derived result, stop register (`retrieve.py:282-327` authorise; `transport.py`). | `source_custody_v1`, `campaign_connected_v1`, `campaign_evidence_v1` (rehearsals only) |
| `source_v1/stops.py` | Builds a stop snapshot from `*stop*.json` records, needs a named-human attestation to be COMPLETE, additive only (`stops.py:73-149`). | `retrieve.authorise` |
| `source_custody_v1` | Turns one verified target receipt plus a named human's claims record into one V002 Quarry package (`custody.py`). | `quarry_v1.import_retrieved` |
| `source_search_v1` | Parses already-captured provider event streams into candidate records; no dispatcher. | tests only (`tests/test_source_search_v1.py`); no `src` importer (grep) |
| `operator` Quarry steps | `QUARRY_IMPORT`, `QUARRY_EXPORT` allowlisted only (`operator/delegate.py:22-27`). There is no `source_v1` or custody step. | Offline operator profile |
| `intelligence_v1/operational.objective` | Scout catalogue and feasibility declaration (`operational.py:154-232`). | Operational Scout |

`lab_v1` and `intelligence_v1` contain no import of `quarry_v1.evidence`, `source_v1` or `source_custody_v1` (grep, empty). `lab_v1/pit.py:418`, `eligibility.py:104` and `evidence_demo.py:210` import only `dataset_custody`. `campaign_v1`, `campaign_connected_v1` and `campaign_evidence_v1` use `source_v1` for rehearsals; they are not the V1 conductor (S12).

### 1.2 What the controls actually establish

Source Retrieval establishes the HTTP transfer of one exact URL (bytes, headers hash, framing, termination, coverage), under an owner scope bound to the implementation hash (`store.py:33-35`), a COMPLETE attested stop snapshot, a cumulative reservation ledger and a clean robots decision. A receipt "establishes" `publication_authenticity: UNKNOWN`, `dataset_completeness: UNKNOWN`, `scientific_meaning: NOT_ESTABLISHED` by constant (`contracts.py:47-49`). That honesty is correct and should be preserved.

Quarry V001 `import-file` establishes only that supplied bytes hash and that the supplier's claims equal the owner-typed route registry. This is a self-consistency check, not provenance (S03-F03).

## 2. Prior research and its implementation

| Prior item | Status at `a9422d0` | Faithful? | Challenge |
| --- | --- | --- | --- |
| REC-EVID-1/3/7 dataset manifest, builder, quality gates | Implemented as `lab_v1/pit.py`, `quality.py` (S05 audits) | Out of scope | Correct priority: the panel path is now the main evidence plane. |
| REC-EVID-4 dataset-level custody | Implemented (`dataset_custody.py`, 170 lines) | Yes | Boundary clean: no overlap with per-document claims. |
| REC-EVID-5 event-driven stop attestation | **Not implemented.** `stops.fresh` still fails on any new `*stop*.json` in a scanned directory (`stops.py:151-163`). | n/a | Agree it is a tax, but the safe form is narrower than "unrelated stop file must not block": an unreadable record (no host) must still block. See WP04. |
| REC-EVID-6 authorised search route | Not implemented; `source_search_v1` still parses captured events only | n/a | I recommend DEFER, not build. No V1 decision depends on automated source search (§3.B). |
| REC-EVID-8 one primary document per hypothesis | Not enforced in code | n/a | Fine as a policy; documentary tier is rare in V1. |
| REC-EVID-11 / D-15 retire `source_search_v1` | **Not done**; docs still say it "governs" (`docs/source_discovery_shared_interface_v001.md:3`) | n/a | Agree: REMOVE (S03-F05). |
| REC-EVID-12 rights register | Partly: licence fields in dataset custody, `known_defects` in PIT | Partial | Not a source-path issue; S05. |
| Prior §2.3 "no chain to a dataset" | Still true for documents; solved for panels through PIT | Yes | Do not bridge documents to panels. A document is evidence for one measurement; a panel is data. |
| Prior claim 16 MiB / 32-URL limits "can't fetch panels" | Still true | Yes | Correct and acceptable: panels enter by owner download plus dataset custody. Do not raise the limits (§3.D). |

Prior finding I extend: the review treated the source layer as unconsumed; I add that the single consumer-shaped interface, the Scout catalogue, is a self-declaration with a defective guard (F01).

## 3. Independent research

### 3.A End-to-end map as implemented

Transitions, with the record created, the human act, what is automated and what refuses.

| # | Transition | Record | Human act | Automation | Refusals (code) |
| --- | --- | --- | --- | --- | --- |
| 1 | candidate | Scout catalogue row `{source, access, fields, note}` (`operational.py:183-186`) | typed by caller | none | free-text length, `access` in (ACCESSIBLE, STOPPED, UNKNOWN) |
| 2 | candidate → registered route | `QUARRY_ROUTE_REGISTRY_V001` route (`contracts.py:6-11`) | owner writes it | schema validation | duplicate id; `stops` and `access_restrictions` block planning (`acquisition.py:34-35`) |
| 3 | route → approved scope | `QUARRY_ACQUISITION_SCOPE_V001` + `SOURCE_RETRIEVAL_SCOPE_V001` | named human owner | `human()` name check, window check | assistant or placeholder names; implementation drift; expired window |
| 4 | stops reconciled | `SOURCE_STOP_SNAPSHOT_V001` + `SOURCE_STOP_ATTESTATION_V001` | named human attests inputs | classify host-level, additive | incomplete attestation; unbound inputs; stale input |
| 5 | accessible → retrieved | request, ledger reservation, receipts, journal, `SOURCE_ACTIVITY_RESULT_V001` | owner instruction to run | pinned GET, robots, no redirect | stopped host/route, exhausted ceilings, non-public address, framing conflict; new stops recorded |
| 6 | retrieved → custody | `QUARRY_RETRIEVAL_CLAIMS_V001` then V002 supply and package | named human claims | native re-verification at import | not finished, interrupted, not custody-eligible, mismatched retained bytes |
| 7 | custody → inspected | `QUARRY_INSPECTION_V001` excerpts + export + `human-inspection.json` | human or tool supplies excerpts | byte-range equality, seal | identity flags, wrong hash, text not UTF-8 |
| 8 | inspected → Jev navigation | Jev input (advisory) | none | offline `N.derive` | contract validation |
| 9 | → scientifically eligible | Level A study packet (S04), Discovery M review (S04) | named humans | `study_readiness_v1` | PENDING by default |
| 10 | documentary claim → Lab | `INVESTIGATION_HANDOFF_V001` `DOCUMENTARY` tier (S04) | named human M review | tier assess | blocked without records |

**Disconnected pathways** (VERIFIED-CODE by grep and read):

1. Steps 5-7 (retrieval, custody, Quarry export) have no consumer in `lab_v1`, `intelligence_v1` or Scout. The operator's allowlist excludes `source_v1` and custody (`delegate.py:27`).
2. Stop records are produced by retrieval (`stops.record`, register journal under `<base>/source-v1/stops/register.jsonl`) and read only by `authorise` for the same base. Scout, Jev, Armoury and memory do not read them. `operational.objective` accepts a `source_stops` argument that no caller in `src` passes (grep: no hit outside the definition).
3. The catalogue (`operational.py:178-186`) carries no pointer to a route id, registry hash, snapshot hash or receipt. "Feasibility" is likewise typed text. Scout can therefore plan on a source that a route stop forbids, provided the caller omits the stop.
4. Quarry V002 packages record `scientific_meaning: NOT_ESTABLISHED`, and nothing later changes it. The only path from a retrieved document to a scientifically eligible claim is the human Level A packet, which is correct but means documents are never evidence in a Lab run.
5. `source_search_v1` outputs (`candidate`, `inspect_capture`) feed nothing.
6. Unreachable states: Quarry `status` returns `usable` / `inspection_usable` booleans with a legacy-semantics label; no consumer reads them except tests.

### 3.B Source discovery: what exists, what V1 should include

Claims below are `REPORTED` from provider documentation unless noted.

| Source | Finding | Class | Limit for Research OS | V1 verdict |
| --- | --- | --- | --- | --- |
| SEC EDGAR APIs (sec.gov/search-filings/edgar-application-programming-interfaces, read 2026-12-10) | `submissions`, `companyfacts`, `frames` JSON on `data.sec.gov`; no key; bulk `companyfacts.zip`, `submission.zip` rebuilt nightly; submissions update in seconds, XBRL in under a minute; "Frames reflect the most recently filed fact for each entity" so values can come from a later filing. | REPORTED | Not point-in-time. Page states no file sizes. CORS unsupported (irrelevant offline). | Candidate source for the panel path (S05). Not for the document path. Use `submissions` for filing clocks only with the four-clock rule. |
| SEC fair access (read 2026-12-10) | Max request rate 10/s; "declare your user agent" as company name plus admin contact email; SEC "does not allow botnets or automated tools to crawl"; users should download only what they need. | REPORTED | Penalty unspecified. | Informs F02. The repo's minimum interval is >= 1 s (`acquisition.py:14`), well under the cap. |
| FRED/ALFRED (`series_observations`, read 2026-12-10) | `realtime_start`, `realtime_end`, `vintage_dates`, `output_type` 1-4 including vintage dates and initial release only; API key required; limit 100000 observations, vintage-date caps (2000 JSON). | REPORTED | Key needed (owner act). Vintage cap forces paging. | Best available vintage macro source. DEFER: no V1 experiment is macro-vintage dependent. Needs custody record with `point_in_time: VENDOR_SNAPSHOT`. |
| OpenAlex, Crossref | Free metadata APIs, CC0 metadata (prior review chapter 05 §5, read 2026-12-09; not re-read). | RECORDED | Coverage labels imperfect; abstracts partly copyrighted. | Candidate-generation aids only. DEFER. |
| Semantic Scholar API | Docs landing page lists Academic Graph, Recommendations and Datasets APIs; the page itself gave no limits or terms. | REPORTED, incomplete | Limits and licence `UNVERIFIED`; verify the Academic Graph API licence page before any use. | DEFER. |
| arXiv API (info.arxiv.org/help/api/tou.html) | One request per 3 s, single connection; metadata CC0; storing e-print content for personal or research use allowed, re-serving not. | REPORTED | Metadata is not evidence of a result. | DEFER. |
| SSRN/RePEc | Not read in this audit. | UNVERIFIED | Would need terms review. | Out. |
| GROBID (grobid.readthedocs.io, read 2026-12-10) | PDF to TEI with header, references, sections, tables, coordinates; about 0.87-0.90 F1 on reference extraction (PMC, bioRxiv sets); Apache-2.0 by badge; Windows support described as "former". | REPORTED | Scientific-paper PDFs, not filings, tables are weakest. Windows owner. | Out of V1. |
| Docling (github.com/docling-project/docling, read 2026-12-10) | MIT code; PDF layout, reading order, table structure; XBRL/iXBRL among supported inputs; local execution, Python >= 3.10; no benchmarks on the page (technical report arXiv:2408.09869 not read). | REPORTED | Model licences are separate; accuracy `UNVERIFIED` for filings. | Candidate for a post-pilot "SUPPLIED_EXTRACTION" producer, never as evidence. |
| LLM extraction with quote-level provenance | Quarry already supports this shape: an extraction text supplied by the caller plus excerpt byte ranges that must reproduce the exact bytes of the supplied text (`evidence.py:200-214`). | ENGINEERING-JUDGEMENT | Verifies the quote against the extraction, not against the PDF; the package says so (`accuracy: UNVERIFIED_AGAINST_ORIGINAL`, `evidence.py:185`). | Keep that boundary. Any extractor output is a claim, never a verified fact. |

**Decision for V1.** Include none of these as live clients. The 100-experiment programme reads a registered panel; a discovery client would change no decision in it. The decision a discovery client would change (what Scout proposes) is better served by an offline `SOURCE_CANDIDATE` register (WP05) that records a candidate as `CANDIDATE` with a locator, a terms note and a date, imported from a file. The owner or a reviewed tool fills it; nothing fetches.

### 3.C Evidence-state machine

**Current state (VERIFIED-RUN).** Crafted-input tests in `scratchpad/S03` (Appendix A):

1. A forged text, a route registry typed by the same person and a `QUARRY_SUPPLY_V001` with `fixture: OWNER_SUPPLIED`, `data_classification: PUBLIC_REPOSITORY`, `originality_claim: ORIGINAL` and matching identity claims imports as `RETAINED_COPY`, `identity_flags: []`, `usable: true`, `inspection_usable: true`. `authenticity` and `historical_availability` remain `UNKNOWN` and the banner states "AUTHENTICITY, M AND READINESS NOT ESTABLISHED". So the label is honest, but `usable: true` and `PUBLIC_REPOSITORY` read as stronger than the evidence.
2. `operational.objective` accepts `access: ACCESSIBLE` for any text. With the same URL also given as a stop, the exact string is refused; `https://www.sec.gov/x/`, `www.sec.gov/x` and `https://sec.gov/x` are accepted as ACCESSIBLE.
3. The V002 path is stronger: `import_retrieved` re-verifies the native retrieval records and requires byte equality, and V002 is refused in `import_file` (`evidence.py:17`). A caller cannot make V002 custody without a native receipt, but the claims inside it are a named human's assertions (preserved correctly).
4. A caller cannot self-declare `SYSTEM_RETRIEVED`: the `fixture` constant is bound to V002 and the retained records must match (`contracts.py:50-54, 121-154`).
5. The disclosure class is also a self-claim in V001: `data_classification` decides whether Jev input is treated as public. S02 should know (cross note).

**Proposed derived state, not stored claim.** A pure function `evidence_state(records) -> state` evaluated at read time, so that no state can be written by a caller.

```
CANDIDATE            locator + terms note, no access evidence
ACCESS_DECLARED      owner catalogue says ACCESSIBLE; basis OWNER_CATALOGUE (unverified)
ACCESS_PERMITTED     owner scope valid + COMPLETE stop snapshot hash that does not stop the URL
RETRIEVED            verified target receipt; coverage COMPLETE | PARTIAL | UNVERIFIED
CUSTODY_CLAIMED      V002 package present; claims by a named human
INSPECTED            human inspection record references verified byte ranges
STUDY_ELIGIBLE       only via Level A review (S04) or the panel eligibility record (S05); never set by S03 code
STOPPED              terminal; derived from any stop entry or register finding for the host/route
```

Each arrow requires the record in the table of §3.A step N and refuses if the record is missing, changed (hash), expired, or stopped. `STOPPED` overrides every state. `ACCESS_DECLARED` is displayed to Scout as unverified. The function reads only existing records; it adds no new human act.

### 3.D Budgets, stops, reuse, feedback

- **Enforcement (VERIFIED-CODE).** Per scope: `attempt_ceiling` <= 8, `total_requests` <= 256, `total_bytes` <= 128 MiB, reservations cumulative and never released (`retrieve.py:317-321`); per-response <= 16 MiB. Requests in one attempt <= 32 with one robots check per host. Interval >= 1 s (`acquisition.py:14`). The check is exact.
- **Reuse across campaigns.** Scope binds `campaign_id`, `branch_id`, `card_sha256` (`retrieve.py:295-297`). Every campaign needs its own owner scope and stop attestation. A retrieved package is not indexed for reuse; nothing prevents re-requesting the same URL under a new scope (the ledger is per `base`). For documents this is acceptable; for a repeated source it is an unmanaged cost. LOW, folded into WP02.
- **Stops to Scout and memory.** None (F01, F04). The stop register is per `base`; new findings are visible to future `authorise` runs on the same base only (`retrieve.py:322`).
- **Stop freshness.** Any new `*stop*.json` under a scanned directory makes the snapshot stale and requires a rebuild and a re-attestation (`stops.py:151-163`). Combined with the `*stop*.json` glob, stops recorded as prose (AGENTS.md) or under names without "stop" never enter the snapshot. The human attestation is the only bridge. This is a deliberate safety rule, but it is brittle (WP04).
- **16 MiB cap, redirect refusal.** Redirects are refused (`transport.py` never follows); EDGAR bulk ZIPs and vendor CDNs fall outside. I recommend KEEP: the document path is for single documents; bulk acquisition is an owner download with dataset custody (S05). Raising the cap would enlarge the attack and cost surface for no V1 decision.
- **Duplicated validators.** Two URL validators (`source_search_v1/common.py:73 public_url`, `quarry_v1/acquisition.py:19 public_locator`) have different rules (the first refuses credential-like query keys; the second does not). The "named human" regex exists twice (`source_v1/contracts.py:29`, `opportunity_scout/post_generation/review.py:38`) and is a name filter only. `source_search_v1` is not retired.

## 4. Findings

### S03-F01: Scout catalogue `access` is self-declared and the stop guard is a string match

- Severity HIGH; confidence CONFIRMED; priority P0; component Scout objective and source catalogue.
- Locations: `intelligence_v1/operational.py:154-232 objective`, `:200-209` guard, `:222-228` `accessible_sources` fed to generation.
- Current behaviour: `ACCESSIBLE`, `STOPPED` and `UNKNOWN` are accepted from the caller. A source is refused as accessible only if its lowercased string equals a stopped string.
- Evidence: `VERIFIED-RUN`: `PYTHONPATH=. python -s scratchpad/S03/stopbypass.py` with `source_stops=["https://www.sec.gov/x"]` printed `refused` for the exact and upper-case forms and `ACCEPTED as ACCESSIBLE despite stop` for `https://www.sec.gov/x/`, `www.sec.gov/x`, `https://sec.gov/x`. `VERIFIED-CODE`: no caller in `src` passes `source_stops`; no code reads the retrieval stop register or any snapshot.
- Root cause: the guard re-implements matching as lowercase text; the catalogue has no link to a route, registry or stop snapshot.
- References: none external. `ENGINEERING-JUDGEMENT`.
- Alternatives: (a) only fix canonicalisation (cheap, still self-declared); (b) require a route id and derive `STOPPED` from the snapshot (chosen); (c) remove `ACCESSIBLE` entirely (loses useful hints).
- Recommendation: S03-WP01.
- Benefit: Scout never proposes a measurement through a recorded stop; every `ACCESSIBLE` shows its basis.
- Scientific risks: over-restrictive host-level matching can hide a legitimate sibling host; keep host-level by design because the repository rule is "unclear scope is host-level".
- Effort S. Dependencies none. Verification: test that the five variants above are refused when a stop is supplied, and a catalogue row without a basis renders `DECLARED_ACCESSIBLE`. Disposition OPTIMISE. Readiness: none assigned; supports R-10 prompt honesty (S01A).

### S03-F02: Retrieval User-Agent carries no contact, contrary to SEC fair access

- Severity HIGH (path would likely misbehave live); confidence PLAUSIBLE; priority P0 before any live retrieval; component Source Retrieval transport.
- Locations: `source_v1/transport.py:14-15` (`USER_AGENT = ROBOTS_AGENT + '/1'`), `:62-69` header set.
- Current behaviour: every request sends `ResearchOS-SourceRetrieval/1`, no owner contact, not configurable, not recorded in the receipt.
- Evidence: `VERIFIED-CODE` as cited. `REPORTED`: SEC asks users to "declare your user agent" in the form company name plus administrative email, with a 10 requests/second cap and discretionary rate limiting (SEC, "Accessing EDGAR Data", read 2026-12-10). Whether SEC blocks a contact-less agent is `UNVERIFIED`; verified only by a live request, which this audit may not make.
- Root cause: the transport was built for loopback and generic hosts.
- Recommendation: S03-WP02. A new scope version supplies the owner's declared agent string; the transport sends exactly that; the receipt records its hash. The contact is owner-provided data; the code and its tests must contain only a synthetic example.
- Alternatives: environment variable (rejected: hidden state); fixed project contact (rejected: invents an identity).
- Benefit: avoids a block and an unauthenticated-identity problem on the first real retrieval.
- Risk: personal contact in receipts; keep records under `.research/` as now.
- Effort S. Verification: a scope without `user_agent` is refused for dispatch; the loopback test asserts the exact header; the receipt hash covers it. Disposition EXTEND. Readiness: none.

### S03-F03: No single evidence-state record; V001 Quarry accepts self-consistent forged supply

- Severity MEDIUM; confidence CONFIRMED; priority P1; component Quarry V001 import and status.
- Locations: `quarry_v1/evidence.py:15-19 import_file`, `:84-95 identification`, `:123-142 status`; `quarry_v1/contracts.py:12-19`.
- Current behaviour: `fixture`, `data_classification`, `source_identity_claim`, `asset_claim`, `historical_availability_claim` are typed by the importer; `identification` compares them to a typed route registry. `status.usable` is true when flags are empty; `usable_semantics` says legacy identity check only.
- Evidence: `VERIFIED-RUN`: `scratchpad/S03/craft.py` produced `status RETAINED_COPY`, `identity_flags []`, `usable true`, `inspection_usable true` for 40 forged bytes, with `authenticity: UNKNOWN`.
- Root cause: V001 is an "owner supplied copy" path by design; the field names (`usable`, `PUBLIC_REPOSITORY`) read stronger than the evidence.
- Recommendation: S03-WP03: rename or replace `usable` in V002 status output, and add the derived state (§3.C). Do not alter V001 files in place.
- Alternatives: remove V001 import (breaks historical packages); leave as is (the banner is honest).
- Benefit: no consumer can mistake a supplied copy for retrieved evidence. Risk: none scientific.
- Effort S-M. Verification: status of the forged package reports `SUPPLIED_COPY_UNVERIFIED`, never `usable: true`; a V002 package reports `RETRIEVED_CUSTODY`. Disposition OPTIMISE.

### S03-F04: Document path and stop records have no consumer; stops are not memory

- Severity MEDIUM; confidence CONFIRMED; priority P1; component source layer integration.
- Locations: grep of `lab_v1`, `intelligence_v1` for `source_v1|quarry_v1.evidence|source_custody` returns nothing; `operator/delegate.py:27` allowlist; `source_v1/stops.py:171-196` register.
- Current behaviour: retrieval and Quarry export finish at a human-inspection record; stops recorded by retrieval live in an ignored per-base journal.
- Evidence: `VERIFIED-CODE` (greps and reads above).
- Root cause: the module group was built for documentary hypotheses (a historical workflow) before the panel path existed.
- Recommendation: do not build a document-to-Lab bridge for V1. Make the stop register and snapshot readable by the objective builder (WP01) and write one `SOURCE_STOP` entry type to Armoury memory only through a reviewed adapter (S11 decides schema). Documentary-tier handoffs (S04) should demand `evidence_state >= INSPECTED` for each cited document.
- Alternatives: a full pipeline from documents to panel (rejected: two cited papers' biases live in the panel; REC-EVID-3).
- Benefit: closes the one loop that matters (a recorded stop shapes Scout). Effort M. Dependencies WP01, S11. Disposition EXTEND (minimal). 

### S03-F05: `source_search_v1` and duplicated validators remain

- Severity LOW; confidence CONFIRMED; priority P2; component source_search_v1.
- Locations: `source_search_v1/*` (466 lines), `tests/offline_inventory.json:2847`, `docs/source_discovery_shared_interface_v001.md:3,190`, `docs/source_search_offline_v001.md`; duplicates `source_search_v1/common.py:73` vs `quarry_v1/acquisition.py:19`; `source_v1/contracts.py:29` vs `opportunity_scout/post_generation/review.py:38`.
- Evidence: `VERIFIED-CODE`; D-15 in `09_disposition_register.md` says REMOVE, P2.
- Recommendation: S03-WP04: move the credential-like-query check into `public_locator`, delete the package and its test with an inventory edit, and rebuild the docs index. Keep the historical docs but mark them superseded.
- Effort S. Verification: `public_locator` refuses `?api_key=`; the offline inventory still equals the test code. Disposition REMOVE.

### S03-F06: Stop freshness is brittle; unrelated stops invalidate, prose stops are invisible

- Severity MEDIUM; confidence CONFIRMED; priority P2; component stop snapshot.
- Locations: `stops.py:151-163 fresh`, `:81-83 scan` (`*stop*.json` glob), `:35-44 classify`.
- Current behaviour: a new stop file anywhere in a scanned directory forces rebuild and re-attestation; stops not in a file whose name contains `stop` are never read.
- Evidence: `VERIFIED-CODE`. REC-EVID-5 not implemented.
- Recommendation: S03-WP06 narrow the staleness rule: a new URL-record whose hosts do not intersect the request's hosts does not block; a record that names no host (cannot be interpreted) still blocks. Retain the glob, but print a count of files that match no pattern at snapshot build time so the human attestation covers them.
- Risk: a stop in an unreadable shape. The safeguard above retains the human step.
- Effort S. Disposition OPTIMISE.

### S03-F07: 16 MiB and per-URL limits cannot fetch EDGAR bulk or large per-company JSON

- Severity LOW; confidence PLAUSIBLE; priority P2; component retrieval ceilings.
- Locations: `contracts.py:31 MAX_BYTES`, `acquisition.py:5-13`.
- Evidence: `VERIFIED-CODE`; EDGAR bulk file sizes are not stated on the page read (`UNVERIFIED`; verify by an owner-run HEAD request through the normal scope). The panel path handles bulk by owner download and dataset custody (`dataset_custody.py`).
- Recommendation: KEEP; document that bulk data enters via dataset custody; do not raise the cap. Disposition KEEP.

### S03-F08: Owner scope is bound to the whole implementation hash

- Severity INFO; confidence CONFIRMED; priority P3.
- `store.py:33-35` hashes every `source_v1/*.py` plus declared dependencies. WP02 changes `source_v1`, so any existing synthetic scope is invalidated (acceptable: none is live) and the implementation team must regenerate test scopes. KEEP; this is the right design.

### S03-F09: Positive confirmations

- Severity INFO. Verified: V002 cannot be created by `import_file`; the native re-verification (`evidence.py:22-42`); the transfer coverage never exceeds the transfer (`contracts.py:38-39, 82-84`); safe paths and create-only writes (`io.py:17-23, 64-70`); reservations never released (`retrieve.py:317-321`); host-level stop default; robots enforced. KEEP.

## 5. Readiness criteria assessment

No criterion is assigned to S03. Relationship to the readiness table: R-03 (real data access) and E-06 stay `EXTERNALLY_BLOCKED` because they need the owner's written licence answer. This layer's engineering capability for documents is complete offline; internal mathematics is not applicable; synthetic operational evidence exists (rehearsals, loopback TLS tests, recorded in `RECORDED` reports I did not re-run); external empirical evidence is zero (no live attempt exists). Internally resolvable deficiencies: F01, F02, F03. Closure of live evidence requires an owner scope, a stop attestation and an owner-instructed first retrieval.

## 6. Proposed work packages

### S03-WP01: Evidence-bound catalogue and canonical stop matching (P0, S-M)

- Objective: Scout can no longer be told a source is accessible without a basis, and recorded stops always override.
- Resolves F01, part of F04.
- Justification: `ENGINEERING-JUDGEMENT`; the verified bypass.
- Files: new `src/research/source_v1/state.py` (pure functions); edit `intelligence_v1/operational.py` (S01A coordinates) and `lab_v1/scout.py` prompt text where it prints `accessible_sources`.
- Contracts. Objective catalogue row V2: `{source, route_id|null, declared_access, access_evidence: {kind: NONE|STOP_SNAPSHOT|RETRIEVAL_RECEIPT|DATASET_CUSTODY, sha256|null}, fields, note}`. `OBJECTIVE_SCHEMA` gets a new version string; V1 objectives remain loadable and are displayed as unverified.
- Algorithm. `canonical_host(s)`: lowercase, strip scheme/port/path/userinfo, strip a leading `www.`, IDNA-encode. `stop_match(source, entries)`: if `source` parses as a URL, compare `source_v1.contracts.dispatch_key` after stripping a trailing slash, and compare `canonical_host` against each entry's host; a host stop blocks the host and its subdomains (`h == s or h.endswith('.'+s)`). For non-URL free text, match when the canonical text equals a stop entry's canonical host or a registered route id. Entries come from a snapshot loaded by `stops.snapshot(ref)` (so COMPLETE, attested, fresh) plus `stops.findings(base)`. The objective takes `stop_snapshot` (path+sha) instead of a caller list; the old `source_stops` argument stays but is merged.
- Display state: `STOPPED` if matched; `VERIFIED_ACCESSIBLE` only when evidence kind is RETRIEVAL_RECEIPT or DATASET_CUSTODY and verified by hash; otherwise `DECLARED_ACCESSIBLE`. Prompt text lists them separately.
- Errors: mismatched evidence hash refuses with `OBJECTIVE_ACCESS_EVIDENCE_MISMATCH`; any stop match refuses a row declared accessible.
- Security: no network; hash reads use `store.read` bounds.
- Compatibility: V1 objective hash unchanged; new field set is V2 only.
- Tests: `test_catalogue_stop_variants_refused` (trailing slash, scheme-less, apex, mixed case, subdomain); `test_declared_access_not_verified_label`; `test_verified_access_needs_matching_hash`; `test_v1_objective_still_valid`; negative control: an unrelated host stays accessible.
- Acceptance: all five bypass strings from Appendix A refuse; the 10-experiment demo objective still builds; offline inventory updated.
- Non-goals: no discovery of new stops; no network check of access.
- Depends on: none. Priority P0.

### S03-WP02: Owner-declared user agent and recorded request identity (P0 before live, S)

- Objective: every real request names the operator contact the owner chose.
- Resolves F02. Research: SEC fair access page (Appendix B).
- Schema: `SOURCE_RETRIEVAL_SCOPE_V002` adds `user_agent` (string, 8-200 chars, no control characters, pattern requires one `@` contact and a name token). `SOURCE_RETRIEVAL_RECEIPT_V002` adds `user_agent_sha256`. V001 scope and receipt stay valid for loopback tests; `authorise` refuses live dispatch (non-loopback host) with a V001 scope.
- Files: `source_v1/contracts.py`, `transport.py` (agent becomes a constructor parameter), `retrieve.py` (pass from scope, record hash), custody preflight (`receipt` key sets), tests.
- Non-goal: the code never contains a real contact; the owner authors the scope.
- Tests: `test_scope_without_agent_refused_for_live`; `test_exact_header_sent_loopback`; `test_receipt_records_agent_hash`; negative control: a V001 scope still dispatches to the loopback server.
- Acceptance: owner-specific string never appears in tracked files (grep test over fixtures uses a synthetic one).
- Priority P0 before live; effort S.

### S03-WP03: Derived evidence state and honest status vocabulary (P1, M)

- Objective: one function says which §3.C state a document is in, from records only.
- Resolves F03, F04.
- Files: `source_v1/state.py` (shared with WP01), `quarry_v1/evidence.py:status` output extended with `evidence_state` (new keys only; V001 keys stay), CLI `python -m src.research.quarry_v1 status` prints it.
- Rules: `SUPPLIED_COPY_UNVERIFIED` for V001 packages; `RETRIEVED_CUSTODY` for V002 with matching retained records; `STOPPED` overrides. `usable` stays for compatibility but adds `usable_semantics` already present; new key `eligible_for_science: false` always (S03 never sets true).
- Tests: forged package gives `SUPPLIED_COPY_UNVERIFIED`; V002 fixture gives `RETRIEVED_CUSTODY`; stop on the route gives `STOPPED`; tampered retained receipt refuses.
- Acceptance: no output of this layer contains `STUDY_ELIGIBLE`.
- Non-goal: no new human record.

### S03-WP04: Retire `source_search_v1` and merge validators (P2, S)

- Objective: one URL validator and no unused package.
- Resolves F05. Files: remove `src/research/source_search_v1/`, `tests/test_source_search_v1.py`, inventory entry; add credential-query refusal to `quarry_v1/acquisition.public_locator`; mark docs `source_search_offline_v001.md` and the shared interface section superseded; `python -m src.research.docs_index build`.
- Tests: `test_public_locator_refuses_credential_like_query`; inventory equality check.
- Acceptance: public suite and the inventory equal the tests; no import of the removed package (grep).
- Non-goal: do not alter frozen historical reports.

### S03-WP05: Offline source candidate register, no discovery client (DEFER live, S)

- Objective: provide a file-based `SOURCE_CANDIDATE_V001` list (locator, terms note, checked date, status CANDIDATE) so that Scout feasibility has a place to read candidates.
- Provisional: implement only if the 10-experiment pilot shows Scout feasibility entries are re-typed repeatedly; evaluation: count of hand-typed catalogue rows per experiment in the pilot (threshold > 5 repeated rows).
- Decision for first 100 experiments: none; DEFER. Alternatives compared: OpenAlex/Crossref client (DEFER), EDGAR full-text search (excluded: SEC prohibits crawlers; no documented search API found in pages read, `UNVERIFIED`), Docling (DEFER).

### S03-WP06: Event-scoped stop freshness (P2, S)

- Objective: implement REC-EVID-5 safely. Resolves F06.
- Files: `source_v1/stops.py:fresh`.
- Rule: for a new unlisted `*stop*.json`, call `classify`; `URL_RECORD` with hosts disjoint from the request's hosts does not block; `QUARRY_REGISTRY` records with no overlap do not block; `UNRESOLVED` blocks. Additions are listed in the check output.
- Tests: `test_unrelated_stop_record_does_not_stale`, `test_affected_host_stale`, `test_unresolved_record_stale`; negative control: a stop naming a request host still refuses.
- Acceptance: no stop that names a request host can pass; existing stop tests unchanged.

## 7. External dependencies

- First live retrieval needs: an owner-authored scope, an attested stop snapshot, the owner's declared contact agent, and an owner instruction to run.
- Documented-availability facts for SEC, FRED, OpenAlex and arXiv are not the owner's confirmed eligibility; the owner confirms terms and keys (S05).
- ALFRED needs an API key (owner act). Semantic Scholar terms and bulk EDGAR file sizes remain `UNVERIFIED`.
- No human inspection, claims record or Level A review can be produced by code.

## 8. Preserve

- V002 creation only through native re-verification; no caller `SYSTEM_RETRIEVED`.
- Coverage derived from the transfer; constants `UNKNOWN` / `NOT_ESTABLISHED` in custody.
- Additive stops, host-level default, cumulative non-released reservations, one attempt claim, create-only files, no redirect, robots required.
- Named-human attestations with assistant-name refusal; "claims, not facts" statements.
- The refusal to treat stopped routes as retryable.

## 9. Cross-component notes for the principal

- S01A: the Scout catalogue is the only consumer of source state; WP01 changes its schema and the prompt text that lists `accessible_sources`. Coordinate the `OBJECTIVE_SCHEMA` version.
- S02: `data_classification` in V001 Quarry supply is a caller claim that gates what may be sent to a provider (Jev input). Provider dispatch must not trust it without the owner payload authorisation.
- S04: documentary-tier handoff should require an `evidence_state` of `INSPECTED` per cited document; S03 never sets `STUDY_ELIGIBLE`.
- S05: bulk EDGAR/FRED data enters through `dataset_custody` and PIT; frames are not point-in-time (SEC page); ALFRED vintages map to `point_in_time: VENDOR_SNAPSHOT`.
- S11: a stop-to-memory adapter needs a schema; S03 only supplies the snapshot hash and entries.
- S13: UA handling, host-level stop matching and the `human()` regex duplication (name filter, not authentication) are in S13's scope too.
- S14: removing `source_search_v1` edits `offline_inventory.json`; the inventory must equal the test code.

## Appendix A: diagnostics

Scratch directory `C:\Users\runni\AppData\Local\Temp\claude\c--Users-runni-quant\56f52e0b-e366-4dfb-a533-398f689b47ea\scratchpad\S03\`.

- `craft.py` (run `PYTHONPATH=. python -s craft.py <dir>` with `<dir>` = `...\S03\w`): imports forged text via `quarry_v1.evidence.import_file` and builds an objective with `ACCESSIBLE`. Output: receipt `RETAINED_COPY`, `identity_flags: []`; status `usable: true, inspection_usable: true, authenticity: UNKNOWN`; objective printed `accessible_sources: ['https://www.sec.gov/x']`.
- `stopbypass.py`: `objective(..., source_stops=["https://www.sec.gov/x"])` with five spellings. Output: refused for the exact and the upper-case forms; accepted for `https://www.sec.gov/x/`, `www.sec.gov/x`, `https://sec.gov/x`.
- No network, provider or credential access. No repository file was modified except the two report files.

## Appendix B: references (accessed 2026-12-10)

- SEC, "Accessing EDGAR Data" (fair access, user agent, 10 requests/second). https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
- SEC, "EDGAR Application Programming Interfaces" (submissions, companyfacts, frames, bulk ZIPs, nightly rebuild). https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- Federal Reserve Bank of St. Louis, FRED API `series/observations` (realtime periods, vintage dates, output types, API key). https://fred.stlouisfed.org/docs/api/fred/series_observations.html
- GROBID documentation, Introduction. https://grobid.readthedocs.io/en/latest/Introduction/
- Docling repository README. https://github.com/docling-project/docling
- Semantic Scholar API documentation landing page (no limits or licence stated there). https://api.semanticscholar.org/api-docs/
- arXiv, API Terms of Use. https://info.arxiv.org/help/api/tou.html
- Prior chapter (not re-read): `reports/research_review_2026-12-09/05_evidence_acquisition.md` citing OpenAlex, Crossref, Shumway (1997), Banz and Breen (1986), Lyle, Siano and Yohn (2024).
