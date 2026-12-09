"""Rebuild Figure 1 upright behavior from local weekly datasets and motion frames."""
import argparse
import csv
import json
import math
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median, stdev

import numpy as np
import pandas as pd

import grid
import traj
from bar import info
from cohort_bars import archived_trials, new_trials, eligible
from cohort_grid import SPEEDS, source_files
from combine import PREVIOUS, decode_csv, pinned_reader


REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / "data"
SIGNED_SPEEDS = sorted([sign * s for sign in (-1, 1) for s in SPEEDS])


def asset(name):
    script = (REPORT / "assets" / (name + "-data.js")).read_text(encoding="utf8")
    return json.loads(script.split("=", 1)[1].strip().removesuffix(";"))


def stats(values):
    values = [v for v in values if v is not None]
    return dict(n=len(values), mean=mean(values) if values else None,
                median=median(values) if values else None,
                sem=stdev(values)/math.sqrt(len(values)) if len(values)>1 else None)


def summarize(rows, fields):
    return {k: stats(r[k] for r in rows) for k in fields}


def scoped(rows, fields, arrays=()):
    result = {}
    for name, group in (("all", rows), ("pass", [r for r in rows if r["activity_pass"]])):
        out = summarize(group, fields)
        for key in arrays:
            per_bin = [stats(col) for col in zip(*(r[key] for r in group))]
            out[key] = {stat: [b[stat] for b in per_bin] for stat in ("n", "mean", "sem")}
        result[name] = out
    return result


def moving_frames(fly, epoch_rows):
    """One index per trial, using the integrated absolute yaw of the actual frames."""
    epochs = defaultdict(list)
    published = {(int(r['trial']), int(r['epoch'])):r for r in epoch_rows}
    indices = []
    for trial, (frame_file, schedule_file) in enumerate(source_files(fly), 1):
        raw = grid.load(frame_file)
        q = grid.state(raw, 1, False, 0)
        t, dt, yaw = q["t"], q["dt"], grid.omega(q)
        move_plan = pd.read_csv(schedule_file).query("kind=='motion'")
        stimulus = move_plan.speed_deg_s * move_plan.direction
        if sorted(stimulus) != sorted(SIGNED_SPEEDS*2):
            raise ValueError(f"Unbalanced grating trial {frame_file}")
        numerator = denominator = 0.
        for e in move_plan.itertuples(index=False):
            cmd = int(e.speed_deg_s * e.direction)
            mask = grid.interval(t, e.t_start_trial_s, e.t_start_trial_s + e.duration_s)
            actual = grid.weighted(yaw, dt, mask)
            row = published[trial, int(e.trial_idx)+1]
            np.testing.assert_allclose([cmd, e.t_start_trial_s, actual],
                                       [float(row[k]) for k in ('grating_deg_s','start_s','fly_deg_s')],
                                       atol=.005)
            epochs[cmd].append(float(row['fly_deg_s']))
            turn = yaw[mask]*dt[mask]
            numerator += float(np.sum(turn)) * np.sign(cmd)
            denominator += float(np.sum(np.abs(turn)))
        indices.append(dict(trial=trial, oi=numerator/denominator if denominator else None,
                            walk_pct=100*float(dt[q["walk"]].sum()/dt.sum())))
    raw = [float(np.mean(epochs[s])) for s in SIGNED_SPEEDS]
    def align(curve):
        return [(curve[SIGNED_SPEEDS.index(s)]-curve[SIGNED_SPEEDS.index(-s)])/2 for s in SPEEDS]
    valid = [x for x in indices if x["oi"] is not None]
    trial_pass = [x for x in valid if x["walk_pct"]>30]
    return dict(signed_raw=list(raw), aligned_raw=align(raw),
                oi=mean(x["oi"] for x in valid) if valid else None, trials=indices,
                oi_active_trials=mean(x["oi"] for x in trial_pass) if trial_pass else None,
                n_active_trials=len(trial_pass))


def light_windows(fly, trials):
    paired = [t for t in trials if eligible(t, "win", "on", "walk")]
    on_r, off_r = (mean(t["win"][state]["Rwalk"] for t in paired) for state in ("on","off"))
    if len(paired) != fly["n_walking_pairs"]:
        raise ValueError(f"Paired-window trial count differs for {fly['sample']}")
    np.testing.assert_allclose([on_r,off_r],[fly["paired_walking_on"],fly["paired_walking_off"]], atol=.00002)
    turns = [abs((t["win"]["off"]["prefWalk"]-t["win"]["on"]["prefWalk"]+180)%360-180)
             for t in paired if all(t["win"][state]["prefWalk"] is not None for state in ("on","off"))]
    return dict(on_r=fly["paired_walking_on"],off_r=fly["paired_walking_off"],n_pairs=len(paired),
                all_on_r=fly["paired_on"],all_off_r=fly["paired_off"],
                delta_on_minus_off=fly["paired_walking_delta"],
                n_angle_pairs=len(turns),mean_abs_shift_deg=mean(turns) if turns else None)


def distribution(sample, archived, recent):
    old = archived["tests"][sample].get("phases")
    bins = old["full-on"] if old else recent[sample]["seconds"]["full-bearing-on"]["angleSeconds"]
    if len(bins) != 36 or sum(bins)<=0:
        raise ValueError(f"Invalid bearing histogram: {sample}")
    return [100*v/sum(bins) for v in bins]


def frontal_windows(fly):
    """First 20 s and full ON front time, using the recorded virtual bar centre."""
    day = fly["date"].replace("-", "")
    folder = REPORT.parent / "data/one dimensional experiment" / day / ("one_d_test_" + fly["test"])
    origin = traj.origin_deg(folder)
    metadata = (folder / "README.txt").read_text(encoding="utf-8-sig")
    is_random = fly["condition"] == "random"
    if (origin != 0 or info(metadata, "BAR_COUNT") != "1"
            or (info(metadata, "RANDOM_INITIAL_BAR_ANGLE") == "True") != is_random
            or "1 experiment=60" not in metadata):
        raise ValueError(f"Unexpected protocol for {folder}")
    trials = []
    for path in sorted(folder.glob(day + "_trial_[0-9][0-9].csv")):
        raw = traj.load(path)
        initial = float(raw.initial_bar_angle_deg.iloc[0])
        if not np.allclose(raw.initial_bar_angle_deg, initial) or (not is_random and initial != 0):
            raise ValueError(f"Inconsistent initial bearing in {path}")
        q = traj.state(raw, 1, False, origin)
        onset = float(raw.time_s[raw.state == 1].iloc[0])
        row = dict(trial=int(path.stem[-2:]), start_deg=initial)
        # The first tracked state-1 sample defines onset. Omit invalid frame intervals.
        for name, w in (("first20", traj.clip_weights(q["t"], q["dt"], onset, onset + 20)),
                        ("full60", q["dt"])):
            # Virtual yaw-only stimulus, before quantization to display columns.
            # The original z_az_deg already contains the randomized offset.
            row[name] = dict(valid_s=float(w.sum()),
                             front_s=float(w[np.abs(q["bar_raw"]) < 10].sum()),
                             smoothed_front_s=float(w[np.abs(q["bar"]) < 10].sum()))
        trials.append(row)
    if len(trials) != fly["n_trials"]:
        raise ValueError(f"Raw recordings and cohort disagree for {folder}")
    result = dict(starts_deg=[r["start_deg"] for r in trials])
    for window in ("first20", "full60"):
        valid = sum(r[window]["valid_s"] for r in trials)
        front = sum(r[window]["front_s"] for r in trials)
        smooth = sum(r[window]["smoothed_front_s"] for r in trials)
        pct = [100*r[window]["front_s"]/r[window]["valid_s"] for r in trials if r[window]["valid_s"]>0]
        result[window] = dict(n_trials=len(pct), valid_s=valid, front_s=front,
                              pooled_pct=100*front/valid, mean_trial_pct=mean(pct),
                              smoothed_pooled_pct=100*smooth/valid)
    return result


def build(repository, refresh_date=None):
    combined = json.loads((DATA/"combined.json").read_text(encoding="utf8"))
    gratings = {r["sample"]:r for r in asset("cohort-grid")}
    bars = {r["sample"]:r for r in asset("cohort-bars")}
    archived, recent = asset("cohort-bar-heat"), asset("bar-angle")
    bar_trials = archived_trials(repository)
    bar_trials.update(new_trials())
    old_epochs = decode_csv(pinned_reader(repository)(f"{PREVIOUS}/grating_epochs.csv"))
    with (DATA/"grating_epochs.csv").open(encoding="utf-8-sig", newline="") as fh:
        all_epochs = old_epochs + list(csv.DictReader(fh))
    grid_flies = [f for f in combined["flies"] if f["condition"]=="grid"]
    bar_flies = [f for f in combined["flies"] if f["condition"]!="grid"]
    saved = {}
    if refresh_date:
        if refresh_date not in {f['date'] for f in combined['flies']}:
            raise ValueError(f'No formal recordings on {refresh_date}')
        previous = json.loads((DATA/'fig1_behavior.json').read_text(encoding='utf8'))
        saved = {r['sample']: r for key in ('grating','light','dark') for r in previous[key]['flies']}
    motion, front10 = {}, {}
    motion_fields = ('signed_raw','aligned_raw','oi',
                     'trials','oi_active_trials','n_active_trials')
    if refresh_date:
        for f in combined['flies']:
            if f['date'] == refresh_date:
                continue
            old = saved.get(f['sample'], {})
            if any(old.get(k) != f[k] for k in ('test','date','condition','n_trials')):
                raise ValueError(f"Missing matching frame summaries for {f['sample']}; rebuild without --date")
            if f['condition'] == 'grid':
                motion[f['sample']] = {k: old[k] for k in motion_fields}
            else:
                front10[f['sample']] = old['front10']
    with ProcessPoolExecutor(max_workers=min(4, len(grid_flies))) as pool:
        jobs = {f["sample"]:pool.submit(moving_frames,f,[r for r in all_epochs if r["sample"]==f["sample"]])
                for f in grid_flies if f['sample'] not in motion}
        angle_jobs = {f["sample"]:pool.submit(frontal_windows,f) for f in bar_flies if f['sample'] not in front10}
        motion.update((sample,job.result()) for sample,job in jobs.items())
        front10.update((sample,job.result()) for sample,job in angle_jobs.items())
    with (DATA/"fixation_recent_trials.csv").open(encoding="utf-8-sig", newline="") as fh:
        dark_trials = defaultdict(list)
        for r in csv.DictReader(fh):
            dark_trials[r["sample"]].append(r)

    speed = {r["sample"]:r for r in asset("cohort-speed")}
    flies, grid_data, light, dark = [], [], [], []
    for fly in combined["flies"]:
        sample = fly["sample"]
        if fly["independent_id"]!=sample:
            raise ValueError(f"Revisit biological replication for {sample}")
        meta = {k:fly[k] for k in ("sample","test","date","operator","activity_pass","condition","n_trials")}
        motor = speed[sample]
        if motor["sample"]!=sample or motor["condition"]!=fly["condition"] or motor["trials"]!=fly["n_trials"]:
            raise ValueError(f"Speed data mismatch: {sample}")
        flies.append(dict(**meta, median_walking_pct=fly["median_walking_pct"],
                          walk_mm_s=motor["speeds"]["walk_mm_s"][0], walk_s=motor["walk_s"],
                          valid_s=motor["valid_s"],walk_time_pct=100*motor["walk_s"]/motor["valid_s"]))
        if fly["condition"] != "grid":
            hist = distribution(sample,archived,recent)
            angle = front10[sample]
            np.testing.assert_allclose(sum(hist[17:19]),angle["full60"]["smoothed_pooled_pct"],atol=.005)
            full_r = bars[sample]["phases"]["full_on"]
            bar_metrics = dict(front10=angle, full_on_trial_r=full_r["all"]["mean"],
                               full_on_trial_walk_r=full_r["walk"]["mean"],
                               full_on_trial_walk_n=full_r["walk"]["n"],
                               full_on_pooled_r=full_r["all"]["pooled"],
                               full_on_pooled_walk_r=full_r["walk"]["pooled"])
        if fly["condition"]=="grid":
            g = gratings[sample]
            np.testing.assert_allclose(motion[sample]['aligned_raw'],g['speeds'],atol=.00005)
            grid_data.append(dict(**meta, n_epochs=fly["n_epochs"],raw_same_pct=fly["raw_same_pct"],
                                  raw_r=g["raw"]["r"], aligned_raw_deg_s=fly["aligned_raw_deg_s"], **motion[sample]))
        elif fly["condition"]=="light":
            light.append(dict(**meta, **bar_metrics, **light_windows(fly,bar_trials[sample,fly["test"]])))
        else:
            walk_trials = [t for t in dark_trials[sample] if t["walk_front_pct"] and float(t["walk_s"])>=5]
            item = dict(**meta,**bar_metrics,front_pct=fly["front_pct"],shuffle_front_pct=fly["shuffle_front_pct"],
                        excess_pp=fly["front_excess_pp"],p=fly["front_raw_p"],bh=fly["front_bh_p"],
                        walk_front_pct=mean(float(t["walk_front_pct"]) for t in walk_trials) if walk_trials else None,
                        n_walking_trials=len(walk_trials), bearing_pct=hist,
                        pooled_front_pct=sum(hist[15:21]), pooled_back_pct=sum(hist[:3]+hist[-3:]))
            if fly["condition"]=="random":
                orient = bars[sample]["randomStart"]
                item.update(start_abs_deg=orient["startAbs"],late_abs_deg=orient["lateAbs"],n_start_pairs=orient["n"])
            dark.append(item)
    counts = {k:dict(n_flies=len(group),n_trials=sum(r["n_trials"] for r in group)) for k,group in
              (("all",flies),("pass",[r for r in flies if r["activity_pass"]]))}
    dark_summary = {}
    for cond in ("dark","random"):
        fields=["front_pct","shuffle_front_pct","excess_pp","walk_front_pct","pooled_front_pct","pooled_back_pct"]
        if cond=="random":
            fields += ["start_abs_deg","late_abs_deg"]
        dark_summary[cond]=scoped([r for r in dark if r["condition"]==cond],fields,["bearing_pct"])
    return dict(counts=counts,flies=flies,motor=scoped(flies,["median_walking_pct","walk_mm_s","walk_time_pct"]),
                grating=dict(speed_deg_s=list(SPEEDS),signed_speed_deg_s=SIGNED_SPEEDS,
                             flies=grid_data,summary=scoped(grid_data,
                             ["oi","oi_active_trials","raw_same_pct","aligned_raw_deg_s"],
                             ["signed_raw","aligned_raw"])),
                light=dict(flies=light,summary=scoped(light,["on_r","off_r","mean_abs_shift_deg","delta_on_minus_off"])),
                dark=dict(flies=dark,bin_centres_deg=list(range(-175,180,10)),summary=dark_summary),
                prespecified_tests=combined["tests"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-repo",type=Path)
    parser.add_argument("--date", help="Refresh frames for YYYY-MM-DD and reuse other dates' checked frame summaries.")
    args=parser.parse_args()
    result=build(args.prior_repo,args.date)
    (DATA/"fig1_behavior.json").write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,
                                                      separators=(",",":"))+"\n",encoding="utf8")
