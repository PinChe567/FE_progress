"""Build the weekly single-bar tables, preserving the original per-day test families."""
from concurrent.futures import ProcessPoolExecutor
from csv import DictReader, DictWriter
from pathlib import Path
import argparse
from datetime import date as calendar_date
import re
import sys

import numpy as np


REPORT = Path(__file__).resolve().parents[1]
WORKSPACE = REPORT.parent
DATE = "20261202"
REPORT_DATES = (DATE, "20261203", "20261208")
DEC03_OPERATORS = {"01": "曾學弟", "02": "蔡學弟", "03": "蔡學弟"}


def sample_code(date, metadata, test):
    if date == "20261203":
        if test not in DEC03_OPERATORS:
            raise ValueError(f"Unmapped 12/03 test: {test}")
        prefix = "D"
    elif date == DATE:
        prefix = "C"
    elif date == "20261208":
        prefix = "F"
    else:
        raise ValueError(f"No sample mapping for {date}")
    return f"{prefix}{int(info(metadata,'Sample ID / number')):02d}"


def circular(angle, weights):
    total = weights.sum()
    if total <= 0:
        return None, None
    vector = np.dot(weights, np.exp(1j * np.deg2rad(angle))) / total
    return float(abs(vector)), float(np.angle(vector, deg=True)) if abs(vector) > 1e-12 else None


def session_identity(date, metadata, test):
    operator = DEC03_OPERATORS[test] if date == "20261203" else info(metadata, "Operator")
    return dict(date=calendar_date.fromisoformat(date).isoformat(),
                operator="" if operator == "(not recorded)" else operator,
                source_sample_id=info(metadata, "Sample ID / number"),
                independent_id=sample_code(date, metadata, test))


def phase(q, weights, minimum_walk):
    valid = float(weights.sum())
    walking = weights * q["walk"]
    walked = float(walking.sum())
    r, angle = circular(q["bar"], weights)
    rw, aw = circular(q["bar"], walking)
    eligible = walked >= minimum_walk
    return dict(valid_s=valid, walking_s=walked, walking_pct=100*walked/valid if valid else None,
                bearing_deg=angle, R1=r, walking_R1=rw if eligible else None,
                walking_bearing_deg=aw if eligible else None, walking_R1_before_min_duration=rw,
                walking_phase_eligible=int(eligible),
                front_pct=100*weights[np.abs(q["bar"]) < 30].sum()/valid if valid else None,
                mean_abs_bearing_deg=np.dot(weights, np.abs(q["bar"]))/valid if valid else None)


def speed_metrics(values, weights):
    if not weights.size or weights.sum() <= 0:
        return None, None, None
    order = np.argsort(-values)
    values, weights = values[order], weights[order]
    total = weights.sum()
    starts = np.r_[0.0, np.cumsum(weights[:-1])]
    result = [float(np.average(values, weights=weights))]
    for fraction in (.5, .2):
        duration = total * fraction
        result.append(float(np.dot(values, np.clip(duration-starts, 0, weights)) / duration))
    return result


def trajectory(raw, q, stage, edge, common, previous_xy):
    # Each point ends a one-second bin in world coordinates. Keep track breaks explicit.
    idx = np.searchsorted(raw.time_s.to_numpy(), q["t"])
    heading = np.deg2rad(raw.z_az_deg.to_numpy()[idx])
    dx, dy = raw.x_mm.to_numpy()[idx], raw.y_mm.to_numpy()[idx]
    x = previous_xy[0] + np.cumsum(dx * np.cos(heading) - dy * np.sin(heading))
    y = previous_xy[1] + np.cumsum(dx * np.sin(heading) + dy * np.cos(heading))
    output = []
    bins = np.floor(q["t"] - edge).astype(int)
    length = 60 if stage == "on" else 20
    for b in range(length):
        indices = np.flatnonzero(bins == b)
        if not len(indices):
            continue
        for seg in np.unique(q["seg"][indices]):
            take = indices[q["seg"][indices] == seg]
            w = q["dt"][take]
            walk = w * q["walk"][take]
            r, angle = circular(q["bar"][take], w)
            rw, angle_walk = circular(q["bar"][take], walk)
            output.append(dict(**common, state=stage, segment=int(seg), relative_s=b+.5+(0 if stage=="on" else 60),
                               bearing_deg=angle, walking_bearing_deg=angle_walk, R1=r, walking_R1=rw,
                               valid_s=w.sum(), walking_s=walk.sum(), walking_pct=100*walk.sum()/w.sum(),
                               x_mm=x[take[-1]], y_mm=y[take[-1]]))
    # Timestamps omitted by tracking quality masks produce breaks, not interpolated motion.
    return output, (x[-1],y[-1])


def analyze_trial(job):
    root, sample, test, condition, trial, path = job
    sys.path[:0] = [str(root / "AI Outputs/code/core"), str(root / "AI Outputs/code/quality")]
    import traj
    from check import omega
    from bar_shuffle import shuffle_front
    raw = traj.load(path)
    # The recorded heading already includes the randomized initial offset.
    # build() checks the arena origin (in_x=60, in_y=0) against each session README.
    states = raw.state.to_numpy()
    start = float(raw.time_s.to_numpy()[np.flatnonzero(states == 1)[0]])
    off = float(raw.time_s.to_numpy()[np.flatnonzero(states == 2)[0]])
    common = dict(sample=sample, test=test, trial=trial, condition=condition)
    rows, trace, xy = [], [], (0.,0.)
    for stage, number in (("on",1),("off",2)):
        q = traj.state(raw, number, False, 0.)
        full = phase(q, q["dt"], 5.)
        left = off-20 if stage=="on" else off
        win = phase(q, traj.clip_weights(q["t"],q["dt"],left,left+20), 3.)
        if win["valid_s"] < 18:
            win.update(walking_R1=None, walking_bearing_deg=None, walking_phase_eligible=0)
        rows.extend((dict(**common, window="full", state=stage, **full),
                     dict(**common, window="win", state=stage, **win)))
        points, xy = trajectory(raw,q,stage,start if stage=="on" else off,common,xy)
        trace.extend(points)
        if stage=="on":
            w = q["dt"]
            yaw = abs(omega(q))
            turn = traj.bouts(yaw>20, w, q["seg"], .1)
            summary = dict(**common, valid_s=w.sum(), walk_s=full["walking_s"], turn_s=w[turn].sum(),
                           walking_pct=full["walking_pct"], start_angle_deg=float(raw.initial_bar_angle_deg.iloc[0]),
                           R1=full["R1"], walking_R1=full["walking_R1"], front_pct=full["front_pct"],
                           late_bearing_deg=win["bearing_deg"])
            for name, values, weights in (
                    ("walk_mm_s",q["vf"][q["walk"]],w[q["walk"]]), ("turn_deg_s",yaw[turn],w[turn]),
                    ("all_turn_deg_s",yaw,w), ("translation_mm_s",q["speed"],w)):
                for key, v in zip(("mean","top50","top20"),speed_metrics(values,weights)):
                    summary[name+"_"+key] = v
            date = int(path.name.split("_", 1)[0])
            null = shuffle_front(q, date*10000 + int(test)*100 + trial)
    windows = [r for r in rows if r["window"] == "win"]
    pair = all(r["valid_s"] >= 18 for r in windows)
    both = pair and all(r["walking_s"] >= 3 for r in windows)
    for row in rows:
        row["walking_pair_eligible"] = int(both) if row["window"]=="win" else None
    summary.update(paired=int(pair), walking_pair=int(both))
    return summary, rows, trace, null


def nice_mean(values):
    return float(np.mean(values)) if values else None


def trial_aggregation(rows, walking):
    radius = "walking_R1" if walking else "R1"
    angle = "walking_bearing_deg" if walking else "bearing_deg"
    weight = "walking_s" if walking else "valid_s"
    use = [r for r in rows if r[radius] is not None]
    if not use:
        return 0,None,None,None,None
    radii=np.array([r[radius] for r in use])
    vectors=radii*np.exp(1j*np.deg2rad([r[angle] or 0 for r in use]))
    pooled=np.average(vectors,weights=[r[weight] for r in use])
    return len(use),float(radii.mean()), float(abs(vectors.mean())),float(abs(pooled)),float(np.angle(pooled,deg=True)) if abs(pooled)>1e-12 else None


def bh(values):
    values=np.asarray(values)
    order=np.argsort(values)
    ranked=values[order]*len(values)/np.arange(1,len(values)+1)
    result=np.empty_like(values)
    result[order]=np.minimum(1,np.minimum.accumulate(ranked[::-1])[::-1])
    return result


def info(text, field):
    return re.search(r"^"+re.escape(field)+r":\s*([^\r\n]+)",text,re.M).group(1).strip()


def write(name, records, report=REPORT):
    (report/"data").mkdir(parents=True,exist_ok=True)
    with (report/"data"/name).open("w",encoding="utf-8-sig",newline="") as stream:
        writer=DictWriter(stream,fieldnames=records[0]);writer.writeheader()
        for row in records:
            writer.writerow({k:format(v,".10g") if isinstance(v,(float,np.floating)) else v for k,v in row.items()})


def analyze_day(root, workers, date):
    directory=root/"data"/"one dimensional experiment"/date
    summaries=[];fixation=[];all_trials=[];all_states=[];all_points=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for folder in sorted(directory.glob("one_d_test_*")):
            meta=(folder/"README.txt").read_text(encoding="utf-8-sig")
            test=folder.name.rsplit("_",1)[1]
            sample=sample_code(date,meta,test)
            condition="random" if info(meta,"RANDOM_INITIAL_BAR_ANGLE")=="True" else ("dark" if info(meta,"INVERT_BAR")=="True" else "light")
            if info(meta,"in_x")!="60" or info(meta,"in_y")!="0" or info(meta,"BAR_COUNT")!="1":
                raise ValueError(f"Unexpected bar geometry in {folder}")
            paths=sorted(folder.glob(f"{date}_trial_[0-9][0-9].csv"))
            if [int(p.stem[-2:]) for p in paths] != list(range(1, int(info(meta,"Planned trials"))+1)):
                raise ValueError(f"Recorded trials do not match the plan in {folder}")
            trials=[];states=[];draws=[]
            for trial,rows,pts,null in pool.map(analyze_trial,[(root,sample,test,condition,int(p.stem[-2:]),p) for p in paths]):
                trials.append(trial);states.extend(rows);all_points.extend(pts);draws.append(null)
            all_trials.extend(trials);all_states.extend(states)
            all_on=[r for r in states if r["state"]=="on" and r["window"]=="full"]
            null=100*np.mean(draws,axis=0)
            front=np.mean([r["front_pct"] for r in trials])
            raw_p=(1+np.count_nonzero(null>=front))/(1+len(null))
            n,r,e,p,angle=trial_aggregation(all_on,False)
            nw,rw,ew,pw,aw=trial_aggregation(all_on,True)
            med=float(np.median([r["walking_pct"] for r in trials]))
            s=dict(sample=sample,test=test,condition=condition,n_trials=len(trials),median_walking_pct=med,
                   activity="pass" if med>=30 else "edge" if med>=20 else "low",
                   mean_walking_pct=np.mean([r["walking_pct"] for r in trials]),mean_walk_s=np.mean([r["walk_s"] for r in trials]),
                   n_R1=n,mean_trial_R1=r,equal_vector_R1=e,pooled_R1=p,pooled_bearing_deg=angle,
                   n_walking_R1=nw,mean_trial_walking_R1=rw,equal_vector_walking_R1=ew,pooled_walking_R1=pw,pooled_walking_bearing_deg=aw,
                   paired_n=sum(t["paired"] for t in trials),walking_pair_n=sum(t["walking_pair"] for t in trials))
            for stage in ["on","off"]:
                valid_trials={t["trial"] for t in trials if t["paired"]}
                tracked=[x for x in states if x["window"]=="win" and x["state"]==stage and x["trial"] in valid_trials]
                s["paired_tracking_R1_"+stage]=nice_mean([x["R1"] for x in tracked])
                wins=[x for x in states if x["window"]=="win" and x["state"]==stage and x["walking_pair_eligible"]]
                # Like the prior report, show both R measures for the SAME walking-eligible trial pairs.
                s["paired_R1_"+stage]=nice_mean([x["R1"] for x in wins])
                s["paired_walking_R1_"+stage]=nice_mean([x["walking_R1"] for x in wins])
                s["paired_walking_pct_"+stage]=nice_mean([x["walking_pct"] for x in wins])
            s.update(front_pct=front,shuffle_front_pct=null.mean(),front_p=raw_p,
                     wing=info(meta,"Wing condition"),starved_h=float(info(meta,"Starvation duration").split()[0]))
            s.update(session_identity(date, meta, test))
            summaries.append(s)
            lo,hi=np.percentile(null,[2.5,97.5])
            fixation.append(dict(sample=sample,test=test,trials=len(trials),observed_pct=front,null_mean_pct=null.mean(),
                                 null_low_pct=lo,null_high_pct=hi,p_one_tailed=raw_p,R1=r,walking_R1=rw,walking_R1_n_trials=nw))
            print(f"{sample} test {test}: {len(trials)} trials, {s['walking_pair_n']} walking pairs, median walk {med:.2f}%",flush=True)
    for f,s,q in zip(fixation,summaries,bh([x["p_one_tailed"] for x in fixation])):
        f["p_BH"]=q;s["front_p_BH"]=q
    return {"bar_trials.csv":all_trials, "bar_states.csv":all_states, "bar_sessions.csv":summaries,
            "bar_fixation.csv":fixation, "bar_trajectory.csv":all_points}


def build(root, workers, report=REPORT, day=None):
    combined = {}
    for date in ([day] if day else REPORT_DATES):
        for filename, rows in analyze_day(root, workers, date).items():
            combined.setdefault(filename, []).extend(rows)
    for filename, rows in combined.items():
        if day:
            with (report/"data"/filename).open(encoding="utf-8-sig",newline="") as source:
                rows = [r for r in DictReader(source) if r['sample'] not in {s['sample'] for s in combined['bar_sessions.csv']}] + rows
        write(filename, rows, report)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fe-root",type=Path,default=WORKSPACE)
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--date",choices=REPORT_DATES)
    args=parser.parse_args()
    build(args.fe_root.resolve(),args.workers,day=args.date)
