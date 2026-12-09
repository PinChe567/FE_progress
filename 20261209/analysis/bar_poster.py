"""Rebuild single-bar ON/OFF panels from the original tracking intervals."""
import argparse
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from bar import REPORT, WORKSPACE, circular
from bar_view import rows as csv_rows


# Order in each packed 2-second cell, after the trial and time are supplied by their indices.
FIELDS = ["valid_s", "walking_s", "walking_pct", "R1", "walking_R1", "abs_yaw_deg_s",
          "turn_pct", "turn_speed_deg_s"]


def record(q, weight, yaw, turning):
    valid = float(weight.sum())
    walking = weight * q["walk"]
    walked = float(walking.sum())
    turn_weight = weight * turning
    turn_s = float(turn_weight.sum())
    return [valid, walked, 100*walked/valid if valid else None,
            circular(q["bar"], weight)[0] if valid >= 1.8 else None,
            circular(q["bar"], walking)[0] if valid >= 1.8 and walked else None,
            np.dot(abs(yaw), weight)/valid if valid else None,
            100*turn_s/valid if valid else None,
            np.dot(abs(yaw), turn_weight)/turn_s if turn_s else None]


def analyze(job):
    project, path, fly, trial = job
    sys.path[:0] = [str(project / "AI Outputs/code/core"), str(project / "AI Outputs/code/quality")]
    import traj
    from check import omega
    raw = traj.load(path)
    off = float(raw.loc[raw.state == 2, "time_s"].iloc[0])
    cells, paired = [], {}
    details = dict(trial=trial)
    for stage, code, left in (("on", 1, -20), ("off", 2, 0)):
        q = traj.state(raw, code, False, 0.)
        w = q["dt"]
        yaw = omega(q)
        turning = traj.bouts(abs(yaw) > 20, w, q["seg"], .1)
        for start in range(left, left+20, 2):
            weight = traj.clip_weights(q["t"], w, off+start, off+start+2)
            cells.append(record(q, weight, yaw, turning))
        window = traj.clip_weights(q["t"], w, off+left, off+left+20)
        paired[stage] = record(q, window, yaw, turning)
        if stage == "on":
            net = float(traj.wrap(np.diff(q["hs"])).sum())
            elapsed = float(np.ptp(q["t"]))
            rate = 60*net/elapsed if elapsed else None
            walk = q["walk"]
            slope = None
            if w[walk].sum() > 3:
                x = q["vf"][walk]
                sqrt_w = np.sqrt(w[walk])
                design = np.column_stack((x, np.ones_like(x)))
                slope = float(np.linalg.lstsq(design*sqrt_w[:,None], yaw[walk]*sqrt_w, rcond=None)[0][0])
            details.update(loop=rate is not None and abs(rate)>360, distance=np.dot(q["speed"],w),
                           netTurn=net, netRate=rate, slope=slope)
    return fly, details, cells, paired


def rounded(values):
    return [None if value is None else round(float(value), 8) for value in values]


def build(project, workers, report=REPORT):
    dates = {r["sample"]:r["date"].replace("-", "") for r in csv_rows("bar_sessions.csv", report)}
    with (report/"data/bar_states.csv").open(encoding="utf-8-sig",newline="") as file:
        states = [r for r in csv.DictReader(file) if r["window"]=="win"]
    paired = {(r["sample"],int(r["trial"]),r["state"]):r for r in states}
    lookup = sorted({(r["sample"],r["test"],int(r["trial"])) for r in states})
    source = project/"data"/"one dimensional experiment"
    jobs = [(project,source/dates[fly]/f"one_d_test_{test}"/f"{dates[fly]}_trial_{trial:02}.csv",fly,trial)
            for fly,test,trial in lookup]
    result = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for fly, detail, bins, wins in pool.map(analyze,jobs):
            trial = detail["trial"]
            summary = {}
            for stage, values in wins.items():
                official = paired[fly,trial,stage]
                for idx, key in enumerate(FIELDS[:5]):
                    if official[key] and not np.isclose(float(official[key]), values[idx], atol=1e-7):
                        raise ValueError(f"{fly}/{trial}/{stage} disagrees with bar_states: {key}")
                    if key == "walking_R1" and not official[key]:
                        values[idx] = None
                summary[stage] = rounded(values)
            summary["track"] = all(wins[s][0]>=18 for s in wins)
            summary["walk"] = bool(int(paired[fly,trial,"on"]["walking_pair_eligible"]))
            detail = {k:round(float(v),8) if isinstance(v,(float,np.floating)) else v for k,v in detail.items()}
            result.setdefault(fly,[]).append(dict(**detail, paired=summary, cells=[rounded(v) for v in bins]))
    dest = report/"assets/bar-poster-data.js"
    data = json.dumps(dict(fields=FIELDS, flies=result), separators=(",",":"), allow_nan=False)
    dest.write_text("window.BarPosterData="+data+";\n",encoding="utf-8")
    print(f"{dest.name}: {len(jobs)} trials, {len(jobs)*20} two-second intervals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,default=WORKSPACE)
    parser.add_argument("--workers",type=int,default=4)
    args = parser.parse_args()
    build(args.workspace.resolve(),args.workers)
