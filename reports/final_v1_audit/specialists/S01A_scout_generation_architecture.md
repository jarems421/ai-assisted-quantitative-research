# S01A — Scout and Forge: generation architecture

**Final V1 independent audit. Commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. 2026-12-10. Read-only research and audit. No production change. Every recommendation is `PROPOSED`.**

---

## 0. Summary

The operational Scout is a real architectural advance over one-shot FORGE. It has a two-stage measurement-first lane, a strict card contract, anchored criticism, one immutable refinement, a consumed-once fixture provider, explicit deferral and a validated handoff. Those are the right controls, and they should be preserved.

The advance stops at the scientific boundary. The handoff validates a full measurement plan and then the consumer drops it. A campaign manifest receives the card's `hypothesis` object, but no source, field, join key, population, window, expected N, units or falsifier. One caller-supplied spec triple is copied to every accepted card, and the contract accepts any non-empty spec string. A card can name a source that the objective declared `STOPPED` and still return `READY_FOR_LAB_HANDOFF`; I reproduced this. Stage 2 returned six ideas and two cards with `rejected: []`, so four mechanisms disappeared with no record. A single provider object serves generation and criticism, but the authorised transport enforces one role, so a live batch cannot run with one authorisation; I reproduced both refusals. The batch records `model_identity: SUPPLIED_BY_CALLER_NOT_VERIFIED` even when a real provider was used. A HARD critic finding can be answered by a one-character edit because the revised card is never re-criticised.

Novelty is internal and lexical only. The card drops the stage-1 `why_unusual` field. Nothing checks a factor catalogue or the literature. The fingerprint is an exact hash of `mechanism|predictor|outcome`, so a new proxy for the same mechanism is counted as a new hypothesis. Concentration is reported but never gates.

R-10 is **PARTIAL**, not PASS. The single most important change is a handoff V002 that carries a per-card measurement binding into the campaign and refuses a mismatch, plus a three-stage `DIVERGE → PROBE → CARD` design that makes source and field existence a deterministic step before a full card is written.

---

## 1. Purpose, current implementation, consumers

### 1.1 Purpose

The component turns one declared research objective into 2–4 measurement-ready cards and one validated `SCOUT_TO_LAB_HANDOFF_V001`. It must not execute a stage, bind a dataset, approve an experiment, write memory or authorise spend. The handoff is an input to the Lab conductor, not a finding.

### 1.2 The actual path

| Step | Function | What it does | Evidence |
|---|---|---|---|
| Objective | `intelligence_v1/operational.py:154 objective` | Binds question, campaign id, family, mode, budget, source catalogue, feasibility, tags, knowledge cutoff and source stops. Rejects a source declared both `ACCESSIBLE` and `STOPPED`. | `VERIFIED-CODE` |
| Plan | `operational.py:279 plan`; `lab_v1/scout.py:154 plan_lane` | Builds prompts and a plan identity. Calls no provider. Adds a feasibility prefix and, for `FORGE_M`, a compact memory brief. | `VERIFIED-CODE` |
| Run | `operational.py:563 run` | Stage 1 and stage 2 (two-stage lanes) or one call; ingests; runs three critics; optionally refines; computes duplicate/concentration report; builds and validates the handoff; writes `session.json`. | `VERIFIED-CODE` |
| Ingest | `scout.py:107 ingest`; `:257 ingest_control` | Validates 6–8 ideas, 2–4 cards, all eight measurement fields, 2–4 analyst hours, and writes one immutable batch. | `VERIFIED-CODE` |
| Critics | `scout.py:287 critique_request`; `:308 ingest_critique` | Three dimensions, `HARD`/`SOFT`, each finding must quote an exact substring of the named field. | `VERIFIED-CODE` |
| Refinement | `scout.py:343 refine_cards` | One revision. Every HARD finding needs a response. A `CHANGED` response must alter the named field. | `VERIFIED-CODE` |
| Diversity | `scout.py:410 mechanism_report` | Token Jaccard over title+mechanism+outcome; duplicate at ≥ 0.8, cluster at ≥ 0.55. | `VERIFIED-CODE` |
| Handoff | `operational.py:389 handoff`; `:488 validate_handoff` | Defers a card for a retained HARD finding, a batch fingerprint duplicate, a near duplicate, a duplicate of a supported prior result, or missing specs. Emits the nine Lab experiment fields. | `VERIFIED-CODE` |
| Consumer | `lab_v1/consumer.py:93 build` | Reads one handoff or session, re-derives its hash, validates it, copies experiments field for field, substitutes caller spec paths, builds a `LAB_CAMPAIGN_V002` manifest, and runs `campaign.check`. | `VERIFIED-CODE` |

### 1.3 Lanes

| Lane | Calls | Catalogue | Memory brief | `why_unusual` | Purpose |
|---|---:|---|---|---|---|
| `DIRECT_LLM` | 1 | No | No | Dropped | Minimal baseline. |
| `FORGE_CONTROL` | 1 | Yes | No | Dropped | Original single-call control. |
| `FORGE_MEASURE` | 2 | Yes | Empty placeholder | Dropped | Two-stage measurement-first. |
| `FORGE_M` | 2 | Yes | Real, hash-checked | Dropped | Memory-informed arm. |
| `FORGE_M_CRITIQUE` | 6 | Yes | Real | Dropped | Memory plus three critics and refinement. |

`VERIFIED-CODE`: `scout.py:64 _card` defines the card fields; `why_unusual` is not among them. `scout.py:143 LANES`; `comparison.py:42 ARMS`.

### 1.4 What the consumer actually consumes

`consumer.build` copies the nine Lab fields (`consumer.py:36`, `:123`). It writes `campaign.json` and `source_binding.json`. It does **not** write `measurement_plans`. The plan survives only in the handoff file. The binding records `deferred`, but not the measurement plan, the critique, the refinement, the novelty rationale or the mechanism clusters.

The demo makes this concrete. `inv1-handoff.json` contains two experiments. Both carry:

```json
"specs": {"crucible": "crucible.json", "temper": "temper.json", "whetstone": "whetstone.json"}
```

The values are file names, not content hashes. `validate_handoff` requires only non-empty strings (`operational.py:488`). The consumer later substitutes a caller-supplied path map (`consumer.py:123`). Nothing compares the card's predictor, outcome, source or population with the specs.

### 1.5 What the demo establishes, and what it does not

`python -s -m src.research.intelligence_v1 loop-demo --out <temp>` returned `DEMO_COMPLETE`.

| Observation | Value | Evidence |
|---|---|---|
| Investigations | 2 | `VERIFIED-RUN` |
| Investigation 1 calls / cards | 6 / 2 | `VERIFIED-RUN` |
| Investigation 1 estimated tokens | 3,736 (chars/4) | `VERIFIED-RUN` |
| Critics | 3 (`SCIENTIFIC`, `ECONOMIC`, `ADVERSARIAL`) | `VERIFIED-RUN` |
| Refinement | 1 | `VERIFIED-RUN` |
| HARD / SOFT findings | 1 / 1 | `VERIFIED-RUN` |
| Stage-1 ideas / final cards / rejected | 6 / 2 / `[]` | `VERIFIED-RUN` |
| Handoff | `READY_FOR_LAB_HANDOFF`, 2 experiments, 0 deferred | `VERIFIED-RUN` |
| Generation arms | 5, 10 items, endpoint `NOT_RUN` | `VERIFIED-RUN` |
| Memory brief in investigation 2 | 3 records | `VERIFIED-RUN` |
| Campaign built from this handoff in the demo | No | `VERIFIED-RUN` |

The demo does not prove that criticism, memory or measurement-first generation improves a card. It proves the plumbing runs on fixtures. The completion report says this itself (`reports/implementation_v001/INTELLIGENCE_LOOP_COMPLETION.md` §6). The integrated lifecycle test (`tests/test_research_lifecycle_v1.py:1-8,28`) does build a campaign from a handoff, but it does not assert that the measurement plan reaches the manifest. No test does.

---

## 2. Prior research and its implementation

| Prior item | Recommendation | Implemented? | Faithful? | My challenge |
|---|---|---|---|---|
| REC-SCOUT-01 | Two-stage: diverge 6–8, then 2–4 full cards | Yes: `FORGE_MEASURE`, `FORGE_M` | Mostly. The prompt asks stage 2 to reject with a reason. | The partition is not validated. Six ideas, two cards, `rejected: []` is accepted. Stage 2 can be a no-op filter. |
| REC-SCOUT-02 | `FORGE_M` with a compact archive brief; keep FORGE as control | Yes | Yes for the run path; brief schema and hash are checked. | The brief is caller-supplied and not provenance-bound. Any future, current-batch or confirmation record can enter it. |
| REC-SCOUT-03 | Retire single-rater scoring; two independent humans, blinded | Partly: `scout.evaluate` takes two score lists and reports kappa | Weak. There is no human-source field, no rater identity, no blinding in this wrapper. | S01B found a seed leak and failed-arm omission in the main harness. The Scout wrapper cannot distinguish two humans from one list duplicated. |
| REC-SCOUT-04 | Record the model's cutoff separately; add an external novelty check before READY | No | — | `knowledge_cutoff` is a workflow string. The batch says `SUPPLIED_BY_CALLER_NOT_VERIFIED`. No external novelty exists. |
| REC-SCOUT-05 | Consolidate overlapping workflows | Partly: `intelligence_v1` is the new layer | Not complete. `opportunity_scout/` still holds 11k lines and several historical workflows. | S15 owns the product shape. The live Scout does not reuse those prompts; two Scout implementations coexist. |
| REC-SCOUT-06 | Make `next_step` a mandatory measurement plan | Yes: eight fields, placeholder refusal | Format only. | The plan is not consumed by the Lab and is not checked against the specs or the catalogue. |
| REC-SCOUT-07 | Bounded literature/document retrieval | No | — | A model's training knowledge is the only prior-literature source. Familiar mechanisms pass. |
| REC-SCOUT-08 | Measure diversity at mechanism level; embeddings, human clustering, family quota | Partly: lexical Jaccard, typed report | Descriptive only. | No gate, no quota, no embedding, no human cluster. A 100% one-family batch is READY. |
| REC-SCOUT-09 | Small blinded model comparison | No | — | S01B owns it; the endpoint is `NOT_RUN`. |
| REC-SCOUT-10 | 3 ideators / 3 critics / synthesiser | No | — | Correctly deferred. The evidence does not justify the cost here. |
| REC-SCOUT-11 | Adaptive prioritisation after 100 measured outcomes | No | — | Correctly deferred. A bandit on fixture outcomes is not evidence. |
| REC-SCOUT-12 | Keep strict schema, lanes, immutability, human READY, stops, advisory critics | Mostly | The schema, lanes, immutability, stops and advisory critics remain. | The human `READY` gate is replaced by a machine `READY_FOR_LAB_HANDOFF`. The owner still approves the campaign plan hash, but the card-level human measurement review is gone. |
| REC-SCOUT-13 | Remove the Antigravity consumer path | No | — | S02 owns it. Historical refusal is preserved. |

The prior review's central diagnosis was right: the weak points were measurement feasibility, source feasibility and diversity, not novelty of prose. The new implementation fixes the *format* of measurement but not its *verification*. That is the main lesson of this audit. The prior 17.9 vs 22.5 comparison remains a confounded single-rater record; its criterion pattern is more credible than its total, and even that pattern needs a second rater.

The new design also over-corrects in one place. Stage 2 selects the mechanisms "that can be measured soonest". That is a feasibility-first selection. It reduces wasted cards, but it can systematically remove the unusual idea whose source is unfamiliar. The missing step is a cheap probe, not a full card and not an early rejection.

---

## 3. Independent research

### 3.1 Pre-execution quality does not survive execution

**Si, Hashimoto & Yang (2026), "The Ideation–Execution Gap: Execution Outcomes of LLM-Generated versus Human Research Ideas", ICLR 2026, arXiv:2506.20803.** Forty-three expert researchers each spent over 100 hours executing a randomly assigned idea written by an expert or generated by an LLM. Expert reviewers scored the same ideas blind before and after execution. AI ideas fell by 1.05 (novelty), 1.76 (excitement), 1.88 (effectiveness) and 1.98 (overall) on a 1–10 scale; human ideas moved by −0.01, +0.08, −0.05 and −0.63. The differences in the drops were significant after FDR correction (p = 0.025, 0.001, 0.003, 0.004). The execution ranking flipped on several metrics, although the post-execution human–AI difference was not significant with 43 projects. This is `EMPIRICAL`, peer-reviewed, and limited to NLP prompting ideas, one generation model and short projects.

Implication for Research OS: a card's pre-execution ratings, however careful, are not a proxy for research value. The Scout endpoint must be measurement-ready or execution-linked, not "sounds novel". The current card has no execution link beyond the handoff, and the handoff drops the measurement plan. The design therefore optimises the one signal the strongest study says is unreliable.

**Si, Yang & Hashimoto (2025), "Can LLMs Generate Novel Research Ideas?", ICLR 2025, arXiv:2409.04109.** Over 100 NLP researchers blind-reviewed ideas. LLM ideas were judged more novel (p < 0.05) but slightly weaker on feasibility. The best LLM evaluator reached 53.3% pairwise agreement; inter-human consistency was 56.1%. This is `EMPIRICAL`, peer-reviewed, and limited to NLP.

Implication: an LLM judge cannot replace the human endpoint, and a novelty win is not a feasibility win. The Scout's measurement plan is the right place to spend effort, but it must be verified, not merely written.

**The AI Scientist (Lu et al., 2024; Yamada et al., 2025).** One of three AI-generated papers passed an ICLR 2025 workshop review (6, 7, 6). A separate critique found an inadequate literature review, false novelty claims, and 42% of proposed experiments failing from coding errors (`REPORTED`, from the prior review; I did not re-run the study). Implication: automation is strongest where a fast verifier exists. Research OS has deterministic stage engines, but it does not have a verifier for the *idea's* measurement. The probe step is that verifier.

**Co-Scientist (Gottweis, Natarajan et al., Nature 655, 2026).** A multi-agent generate/cluster/reflect/tournament/evolve system. Experts preferred its outputs in a small evaluation; the paper states the Elo metric is auto-evaluated and not independent ground truth (`REPORTED`, prior review). Implication: the useful structure is clustering and pairwise comparison, not the number of agents. The Scout already has a (lexical) cluster; it lacks a pairwise comparison that a human can use.

### 3.2 Self-critique is not external evidence

**Huang et al. (2024), "Large Language Models Cannot Self-Correct Reasoning Yet", ICLR 2024, arXiv:2310.01798.** The paper separates intrinsic self-correction (no external feedback) from correction with a reliable verifier. It finds that LLMs struggle to self-correct reasoning without external feedback, and performance sometimes degrades. This is `EMPIRICAL`, peer-reviewed, and mostly reasoning benchmarks.

**Stechly, Valmeekam & Kambhampati (2025), "On the Self-Verification Limitations of Large Language Models on Reasoning and Planning Tasks", ICLR 2025.** The study compares a model critiquing itself with a sound external verifier on Game of 24, graph colouring and STRIPS planning. It reports performance collapse with self-critique and gains with sound external verification; re-prompting with a verifier retains most of the benefit (`REPORTED`; I read the abstract and result summary, not the full paper). This is `EMPIRICAL`, peer-reviewed.

Implication: the current three-critic design is intrinsic critique. The critics see only the cards; they have no source, dataset, literature or measurement tool. They can check internal consistency, economic plausibility and the presence of a falsifier. They cannot check whether the source exists, whether the field is in the panel, whether the join key is valid or whether the sample is large enough. Those checks are deterministic and should not be delegated to an LLM. A useful split is:

- Deterministic checks (source in catalogue, access not `STOPPED`, field exists, join key declared, `expected_n` above a floor, units present, falsifier structured).
- LLM critics for mechanism coherence, competing explanations, materiality and the strongest rejection argument.
- A human for the measurement-ready endpoint.

That split is cheaper than three LLM critics and more verifiable.

**Panickssery et al. (2024), "LLM Evaluators Recognize and Favor Their Own Generations", NeurIPS 2024.** Frontier models can recognise their own text and give it higher scores; self-recognition correlates with self-preference (`REPORTED`, prior review). The magnitude is contested: **Roytburg et al. (2026), "Are LLM Evaluators Really Narcissists? Sanity Checking Self-Preference Evaluations", PMLR v306** finds that much of the measured self-preference is evaluator uncertainty, and only about 51% of examples remain significant against a quality baseline (`REPORTED`). Implication: do not claim a precise self-preference effect. The design argument against same-model critique does not depend on it. The stronger argument is that intrinsic critique adds no new evidence and has a documented failure mode. A cross-model critic is a cheap risk reduction, not a proven quality gain.

### 3.3 Retrieval helps breadth more than average quality

**ResearchAgent (Baek et al., NAACL 2025)** reports that literature and entity retrieval improve originality and innovativeness, using model-based and human evaluation; the human study is small and the domain is computer science (`REPORTED`, prior review). **Nova (Wang et al., 2025)** reports 3.4× more unique novel ideas and at least 2.5× more top-rated ideas over 170 seed papers; "unique novel" is author-defined and the paper is a preprint (`REPORTED`, prior review).

**"Tracing the Influence of Retrieved Literature on Scientific Ideation in LLMs", arXiv:2610.39060 (2026)** finds that retrieved literature broadens directions more than it improves average quality or novelty, that models rely on a few papers, and that attribution varies with presentation position (`REPORTED`, prior review; preprint). Implication: retrieval is a breadth and novelty-check tool. It should log queries, sources and concentration. It should not be the default generator until an arm measures it.

The **factor zoo** is the finance-specific version of the same problem. Chen & Zimmermann (2022, *Critical Finance Review* 11(2):207–264) document a large open-source cross-section of factors. Hou, Xue & Zhang (2020, *Review of Financial Studies* 33(5):2019–2133) show that many published anomalies fail replication under stricter tests. Harvey, Liu & Zhu (2016, *Review of Financial Studies* 29(1):5–68) argue that a t-statistic near 2 is not enough after multiple testing. These are `REPORTED`/`ESTABLISHED` references for the need for a prior-literature and multiple-testing check; they are not evidence about this repository's data.

Implication: a "new" Scout mechanism can be a known factor with a new label and a new proxy. The current code cannot see this. The cheap V1 fix is an honest `novelty: NOT_CHECKED` plus a preserved `why_unusual`. The bounded literature/factor check is an experiment, not a filter (WP06).

### 3.4 More agents have diminishing returns

**Ueda et al. (2025), "Exploring the Design of Multi-Agent LLM Dialogues for Research Ideation", SIGDIAL 2025** reports that more agents, deeper interaction and persona heterogeneity increase diversity, and that critic-side diversity improves feasibility. The gains peak around three critics and three iterations, then diminish (`REPORTED`, prior review). **Co-Scientist** uses a larger tournament but relies on an auto-evaluated Elo. Implication: the current three critics are at the peak of the *count*, but they are not diverse because they are the same model. A cross-model critic is the cheaper way to get critic diversity. A seven- or eight-call swarm is not justified for the first 100 experiments.

### 3.5 Agentic factor mining: structure transfers, returns do not

**RD-Agent-Quant (Li et al., NeurIPS 2025, arXiv:2505.15155)** is a research→development→feedback loop with a contextual-bandit scheduler. It reports up to about 2× higher annualised return than factor-library and deep-model baselines in a historical real-market backtest, with 70% fewer factors and a cost under $10 (`REPORTED`, prior review; one market, short backtest, no live trading). Implication: the loop structure is already local (Scout → Lab → Jev → memory → adaptation). The reported return is not transferable, and a bandit needs real trial data. REC-SCOUT-11's deferral is correct.

**AlphaEvolve / FunSearch** are evolutionary search systems with automatic evaluators. Their gains are strongest where a fast, cheap verifier exists (`REPORTED`, prior review). Implication: the Lab's deterministic stages are a verifier, but each evaluation is expensive and the hypothesis space is open-ended. Broad evolutionary search is not justified at 10–100 experiments. A small propose-and-select batch with human review is the better fit.

### 3.6 Measurement constraints by stage

The evidence supports a staged design, not a single gate:

| Stage | What is mandatory | What is deliberately not mandatory | Why |
|---|---|---|---|
| Objective | Question, campaign family, mode, budget, catalogue, feasibility, stops, knowledge cutoff | Full measurement spec | The objective is the contract for the batch. |
| Diverge | Mechanism, actor, friction, information channel, transmission, sign, horizon, predictor, outcome, `why_unusual` | Source, field, N, analyst hours | Demanding a full plan here causes premature rejection and generic, familiar ideas. |
| Probe (missing) | Catalogue entry exists, access state, field exists in the declared source, join key plausible, order-of-magnitude N, cheapest weakening observation, estimated analyst hours | Full units/falsifier prose | This is the cheap check that separates an impossible idea from an expensive one. It should be deterministic where the catalogue allows. |
| Card | All eight measurement fields, units, structured falsifier, sample floor, novelty status, source access | Nothing further | A card is a commitment; it should be complete before READY. |
| Handoff | Claim, derived tier, spec content hashes, measurement binding, dataset binding | — | The Lab must execute the reviewed measurement. |

The current implementation jumps from Diverge to Card. That is why stage 2 can silently drop four mechanisms and why a card can name a stopped source: there is no probe record to check.

**Sample adequacy.** `expected_n > 0` is not a power check. A crude screen for a rank IC is the two-sided 95% threshold under the null:

\[
\mathrm{MDE}_{\mathrm{screen}} \approx \frac{1.96}{\sqrt{n_{\mathrm{eff}}-1}},
\]

where \(n_{\mathrm{eff}}\) is the number of independent IC periods, not the number of rows. For \(n_{\mathrm{eff}}=100\), the screen is 0.197; for 400, 0.098; for 1,000, 0.062. This is a screen, not a power analysis; S06 and S09 own the exact calculation. A card with `expected_n=100` and a claimed effect of 0.05 is underpowered by this screen, and the Scout should say so rather than mark it ready. The current `expected_n` field has no such check.

### 3.7 What the evidence does not establish

- It does not show that the two-stage Scout beats one-shot FORGE in this repository. The only completed comparison is a confounded, single-rater record.
- It does not show that memory improves hypothesis quality. The demo shows the prior record is in the prompt; it does not show a better card.
- It does not show that criticism improves measurement readiness. No human labels exist.
- It does not show that retrieval improves economic hypothesis quality. The evidence is from NLP and computer-science ideation.
- It does not show that a cross-model critic is better here. It is a risk reduction and an independence control.
- It does not show that a bandit or an evolutionary search is justified at 10–100 experiments.

### 3.8 Alternatives compared

| Design | Expected benefit | Cost and risk | Evidence | Verdict |
|---|---|---|---|---|
| A. Current two-stage measurement-first | Targets feasibility; auditable | Drops the plan at the Lab; no probe; familiar-dataset bias | Internal record; Si et al. | **OPTIMISE** |
| B. One-shot FORGE_CONTROL | Cheap, independent | Weak feasibility; repeated modes | Prior comparison | **KEEP as control** |
| C. `DIVERGE → PROBE → CARD` | Catches impossible sources before a full card; keeps unusual ideas alive | One more deterministic step; needs a catalogue | This audit; Si et al. | **ADOPT (P0)** |
| D. Memory-informed `FORGE_M` | Fewer repeats; better feasibility | Anchoring; provenance risk | Prior comparison; RD-Agent | **KEEP as arm, bound** |
| E. Retrieval-first generation | Breadth, novelty check | Concentration, licensing, contamination | ResearchAgent; Nova; 2026 preprint | **EXPERIMENT (P2)** |
| F. Multi-model debate | Diversity, criticism | 7–8 calls; coordination; diminishing returns | Ueda et al.; Co-Scientist | **DEFER; cross-model critic first** |
| G. Large agentic swarm | Highest ceiling | Compute, circular evaluation, hard audit | Co-Scientist | **DEFER** |
| H. Fine-tuned generator | Domain fit | No outcome data; overfitting | None here | **DEFER** |
| I. Bandit / information-value selection | Better allocation | Needs real outcomes | RD-Agent(Q) | **DEFER until ≥100 real outcomes** |
| J. Typed mechanism schema + semantic diversity | Mechanism-level measurement | New schema; semantic score can be gamed | Prior review | **ADOPT as a record, not a gate** |

---

## 4. Findings

### S01A-F01 — Measurement plan is discarded before the Lab campaign

**Severity** CRITICAL · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** REPLACE · **Effort** L.

**Locations.** `intelligence_v1/operational.py:389 handoff`; `:374 _experiment`; `lab_v1/consumer.py:93 build`; `:123 copied.append`.

**Current behaviour.** `handoff` validates a measurement plan for every accepted card and keeps it in `measurement_plans`, keyed by experiment id. `consumer.build` copies only the nine Lab experiment fields into `campaign.json`. The measurement map is not written to the manifest, a sidecar or the source binding. The handoff's `specs` field is one dict passed to every card; the consumer replaces it with a caller-supplied path map. No code compares the card's predictor, outcome, source or population with the specs.

**Evidence.** `VERIFIED-CODE` `consumer.py:123` copies experiment fields only; `measurement_plans` appears nowhere in `build`. `VERIFIED-RUN` `loop-demo` `inv1-handoff.json`: two experiments, identical spec values (`crucible.json`, `temper.json`, `whetstone.json`). `VERIFIED-RUN` a grep of the tests finds only one test that touches `measurement_plans`; it deletes the map to check that validation refuses it (`tests/test_intelligence_completion.py:317-321`). The integrated lifecycle test builds a campaign from a handoff (`tests/test_research_lifecycle_v1.py:1-8,28`) but does not assert that the plan reaches the manifest.

**Root cause.** The handoff was designed to match the Lab's experiment field set, not to carry the measurement contract. The field-set test made the contract look correct while the scientific content was dropped.

**References.** Si et al. (2026); REC-SCOUT-06; S04-F01 and S04-F04.

**Alternatives.** (a) Require an `INVESTIGATION_HANDOFF_V001` per card and bind its claim hash. (b) Keep the plan only in the handoff and accept that the Lab is not measurement-aware. (b) defeats the design.

**Recommended solution.** Handoff V002 with a per-experiment `measurement_binding` and `spec_sha256`. The consumer writes the binding into a `LAB_CAMPAIGN_V003` manifest (or a hash-bound sidecar) and refuses unless the Whetstone predictor, Temper signal, panel column, population and falsifier match. For a non-synthetic handoff, require a verified investigation handoff. Do not trim a field silently. Preserve V001 for historical replay.

**Expected benefit.** The executed experiment is provably the measured claim.

**Scientific risks.** A legitimate panel claim with incomplete evidence typing may be refused. That is the intended boundary; the owner can fix the typing.

**Verification.** `test_handoff_measurement_binding_reaches_manifest` fails now and passes after; `test_consumer_refuses_predictor_mismatch`.

### S01A-F02 — One authorisation cannot serve generation and criticism

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** EXTEND · **Effort** M.

**Locations.** `operational.py:563 run`; `:335 _merged_critique`; `:339` critic call; `provider_transport.py:210 complete`.

**Current behaviour.** `run` takes one provider object and calls `complete(..., role="GENERATION")` for generation and refinement, and `role="CRITIC"` for the three critics. `AuthorisedProvider.complete` refuses any role other than the single role in its authorisation record.

**Evidence.** `VERIFIED-CODE` `provider_transport.py:210-213`. `VERIFIED-RUN`: a `GENERATION` authorisation refused `CRITIC` with `PROVIDER_ROLE_NOT_AUTHORISED:CRITIC`; a `CRITIC` authorisation refused `GENERATION`. Same-role calls proceeded to the credential check. The registry's own role defaults are `GENERATION: claude-opus-5-5`, `CRITIC: gpt-6.1-sol`, `INTERPRETATION: claude-opus-5-5` (`providers.py:41-46`), which the single-provider Scout cannot execute.

**Root cause.** The Scout contract predates role-based authorisation. The in-process fixture accepts both roles, so the tests hide the live mismatch.

**References.** S02; S01B-F03; Panickssery et al. (2024).

**Alternatives.** (a) Two authorisation records and two provider objects for the same model (minimum viable). (b) Relax the transport role check (rejected: removes a useful boundary).

**Recommended solution.** A `ProviderSet` maps `GENERATION`, `CRITIC` and `INTERPRETATION` to separately authorised providers. `run` takes the set and records each role's adapter, model and authorisation hash. Default the critic to a different model; a same-model critic requires an explicit `SELF_CRITIQUE` arm.

**Expected benefit.** A live Scout batch becomes executable and attributable.

**Scientific risks.** Cross-model criticism adds provider and cost complexity; it also reduces the chance that the critic shares the generator's blind spot.

**Verification.** `test_single_role_provider_refused_for_full_scout`; `test_roles_route_to_declared_providers`.

### S01A-F03 — A stopped source passes into a READY handoff

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** OPTIMISE · **Effort** S.

**Locations.** `scout.py:46 _measurement`; `operational.py:389 handoff`; `:488 validate_handoff`.

**Current behaviour.** `objective` assembles the stopped-source set and `feasibility_note` prefixes the prompt with "Stopped sources, do not propose". No code compares a card's `measurement.source` or `source_route` with the catalogue. A card naming a `STOPPED` source is accepted, marked measurement-ready and returned as `READY_FOR_LAB_HANDOFF`.

**Evidence.** `VERIFIED-RUN` (`/tmp/s01a/diag.py`): a card whose `measurement.source` was the `STOPPED` catalogue entry `closed archive` produced:

```text
HANDOFF_STATUS READY_FOR_LAB_HANDOFF
MEASUREMENT_SOURCE closed archive
HANDOFF_VALID VALID
```

`VERIFIED-CODE`: `_measurement` validates text and placeholders only.

**Root cause.** Feasibility is a prompt prefix, not an output contract.

**References.** REC-SCOUT-04; S03 source states.

**Alternatives.** (a) Let the human reviewer catch it (rejected: the handoff claims machine readiness). (b) Remove stopped sources from the prompt (insufficient: the model can still name one).

**Recommended solution.** Compare `measurement.source` and `source_route` with the objective catalogue. Refuse `STOPPED` with `SOURCE_STOPPED`; defer `UNLISTED` with `SOURCE_NOT_IN_CATALOGUE`; accept `ACCESSIBLE` and record the catalogue entry hash and access state in the card.

**Expected benefit.** A recorded stop cannot be bypassed by generation.

**Scientific risks.** A genuine new source not in the catalogue is deferred, not silently tested. The owner can add it.

**Verification.** `test_stopped_source_card_refused` fails now and passes after; `test_unlisted_source_deferred`.

### S01A-F04 — Stage 2 silently drops mechanisms; rejected list may be empty

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** EXTEND · **Effort** S.

**Locations.** `scout.py:107 ingest`; `:74 plan_prompts`.

**Current behaviour.** Stage 1 must return 6–8 ideas; stage 2 returns 2–4 cards and an optional `rejected` list. `ingest` checks only that `rejected` is a list. It does not require an entry for every un-carded idea. The demo returned six ideas, two cards and `rejected: []`; four mechanisms vanished with no record.

**Evidence.** `VERIFIED-RUN`: `inv1/batch/batch.json` has `ideas 6, cards 2, rejected []`. `VERIFIED-CODE`: the handoff's `deferred` list covers cards only; the four ideas are in neither the batch's rejected list nor the handoff.

**Root cause.** The reject reason is prompt guidance, not a validated partition.

**References.** REC-SCOUT-01.

**Alternatives.** (a) Allow silent drops and measure only final cards (rejected: hides the filter's behaviour). (b) Ask stage 1 for 2–4 ideas only (reduces breadth; a different arm).

**Recommended solution.** Require every stage-1 idea to be either carded or in `rejected` with `idea_index` and `reason`. Refuse an unexplained drop with `STAGE2_IDEA_UNACCOUNTED`. Carry the partition and counts into the batch and handoff. Report the reject rate per batch; a zero rate over many batches is evidence that stage 2 is not filtering.

**Expected benefit.** The two-stage filter becomes auditable and its reject rate measurable.

**Scientific risks.** Forcing a reason can produce boilerplate. The reason is a record, not proof.

**Verification.** `test_stage2_partition_required`; `test_unexplained_idea_drop_refused`.

### S01A-F05 — No external novelty check; why_unusual is discarded

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 (label), P1 (retrieval) · **Disposition** EXTEND · **Effort** S (label), L (retrieval).

**Locations.** `scout.py:64 _card`; `operational.py:389 handoff`; `scout.py:410 mechanism_report`.

**Current behaviour.** Stage 1 asks for `why_unusual`; the card contract has no such field, so it is dropped. Nothing queries literature, a factor catalogue or an external source. The only novelty controls are an exact `mechanism|predictor|outcome` fingerprint and lexical Jaccard similarity. The demo cards are familiar pass-through and freight/inventory mechanisms.

**Evidence.** `VERIFIED-CODE`: `CARD_FIELDS` omits `why_unusual`; no literature client exists in the Scout path. `VERIFIED-RUN`: six ideas, two familiar cards. `RECORDED`: the prior 17.9 vs 22.5 comparison found novelty close but measurement and source feasibility weak. `REPORTED`: Si et al. (2026) shows pre-execution scores do not survive execution.

**Root cause.** Novelty was treated as prompt rhetoric and internal duplication, not as a recorded external check.

**References.** Si et al. (2025, 2026); Chen & Zimmermann (2022); Hou, Xue & Zhang (2020); Harvey, Liu & Zhu (2016); ResearchAgent; Nova; arXiv:2610.39060.

**Alternatives.** (a) Use a model's own novelty judgment (unreliable; self-preference and hallucinated citations). (b) Block all familiar mechanisms (over-restrictive; replication can be valuable).

**Recommended solution.** Carry a `novelty` object: `status: NOT_CHECKED|CHECKED`, `closest_prior`, `factor_zoo_match`, `check_date`, `checker`, and preserve `why_unusual`. The minimum V1 fix is an honest `NOT_CHECKED` label. A bounded literature check is an experimental lane (WP06), never an automatic rejection.

**Expected benefit.** A card no longer implies novelty it has not checked.

**Scientific risks.** A retrieval check can concentrate on a few sources and miss adjacent literature. Label it; do not gate on it.

**Verification.** `test_card_carries_novelty_status`; `test_why_unusual_preserved`; `test_not_checked_is_visible`.

### S01A-F06 — Batch does not record the dispatched model or cutoff

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** EXTEND · **Effort** M.

**Locations.** `scout.py:129 ingest`; `:269 ingest_control`; `operational.py:563 run`.

**Current behaviour.** Every batch records `model_identity` as the constant `SUPPLIED_BY_CALLER_NOT_VERIFIED`. `run` never passes the provider's adapter, model or returned identity into the batch. `knowledge_cutoff` is a free workflow string, not the model's training cutoff. A session's usage block can name the provider, but the batch cannot.

**Evidence.** `VERIFIED-CODE` `scout.py:129` and `:269`. `VERIFIED-RUN` the demo batch has `model_identity: SUPPLIED_BY_CALLER_NOT_VERIFIED` although the session usage names the fixture. `REPORTED`: Opus 5.5 cutoff June 2026; GPT-6.1 Sol cutoff 2026-04-30; neither is expressible as a verified field.

**Root cause.** The batch was designed for one fixture, not for model-attributed arms.

**References.** S01B-F03; S02.

**Alternatives.** (a) Record only the requested model (weaker: server-side aliasing can change it). (b) Store the provider audit beside the session (necessary but not sufficient for the batch).

**Recommended solution.** Record `generator` and `critic` blocks: adapter, authorised model, `model_returned`, authorisation hash, reasoning setting and model cutoff. Refuse or flag a returned-identity mismatch. Put the generator identity in the plan hash and the handoff.

**Expected benefit.** A card can be attributed to a model, and an arm comparison becomes possible.

**Scientific risks.** Provider-reported identity may itself be unverified; label it as reported.

**Verification.** `test_batch_records_generator_and_critic`; `test_returned_model_mismatch_refused`.

### S01A-F07 — Stage-2 prompt is not bound and the session records the wrong one

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** OPTIMISE · **Effort** S.

**Locations.** `operational.py:563 run`; `:600` stage-2 call; `scout.py:107 ingest`.

**Current behaviour.** After stage 1, `plan2` is built with the returned ideas and used for the call, but `plan2["identity"]` is replaced with `plan1["identity"]` and `plan2["plan_sha256"]` with `plan1["plan_sha256"]`. The session's `prompts` block is taken from `plan1`, whose `stage2_prompt` contains `Ideas: []`. The exact stage-2 request is not stored or hashed.

**Evidence.** `VERIFIED-RUN` `inv1/session.json`: `prompts.stage2_prompt` has `Ideas: []`; the batch has six ideas; usage has a `generation:stage2` call. `VERIFIED-CODE` `run` overwrites the stage-2 identity.

**Root cause.** The plan hash was defined over the objective and catalogue, not over the actual per-call prompt.

**References.** S02 `ReplayTransport`.

**Alternatives.** (a) Keep only the batch and reconstruct the prompt (fragile; the template may change). (b) Hash the template and inputs separately (weaker than the exact text).

**Recommended solution.** Record a call ledger with role, `prompt_sha256`, `reply_sha256`, model and usage. Include the stage-1 output hash in the plan identity. Store the exact stage-2 prompt or a content-addressed reference. Write the provider audit beside the session. Replay must reproduce every request hash.

**Expected benefit.** The session becomes a faithful replay record.

**Scientific risks.** Storing prompts can retain untrusted text; mark it as data and never execute it.

**Verification.** `test_stage2_prompt_hash_matches_dispatched`; `test_session_replay_reproduces_all_calls`.

### S01A-F08 — Memory brief is caller-supplied and not provenance-checked

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** OPTIMISE · **Effort** M.

**Locations.** `operational.py:563 run`; `scout.py:154 plan_lane`; `:222 _check_brief`.

**Current behaviour.** `run` accepts any `memory_brief`. `_check_brief` verifies schema, hash, a positive count and per-record result hashes. It does not verify that records predate the batch, exclude the current batch's cards, exclude confirmation outcomes, or come from the declared index.

**Evidence.** `VERIFIED-CODE` `run` signature and `_check_brief`. `VERIFIED-RUN` the demo passes a genuine brief; nothing in the contract prevents a hand-built one.

**Root cause.** The brief was treated as a hashed input, not as a query result with provenance.

**References.** REC-SCOUT-02; S11.

**Alternatives.** (a) Let the caller construct the brief but record its provenance (weaker). (b) Disable `FORGE_M` until S11 provides a provenance-bound brief (safe but loses the arm).

**Recommended solution.** Require briefs produced by `Index.brief` for the objective with `as_of_batch`, `record_ids`, `record_times` and `index_sha256`. Refuse a future record, a current-batch card, a confirmation record or an unverified record. Record the query and returned ids in the batch.

**Expected benefit.** Memory cannot leak the current outcome or a confirmation result into generation.

**Scientific risks.** A strict time boundary may exclude useful contemporaneous records; the boundary is what makes the arm interpretable.

**Verification.** `test_future_record_in_brief_refused`; `test_current_batch_card_in_brief_refused`.

### S01A-F09 — Scout handoff cannot express the derived tier or a claim

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** CONSOLIDATE · **Effort** L.

**Locations.** `operational.py:488 validate_handoff`; `lab_v1/lifecycle.py:118 declaration`; `lab_v1/campaign.py:38 TIERS`; `lab_v1/consumer.py:93 build`.

**Current behaviour.** The Scout handoff and the campaign both accept only `STANDARD` or `HIGH`. The canonical derived tiers are `EXPLORATORY_PANEL`, `DOCUMENTARY` and `CONFIRMATORY` in `study_readiness_v1`. A Scout card has no claim hash, falsifier structure, M profile or investigation-handoff reference. The consumer builds a campaign without one.

**Evidence.** `VERIFIED-CODE`: `lifecycle.py:118` restricts `review_tier`; `campaign.py:38` defines `TIERS = {"STANDARD", "HIGH"}`; `operational.validate_handoff` has the same set. `VERIFIED-RUN` the demo handoff says `STANDARD`. `RECORDED`: S04-F01/F06.

**Root cause.** Two tier vocabularies and two doors into the Lab; the Scout door predates the derived tier.

**References.** S04-F01, F04, F06.

**Alternatives.** (a) Make the investigation handoff mandatory for every Scout campaign (safe; more owner work). (b) Retire the derived tier for panel claims (rejected: removes the M review).

**Recommended solution.** Handoff V002 carries a claim or `investigation_handoff_sha256` and the derived tier. The consumer refuses a non-synthetic handoff without a verified `INVESTIGATION_HANDOFF_V001` whose claim and specs match. A synthetic fixture may keep `STANDARD` with a visible `SYNTHETIC` label.

**Expected benefit.** The reviewed claim and the executed experiment are one object.

**Scientific risks.** A panel claim with incomplete evidence typing may be refused; that is the intended boundary.

**Verification.** `test_non_synthetic_handoff_requires_investigation_handoff`; `test_derived_tier_travels`.

### S01A-F10 — Self-critique is the default; refinement runs on soft findings

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** OPTIMISE · **Effort** S.

**Locations.** `operational.py:335 _merged_critique`; `:563 run`; `scout.py:287 critique_request`.

**Current behaviour.** The same provider object generates, criticises in three dimensions and refines. `run` defaults `critique` and `refine` to true and refines whenever any finding exists, including a SOFT-only finding. The demo spent six calls on two cards.

**Evidence.** `VERIFIED-CODE` and `VERIFIED-RUN` usage: generation 2, critics 3, refinement 1. `REPORTED`: Huang et al. (2024) finds intrinsic self-correction can degrade reasoning; the ICLR 2025 self-verification study reports performance collapse with self-critique; self-preference is documented but its magnitude is contested.

**Root cause.** Criticism was implemented as a same-model review with no independence contract and no severity-based stop.

**References.** Huang et al. (2024); Stechly et al. (2025); Panickssery et al. (2024); Roytburg et al. (2026).

**Alternatives.** (a) Keep same-model critique but add a second independent model as a tie-breaker. (b) Remove refinement and keep only criticism (cheaper; loses the revision record).

**Recommended solution.** Default to a distinct critic model via role routing. Refine only when a HARD finding exists. Declare `SELF_CRITIQUE` as a control arm. Record critic identity and independence. Do not claim improvement without S01B evidence.

**Expected benefit.** Lower cost and a critic less likely to share the generator's blind spot.

**Scientific risks.** A different model may be weaker at the domain; that is an empirical question for S01B.

**Verification.** `test_self_critique_requires_declaration`; `test_no_refinement_for_soft_only`.

### S01A-F11 — Exact-triple fingerprint and lexical clusters miss mechanism duplicates

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** EXTEND · **Effort** M.

**Locations.** `lab_v1/memory.py:28 fingerprint`; `scout.py:410 mechanism_report`; `operational.py:389 handoff`.

**Current behaviour.** The fingerprint is `SHA256(lower(mechanism)|lower(predictor)|lower(outcome))`. A rewording, a new proxy or a new outcome gives a new fingerprint. `mechanism_report` computes token Jaccard on title+mechanism+outcome and reports duplicate pairs, clusters, duplicate rate and largest-cluster share. Only exact fingerprints and Jaccard ≥ 0.8 defer a card. Concentration is reported, never gated.

**Evidence.** `VERIFIED-RUN`: base, reworded, `new_proxy` and `new_outcome` all produced different fingerprints. `VERIFIED-RUN` demo: two cards, two clusters, largest share 0.5, still READY. `RECORDED`: the prior comparison found a 50% family share.

**Root cause.** Identity, mechanism similarity and measurement variation were collapsed into one hash.

**References.** REC-SCOUT-08; Ueda et al. (2025).

**Alternatives.** (a) Embedding-only clustering (useful, but not a gate). (b) A hard per-family quota (effective, but can suppress a legitimate second measurement).

**Recommended solution.** Keep the fingerprint as an identity key. Add a typed mechanism record (actor, friction, channel, transmission, sign, horizon, population) and a `mechanism_family` id. Use semantic similarity as a review prompt, never an automatic rejection. Require an owner acknowledgement above a declared concentration threshold.

**Expected benefit.** Mechanism-level diversity becomes visible and measurable.

**Scientific risks.** A semantic score can be gamed by rewording; keep the human cluster and the typed record.

**Verification.** `test_same_mechanism_new_proxy_flagged`; `test_concentration_over_threshold_requires_ack`.

### S01A-F12 — Refinement accepts a cosmetic edit as resolving a HARD finding

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** OPTIMISE · **Effort** S.

**Locations.** `scout.py:343 refine_cards`; `operational.py:563 run`.

**Current behaviour.** A `CHANGED` response to a HARD finding is accepted when the named field differs at all. `refine_cards` compares before and after strings; it does not verify that the problem is fixed. `run` does not re-criticise the revised card. A one-character edit satisfies the contract.

**Evidence.** `VERIFIED-CODE` `refine_cards`: the `CHANGED` branch requires only `before != after`. `VERIFIED-RUN` the demo answered one HARD falsifier finding with a changed falsifier and accepted the card; the session contains no post-refinement critique.

**Root cause.** Refinement integrity was defined as a recorded response, not as a resolved finding.

**References.** Huang et al. (2024); Stechly et al. (2025).

**Alternatives.** (a) Require a structured resolution with old text, new text and a reason, reviewed by a human (slower). (b) Drop refinement and defer every card with a HARD finding (safe but loses revision).

**Recommended solution.** Re-run the same critic on the revised card and require the HARD finding's field to pass, or record a critic verdict per response. Keep the response record and the parent hash. A retained or unresolved HARD finding defers the card.

**Expected benefit.** A HARD finding cannot be answered by a cosmetic edit.

**Scientific risks.** A second critic call adds cost and can itself be wrong; the record shows both verdicts.

**Verification.** `test_cosmetic_change_does_not_resolve_hard`; `test_refined_card_rechecked_by_critic`.

---

## 5. Readiness R-10

| Dimension | Assessment |
|---|---|
| Engineering capability | **PARTIAL.** The objective-to-handoff path exists. The consumer exists. But the measurement plan is not consumed, a stopped source passes, one role authorisation blocks a live batch, stage 2 can drop mechanisms silently, and the batch cannot name its model. |
| Internal mathematical verification | **WEAK.** Hash and kappa code exist; no statistical claim. The fingerprint is an exact triple; lexical Jaccard is descriptive. The sample-size field is not a power check. |
| Synthetic operational evidence | **PARTIAL.** `loop-demo` runs two investigations and five fixture arms. The integrated lifecycle test builds a campaign. No test compares the measurement binding with the campaign. No human rating exists. |
| External empirical evidence | **NONE.** No live provider, no human measurement-ready rate, no real data, no completed investigation. S01B owns the endpoint. |

**Status: PARTIAL.** The internally resolvable deficiencies are F01–F12. The required changes are WP01–WP05. The internal acceptance evidence is a V002 handoff whose measurement binding reaches a campaign and refuses a mismatch, a two-role fixture batch that records both models, a stopped-source refusal, a stage-2 partition check, a post-refinement critic, and a replayable session. Legitimate closure also needs two independent human raters on a preregistered card set, a live authorised provider, and a real dataset. Those are external acts; they cannot be manufactured by code.

R-10 should not be marked PASS on the strength of the handoff field-set test. That test shows the fields match; it does not show the science is connected.

---

## 6. Proposed work packages

### S01A-WP01 — Handoff V002 binds measurement, claim and specs

**Objective.** Make the executed campaign provably the reviewed measurement, not a card with a caller-supplied spec triple.

**Resolves.** F01, F09.

**Files.** `src/research/intelligence_v1/operational.py`, `src/research/lab_v1/consumer.py`, `src/research/lab_v1/lifecycle.py`.

**Contract sketch.**

```json
{
  "schema": "SCOUT_TO_LAB_HANDOFF_V002",
  "experiments": [{
    "id": "C1-E01",
    "hypothesis_id": "H-...",
    "family": "supply_chain",
    "comparison_family": "supply_chain",
    "specs": {"crucible": "<sha256>", "whetstone": "<sha256>", "temper": "<sha256>"},
    "spec_sha256": {"crucible": "<sha256>", "whetstone": "<sha256>", "temper": "<sha256>"},
    "measurement_binding": {
      "source": "synthetic supplier panel",
      "source_access": "ACCESSIBLE",
      "catalogue_sha256": "<sha256>",
      "field": "contract_renewal_month",
      "join_key": "supplier_id",
      "population": "listed manufacturers",
      "window": "2018-2024",
      "horizon_days": 20,
      "expected_n": 400,
      "units": "months and percentage points",
      "falsifier": {"stage": "WHETSTONE", "metric": "rank_ic", "comparator": "<=", "threshold": 0.02},
      "spec_sha256": {"whetstone": "<sha256>", "temper": "<sha256>"}
    },
    "claim_sha256": "<sha256 or null>",
    "investigation_handoff_sha256": "<sha256 or null>",
    "review_tier": "EXPLORATORY_PANEL"
  }]
}
```

**Architecture change.** The handoff stops being a field-set adapter and becomes a measurement contract. The consumer either writes the binding into a `LAB_CAMPAIGN_V003` manifest or writes a hash-bound sidecar that the campaign plan includes. A non-synthetic handoff requires a verified investigation handoff. V001 remains readable for historical replay; a V001 handoff is refused for a new non-synthetic campaign.

**Refusal behaviour.** `HANDOFF_MEASUREMENT_MISSING`, `HANDOFF_SPEC_NOT_BOUND`, `HANDOFF_PREDICTOR_MISMATCH`, `HANDOFF_OUTCOME_MISMATCH`, `HANDOFF_POPULATION_MISMATCH`, `HANDOFF_FALSIFIER_MISMATCH`, `HANDOFF_CLAIM_MISSING`, `HANDOFF_TIER_NOT_DERIVED`, `HANDOFF_SYNTHETIC_LABEL_REQUIRED`.

**Compatibility and migration.** V002 is a new schema. `load_handoff` accepts V001 and V002, but `build` refuses V001 unless `fixture == "SYNTHETIC"` and records `legacy_handoff: true`. Existing tests that use V001 keep working on the synthetic path. No frozen artifact is edited.

**Downstream consumers.** `lab_v1.consumer`, `lab_v1.campaign.check`, `lab_v1.driver`, the source binding, and the report. S04 and S12 must accept the new manifest field or sidecar.

**Tests.**
- `test_handoff_measurement_binding_reaches_manifest`: the manifest or sidecar carries the same values.
- `test_consumer_refuses_predictor_mismatch`: Whetstone feature differs.
- `test_consumer_refuses_unbound_spec`: a spec path with no hash.
- `test_non_synthetic_handoff_requires_investigation_handoff`: no claim, no campaign.
- `test_v001_handoff_still_loads_for_synthetic_replay`: compatibility.
- `test_plan_hash_changes_when_binding_changes`: the binding is in the plan identity.

**Acceptance.** A campaign built from a V002 handoff re-derives the binding and the plan hash. A mismatch is refused before any stage run. No field is silently dropped. The demo is updated to build and check a campaign.

**Non-goals.** No change to the frozen Crucible schema. No drafted investigation or human record. No stage execution change owned by S12. No claim that the binding proves the measurement is economically right.

**Dependencies.** S04-WP01, S12, S05 panel schema.

**Effort.** L.

### S01A-WP02 — Role-routed providers, model provenance and refinement verification

**Objective.** Allow a live Scout batch to use separate generation and critic authorisations, record what actually ran, and stop cosmetic HARD resolutions.

**Resolves.** F02, F06, F10, F12.

**Files.** `src/research/intelligence_v1/operational.py`, `src/research/lab_v1/scout.py`.

**Architecture change.** A `ProviderSet` maps roles to providers:

```python
class ProviderSet:
    def __init__(self, generation, critic, interpretation=None): ...
    def for_role(self, role): ...
```

`run(session, lane, providers, out, ...)` accepts the set. `FixtureProvider` remains a test double that can serve all roles. Each provider has its own authorisation record. The batch records `generator` and `critic` blocks. Refinement is called only when `critique["hard"] > 0`. After refinement, the same critic dimension re-checks the revised card; the response is accepted only if the finding's field passes.

**Refusal behaviour.** `PROVIDER_SET_REQUIRED`, `PROVIDER_ROLE_MISSING:CRITIC`, `PROVIDER_ROLE_NOT_AUTHORISED`, `MODEL_IDENTITY_MISMATCH`, `REFINEMENT_UNRESOLVED_HARD`.

**Tests.** `test_single_role_provider_refused_for_full_scout`; `test_roles_route_to_declared_providers`; `test_batch_records_generator_and_critic`; `test_no_refinement_for_soft_only`; `test_cosmetic_change_does_not_resolve_hard`; `test_refined_card_rechecked_by_critic`.

**Acceptance.** A two-authorisation fixture completes a batch and records both roles. A missing critic provider refuses before generation. The plan hash includes the generator and critic identity. A one-character change fails to resolve a HARD finding.

**Non-goals.** No live call. No change to the transport internals owned by S02. No claim that cross-model criticism improves quality; that is S01B.

**Dependencies.** S02.

**Effort.** M.

### S01A-WP03 — Validate source access in every card

**Objective.** Prevent a stopped or unlisted source from entering a READY handoff.

**Resolves.** F03.

**Files.** `operational.py`, `scout.py`.

**Architecture change.** `validate_card_sources(session, card)` compares `measurement.source` and `source_route` with the objective catalogue. `STOPPED` refuses; `UNLISTED` defers with a reason; `ACCESSIBLE` passes and records the catalogue entry hash and access state.

**Refusal behaviour.** `SOURCE_STOPPED:<name>`, `SOURCE_UNLISTED:<name>`, `SOURCE_ACCESS_UNKNOWN:<name>`.

**Tests.** `test_stopped_source_card_refused`; `test_unlisted_source_deferred`; `test_accessible_source_accepted`; `test_source_hash_in_handoff`.

**Acceptance.** The diagnostic card that was READY becomes refused. Every accepted card names a catalogue entry and its access state.

**Non-goals.** No live retrieval. No change to S03's stop records.

**Dependencies.** S03.

**Effort.** S.

### S01A-WP04 — Partition, novelty record and mechanism diversity

**Objective.** Make stage-2 filtering auditable and stop treating a new proxy as a new mechanism.

**Resolves.** F04, F05 (label), F11.

**Files.** `scout.py`, `operational.py`.

**Architecture change.** Every stage-1 idea is carded or rejected with a reason. Cards carry `why_unusual` and a `novelty` object. A typed mechanism record and `mechanism_family` id sit beside the fingerprint. Concentration is reported; a declared threshold requires an owner acknowledgement, not an automatic reject.

**Schema sketch.**

```json
{
  "why_unusual": "text",
  "novelty": {"status": "NOT_CHECKED", "closest_prior": null,
              "factor_zoo_match": null, "check_date": null, "checker": null},
  "mechanism_record": {"actor": "supplier", "friction": "switching cost",
                       "channel": "contract renewal", "transmission": "delayed pass-through",
                       "sign": "positive", "horizon": "1-2 quarters",
                       "population": "listed manufacturers",
                       "family": "supply_chain_pass_through"}
}
```

**Tests.** `test_stage2_partition_required`; `test_unexplained_idea_drop_refused`; `test_card_carries_novelty_status`; `test_why_unusual_preserved`; `test_same_mechanism_new_proxy_flagged`; `test_concentration_over_threshold_requires_ack`.

**Acceptance.** The 6/2/empty fixture is refused. A card cannot be READY without a visible novelty status. A high-concentration batch carries an acknowledgement requirement.

**Non-goals.** No literature retrieval in this package. No automatic semantic rejection. No hard family quota unless the owner declares one.

**Dependencies.** S11 (memory schema), S01B (evaluation).

**Effort.** M.

### S01A-WP05 — Prompt and memory provenance ledger

**Objective.** Make a session a faithful replay record and bind memory to prior records only.

**Resolves.** F07, F08.

**Files.** `operational.py`, `scout.py`.

**Architecture change.** A call ledger records role, `prompt_sha256`, `reply_sha256`, model, usage and status for every call. The stage-1 output hash enters the plan identity. The session stores the exact stage-2 prompt or a content-addressed reference. A memory brief declares `as_of_batch`, record ids and times, and the index hash; future, current-batch and confirmation records are refused.

**Tests.** `test_stage2_prompt_hash_matches_dispatched`; `test_session_replay_reproduces_all_calls`; `test_future_record_in_brief_refused`; `test_current_batch_card_in_brief_refused`; `test_confirmation_record_in_brief_refused`.

**Acceptance.** Replay from the session reproduces each request hash. A hand-built brief with a future record is refused.

**Non-goals.** No change to S11's index internals. No credential or prompt retention outside the session root. No claim that memory improves quality.

**Dependencies.** S11, S02.

**Effort.** M.

### S01A-WP06 — Bounded literature novelty experiment

**Objective.** Test whether a bounded external check improves novelty judgment without suppressing legitimate replication.

**Resolves.** F05 (the retrieval part).

**Files.** `src/research/intelligence_v1/` (new module, proposed `novelty.py`), `docs/`.

**Design.** An offline protocol with a fixture corpus compares `NO_CHECK`, `LEXICAL` and `RETRIEVAL` arms on the same cards. The retrieval arm uses OpenAlex or Crossref abstracts with query logs and source concentration; two human raters label external novelty blind. The check is a review prompt, never an automatic filter. No live retrieval until the owner authorises it.

**Tests.** `test_protocol_hash_stable`; `test_no_live_call`; `test_arm_requires_two_human_raters`.

**Acceptance.** A preregistered protocol with a power calculation exists. The endpoint is `NOT_RUN` without human labels.

**Non-goals.** No production filter. No claim that retrieval improves research. No vendor or paid source.

**Dependencies.** S03, S01B.

**Effort.** L. **Priority** P2.

### 6.1 The three-stage design

The most important architectural change is not a new model. It is a new stage. The current two-stage batch conflates "can this be measured?" with "write the full measurement plan". The proposed design is:

1. **DIVERGE.** 6–8 mechanisms. Fields: title, mechanism, actor, friction, channel, transmission, sign, horizon, predictor, outcome, `why_unusual`. No source, N or units required. This keeps unusual ideas alive.
2. **PROBE.** For each idea, a cheap check against the declared catalogue and the source list. Fields: source, access, field, join key, `n_order`, cheapest weakening observation, estimated analyst hours. Deterministic where the catalogue allows. Output: `EXISTS`, `MISSING` or `UNKNOWN`. No full card. A stopped source is caught here.
3. **CARD.** 2–4 full cards only for probes that pass. Add units, structured falsifier, `expected_n`, sample screen, novelty status and uncertainty. This is the commitment.

This design costs one extra deterministic step and saves full cards for impossible ideas. It also gives the owner a record of why an idea was dropped, which the current `rejected: []` does not.

### 6.2 Budget and cost model

The demo used 6 calls for 2 cards. The prompt sizes were 590 chars (stage 1), 2,385 chars (stage 2), about 1,740 chars per critic and 2,287 chars for refinement. At 4 chars per token, that is roughly 0.15k, 0.6k, 0.44k and 0.57k input tokens. The output is 2 cards and 3 critic findings.

The money reservation is the binding constraint. `provider_transport._worst_case` uses the model's `max_output_tokens`, not a per-call cap. For Opus 5.5 at $20 per million output tokens and 128k max output:

\[
\text{reservation per call} = \frac{128{,}000 \times 20}{1{,}000{,}000} = \$2.56.
\]

Six calls reserve about **$15.36** before input. At GPT-6.1 Sol ($10 per million output), six calls reserve about **$7.68**. This is a `VERIFIED-CODE` plus arithmetic calculation, not an invoice. A single `FORGE_M_CRITIQUE` batch therefore needs an authorisation ceiling above $15 at Opus, even though the actual reply is a few cents. A 10-batch pilot needs a ceiling above $150 reserved. S02 owns the reservation design; this is the Scout-side implication. The owner should see it before approving a budget.

The human cost is larger. The prior review estimated about 3 minutes per card per rater, so 80 cards × 2 raters is about 8 hours per arm before measurement checks. That is why the Scout should generate wide and spend human time narrow. The current `analyst_hours` cap of 24 is too high for a first probe; a probe should be capped much lower (for example 2 hours) and a full card should carry a declared budget.

---

## 7. External dependencies

- **Owner authorisation and credentials** for any live generation, critic or interpretation model. Without them the Scout remains a fixture path.
- **Two independent human raters and an adjudicator** for the measurement-ready endpoint. No code can supply a human label.
- **A licensed point-in-time panel and a named licence** for a real campaign. The Scout can describe a source; it cannot acquire it.
- **Owner approval of any external literature retrieval** and its terms. WP06 starts offline.
- **A decision on the critic model** and its spend. A cross-model critic is a cost decision, not only a design decision.

---

## 8. Preserve

1. **Anchored critic quotes.** A finding must quote an exact substring of the named field (`scout.py:308`). This is a strong anti-hallucination control.
2. **Immutable batch and refinement records.** A revised card is a new version with a parent hash; nothing is edited in place.
3. **Consumed-once fixture replies.** A repeated or unmatched prompt raises; a redundant call cannot hide.
4. **Explicit deferral with a reason.** A card with a retained HARD finding, a duplicate or no specs is deferred, not dropped. This should be extended to stage-1 ideas.
5. **Empty `authorises`.** The Scout confers no authority.
6. **Lane separation.** `FORGE_CONTROL` is a genuine control; `DIRECT_LLM` is a genuine minimal baseline.
7. **Strict measurement fields.** Placeholders are refused; a card with an empty source, field or join key cannot be ingested.
8. **Usage accounting.** Characters/4 is labelled "not an invoice"; this honesty should remain.
9. **No provider call in the default path.** A fixture is the only provider the module opens.
10. **The handoff field-set test.** It is valuable, but it should be a necessary condition, not the only one.

---

## 9. Cross-component notes for the principal

- **S02 (providers).** The transport's single-role check is correct, but the Scout needs a `ProviderSet`. The transport's `_worst_case` reserves the full model output ceiling per call, which makes a 6-call Scout batch need a much larger money ceiling than the actual spend. S02 should decide whether a per-call output cap belongs in the authorisation record.
- **S04 (Discovery/M/Anvil).** S04-F01 and S04-F04 already record that the bound handoff is a gate, not a binding. My F01 is the Scout-side version: the measurement plan is dropped by the consumer. S04-WP01 and S01A-WP01 must be designed together, or the claim hash will still not reach the result.
- **S12 (orchestration).** The consumer is the only Scout-to-Lab door. It copies experiments without the measurement plan. A `LAB_CAMPAIGN_V003` or a sidecar is needed; S12 owns the manifest version and the plan hash.
- **S11 (memory).** The `FORGE_M` brief is hash-checked but not provenance-bound. S11 should expose `as_of_batch` and record ids; the Scout can enforce the boundary.
- **S01B (evaluation).** The generation arms are fixture-only and the endpoint is `NOT_RUN`. The batch's constant `model_identity` makes a real model comparison impossible until F06 is fixed. S01B's blinding leak and failed-arm omission are separate defects; both must be fixed before any winner is claimed.
- **S03 (sources).** The objective's catalogue is a good start. The Scout must validate the card against it; S03 should expose a stable source id and access state rather than free text.
- **S05 (data).** The measurement binding needs a stable panel field and join-key identity. A V002 panel schema is the natural place to expose it.

---

## Appendix A — Diagnostics performed

All outputs are in `/tmp/s01a/` (Git Bash) = `C:\Users\runni\AppData\Local\Temp\s01a\` (Windows). No production file was changed.

1. **Loop demo.**
   `python -s -m src.research.intelligence_v1 loop-demo --out /tmp/s01a/loopdemo`
   Result: `DEMO_COMPLETE`. Two investigations. Investigation 1: 6 calls, 2 cards, 3 critics, 1 refinement, 1 HARD and 1 SOFT finding, `READY_FOR_LAB_HANDOFF`, 2 experiments, 0 deferred. Investigation 2: 5 calls, `FORGE_M`, 3 memory records. Five generation arms, 10 items, endpoint `NOT_RUN`.

2. **Stage-2 partition.** `inv1/batch/batch.json`: `ideas 6, cards 2, rejected []`. Four stage-1 mechanisms are unaccounted for.

3. **Session prompt.** `inv1/session.json`: `prompts.stage2_prompt` contains `Ideas: []`, although the batch has six ideas and the usage block has a `generation:stage2` call.

4. **Stopped-source acceptance.** `/tmp/s01a/diag.py` built an objective with `closed archive` declared `STOPPED`, then a card whose `measurement.source` was `closed archive`. Result: `READY_FOR_LAB_HANDOFF`, `MEASUREMENT_SOURCE closed archive`, `HANDOFF_VALID VALID`.

5. **Role refusal.** The same script built a `GENERATION` authorisation and a `CRITIC` authorisation for `claude-opus-5-5` via `provider_transport.authorisation`, then called `AuthorisedProvider.complete` with both roles. Result: `GENERATION -> CRITIC PROVIDER_ROLE_NOT_AUTHORISED:CRITIC`; `CRITIC -> GENERATION PROVIDER_ROLE_NOT_AUTHORISED:GENERATION`; same-role calls proceeded to `AUTHORISATION_CREDENTIAL_VARIABLE`, proving the role gate is the only difference.

6. **Fingerprint sensitivity.** `lab_v1.memory.fingerprint` on five crafted cases: base, reworded mechanism, new predictor, new outcome, different mechanism. All five hashes differ. A rewritten mechanism or a new proxy is not an exact duplicate.

7. **Test search.** The only test that touches `measurement_plans` deletes the map to check refusal (`tests/test_intelligence_completion.py:317-321`). No test compares the measurement plan with a campaign manifest.

8. **Registry and transport lines.** `providers.py:41-46` role defaults; `provider_transport.py:210-213` role check; `campaign.py:38` `TIERS`; `lifecycle.py:118` review tier.

I did not run the full offline suite, the guarded shards, any live provider, any credential store, any data acquisition or any campaign. The diagnostics are fixture-level only.

---

## Appendix B — References

1. Si, C., Hashimoto, T., & Yang, D. (2026). *The Ideation–Execution Gap: Execution Outcomes of LLM-Generated versus Human Research Ideas.* ICLR 2026. arXiv:2506.20803. https://arxiv.org/abs/2506.20803. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. Limits: 43 projects, NLP prompting ideas, one generation model, short projects.
2. Si, C., Yang, D., & Hashimoto, T. (2025). *Can LLMs Generate Novel Research Ideas? A Large-Scale Human Study with 100+ NLP Researchers.* ICLR 2025. arXiv:2409.04109. https://arxiv.org/abs/2409.04109. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. Limits: NLP, one generation model.
3. Huang, J., Chen, X., Mishra, S., Zheng, H. S., Yu, A. W., Song, X., & Zhou, D. (2024). *Large Language Models Cannot Self-Correct Reasoning Yet.* ICLR 2024. arXiv:2310.01798. https://arxiv.org/abs/2310.01798. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. Limits: reasoning benchmarks; intrinsic self-correction only.
4. Stechly, K., Valmeekam, K., & Kambhampati, S. (2025). *On the Self-Verification Limitations of Large Language Models on Reasoning and Planning Tasks.* ICLR 2025. https://proceedings.iclr.cc/paper_files/paper/2025/hash/f3c5e56274140e0420baa3916c529210-Abstract-Conference.html. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. Limits: GPT-4-era, three planning/reasoning domains.
5. Panickssery, A., Bowman, S. R., & Feng, S. (2024). *LLM Evaluators Recognize and Favor Their Own Generations.* NeurIPS 2024. https://proceedings.neurips.cc/paper_files/paper/2024/file/7f1f0218e45f5414c79c0679633e47bc-Paper-Conference.pdf. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. Limit: summarisation tasks; self-preference magnitude is contested.
6. Roytburg, D. J., et al. (2026). *Are LLM Evaluators Really Narcissists? Sanity Checking Self-Preference Evaluations.* PMLR v306. https://proceedings.mlr.press/v306/roytburg26a.html. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. It finds much of the measured self-preference is evaluator uncertainty; about 51% of examples remain significant against a quality baseline. Treat self-preference as real but not precisely sized.
7. Baek, J., et al. (2025). *ResearchAgent: Iterative Research Idea Generation over Scientific Literature with Large Language Models.* NAACL 2025. https://aclanthology.org/2025.naacl-long.342.pdf. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. Limit: computer-science papers, small human study.
8. Wang, Q., et al. (2025). *Nova: An Iterative Planning and Search Approach to Enhance Novelty and Diversity of LLM Generated Ideas.* arXiv:2410.14255. https://arxiv.org/html/2410.14255. Accessed 2026-12-10. `EMPIRICAL`, preprint. Limit: computer-science ideas; "unique novel" is author-defined.
9. *Tracing the Influence of Retrieved Literature on Scientific Ideation in LLMs.* arXiv:2610.39060 (2026). https://arxiv.org/html/2610.39060v2. Accessed 2026-12-10. `EMPIRICAL`, preprint. Limit: controlled ideation, not economics.
10. Ueda, R., et al. (2025). *Exploring the Design of Multi-Agent LLM Dialogues for Research Ideation.* SIGDIAL 2025. https://aclanthology.org/2025.sigdial-1.26/. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. Limit: ideation benchmark, partly model-based evaluation.
11. Gottweis, J., Natarajan, V., et al. (2026). *Accelerating Scientific Discovery with Co-Scientist.* Nature 655. https://www.nature.com/articles/s41586-026-10644-y. Accessed 2026-12-10. `EMPIRICAL`, peer-reviewed. Limit: biomedical goals, small expert samples, auto-evaluated Elo.
12. Lu, C., et al. (2024). *The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery.* arXiv:2408.06292. And Yamada, Y., et al. (2025). *The AI Scientist-v2.* https://sakana.ai/ai-scientist-first-publication. Accessed 2026-12-10. `REPORTED` via the prior review; one workshop acceptance is not scientific value.
13. Li, et al. (2025). *R&D-Agent-Quant: A Multi-Agent Framework for Data-Centric Factors and Model Joint Optimization.* NeurIPS 2025. arXiv:2505.15155. https://arxiv.org/abs/2505.15155. Accessed 2026-12-10. `REPORTED` via the prior review. Limit: one market, historical backtest, no live trading.
14. Chen, A. Y., & Zimmermann, T. (2022). *Open Source Cross-Sectional Asset Pricing.* Critical Finance Review 11(2):207–264. `ESTABLISHED` reference for the factor catalogue. The exact factor count is not relied on here.
15. Hou, K., Xue, C., & Zhang, L. (2020). *Replicating Anomalies.* Review of Financial Studies 33(5):2019–2133. `ESTABLISHED` reference for replication failure. The exact failure rate is not relied on here.
16. Harvey, C. R., Liu, Y., & Zhu, H. (2016). *…and the Cross-Section of Expected Returns.* Review of Financial Studies 29(1):5–68. `ESTABLISHED` reference for multiple-testing thresholds. The exact t-threshold is not relied on here.
17. Repository evidence: `reports/research_review_2026-12-09/01_scout_hypothesis_generation.md`; `reports/implementation_v001/INTELLIGENCE_LOOP_COMPLETION.md`; `docs/intelligence_loop_v001.md`; `docs/open_source_landscape_v001.md`; `reports/implementation_v001/READINESS.md`; `reports/final_v1_audit/process/AUDIT_BRIEF.md`.

---

*End of S01A report. No production implementation was changed. Every recommendation is `PROPOSED`. All outputs keep `authorises: []`.*
