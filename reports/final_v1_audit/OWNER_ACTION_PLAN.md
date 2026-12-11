# Owner action plan

**The audit is complete. The implementation programme is specified. These are the acts that only you can take.**

Nothing here is drafted for you. A typed name is an attestation, not authentication. A licence acceptance, a spend decision, a rating and a review are your acts, not an assistant's.

## 1. Read first

1. `EXECUTIVE_SUMMARY.md` — the result in eight pages.
2. `READINESS_REASSESSMENT.md` — why 0 of 18 criteria are PASS today.
3. `FINDINGS_REGISTER.md` §14 — the official records that are false.
4. `FINAL_IMPLEMENTATION_SPECIFICATION.md` — what the engineering programme will change.
5. `PILOT_10_EXPERIMENT_PROTOCOL.md` — what the first real work will be.

Do not start a real-data run before the P0 work packages are merged. The audit found defects that can make a campaign run something other than the reviewed claim.

## 2. Decisions only you can make

| # | Decision | Why it matters | Recommended default | Needed by |
| --- | --- | --- | --- | --- |
| D1 | Hold an owner signing key and a trust file outside the checkout | Without it, a run is `UNANCHORED`; tamper evidence is absent | Yes: one Ed25519 key, offline backup, trust file in a private folder | WP-02 |
| D2 | Claim grade of the 10-experiment pilot | A pilot cannot produce a confirmatory claim | `EXPLORATORY`; output `EXPLORATORY_CONFIRMED` at best | Pilot |
| D3 | Data route | No run without a licensed panel | Query Loughborough WRDS first; Sharadar or Norgate as the funded fallback | Pilot |
| D4 | Data spend and storage | Only you can accept a licence or spend | Set a hard ceiling before any order | Pilot |
| D5 | Provider accounts and budget | No live intelligence without them | API keys for Anthropic, OpenAI and Google; provider-side hard limit | Smoke test |
| D6 | Model routes | The stack is provisional until the evaluation runs | Astra or Opus for generation; a different family for criticism; Sol or Sonnet for extraction | Smoke test |
| D7 | Two raters and an adjudicator | R-17 cannot close without them | Two colleagues, independent, calibrated on five anchors | Evaluation |
| D8 | Documentary M review | Only a named human can supply it | Only if a documentary claim enters the pilot | R-16 |
| D9 | Level A packet | Only a human can sign it; trust must be outside the checkout | Not for the pilot; only for a confirmatory study | R-16 |
| D10 | One programme root for the 100 campaign | The registry needs one owner-assigned id | One root, one id, no forks | 100 campaign |

Record each decision in your own file with a date and a hash of the evidence. Do not ask an assistant to complete it.

## 3. Sequence

### Phase 0 — while the engineering runs (now)

1. Read the audit.
2. Write to Loughborough Library and your department about WRDS and LSEG Workspace. Ask four questions: Is the university a WRDS subscriber? Can an undergraduate have an account, and with which sponsor? Does the licence permit local storage of derived panels? Does it permit research use of CRSP/Compustat?
3. Ask the same four questions of one paid vendor (Sharadar or Norgate).
4. Decide D1 and D2.
5. Open the three provider accounts or confirm that you will not. Set a provider-side hard limit.
6. Choose two raters and ask them whether they are willing. Do not show them any card yet.

### Phase 1 — after G1 (programme, providers, inference, Temper, PIT, security)

1. Approve the provider routes and a first smoke budget.
2. Run one smoke test per vendor with the fixture and then, if you choose, live. Keep the receipts.
3. Review the calibration table. If the size is outside 3.5–7.5%, do not proceed; the implementation is wrong.
4. Choose the data route and record the decision.

### Phase 2 — after G2 (Scout, selection, Battle)

1. Run the Scout with a fixture and read one card yourself. Check that the measurement plan is one you could defend.
2. Approve one synthetic campaign and read the report. Check that the claim hash matches the card and the confirmation basis matches the selection.
3. Run the 10-experiment rehearsal. Do not use real data yet.

### Phase 3 — after G4 (integration acceptance)

1. Obtain the licence and the extract. Record the custody hash.
2. Write the ten cards with the Scout. Do not let it invent a field.
3. Approve the plan hash.
4. Run the pilot. Label it `EXPLORATORY`.
5. Read the report, the confirmation and the memory record. Decide whether the next campaign is justified.

## 4. What you must not do

- Do not accept a licence on the assumption that a university subscription covers you personally.
- Do not send licensed data to a model provider without a written licence check and a disclosure decision.
- Do not treat a typed reviewer name as identity.
- Do not let an assistant draft an M review, a rating, an owner decision or a Level A packet.
- Do not approve a plan you have not read.
- Do not run a campaign after a calibration failure.
- Do not describe a synthetic or retrospective result as live evidence.
- Do not trade, place an order or allocate capital from any output.

## 5. Cost expectations

| Item | Order of magnitude | Basis |
| --- | --- | --- |
| Provider smoke test | < $5 | Three calls, 256 output tokens, $1 ceiling each |
| Scout batch | ~$2–$20 | Six calls; actual vs worst-case reservation |
| Intelligence evaluation | ~$650–$1,500 | Eight arms × 150 cards; compute from the declared mix |
| Data | External | Vendor page; no estimate here |
| Human raters | Your arrangement | Do not assume free labour |

The provider figures are arithmetic from published prices, not quotes. The data figure is deliberately absent: a price copied from memory would be false.

## 6. What success looks like

The pilot succeeds if:

- every experiment is the reviewed card;
- the confirmation uses the selection accounting;
- the programme records every attempt;
- the report states what the evidence supports and what it does not;
- a negative result is recorded and useful;
- the next generation reads the mechanism, not only an id.

The pilot does **not** succeed because a strategy is profitable. A profitable synthetic or retrospective result is not evidence. A well-run null result is a success for the system.

## 7. Where to record your decisions

Create your own files outside the repository, or in a private folder you control:

- `owner_data_decision_<date>.md`
- `owner_provider_decision_<date>.md`
- `owner_pilot_approval_<date>.md`
- `owner_signing_key.md` (fingerprint only; never the private key)

Give each a hash and a date. The system records the hash; it never records the secret.
