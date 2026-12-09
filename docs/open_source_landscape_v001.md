# Open-source landscape for Research OS

**2026-12-09. REVIEW NOTE; NO CODE COPIED FROM THESE PROJECTS.**

This note records what the best public systems do, what Research OS should adopt and what it should not copy. The goal is not to rebuild a platform. It is to take proven structure and keep the repository's own evidence and authority rules.

## Microsoft RD-Agent

[RD-Agent](https://github.com/microsoft/RD-Agent) is an MIT-licensed framework for automating data-driven research and development. Its core split is **Research** (propose a hypothesis) and **Development** (implement and execute it). It has a data-science scenario and a quantitative-finance scenario, RD-Agent(Q), that runs factor and model loops over Qlib.

The most useful parts for Research OS are structural, not code:

- **Specification unit.** One shared context and output format for data, models and backtests. Research OS already has versioned stage contracts; the new Crucible, Whetstone and Temper contracts are a local version of this.
- **Synthesis unit.** Generate a testable hypothesis from prior traces and domain knowledge, and keep an explicit exploration/development balance. Research OS should keep hypothesis generation in Scout, not in the conductor.
- **Implementation unit.** Turn a hypothesis into runnable code with feedback. Research OS deliberately does not let the conductor write code; a new stage needs reviewed code and a version.
- **Validation unit.** Combine the new factor or model with the current best baseline and evaluate it in a fixed backtest. Whetstone's baseline and Temper's costed test are the local equivalent.
- **Analysis unit.** Diagnose each loop, update the best set and choose the next action. The RD-Agent(Q) paper describes a linear Thompson-sampling scheduler. Research OS should adopt the trace and trial accounting first; a scheduler is only meaningful when there are real trials.
- **Knowledge management.** Keep what worked and what failed across loops. The new Armoury V001 is a small append-only version of this.
- **Trace storage.** Every proposal, experiment, result and decision remains inspectable. The stage results and Search V001 event journal follow that rule.

RD-Agent also persists Python objects with a signing envelope. Research OS should not copy that design: its records are canonical JSON, not serialized Python, and human authority stays in separate records.

## Microsoft Qlib

[Qlib](https://github.com/microsoft/qlib) is an MIT-licensed AI-oriented quantitative investment platform. It provides a data layer, model zoo, workflow, rolling task management, portfolio and backtest components, and online serving. RD-Agent(Q) uses Qlib for its backtests.

Useful ideas:

- A **data layer with a point-in-time expression engine**. Research OS has source-first data and availability records, but no general expression engine. Do not add one until a real study needs it.
- **Model zoo and workflow configuration.** Whetstone has a small fixed model registry: OLS, Ridge, Elastic Net, Random Forest, Extra Trees and Gradient Boosting. A larger zoo is not automatically better.
- **Rolling task management.** Whetstone requires explicit folds and an embargo; this is stricter than a generic rolling task.
- **Portfolio and risk components.** Temper deliberately starts with equal-weight quantile legs. A factor risk model and an optimiser are separate capabilities, not hidden assumptions in the backtest.
- **Online serving and production.** Out of scope. Research OS stops at forward paper observation, and does not place orders.

Qlib is a platform. Research OS is an evidence system. Copying Qlib's data format would add a large dependency without solving the repository's authority problem.

## Other projects worth a bounded look

| Project | What it does well | Decision |
|---|---|---|
| [FinRL](https://github.com/AI4Finance-Foundation/FinRL) | Reinforcement-learning trading pipelines and market environments | Do not adopt. RL needs a simulator and a stable reward; the repository has neither. |
| [vectorbt](https://github.com/polakowo/vectorbt) | Fast vectorised backtesting and parameter sweeps | Borrow the speed idea only if Temper becomes a bottleneck. Do not add a second backtest engine now. |
| [bt](https://github.com/pmorissette/bt) | Portfolio-level backtesting with algos | Its portfolio construction model is worth studying before Temper gains a risk model. |
| [Riskfolio-Lib](https://github.com/dcajasn/Riskfolio-Lib) | Portfolio optimisation and risk measures | Candidate for a later P4 pack. Not in V1's first tranche. |
| [PyPortfolioOpt](https://github.com/robertmartin8/PyPortfolioOpt) | Mean-variance and Black-Litterman optimisation | Same: a later, separately specified portfolio stage. |
| [skfolio](https://github.com/skfolio/skfolio) | scikit-learn-compatible portfolio and risk models | Strong candidate for a later P4 implementation. |
| [MLflow](https://github.com/mlflow/mlflow) | Experiment tracking and model registry | Do not adopt. Research OS already binds plans and results by hash; MLflow would add a second authority. |
| [DVC](https://github.com/iterative/dvc) | Data and pipeline versioning | Do not adopt. The repository hashes exact dataset bytes in the plan. |
| [Optuna](https://github.com/optuna/optuna) | Hyperparameter search | Candidate for a later model-selection pack. It must write to the trial ledger; tuning on a test fold is still forbidden. |

## What was adopted in this pass

- A **Search V001 conductor** that runs predeclared hypotheses through Crucible, Whetstone and Temper, records every result hash and continues after a failed branch.
- An **Armoury V001** append-only memory with a brief of prior outcomes.
- A **Battle V001** forward ledger that refuses an observation before the declared horizon and refuses a second observation.
- **Elastic Net** and **Extra Trees** added to Whetstone's fixed model registry.
- A **trial count** in Temper's deflated Sharpe. This is the local answer to the multiple-comparisons problem that RD-Agent and Qlib handle through repeated experiments.

## What was deliberately not adopted

- LLM code generation inside the conductor. The repository's authority model requires reviewed stage code.
- Automatic factor mining from papers. Scout already proposes hypotheses; the conductor does not invent them.
- A full Qlib data layer, expression engine or production serving stack.
- A reinforcement-learning loop without a validated simulator.
- Any claim that RD-Agent's reported returns transfer to this repository's data or costs.

## Gaps this review exposes

1. **No scheduler.** Search V001 runs every declared hypothesis in order. RD-Agent(Q) uses a bandit to choose factor versus model work. A scheduler is the next useful addition, but only after real trial data exists.
2. **No factor library.** Whetstone evaluates supplied features; it does not compute a Qlib-style Alpha158 set. That is a separate feature-engineering pack.
3. **No combinatorial PBO.** Temper reports the deflated Sharpe and leaves PBO as `NOT_COMPUTED`.
4. **No portfolio optimiser or risk model.** Equal-weight quantile legs are a baseline, not a portfolio platform.
5. **No live knowledge loop.** Armoury stores outcomes; it does not change the next hypothesis. That is correct until a human or an authorised Scout loop consumes the brief.

## Sources

- https://github.com/microsoft/RD-Agent
- https://github.com/microsoft/qlib
- https://www.microsoft.com/en-us/research/articles/rd-agent-an-open-source-solution-for-smarter-rd
- https://www.microsoft.com/en-us/research/articles/rd-agent-quant
- https://github.com/AI4Finance-Foundation/FinRL
- https://github.com/polakowo/vectorbt
- https://github.com/pmorissette/bt
- https://github.com/dcajasn/Riskfolio-Lib
- https://github.com/robertmartin8/PyPortfolioOpt
- https://github.com/skfolio/skfolio
- https://github.com/mlflow/mlflow
- https://github.com/iterative/dvc
- https://github.com/optuna/optuna
