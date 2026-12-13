"""Run with python -B reports/independent_system_audit/evidence/checks.py at repo root."""
import csv
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
from tests import test_features_population_v1 as f, test_pit_provenance_v2 as v
from tests import test_temper_v2 as t, test_whetstone_v2 as w
from src.research.lab_v1 import pit, population, inference_v2 as I
from src.research.whetstone_v1 import engine_v2 as W
from src.research.crucible_v1.data import load_table
from src.research.temper_v1 import engine as T


def data(root):
    d = v.days()
    inputs = {"prices": v.prices(d), "security_master": v.master(d),
              "fundamentals": v.fundamentals(),
              "distributions": f"entity,ex_date,distribution\nA,{d[5]},1\n"}
    base = v.Base()
    base.root = root
    m, path = base.build(inputs, return_basis="TOTAL_RETURN")
    r = f.PopulationTests()
    r.root = root
    rules = [dict(column="target", op="GT", value=.005, as_of="date",
                  reason="Audit future conditioning only")]
    s = r.spec(path, rules=rules, maximum=.999, minimum_rows=1, minimum_entities=1)
    _, p = population.build(r._write("selection.json", s), root / "selection")
    print("population", population.verify(p)["status"], sorted(
        (x["date"], x["entity"], x["target"]) for x in read(p)))
    _, cut = pit.slice_panel(path, d[0], d[9], root / "slice")
    print("slice", pit.verify(cut)["status"], max(x["date"] for x in read(cut)),
          max(x["target_realised_at"] for x in read(cut)))
    spec = w.spec_for("0"*64, w.weekdays())
    spec["variables"]["features"] = ["price"]
    for manifest in (path, cut):
        for mode in ("ENFORCED", "RETROSPECTIVE"):
            spec["point_in_time"]["mode"] = mode
            try:
                rows = W._rows(load_table(manifest.parent / "panel.csv", "CSV"), spec)
                print(manifest.parent.name, mode, len(rows), max(x.realised for x in rows))
            except ValueError as e:
                print(manifest.parent.name, mode, str(e)[:90])
    inputs["corporate_actions"] = f"entity,ex_date,split_ratio\nA,{d[12]},2\n"
    lines = list(csv.reader(inputs["prices"].splitlines()))
    for a in lines[1:]:
        if a[1] == "A" and a[0] >= d[12]:
            a[3] = str(float(a[3])/2)
    inputs["prices"] = "".join(",".join(a)+"\n" for a in lines)
    _, later = base.build(inputs, name="later", return_basis="TOTAL_RETURN")
    print("before / after later split", [next(x["target"] for x in read(q)
          if x["entity"] == "A" and x["date"] == d[4]) for q in (path, later)])


def read(q):
    with (q.parent / "panel.csv").open() as file:
        return list(csv.DictReader(file))


def books(root):
    for mode in ("DRIFT", "FIXED_WEIGHTS"):
        rows = [dict(date=d, entity=e, price=110 if e=="A" and i else 100, signal=4-j)
                for i,d in enumerate(t._dates(5)) for j,e in enumerate("ABCD")]
        h = t.write_csv(root, "data.csv", rows[0].keys(), rows)
        spec = t.make_spec(root, h, portfolio={"hold_mode":mode}, costs={
            "commission_bps":100, "slippage_bps":0, "cost_basis":"PER_SIDE"})
        x = T.backtest(spec, root / "data.csv")
        print(mode, [round(y["return"],8) for y in x["daily_returns"]])


def probes(root):
    from src.research.lab_v1 import init
    from src.research.battle_v1 import contract as battle
    for check, default in [(battle._validate_portfolio,init.DEFAULT_PORTFOLIO),
                           (battle._validate_costs,init.DEFAULT_COSTS)]:
        try:
            check(dict(default))
            print(check.__name__, "accepted")
        except battle.BattleError as error:
            print(check.__name__, error)
    from src.research.crucible_v1 import data as cd, estimators as ce
    from tests import test_crucible_v1 as cr
    from src.research.lab_v1 import feasibility as F
    from scipy.stats import t as student
    print("HAC 30 pairs", F.assess_confirmation(250,2,inference="HAC",test_days=60)["status"],
          I.ewc_mean(np.random.default_rng(51).normal(size=30))["resolution"])
    for slope in [0,.03,2,"square","switch"]:
        rows = cr.make_rows()
        for j,row in enumerate(rows):
            x = row["x1"]
            row["outcome"] = (x*x if slope=="square" else
                              row["outcome"]+(slope-2)*x if slope!="switch" else
                              (2 if j<120 else -2)*x)
        file,h = cr.write_csv(root,rows)
        s = cr.make_spec(h)
        table = load_table(file,"CSV")
        keep,_ = cd.prepare(table,s)
        print(slope, ce.fit(s,cd.vectors(table,keep,s))["classification"])
    h,days = w.panel(root)
    spec = w.spec_for(h,days,baselines=["TRAIN_MEAN","PERSISTENCE",
                                      "ONE_FEATURE_SORT","EQUAL_WEIGHT_COMPOSITE"])
    spec["model"]["per_fold"] = [{"alpha":a} for a in (1.,10.,100.,1000.)]
    w.C.validate_spec(spec)
    print("fold alpha", [W._tune(spec,[],j)[0]["alpha"] for j in range(4)])
    result = W.evaluate(spec, root / "data.csv")
    print(result["classification"],result["metrics"]["mean_rank_ic"])
    del spec["model"]["per_fold"]
    w.C.validate_spec(spec)
    fixed = W.evaluate(spec, root / "data.csv")
    print("same forecasts as fixed", result["predictions"] == fixed["predictions"])
    print("T=60 critical",[(i,round(float(student.isf(.05/(i*(i+1)),I.ewc_bandwidth(60))),2))
                           for i in [1,10,100,1000]])


def stats():
    from tests.test_inference_v2 import _panel_ic_series
    for n in (60,250):
        base = _panel_ic_series(np.random.default_rng(600), n, loading=0)
        factor = _panel_ic_series(np.random.default_rng(600), n, loading=.7)
        print("same rank IC with / without common factor", n, np.array_equal(base, factor))
    # Equal-weighted cosine variance test, independent Gaussian paths vs lag-2 AR.
    rng = np.random.default_rng(600)
    for a in [0., .85]:
        counts = np.zeros(3)
        bounded = 0
        for _ in range(2000):
            x = rng.normal(size=60)
            for j in range(2,len(x)):
                x[j] = a*x[j-2]+(1-a*a)**.5*x[j]
            e = I.ewc_mean(x)
            # Odd transformation preserves a zero marginal mean. Clip to IC support.
            b = I.ewc_mean(np.clip(x/5, -1, 1))
            bounded += int(b["classifiable"] and b["p_value"]<.05 and b["mean"]>0)
            counts += [e["classifiable"], e["p_value"]<.05,
                       e["classifiable"] and e["p_value"]<.05 and e["mean"]>0]
        print("lag2", a, "classifiable, two-tail, positive & admitted", counts,
              "bounded positive & admitted", bounded)


def control(root):
    from src.research.lab_v1 import campaign as c, feasibility as F, programme as P
    from src.research.lab_v1 import claims as C, ledger as L
    from src.research.temper_v1 import pbo
    days = [str(d) for d in w.weekdays(350)]
    spec = w.spec_for("0"*64, w.weekdays())
    file = root / "folds.csv"
    file.write_text("date\n" + "".join((d+"\n")*50 for d in days[100:]))
    def count(folds):
        return len({d for fold in folds for d in days[100:]
                    if fold["test_start"] <= d <= fold["test_end"]})
    declared = count(spec["validation"]["folds"])
    folds = c._confirmation_folds(spec, file)
    actual = count(folds)
    for n in (declared, actual):
        print("confirmation", n, F.assess_confirmation(250,1,test_days=n)["status"])
    for h in [1,5,20,40]:
        print("geometry", h, F.usable_ic_periods(250,h), F.minimum_panel_days(h))
    from tests.test_feasibility_v1 import ExecutionFeasibilityTests
    for method in ["EWC","HAC","BLOCK_BOOTSTRAP"]:
        plan = ExecutionFeasibilityTests()._plan(root,250,3,method)
        design = c._design_feasibility(plan,root)["confirmation"]["experiments"][0]
        print(method,design["actual_test_days"],design["paired_usable_ic_periods"],design["status"])
    for point, interval in [(.12,[.08,.16]),(.05,[.04,.06]),(.08,[.06,.11])]:
        status = C.confirmation_status("CONFIRMATORY",True,point,.10,60,interval)
        body = dict(schema="LAB_CONFIRMATION_V003",status=status,one_use=True,
                    claim_grade="CONFIRMATORY", campaign_id="EXP999",
                    candidate_configuration_id="test", result_sha256="1"*64,
                    selection_accounting_sha256="2"*64, confirmation_dataset_sha256="3"*64,
                    selection_range={},confirmation_range={},deflation_basis={},recorded_at_utc="")
        try:
            L.write_confirmation(root / (status+".json"), body)
            print(status,"accepted")
        except ValueError as e:
            print(status,str(e))
    for size,offset in [(50001,0),(50001,50001),(50000,0)]:
        file.write_text("date,entity\n"+"".join(f"2021-01-01,E{i}\n"
                        for i in range(offset,offset+size)))
        obs = P.observation(file, str(offset//50001 + size%2)*64)
        if not offset and size==50001:
            first = obs
        else:
            print("overlap", size, offset, P.overlap(first,obs))
    x = np.random.default_rng(3).normal(size=(120,1))
    try:
        pbo.compute(np.repeat(x, 5, axis=1), 10)
    except pbo.PBOError as e:
        print("clones refused", e)
    # Same mean and variance in every block, distinct permutations.
    tie_block = np.array([np.roll(np.arange(12.), i) for i in range(5)]).T
    print("equal Sharpes", pbo.compute(np.tile(tie_block,(10,1)), 10)["pbo"])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        data(Path(folder))
        books(Path(folder))
        control(Path(folder))
        stats()
        probes(Path(folder))
