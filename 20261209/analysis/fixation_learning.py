"""Estimate repeated-trial changes for the 30 November–3 December dark-bar cohort."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from scipy.special import betaincinv


REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / "data"
REPORT_DATES = ("2026-11-30", "2026-12-03")
CONDITION_KEYS = {"dark": "fixed", "random": "random_start"}
CONDITIONS = {"fixed": "固定起始暗條", "random_start": "隨機起始暗條"}
METRICS = {"front": "全部有效時間的前方停留", "walk": "有效行走時的前方停留",
           "excess": "前方停留減同起點打亂平均"}


def number(row, key):
    v = row.get(key)
    if v is None or str(v).strip().lower() in ("", "nan", "na", "none", "null"):
        return None
    v = float(v)
    if not math.isfinite(v):
        raise ValueError(f"Invalid value for {key}: {v}")
    return v


def mean_present(seq):
    values = [v for v in seq if v is not None]
    return mean(values) if values else None


def rank(seq):
    ranks = defaultdict(list)
    for i, v in enumerate(sorted(seq)):
        ranks[v].append(i + 1)
    return [mean(ranks[v]) for v in seq]


def slopes(points):
    """Change across the full planned sequence, with no compression over missing trials."""
    xs, ys = zip(*points)
    mx, my = mean(xs), mean(ys)
    slope = sum((x-mx)*(y-my) for x,y in points) / sum((x-mx)**2 for x in xs)
    rx, ry = rank(xs), rank(ys)
    ax, ay = mean(rx), mean(ry)
    denom = (sum((x-ax)**2 for x in rx)*sum((y-ay)**2 for y in ry))**0.5
    rho = sum((x-ax)*(y-ay) for x,y in zip(rx,ry))/denom if denom else None
    return slope, rho


def estimate(trials, key):
    n = len(trials)
    if n < 3:
        return None
    k = max(1, n//3)
    def part(rows):
        present = [t[key] for t in rows if t[key] is not None]
        return len(present), (mean(present) if len(present)*2 >= len(rows) else None)
    n_early, early = part(trials[:k])
    n_late, late = part(trials[-k:])
    _, mid = part(trials[k:-k])
    points = [(t["x"], t[key]) for t in trials if t[key] is not None]
    if early is None or late is None or len(points) < 3:
        return None
    slope, rho = slopes(points)
    return dict(n_early=n_early,n_late=n_late,n_valid=len(points),early=early,mid=mid,late=late,
                delta=late-early,slope=slope,rho=rho)


def get_sessions():
    # Use the same formal animals and activity screen as the four-day report.
    roster = json.loads((DATA/"combined.json").read_text(encoding="utf-8-sig"))["flies"]
    formal = {(f["date"], f["test"]): f for f in roster if f["condition"] in CONDITION_KEYS
              and REPORT_DATES[0] <= f["date"] <= REPORT_DATES[1]}
    sessions = defaultdict(list)
    with (DATA/"fixation_recent_trials.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = (row["date"], row["test"])
            if key not in formal:
                continue
            fly = formal[key]
            if (row["sample"], row["fly_id"], row["condition"]) != (
                fly["sample"], fly["independent_id"], CONDITION_KEYS[fly["condition"]]
            ):
                raise ValueError(f"Trial identity does not match the four-day report: {key}")
            sessions[key].append(row)
    if set(sessions) != set(formal):
        raise ValueError(f"Missing dark-bar sessions from four-day report: {set(formal) - set(sessions)}")
    result=[]
    for key, records in sorted(sessions.items()):
        fly = formal[key]
        head = records[0]
        identity = head["session_id"]
        lookup = {int(r["trial"]):r for r in records}
        if len(lookup)!=len(records) or min(lookup)<1:
            raise ValueError(f"Ambiguous trial number in {identity}")
        planned = int(fly["n_trials"])
        if planned < max(lookup):
            raise ValueError(f"Trial number exceeds planned duration: {identity}")
        trials=[]
        for i in range(1,planned+1):
            r=lookup.get(i,{})
            valid, walking = number(r,"valid_s"), number(r,"walk_s")
            nominal = number(head,"nominal_s")
            if nominal is None or nominal<=0:
                raise ValueError(f"Missing stimulus duration in {identity}")
            track_ok = valid is not None and valid >= .9*nominal
            raw_front = number(r,"front_pct")
            front = raw_front if track_ok else None
            walk = number(r,"walk_front_pct") if track_ok and walking is not None and walking>=5 else None
            expected, start = number(r,"shuffle_front_pct"), number(r,"start_angle_deg")
            walk_pct = 100*walking/valid if valid and walking is not None else None
            for v in (front,walk,expected,walk_pct):
                if v is not None and not -1e-7 <= v <= 100.0000001:
                    raise ValueError(f"Percentage outside its domain in {identity}, trial {i}: {v}")
            trials.append(dict(trial=i,x=(i-1)/(planned-1) if planned>1 else 0,
                               valid_s=valid,walk_s=walking,track_ok=track_ok,front_recorded=raw_front,
                               front=front,walk=walk,excess=front-expected if front is not None and expected is not None else None,
                               walk_pct=walk_pct if track_ok else None,
                               start_abs=abs((start+180)%360-180) if track_ok and start is not None else None))
        # The original session activity screen used all trials with valid tracking.
        median_walk = [100*t["walk_s"]/t["valid_s"] for t in trials if t["valid_s"] and t["walk_s"] is not None]
        result.append(dict(id=identity,fly=head["fly_id"],sample=head.get("sample") or head["fly_id"],
                           operator=head.get("operator",""),
                           test=head.get("test",""),date=head.get("date",""),cohort=head["cohort"],
                           condition=head["condition"],activity_pass=fly["activity_pass"],
                           direction_eligible=True,quality_note="",
                           nominal_s=number(head,"nominal_s"),n_trials=planned,
                           median_walk=median(median_walk) if median_walk else None,trials=trials,
                           estimates={key:estimate(trials,key) for key in [*METRICS,"start_abs","walk_pct"]}))
    return result


def exact_sign_ci(up, down):
    """Two-sided conditional sign test and exact interval for Pr(up | non-tie)."""
    n=up+down
    if not n:
        return None,None
    tail=sum(math.comb(n,i) for i in range(min(up,down)+1))/2**n
    lo=0. if up==0 else float(betaincinv(up,down+1,.025))
    hi=1. if down==0 else float(betaincinv(up+1,down,.975))
    return min(1.,2*tail),[100*lo,100*hi]


def median_interval(values):
    ordered=sorted(values)
    n=len(values)
    count=0
    for k in range(1,(n+1)//2+1):
        tail=sum(math.comb(n,i) for i in range(k))/2**n
        if 2*tail>.05:
            break
        count=k
    return [ordered[count-1],ordered[-count]] if count else None


def summarize(selected, cohort, condition, scope, metric):
    paired=defaultdict(list)
    for session in selected:
        e=session["estimates"][metric]
        if e is not None:
            paired[session["fly"]].append((session,e))
    flies=[]
    for identity,records in sorted(paired.items()):
        svalues=[v for s,v in records]
        vals={k:mean_present(v[k] for v in svalues) for k in ("early","mid","late","delta","slope","rho")}
        flies.append(dict(fly=identity,n_sessions=len(records),sessions=[s["id"] for s,_ in records],**vals))
    vals=[f["delta"] for f in flies]
    up=sum(v>1e-8 for v in vals)
    down=sum(v< -1e-8 for v in vals)
    p,interval=exact_sign_ci(up,down)
    slope_up=sum(f["slope"]>1e-8 for f in flies)
    slope_down=sum(f["slope"]< -1e-8 for f in flies)
    slope_p,_=exact_sign_ci(slope_up,slope_down)
    def avg(k):
        return mean_present(f[k] for f in flies)
    return dict(cohort=cohort,condition=condition,scope=scope,metric=metric,
                available_sessions=len(selected),available_flies=len({s["fly"] for s in selected}),
                n_flies=len(flies),n_sessions=sum(len(r) for r in paired.values()),
                n_up=up,n_down=down,n_tie=len(vals)-up-down,
                early=avg("early"),mid=avg("mid"),late=avg("late"),
                n_mid=sum(f["mid"] is not None for f in flies),
                mean_delta=avg("delta"),median_delta=median(vals) if vals else None,
                mean_slope=avg("slope"),mean_rho=avg("rho"),n_slope_up=slope_up,n_slope_down=slope_down,slope_p=slope_p,
                n_step_up=sum(f["mid"] is not None and f["early"]<f["mid"]<f["late"] for f in flies),
                median_ci=median_interval(vals),positive_fraction_ci=interval,p=p,holm_p=None,
                fly_effects=flies)


def holm(groups):
    family=sorted((g for g in groups if g["scope"]=="all"
                   and g["metric"]=="front" and g["condition"] in ("fixed","random_start") and g["p"] is not None),
                  key=lambda g:g["p"])
    bound=0.
    for i,g in enumerate(family):
        bound=max(bound,g["p"]*(len(family)-i))
        g["holm_p"]=min(1.,bound)


def compact(obj):
    if isinstance(obj,list):
        return [compact(v) for v in obj]
    if isinstance(obj,dict):
        return {k:compact(v) for k,v in obj.items()}
    if isinstance(obj,float):
        return round(obj,6)
    return obj


def main():
    sessions=get_sessions()
    groups=[]
    for condition in CONDITIONS:
        matches=[s for s in sessions if s["condition"]==condition]
        for scope in ("all","pass"):
            subset = matches if scope=="all" else [s for s in matches if s["activity_pass"]]
            for metric in METRICS:
                groups.append(summarize(subset,"recent_60s",condition,scope,metric))
    holm(groups)
    def options(d):
        return [{"id":k,"label":v} for k,v in d.items()]
    payload=dict(cohorts=options({"recent_60s":"11/30–12/03 · 60 秒暗條"}),conditions=options(CONDITIONS),metrics=options(METRICS),
                 sessions=sessions,groups=groups)
    dest=REPORT/"assets/fixation-learning-data.js"
    dest.write_text("window.FEFixationLearning="+json.dumps(compact(payload),allow_nan=False,
                    ensure_ascii=False,separators=(",",":"))+";\n",encoding="utf8")
    flat=[]
    for s in sessions:
        for metric in METRICS:
            e=s["estimates"][metric]
            flat.append({**{k:s[k] for k in ("id","fly","sample","test","date","operator","cohort","condition","activity_pass",
                         "direction_eligible","quality_note","nominal_s","n_trials")},"metric":metric,
                         **{k:e[k] if e else None for k in ("n_valid","n_early","n_late","early","mid","late","delta","slope","rho")}})
    with (DATA/"fixation_learning_by_test.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    for g in groups:
        if g["scope"]=="all" and g["metric"]=="front":
            print(g["condition"],g["n_flies"],g["n_up"],g["mean_delta"],g["p"],g["holm_p"])


if __name__=="__main__":
    main()
