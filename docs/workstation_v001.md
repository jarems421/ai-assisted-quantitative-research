# Forgehall V001: local Research OS workstation

Forgehall is a local, browser-based surface for the declared Research OS workflow. It
removes the terminal and JSON steps from four operations: posting an objective,
stocking and sealing one campaign, watching its run, and reading the record.

It is an operator surface, not a research engine. Every scientific decision stays in
`src/research/lab_v1`. The workstation reads Lab artifacts, writes an objective and a
programme declaration, and starts the existing conductor. It cannot write a stage
result, change a hash, approve a claim or grant capital.

## Start the hall

Python 3.11 or later is sufficient; the workstation uses the standard library.

```sh
python -m src.research.workstation
```

The command opens `http://127.0.0.1:8787/`. Options:

```sh
python -m src.research.workstation --root .research/workstation --port 8787 --no-open
```

The default workspace is the ignored folder `.research/workstation`. The server
binds to loopback only and refuses a request whose `Host` header is not `127.0.0.1`
or `localhost`.

## Desktop app (Windows)

On Windows x64, build the standalone Forge Hall window and install the desktop
and login shortcuts. The build downloads the pinned Microsoft WebView2 SDK from
NuGet once and uses the .NET Framework compiler. The app uses the installed
WebView2 runtime and its own local profile. Close Forge Hall before rebuilding.

```sh
python tools/build_forgehall_desktop.py
python -m src.research.workstation.desktop --install
```

This creates two shortcuts and starts the hidden engine on `127.0.0.1:8787`:

| Shortcut | Location | Action |
| --- | --- | --- |
| `FORGEHALL` | Desktop | Opens the app window. Starts the engine if it is not active. |
| `FORGEHALL (background)` | Startup folder | Keeps the engine active after login. Opens no window. |

The shortcut opens the maximized ForgeHall.exe window. Pin the running app
from the taskbar. Remove any older Python pin when switching to this build.
Source-only installations without the executable use Edge app mode or the
default browser. The login shortcut continues to run the Python engine.
Closing the window does not stop the engine. Double-click the icon again to reopen
the same active engine.

The shortcuts store absolute paths. Rerun `--install` after moving the repository
or changing the Python installation. The login shortcut starts the engine once; if
the process is ended, double-click the desktop icon to start it again.

```sh
python -m src.research.workstation.desktop --open      # open and start if needed
python -m src.research.workstation.desktop --serve     # keep active, no window
python -m src.research.workstation.desktop --status    # engine state and window mode
python -m src.research.workstation.desktop --uninstall # remove both shortcuts
```

`--uninstall` removes the two shortcuts. It does not stop an engine that is already
running; end its Python process to close it now. The engine is a hidden `pythonw`
process, not a tray icon. Its log is `.research/workstation/desktop.log`.

The icon is reproducible from the pixel source:

```sh
python tools/build_forgehall_icon.py
```

This writes `web/forgehall.ico`, `web/icon-192.png` and `web/icon-512.png`. The
manifest and ICO are served by the same loopback server and add no network route.

For an optional end-to-end UI check, install Python Playwright and have
Edge available, then run `python -m tools.check_forgehall_ui`. It starts an
isolated temporary server, runs a synthetic campaign and checks the results
and memory screens. It never targets the installed workspace.

## The working path

| Screen | What it does |
| --- | --- |
| Home | Choose New run, Campaigns or Results with the mouse or arrow keys and Enter. |
| New run | Choose a Scout rehearsal or classic demo as James. |
| Campaigns | Open a draft, build a plan, inspect its details, then seal and run with the matching owner and exact 64-character plan hash. |
| Results | Select a run for live progress or recorded outcomes. Open an experiment row for artifacts or expand Run activity for the ledger. |
| Forecasts | Read frozen Battle forecasts. |
| Archive | View cumulative memory records by run, filter by outcome, read EXP001 findings or compare two complete runs. |

**Scout rehearsal** sends the objective through the operational prompts with scripted
replies. The proxy selector determines which two specifications run. Classic demo
keeps the original three fixed experiments. Editing the question alone cannot
change either fixture's hypotheses.
The archive charts use up to the latest 200 records and label truncated views.
Repeated runs add records without establishing any improvement in skill.
Forecast scores are frozen synthetic outputs with links back to their runs.

The flow is one objective to one campaign and one campaign to one run. The stock
action calls the existing Lab demo generator with `execute=False`, creates a real
nested programme declaration, and rebinds the campaign to it. The campaign ID is the
build ID and the programme ID is the objective ID.

The seal action starts:

```sh
python -m src.research.lab_v1 run --manifest <campaign.json> --out <run-dir> \
  --owner <owner> --confirm <plan-hash>
```

The owner must type the exact plan hash because that value is the approval. The Lab,
not the workstation, enforces one run per plan, review tiers, PBO rules and the
confirmation decision.

### What the Scout rehearsal verifies

1. Six fixture ideas enter the batch. Measurement retains x1 and the chosen proxy.
   The other four stay in the review with their reasons. Three critic calls and
   one revision exercise a sign correction. All required routes are checked before
   generation. No model has evaluated these ideas.
2. The optional comparison adds four calls across direct generation, control and
   measurement. All calls share one ledger with a ceiling of six or ten attempts,
   100,000 tokens, one simulated dollar and zero retries. The fixture bills nothing.
   The six items are shuffled and their key is stored separately. Anyone who has
   seen the review may recognise ideas. This tests masking only. No ratings or
   measurement-ready rate exist.
3. Build checks the idea identities, predictor fields, unique entity/date keys and
   6,720 selection rows against the [Lab generator](../src/research/lab_v1/__main__.py).
   The noisy proxy mixes 60% signal with 40% noise, the weak one 5% with 95%.
   The target is the return from D+1 to D+2 for a signal on D. The compiler binds
   the same field in Crucible, Whetstone and Temper and uses the fixture's adjusted
   price and terminal return columns. Proposed weakening checks remain proposals.
4. The V002 handoff binds the review and specification hashes to the V003 campaign.
   The Lab checks the plan before the owner seals it. A subsequent objective may
   include synthetic memory from a completed run after status verification.
   Integrity and owner authentication remain separate. Scripted replies cannot
   demonstrate that memory improved the next proposal.

### Why these checks matter

[Harvey, Liu and Zhu](https://www.nber.org/papers/w20592) show why financial
factor searches must account for multiple testing. Retaining dropped ideas makes
the search auditable. The ledger alone cannot correct selection bias.
[Si, Yang and Hashimoto](https://arxiv.org/abs/2409.04109) found that expert
assessments of novelty and feasibility could diverge in NLP. That motivates
separate blind human ratings here. It supplies no estimate of financial value.
[Huang and colleagues](https://arxiv.org/abs/2310.01798) found that self-correction
without external feedback can degrade reasoning. The rehearsal uses a bounded
revision and independent checks on recorded fields and hashes. One revision is a
fixture choice. Its optimality has never been established.

A credible comparison needs predeclared objectives, equal budgets, independent
ratings and recorded refusals. Live generation still depends on the
[activation procedure](provider_activation_v001.md). A real campaign separately
requires the [pilot protocol](pilot_10_experiment_v001.md).

## Evidence and boundaries

- A campaign built from a scripted Scout review is a **synthetic** Lab
  calibration fixture; its declaration, run and memory carry `SYNTHETIC`.
- A campaign built from a live Scout review uses a **verified dataset** and the
  existing Lab plan/conductor. The dataset must be registered by absolute path;
  the build refuses a missing dataset, an unknown feature or an out-of-range
  fold. Adaptive children are not started by this surface.
- The provider settings page stores only the **name** of the environment
  variable that holds a key. The browser never receives the value. A live Scout
  reads it in the engine process at dispatch, uses the existing `ProviderSet`
  budget and ledger, and writes a review. A card is a proposal, not a result.
- The **Findings** tab reads the recorded EXP001 result. It is separate from the
  synthetic workstation runs and is stamped `RECORDED`.
- **Cohort evidence** projects the existing Scout session, campaign plan, ledger
  and confirmation into one `COHORT_EVIDENCE_V001` record. It keeps failed
  deliveries in the denominator and shows the worksheet gaps. A POST writes
  `evidence.json` once; it does not add a second registry or a human rating.
- Memory is read from each campaign's `records.jsonl`; nothing is inferred or
  rewritten. Duplicate or failed stages stay visible.
- Compare reads two complete run summaries. It does not recompute a metric.
- The Forecasts screen shows a frozen scalar and its source hash. It has no observation clock,
  scoreboard or execution path.
- The server holds no provider key, market feed or order route. A live Scout
  uses the engine's environment and the existing provider transport. The
  subprocesses it starts are the Lab conductor and the existing Scout path.

## Workspace layout

```text
.research/workstation/
  forgehall/provider.json  adapter, model and credential variable NAME only
  objectives/<OBJ-ID>.json
  scout/<OBJ-ID>/          prompt records, review, spend ledger and optional blind sheet
  builds/<CAM-ID>/
    campaign.json          declared plan, hashes and experiments
    review.json            exact live review bound to the build
    workstation.json       workstation build metadata
    programme/             real programme declaration
    evidence.json          projected first-run cohort record, when captured
    run/                   Lab run artifacts, ledger, stage results, summary
    run.log                conductor stderr/stdout
    run.json               workstation run reservation
    run-anchor/            Lab anchor record when one is written
.research/datasets.json  verified dataset manifest paths
```

Delete the folder to reset the hall. The repository ignores it; no recorded research
artifact is stored there.

## API

The browser uses the same small JSON API that an operator can inspect:

| Path | Method | Purpose |
| --- | --- | --- |
| `/api/health` | GET | Version and server state. |
| `/api/overview` | GET | Hearth counts, next action, boundaries, recent items. |
| `/api/objectives` | GET, POST | List objectives or post one. |
| `/api/providers` | GET, POST | Provider settings, model list and key-presence flag; stores no key. |
| `/api/datasets` | GET, POST | Verified dataset registry. |
| `/api/datasets/folds` | GET | Suggested expanding folds for one verified dataset. |
| `/api/live/scout` | POST | One live Scout on the configured provider route. |
| `/api/reviews/<objective-id>` | GET | Checked Scout review for one objective. |
| `/api/blind/<objective-id>` | GET | Checked comparison items with the method key omitted. |
| `/api/builds` | GET, POST | List builds or stock one from an objective. |
| `/api/builds/<id>` | GET | Plan, hashes, experiments and run state. |
| `/api/builds/<id>/check` | GET, POST | Re-run the Lab plan check. |
| `/api/builds/<id>/seal` | POST | Verify owner and plan hash, then start one run. |
| `/api/builds/<id>/evidence` | GET, POST | Read or capture the cohort evidence projection. |
| `/api/runs` | GET | Campaign list with run state. |
| `/api/runs/<id>` | GET | Progress, stages, ledger activity and summary views. |
| `/api/runs/<id>/experiments/<exp>` | GET | Recorded Crucible, Whetstone and Temper artifacts. |
| `/api/memory` | GET | Search and facet typed memory records. |
| `/api/compare` | GET | Complete runs or a two-campaign comparison. |
| `/api/findings` | GET | Recorded EXP001 findings. |
| `/api/battle` | GET | Frozen forecast records. |

All responses are local JSON. Unknown API paths return 404; refused operations
return a short error code and `authorises: []`.

## Verification

```sh
python -m unittest tests.test_workstation_v1 -v
```

The tests use a temporary workspace. They cover objective and campaign declaration,
a wrong seal refusal, a real sealed conductor run with verified artifacts and
memory, the HTTP asset/API surface, and the loopback host guard. They run the
synthetic Lab demo and take about a minute.

The sealed test starts the existing conductor as a real subprocess. It is therefore
registered as a `process` test, not part of the restricted `additional` runner. The
inventory still validates its declared method names:

```sh
python -m src.research.offline_checks --inventory
python -m src.research.docs_index check
```

## Known limits

- Scout fixes two experiments and classic demo fixes three. This surface does not expose the
  adaptive or custom-manifest paths.
- A campaign cannot be resealed or run twice; the Lab's one-run rule is final.
- The workstation does not backfill missing stage results. A failed stage stays
  failed and the downstream absence stays visible.
- Compare is available only after two complete runs. The demo fixture is
  deterministic, so two demo campaigns can show the same recorded metrics; the plan
  hashes and questions still differ.
- Restarting the server while a conductor is running loses the live process handle.
  The conductor can continue, but the page may stop polling until it is reloaded; do
  not use a restart as a run-recovery path.
- The page is local and unauthenticated. Keep it on loopback. It is not a hosted
  service and must not be exposed to a network.
