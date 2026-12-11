# Implementation tracking register

**State: NOT STARTED. The audit is complete; no production work has begun.**

Owner, priority, state and gate are authoritative in this table. Wave and effort are authoritative in `../FINAL_IMPLEMENTATION_SPECIFICATION.md` and `../IMPLEMENTATION_ORDER.md`. If a prompt differs on ownership, this table wins.

## 1. Work packages

| WP | Title | Workstream | Priority | State | Branch | Gate | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| WP-00 | Contracts and schema registry | W0 | P0 | NOT STARTED | `impl/v1-contracts` | G0 | — |
| WP-01 | Programme registry | A | P0 | NOT STARTED | `impl/v1-programme` | G1 | — |
| WP-02 | Run anchor | A | P0 | NOT STARTED | `impl/v1-programme` | G1 | — |
| WP-03 | Status re-derivation | A | P0 | NOT STARTED | `impl/v1-programme` | G1 | — |
| WP-04 | Claim grade and error control | I | P1 | NOT STARTED | `impl/v1-integration` | G5 | — |
| WP-05 | Scout handoff V002 and consumer | B | P0 | NOT STARTED | `impl/v1-scout` | G2 | — |
| WP-06 | Measurement plan V002 and probe | B | P0 | NOT STARTED | `impl/v1-scout` | G2 | — |
| WP-07 | Critic, refinement, diversity, evaluation | B | P1 | NOT STARTED | `impl/v1-scout` | G2 | — |
| WP-08 | Memory record V002 | B | P0 | NOT STARTED | `impl/v1-scout` | G2 | — |
| WP-09 | Provider registry and transports | C | P0 | NOT STARTED | `impl/v1-providers` | G1 | — |
| WP-10 | Provider budget and concurrency | C | P0 | NOT STARTED | `impl/v1-providers` | G1 | — |
| WP-11 | Jev live path | C | P1 | NOT STARTED | `impl/v1-providers` | G2 | — |
| WP-12 | Provider activation and smoke | I | P1 | NOT STARTED | `impl/v1-integration` | G5 | — |
| WP-13 | Inference V002 | D | P0 | NOT STARTED | `impl/v1-inference` | G1 | — |
| WP-14 | Whetstone V002 | D | P0 | NOT STARTED | `impl/v1-inference` | G1 | — |
| WP-15 | Temper V002 | E | P0 | NOT STARTED | `impl/v1-portfolio` | G1 | — |
| WP-16 | PIT provenance V002 | E | P0 | NOT STARTED | `impl/v1-portfolio` | G1 | — |
| WP-17 | Selection and confirmation V003 | E | P0 | NOT STARTED | `impl/v1-portfolio` | G2 | — |
| WP-18 | Battle integrity V003 | F | P0 | NOT STARTED | `impl/v1-battle` | G2 | — |
| WP-19 | Repro schema registry and recovery | G | P0 | NOT STARTED | `impl/v1-ops` | G3 | — |
| WP-20 | Front door and scaffold | G | P0 | NOT STARTED | `impl/v1-ops` | G3 | — |
| WP-21 | Filesystem and path hardening | H | P0 | NOT STARTED | `impl/v1-security` | G1 | — |
| WP-22 | Prompt injection and disclosure | H | P0 | NOT STARTED | `impl/v1-security` | G2 | — |
| WP-23 | Supply chain and CI | H | P1 | NOT STARTED | `impl/v1-security` | G3 | — |
| WP-24 | Integration acceptance | I | P0 | NOT STARTED | `impl/v1-integration` | G5 | — |

## 2. Finding closure

A finding is `CLOSED` only when its named test fails on the base commit and passes on the workstream commit, and the evidence is in the PR. A finding is `DEFERRED` with a reason and a date. No finding is `CLOSED` by a comment.

| Finding group | WP | State | Test |
| --- | --- | --- | --- |
| S13-F01, C3-F01 | WP-02/03 | OPEN | anchor/status |
| S09-F02, S13-F02, S14-F03 | WP-01 | OPEN | programme |
| S01A-F01/F09, S04-F01/F04, S12-F01/F02/F07 | WP-05 | OPEN | handoff V002 |
| S01A-F03/F05, S03-F01, S04-F07/F08 | WP-06 | OPEN | measurement probe |
| S01A-F04/F12, S01B-F01/F02/F04 | WP-07 | OPEN | critique/evaluation |
| S11-F01/F02/F05, S12-F03 | WP-08 | OPEN | memory |
| S02-F01–F04, S13-F04 | WP-09 | OPEN | provider v2 |
| S02-F05, S13-F03 | WP-10 | OPEN | budget |
| S06-F01–F10 | WP-13 | OPEN | calibration |
| S07-F01–F04 | WP-14 | OPEN | leakage |
| S08-F01–F04, S05-F01/F07 | WP-15 | OPEN | Temper |
| S05-F01–F09 | WP-16 | OPEN | PIT |
| S09-F01–F05, S04-F02/F03/F05 | WP-17 | OPEN | selection |
| S09-F10, C2 | WP-04 | OPEN | claim grade |
| S02-F12, S11-F03/F04 | WP-11 | OPEN | Jev |
| S02-F11/F13 | WP-12 | OPEN | activation |
| S10-F01–F06 | WP-18 | OPEN | Battle |
| S14-F01–F04 | WP-19 | OPEN | repro |
| S15-F01/F02 | WP-20 | OPEN | owner journey |
| S13-F07, C3-F03 | WP-21 | OPEN | paths |
| S13-F06, S11-F06 | WP-22 | OPEN | injection |
| S13-F09/F14, S03-F02 | WP-23 | OPEN | supply chain |

## 3. Cross-component requests

| Date | From | File | Reason | Owner | State |
| --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — |

## 4. Open decisions

| Decision | Owner | Needed by | State |
| --- | --- | --- | --- |
| Owner signing key and trust file | Owner | WP-02 | OPEN |
| Claim grade of the pilot | Owner | WP-04 | OPEN |
| Provider routes and budget | Owner | WP-12 | OPEN |
| Data route and licence | Owner | Pilot | OPEN |
| Two raters and adjudicator | Owner | R-17 | OPEN |
| Level A packet (confirmatory) | Owner + human | R-16 | OPEN |

## 5. Progress log

| Date | Workstream | Event | Commit | Note |
| --- | --- | --- | --- | --- |
| 2026-12-10 | Audit | Package complete | — | No production change |
