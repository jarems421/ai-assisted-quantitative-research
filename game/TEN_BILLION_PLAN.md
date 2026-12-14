# The Ten-Billion-Dollar Plan

**Target:** a $10B consumer software business built on NEON DASH.

**Status today:** a playable prototype with three verified levels, no users, no revenue, no
company. Everything below is a planning hypothesis with a test and a kill rule. It is not a
forecast, an offer, or investment advice. Read the [truth ledger](#11-truth-ledger) first.

---

## 1. The honest frame

A $10B enterprise value is a *revenue* problem, not a game-feel problem. At a 3.5× revenue
multiple — a plausible range for a scaled, profitable consumer platform, though multiples move
— the business must produce roughly **$2.9B of annual revenue**.

That is 60M monthly players paying about **$4 per month** on average, or 150M players paying
about $1.60. Both are top-decile outcomes for a casual game. The plan therefore does not start
with a marketing budget. It starts with a product that can retain players for years and a
level economy that keeps producing new content.

```
Enterprise value  =  annual revenue  ×  multiple
$10.0B            =  $2.86B          ×  3.5
$2.86B / yr       ≈  60M MAU × $3.97 ARPMAU / month
```

One-button rhythm games have a ceiling worth noting: Geometry Dash is widely reported to have
sustained a large player-created level economy for a decade, with millions of user levels. That
is evidence that the *category* can last. It is not evidence that this game will, and the claim
is not measured here.

## 2. The wedge

**Free, instant, no install.** A web build loads in seconds. A player can die and retry before a
mobile game has finished its first ad.

**One input.** No tutorial, no controller, no camera. Anybody can start; the skill ceiling is
the content.

**A level economy, not a campaign.** Three hand-made levels are a demo. The product is a level
editor, discovery, leaderboards and creators, because that is what turns a 40-second idea into
a daily habit.

**Verified playability as a feature.** The prototype ships a headless solver that proves every
level can be finished. Applied to user levels, it becomes a quality guarantee no clone can
match quickly: every published level is auto-cleared before it goes live, and difficulty and
timing windows are measured, not guessed.

## 3. What exists now

| Thing | State |
| --- | --- |
| Playable game | Yes: 3 levels, 3 movement modes, coins, practice mode |
| Physics | Deterministic, 120 Hz, verified completable at 5 Hz input |
| Audio | Procedural WebAudio; runs without errors, not listening-tested here |
| Records | Local `localStorage` only |
| Accounts, cloud, UGC, editor | Not built |
| Users, revenue, analytics | Zero |
| Mobile apps | Not built; the web build works with pointer input |
| Cost to serve | Unknown; no hosting measurement yet |

This is a strong prototype and a weak business. The plan closes that gap in stages, and each
stage must pass before the next one gets money.

## 4. Five stages, one gate each

### Stage 0 — Proof of fun (months 0–3)

Build the smallest loop that can be tested: the current web game, a share link, and an
instrumented playtest. Spend on players, not features.

- **Gate:** 100 external players; at least 60% clear `NEON ASCENT` within 10 attempts; 35% start
  a second run without being asked; median session at least 6 minutes.
- **Kill:** if D7 retention in the test cohort is below 8% after three content drops, stop the
  platform thesis and keep the game as a portfolio product.

### Stage 1 — Creation (months 3–9)

Ship the editor, level sharing by link, a ghost replay of your best run, and a level browser.
The editor is the product. The campaign levels become the tutorial.

- **Gate:** 5% of weekly players publish a level; median published level gets 20 plays; at least
  30% of play time is on user levels.
- **Kill:** if publish rate stays below 1% of MAU, creators are not coming. Pivot to a premium
  level-pack game with licensed music, a smaller and more honest business.

### Stage 2 — Platform (months 9–24)

Accounts, cloud saves, weekly leaderboards, moderation, mobile wrappers and a first live season.
Launch a free tier and a $4.99 season pass that contains only cosmetics and creator rewards.

- **Gate:** 1M MAU, D30 retention at least 15%, 40% of play time in UGC, positive gross margin
  on hosting, moderation cost under 8% of revenue.
- **Kill:** if paid acquisition payback exceeds 18 months at $1M of tested spend, turn paid
  growth off and grow only through creators and shares.

### Stage 3 — Economy (months 18–36)

Creator storefronts, revenue share, level packs, brand levels, music pack commissions, and a
marketplace for verified challenge levels. Keep the core free forever.

- **Gate:** 20M MAU, ARPMAU at least $0.60, creator payouts at least $10M per year, positive
  contribution margin, top 1% of creators earning a living.
- **Kill:** if ARPMAU plateaus below $0.30 for two quarters, the consumer spend thesis is wrong.
  Reposition as an ad-light, low-ARPU platform or sell level packs.

### Stage 4 — Franchise (months 36–60)

Esports-lite weekly challenges, licensed music, an education/creator tool licence, and a
second game in the same engine. This is the stage that can plausibly produce $2–3B of revenue.

- **Gate:** 60M MAU, $2.9B annual revenue, 25% from UGC/creator economy, EBITDA positive,
  brand-safe moderation at scale.
- **Kill:** none at this level — the company is either there or it is a smaller, good business.

## 5. The $10B arithmetic

All figures are planning assumptions, monthly blended revenue per MAU (ARPMAU), not measured.

| Scenario | MAU | ARPMAU/mo | Annual revenue | Multiple | Enterprise value |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lean | 8M | $1.20 | $115M | 4.0× | $0.46B |
| Base | 25M | $3.00 | $900M | 3.5× | $3.15B |
| **Scale** | **60M** | **$3.97** | **$2.86B** | **3.5×** | **$10.0B** |
| Stretch | 150M | $5.00 | $9.0B | 4.0× | $36B |

**What must be true for the Scale row**

| Assumption | Required | Why it is hard |
| --- | ---: | --- |
| D30 retention | ≥ 20% | Top-decile for casual games |
| Payer conversion | 3–5% at $40–80 ARPPU, plus pass and ads | Needs a cosmetics economy players care about |
| Creator supply | 1M published levels, 30% of play time | Editor must be a toy, not a tool |
| CAC payback | < 9 months | Paid growth is optional, not the engine |
| Hosting cost | < $0.01 per session | Web-first must stay cheap |
| Music cost | < 10% of revenue | Procedural music is the default for a reason |
| Moderation | < 8% of revenue, 99% of reports in 24h | UGC at 60M MAU is a trust-and-safety company |

If two or more of these fail at the same time, the $10B target is gone and the honest plan is a
$100M–$500M business. That is still a good outcome; say so early.

## 6. Revenue model

| Stream | Share of revenue at Scale | Notes |
| --- | ---: | --- |
| Season pass and cosmetics | 40% | Cosmetic only. Nothing that changes physics or difficulty |
| Creator marketplace fee | 25% | 30% platform / 70% creator, transparent |
| Brand and licensed levels | 15% | Clearly labelled; no gameplay advantage |
| Ads (optional, capped) | 15% | One interstitial per session at most, never on death |
| Education / team licences | 5% | Classrooms, game-design courses |

**Never:** loot boxes aimed at minors, ads on the retry screen, paid extra lives, selling
difficulty, or a paid level that is required to progress.

## 7. Moat

1. **Verified playability.** A solver that clears every level before publication, plus measured
   difficulty and timing windows. It makes the library reliable and gives creators feedback.
2. **Feel.** Fixed-step physics, one input, music-grid level design. Feel is hard to copy and
   easy to lose.
3. **Creator reputation and discovery.** The more levels, the better the recommendations, the
   more reasons to publish.
4. **Zero-friction web play.** A link beats an install for the first session.
5. **Owned audio.** Procedural music removes licensing risk and lets every level have a unique
   soundtrack at zero marginal cost.

## 8. Use of funds

**First $2M (18 months):** 4 engineers, 1 designer, 1 community/moderation lead, $300k for
content and creator grants, $200k for infrastructure and tooling.

**At scale ($50M+/year):** 45% creator payouts and content, 25% growth, 20% engineering and
trust and safety, 10% operations. Keep the team small relative to revenue; this is a software
margin business.

## 9. The next 30 days

| Experiment | Cost | Pass condition |
| --- | ---: | --- |
| 100-player instrumented playtest | $2k | 60% clear level 1 in ≤10 tries; 35% replay |
| Editor spike: 3 creators, 1 week | $8k | A playable level published in under 10 minutes |
| Ghost-replay share link | $5k | 20% of link recipients start a run |
| Cost model: 1k sessions on 3 hosts | $0 | Under $0.01 per session, p95 under 200 ms |
| Music listening panel | $1k | 7 of 10 players can hum the level 1 hook |

Total: about **$16k and four weeks**. If the playtest and the editor spike both miss, stop and
write the honest post-mortem instead of raising money.

## 10. Risks and falsifiers

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Casual rhythm ceiling | High | High | Test retention before building the platform |
| UGC moderation overload | High | High | Bot clearing, report queues, publish limits, age gates |
| Clone competition | High | Medium | Creator network and verified-level quality |
| Music licensing at scale | Medium | Medium | Default to procedural; licence only for marquee packs |
| Platform dependence (browser/app stores) | Medium | High | Direct web, PWA, email/creator channels |
| Key-person risk | Medium | High | Document the engine; the solver is the spec |
| Adversarial content | Medium | High | Trust and safety budget from day one of UGC |

**Falsifiers, in plain terms**

- If players do not retry a level after dying, the loop is wrong.
- If nobody opens the editor in week one, the platform thesis is wrong.
- If creators publish but nobody plays their levels, discovery is wrong.
- If players will not pay for cosmetics, the $10B target is impossible; plan for a smaller exit.

## 11. Truth ledger

**Proven here**

- The game runs from a static folder with no dependencies and no network.
- All three levels are completable by the real engine at a 5 Hz input decision rate.
- Every coin in all three levels is reachable by the same engine.
- The attract-mode bot run is generated by the same engine and reaches the finish.
- The WebAudio graph schedules music and all sound effects without runtime errors.
- Records persist in `localStorage` across menu, pause, retry and reload.

**Assumed, not proven**

- That the game is fun for anyone but its author.
- That strangers will finish a level, retry it, and return the next day.
- That an editor can be simple enough for players and powerful enough for creators.
- That a cosmetics economy works at this scale.
- That the audio sounds good on real speakers; it was not listening-tested.
- That Geometry Dash's user-level economy is as large and long-lived as public reporting says.
- That the cost per session is under one cent; no host was measured.
- Any market size, retention, ARPU or valuation figure above.

## 12. One paragraph

Build the smallest game that people replay, then give them the tools to build levels, then give
them a reason to share them, then let the best creators earn. Charge for identity, not for
difficulty. Verify every level with a bot, measure every gate, and stop at the first gate that
fails twice. That is how a 40-second prototype becomes a $10B plan — or an honest, smaller
business with the same engine and a much better story.
