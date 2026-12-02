"""Recompute the report's fly-level tests from its published tables (Python 3 + NumPy)."""
import csv
from collections import defaultdict
from itertools import product
import json
import math
from pathlib import Path

import numpy as np

from holder_permutation import exact_group_test

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
COLUMNS = ("mean", "top50", "top20")
CONDITIONS = ("all", "bars", "bright", "dark", "grid")
MODES = ("walk", "turn", "turnAll")


def read_table(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_table(name, rows):
    with (DATA / name).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def holm(p_values):
    p = np.asarray(p_values, dtype=float)
    order = np.argsort(p)
    result = np.empty_like(p)
    result[order] = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)))
    return result.tolist()


def subset(fly, stimulus):
    if stimulus == "all":
        return fly["all"]
    if stimulus == "bars":
        conditions = fly["byCond"]
        if "bars" in conditions:
            return conditions["bars"]
        if set(conditions).issubset({"bright", "dark"}):
            return fly["all"]
        return conditions.get("bright") or conditions.get("dark")
    return fly["byCond"].get(stimulus)


def holder_data():
    lines = (ROOT/"assets/analysis-data.js").read_text(encoding="utf8").splitlines()
    return json.loads(next(line for line in lines if line.startswith("const FEData="))[13:-1])


def bootstrap_mean_difference(new, old, rng):
    # Resample whole flies. All measurements from each selected fly stay together.
    bnew = new[rng.integers(len(new), size=(20000, len(new)))].mean(axis=1)
    bold = old[rng.integers(len(old), size=(20000, len(old)))].mean(axis=1)
    return np.percentile(bnew-bold, [2.5, 97.5], axis=0)


def adjust_holder_tests(records):
    tested = [r for r in records if r["raw_p"] is not None]
    for row, adjusted in zip(tested, holm([r["raw_p"] for r in tested])):
        row["holm_p"] = adjusted
        row["marker"] = p_marker(adjusted)


def holder_tests(payload=None):
    if payload is None:
        payload = holder_data()
    flies = payload["holder-data"]["flies"]
    catalog = payload["sample-catalog"]["flies"]
    records, inputs = [], []
    rng = np.random.default_rng(1201)
    for condition in CONDITIONS:
        groups = {"new": [], "old": []}
        for fly in flies:
            values = subset(fly, condition)
            if values is None:
                continue
            row = [x for mode in MODES for x in values[mode]]
            assert np.isfinite(row).all()
            group = fly["holder"]
            groups[group].append(row)
            item = {"condition": condition, "sample":catalog[f"{fly['date']}-{fly['sid']}"], "holder":group}
            item.update({f"{mode}_{col}":v for (mode,col),v in zip(product(MODES,COLUMNS),row)})
            inputs.append(item)
        new, old = [np.asarray(groups[g], dtype=float) for g in ("new", "old")]
        for group, values in [("new",new),("old",old)]:
            for j, mode in enumerate(MODES):
                plotted = payload["figure-data"][condition+"-"+mode]["stats"][group]
                assert plotted["n"] == len(values)
                if len(values):
                    assert np.allclose(values[:,3*j:3*j+3].mean(axis=0),plotted["mean"])
        if len(new) and len(old):
            p, permutations = exact_group_test(new, old)
            lo, hi = bootstrap_mean_difference(new, old, rng)
        for i,(mode,col) in enumerate(product(MODES,COLUMNS)):
            comparable = bool(len(new) and len(old))
            unit = "mm_s" if mode == "walk" else "deg_s"
            record = dict(condition=condition, window=mode, metric=col, n_new=len(new), n_old=len(old))
            record[f"new_mean_{unit}"] = float(new[:,i].mean()) if len(new) else None
            record[f"old_mean_{unit}"] = float(old[:,i].mean()) if len(old) else None
            record[f"delta_new_minus_old_{unit}"] = float(new[:,i].mean()-old[:,i].mean()) if comparable else None
            record[f"ci95_low_{unit}"] = float(lo[i]) if comparable else None
            record[f"ci95_high_{unit}"] = float(hi[i]) if comparable else None
            record.update(raw_p=float(p[i]) if comparable else None, holm_p=None,
                          assignments=permutations if comparable else 0, marker="NA")
            records.append(record)
    adjust_holder_tests(records)
    for name, modes in [("walking", ("walk",)), ("turning", ("turn", "turnAll"))]:
        tests = [r for r in records if r["window"] in modes]
        columns = ["condition", "sample", "holder"] + [f"{m}_{c}" for m,c in product(modes,COLUMNS)]
        write_table(f"holder_{name}_tests.csv", tests)
        write_table(f"holder_{name}_inputs.csv", [{key: row[key] for key in columns} for row in inputs])
    return records


def holder_walking_time_tests(payload):
    """Average state-1 walking seconds per recorded trial within each fly."""
    catalog = payload["sample-catalog"]["flies"]
    sessions = payload["holder-data"]["sessions"]
    rng = np.random.default_rng(1201)
    inputs, records = [], []
    for condition in CONDITIONS:
        by_fly = defaultdict(list)
        for s in sessions:
            if matches_stimulus(condition, s["cond"]):
                by_fly[s["id"]].append(s)
        grouped = {"new": [], "old": []}
        for fly_id, included in by_fly.items():
            group = included[0]["holder"]
            n = sum(s["n"] for s in included)
            walked = sum(s["walkS"] for s in included)
            valid = sum(s["valid"] for s in included)
            assert n > 0 and 0 <= walked <= valid
            grouped[group].append(walked / n)
            inputs.append(dict(condition=condition, sample=catalog[fly_id], holder=group, n_trials=n,
                               total_walk_s=walked, total_valid_s=valid, mean_walk_s=walked/n, mean_valid_s=valid/n))
        records.append(walking_outcome_row(condition, grouped, "s", "s", rng))
    # Duration is reported as its own outcome family across comparable stimulus filters.
    adjust_holder_tests(records)
    write_table("holder_walking_time_inputs.csv", inputs)
    write_table("holder_walking_time_tests.csv", records)
    return records


def matches_stimulus(condition, stimulus):
    return condition == "all" or condition == stimulus or (condition == "bars" and stimulus in ("bright", "dark"))


def cohort_inventory():
    """Count unique flies within each protocol and give each fly equal weight."""
    grouped = defaultdict(lambda: defaultdict(list))
    for row in read_table("holder_walking_time_trials.csv"):
        valid = float(row["valid_s"])
        grouped[row["condition"], row["holder"]][row["sample"]].append(
            100 * float(row["walk_s"]) / valid if valid > 0 else None)
    inventory = []
    for (condition, holder), flies in sorted(grouped.items()):
        fly_means = []
        for trials in flies.values():
            valid = [x for x in trials if x is not None]
            if valid:
                fly_means.append(float(np.mean(valid)))
        inventory.append(dict(condition=condition, holder=holder, flies=len(flies),
                              trials=sum(map(len, flies.values())), mean_pct=float(np.mean(fly_means)) if fly_means else None))
    return inventory


def walking_outcome_row(condition, grouped, unit, difference_unit, rng):
    row = dict(condition=condition, n_new=len(grouped["new"]), n_old=len(grouped["old"]))
    for group, values in grouped.items():
        row[f"{group}_mean_{unit}"] = float(np.mean(values)) if values else None
        row[f"{group}_sem_{unit}"] = float(np.std(values, ddof=1)/np.sqrt(len(values))) if len(values)>1 else None
    delta = f"delta_new_minus_old_{difference_unit}"
    ci_low, ci_high = f"ci95_low_{difference_unit}", f"ci95_high_{difference_unit}"
    row.update({delta: None, ci_low: None, ci_high: None}, raw_p=None, holm_p=None, assignments=0, marker="NA")
    if grouped["new"] and grouped["old"]:
        new, old = (np.asarray(grouped[g]) for g in ("new", "old"))
        p, assignments = exact_group_test(new[:, None], old[:, None])
        low, high = bootstrap_mean_difference(new, old, rng)
        row.update({delta: float(new.mean()-old.mean()), ci_low: float(low), ci_high: float(high)},
                   raw_p=float(p[0]), assignments=assignments)
    return row


def holder_walking_proportion_tests(payload):
    """Trial percent = 100 × walking / valid state-1 seconds; average trials per fly."""
    sessions = defaultdict(dict)
    for trial in read_table("holder_walking_time_trials.csv"):
        key = trial["sample"], trial["test"], trial["condition"], trial["holder"]
        number = int(trial["trial"])
        walked, valid = float(trial["walk_s"]), float(trial["valid_s"])
        assert number not in sessions[key] and 0 <= walked <= valid and math.isfinite(valid)
        sessions[key][number] = walked, valid

    catalog = payload["sample-catalog"]["flies"]
    expected = {(catalog[s["id"]], s["test"], s["cond"], s["holder"]): s for s in payload["holder-data"]["sessions"]}
    assert sessions.keys() == expected.keys()
    for key, durations in sessions.items():
        session = expected[key]
        assert set(durations) == set(range(1, session["n"] + 1))
        for column, metric in enumerate(("walkS", "valid")):
            assert math.isclose(sum(v[column] for v in durations.values()), session[metric], abs_tol=1e-8)

    records, inputs = [], []
    rng = np.random.default_rng(1201)
    for condition in CONDITIONS:
        by_fly = defaultdict(list)
        for (sample, test, stimulus, group), durations in sessions.items():
            if matches_stimulus(condition, stimulus):
                by_fly[sample, group].extend(100 * walk / valid for walk, valid in durations.values() if valid > 0)
        grouped = {"new": [], "old": []}
        for (sample, group), percentages in by_fly.items():
            if percentages:
                mean = float(np.mean(percentages))
                grouped[group].append(mean)
                inputs.append(dict(condition=condition, sample=sample, holder=group,
                                   n_trials=len(percentages), mean_walk_pct=mean))
        records.append(walking_outcome_row(condition, grouped, "pct", "pp", rng))
    adjust_holder_tests(records)
    write_table("holder_walking_proportion_inputs.csv", inputs)
    write_table("holder_walking_proportion_tests.csv", records)
    return records, inputs


def positive_effect_test(effects):
    """Exact one-sided sign flip of the fly effects (symmetric zero null)."""
    x = np.asarray(effects)
    signs = np.asarray(list(product([-1,1], repeat=len(x))))
    return float(np.mean((signs*x).mean(axis=1) >= x.mean()-1e-12))


def grating_fit(stimulus, response):
    x, y = np.asarray(stimulus, dtype=float), np.asarray(response, dtype=float)
    finite = np.isfinite(x) & np.isfinite(y)
    x, y = x[finite], y[finite]
    result = dict(pearson_r=None, spearman_rho=None, r2=None)
    if len(x) < 2 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return result

    def average_ranks(values):
        _, indices, counts = np.unique(values, return_inverse=True, return_counts=True)
        return (np.cumsum(counts) - (counts - 1) / 2)[indices]

    slope, intercept = np.linalg.lstsq(np.column_stack((x, np.ones(len(x)))), y, rcond=None)[0]
    residual = y - (slope*x + intercept)
    return dict(pearson_r=float(np.corrcoef(x, y)[0, 1]),
                spearman_rho=float(np.corrcoef(average_ranks(x), average_ranks(y))[0, 1]),
                r2=float(1 - np.dot(residual, residual) / np.sum((y - y.mean())**2)))


def behavior_tests():
    sessions = read_table("sessions.csv")
    activity = {(r["sample"],r["test"]):r["activity"] for r in sessions}
    kinds = {(r["sample"],r["test"]):r["condition"] for r in sessions}
    fixation = read_table("fixation.csv")
    front=[]
    for row in fixation:
        obs,expected,p = map(float,(row["observed_pct"],row["null_mean_pct"],row["p_BH"]))
        front.append(dict(sample=row["sample"],test=row["test"],kind=kinds[row["sample"],row["test"]],
                    observed=obs,expected=expected,effect=obs-expected,raw_p=float(row["p_one_tailed"]),adjusted_p=p,
                    supported=bool(obs>expected and p<.05)))
    readouts = defaultdict(dict)
    for r in read_table("bar_states.csv"):
        if r["condition"]!="light" or r["window"]!="win": continue
        readouts[r["sample"],r["test"],r["trial"]][r["state"]] = r
    r_pairs=[]
    for (fly,test,trial),states in readouts.items():
        if set(states)!={"on","off"}:continue
        on,off = (states[state] for state in ("on","off"))
        if not all(r["walking_R1"] and float(r["valid_s"])>=18 and float(r["valid_s"])*float(r["walking_pct"])/100>=3 for r in (on,off)):continue
        x,y = float(on["walking_R1"]),float(off["walking_R1"])
        u,v = float(on["R1"]),float(off["R1"])
        r_pairs.append(dict(sample=fly,test=test,trial=int(trial),all_r1_on=u,r1_on=x,
                            all_r1_off=v,r1_off=y,all_delta_on_minus_off=u-v,delta_on_minus_off=x-y))
    write_table("light_bar_r1_pairs.csv",r_pairs)
    light=[]
    for fly,test in sorted({(k["sample"],k["test"]) for k in r_pairs}):
        pairs=[k for k in r_pairs if k["sample"]==fly and k["test"]==test]
        x=np.array([k["r1_on"] for k in pairs]);y=np.array([k["r1_off"] for k in pairs])
        u=np.array([k["all_r1_on"] for k in pairs]);v=np.array([k["all_r1_off"] for k in pairs])
        light.append(dict(sample=fly,n_pairs=len(x),n_positive=int((x>y).sum()),on=float(x.mean()),
                          off=float(y.mean()),effect=float((x-y).mean()),all_on=float(u.mean()),
                          all_off=float(v.mean()),all_effect=float((u-v).mean()),all_positive=int((u>v).sum())))
    epochs=read_table("grating_epochs.csv")
    grouped=defaultdict(list)
    for r in epochs:
        assert float(r["motion_valid_s"])>0 and float(r["pre_valid_s"])>0
        grouped[r["sample"],int(r["trial"])].append(r)
    trial_grid=[]
    for (fly,trial),rows in sorted(grouped.items()):
        assert len(rows)==24
        aligned=[];same=0
        for e in rows:
            stim,raw,before=map(float,[e["grating_deg_s"],e["fly_deg_s"],e["pre_deg_s"]])
            assert stim!=0
            same+=raw*stim>0
            delta=np.sign(stim)*(raw-before)
            assert np.isclose(delta,float(e["aligned_delta_deg_s"]))
            aligned.append(delta)
        record = dict(sample=fly,trial=trial,n_epochs=len(rows),same_direction=same,
                      same_direction_pct=100*same/len(rows),aligned_delta_deg_s=float(np.mean(aligned)))
        stimulus = [e["grating_deg_s"] for e in rows]
        for prefix, column in [("raw", "fly_deg_s"), ("delta", "delta_deg_s")]:
            fit = grating_fit(stimulus, [e[column] for e in rows])
            record.update({prefix + "_" + name: value for name, value in fit.items()})
        trial_grid.append(record)
    write_table("grating_by_trial.csv",trial_grid)
    grating=[]
    for fly in sorted({i["sample"] for i in trial_grid}):
        trials=[i for i in trial_grid if i["sample"]==fly]
        n=sum(i["n_epochs"] for i in trials);same=sum(i["same_direction"] for i in trials)
        test=next(r["test"] for r in sessions if r["sample"]==fly and r["condition"]=="grid")
        grating.append(dict(sample=fly,activity=activity[fly,test],n_trials=len(trials),same=same,n=n,
                            pct=100*same/n,pass80=bool(same>=.8*n),aligned=float(np.mean([i["aligned_delta_deg_s"] for i in trials]))))
    summaries=[]
    for name,units,effects in [("light_R1_on_minus_off","R1",[i["effect"] for i in light]),
                               ("grating_aligned_baseline_response","deg/s",[i["aligned"] for i in grating])]:
        summaries.append(dict(outcome=name,unit=units,n_flies=len(effects),positive_flies=sum(e>0 for e in effects),
                              mean_fly_effect=float(np.mean(effects)),raw_p=positive_effect_test(effects),holm_p=None))
    for row,adj in zip(summaries,holm([r["raw_p"] for r in summaries])):row["holm_p"]=adj
    write_table("behavior_group_tests.csv",summaries)
    return dict(fixation=front, light=light, grating=grating, group=summaries)


def p_marker(value):
    return "***" if value < .001 else "**" if value < .01 else "*" if value < .05 else "ns"


def render_holder_figures(records):
    """Draw the current per-fly data, then add the corresponding test results."""
    import re
    from xml.etree import ElementTree
    from xml.sax.saxutils import escape
    from holder_speed_figures import render_speeds

    render_speeds()

    def p_text(value):
        return f"{value:.4f}" if value < .1 else f"{value:.3f}"

    for condition,mode in product(CONDITIONS,MODES):
        file=ROOT/"figures"/"holder"/f"{condition}-{mode}.svg"
        text=file.read_text(encoding="utf8")
        text=re.sub(r"<!--inference-start-->.*?<!--inference-end-->", "", text, flags=re.S)
        svg=ElementTree.fromstring(text)
        labels={e.text:float(e.attrib["x"]) for e in svg.iter("{http://www.w3.org/2000/svg}text")
                if e.text in ("平均","最快 50%","最快 20%")}
        assert len(labels)==3
        view='height="248.4pt" viewBox="0 0 360 248.4"'
        padded='height="283.4pt" viewBox="0 -35 360 283.4"'
        assert view in text or padded in text
        text=text.replace(view,padded,1)
        parts=['<!--inference-start--><g id="holder-inference" font-family="Arial,Microsoft JhengHei,sans-serif" text-anchor="middle">',
               '<rect x="0" y="-35" width="360" height="35" fill="white"/>']
        rows=[r for r in records if r["condition"]==condition and r["window"]==mode]
        if rows[0]["holm_p"] is None:
            parts.append('<text x="180" y="-11" font-size="9" fill="#41514b">舊光柵使用早期追蹤，缺少同尺度個體供速度檢定。</text>')
        else:
            for label,r in zip(("平均","最快 50%","最快 20%"),rows):
                x=labels[label]
                primary=f'Holm {r["marker"]} · p={p_text(r["holm_p"])}'
                secondary=f'原始 {p_marker(r["raw_p"])} · p={p_text(r["raw_p"])}'
                parts += [f'<text x="{x}" y="-22" font-size="8.3" font-weight="bold" fill="#193e35">{escape(primary)}</text>',
                          f'<text x="{x}" y="-10" font-size="7.3" fill="#465855">{escape(secondary)}</text>',
                          f'<path d="M {x-14} -0.5 v -3.5 h 28 v 3.5" fill="none" stroke="#667970" stroke-width=".8"/>']
        parts.append('</g><!--inference-end-->')
        file.write_text(text.replace("</svg>","".join(parts)+"</svg>",1),encoding="utf8")


if __name__=="__main__":
    from holder_matched_activity import matched_activity_tests
    from holder_walking_time_figures import render_all
    payload = holder_data()
    results={"holder":holder_tests(payload),"behavior":behavior_tests(),"walkingTime":holder_walking_time_tests(payload)}
    results["walkingProportion"], results["walkingProportionInputs"] = holder_walking_proportion_tests(payload)
    results["matchedWalking"] = matched_activity_tests()
    results["cohorts"] = cohort_inventory()
    results["historicalGrating"] = read_table("historical_grating_sessions.csv")
    render_holder_figures(results["holder"])
    render_all()
    (ROOT/"assets/quantitative-results.js").write_text("const FEInference="+json.dumps(results,ensure_ascii=False,allow_nan=False,separators=(",",":"))+";\n",encoding="utf8")

