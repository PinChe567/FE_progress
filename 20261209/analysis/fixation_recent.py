"""Retain ordered dark-bar trials for the repeated-exposure analysis.

Full-ON summaries and starting positions are taken from the pinned prior report
or current CSVs. Reopen just the qualifying raw trials to obtain walking-only
frontal time and a separate start-preserving null expectation for each trial.
"""
import argparse
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from bar import WORKSPACE, info, write
from bar_shuffle import shuffle_front
from combine import DATES, PREVIOUS, REPORT, decode_csv, pinned_reader, read_new


def source_rows(repository):
    read = pinned_reader(repository)
    previous = {name: decode_csv(read(f"{PREVIOUS}/{name}.csv")) for name in ("bar_states", "trials", "sessions")}
    full = {}
    starts = {}
    by_test = {}
    tables = [(previous["bar_states"], previous["trials"], previous["sessions"]),
              (read_new("bar_states.csv"), read_new("bar_trials.csv"), read_new("bar_sessions.csv"))]
    for states, trials, sessions in tables:
        for r in sessions:
            if r["condition"] in ("dark", "random"):
                key = (r["sample"][0], r["test"])
                if key in by_test:
                    raise ValueError(f"Duplicated dark-bar test: {key}")
                by_test[key] = r
        for r in states:
            if r["condition"] in ("dark", "random") and r["window"] == "full" and r["state"] == "on":
                full[r["sample"], int(r["trial"])] = r
        for r in trials:
            if r["condition"] in ("dark", "random"):
                starts[r["sample"], int(r["trial"])] = float(r["start_angle_deg"])
    return full, starts, by_test


def jobs(repository):
    full, starts, by_test = source_rows(repository)
    data = WORKSPACE / "data/one dimensional experiment"
    result = []
    for prefix, iso in DATES.items():
        date = iso.replace("-", "")
        for folder in sorted((data / date).glob("one_d_test_*")):
            meta = (folder/"README.txt").read_text("utf-8-sig")
            if info(meta, "INVERT_BAR") != "True" or info(meta, "BAR_COUNT") != "1":
                continue
            test = folder.name.split("_")[-1]
            session = by_test[prefix,test]
            sample = session["sample"]
            if session.get("source_sample_id") and info(meta, "Sample ID / number") != session["source_sample_id"]:
                raise ValueError(f"Raw specimen ID and report disagree for {folder}")
            passed = float(session["median_walking_pct"]) >= 30
            if info(meta, "in_x") != "60" or info(meta, "in_y") != "0" or "1 experiment=60" not in meta:
                raise ValueError(f"Unexpected bar geometry or duration in {folder}")
            condition = "random_start" if info(meta, "RANDOM_INITIAL_BAR_ANGLE") == "True" else "fixed"
            if session["condition"] != ("random" if condition == "random_start" else "dark"):
                raise ValueError(f"Raw schedule and report disagree for {folder}")
            for path in sorted(folder.glob(f"{date}_trial_[0-9][0-9].csv")):
                trial = int(re.search(r"trial_(\d+)$", path.stem).group(1))
                result.append((path, date, iso, sample, test, condition, trial, passed,
                               full[sample,trial], starts[sample,trial], session.get("operator", "")))
    if {(j[3],j[6]) for j in result} != set(full) or len(result) != len(full):
        raise ValueError("Raw recordings do not match the published formal dark-bar trials")
    return result


def trial_metrics(job):
    sys.path.insert(0, str(WORKSPACE/"AI Outputs/code/core"))
    import traj

    path, date, iso, sample, test, condition, trial, passed, existing, start_angle, operator = job
    raw = traj.load(path)
    if not np.allclose(raw["initial_bar_angle_deg"], start_angle, atol=1e-6):
        raise ValueError(f"Start angle mismatch for {path}")
    q = traj.state(raw, 1, False, 0.)
    w, walk = q["dt"], q["walk"]
    front = np.abs(q["bar"]) < 30
    valid_s, walk_s = w.sum(), w[walk].sum()
    front_s, walk_front_s = w[front].sum(), w[front & walk].sum()
    np.testing.assert_allclose([valid_s, walk_s, 100*front_s/valid_s],
                               [float(existing[k]) for k in ("valid_s","walking_s","front_pct")],
                               rtol=1e-8, atol=1e-7)
    seed = int(date)*10000 + int(test)*100 + trial
    expectation = 100*shuffle_front(q, seed).mean()
    return dict(session_id=f"{date}_one_d_{test}", fly_id=sample, sample=sample, test=test, date=iso,
                trial=trial, condition=condition, cohort="recent_60s", nominal_s=60,
                valid_s=float(existing["valid_s"]), walk_s=float(existing["walking_s"]),
                walking_pct=float(existing["walking_pct"]), front_s=front_s, front_pct=float(existing["front_pct"]),
                walk_front_s=walk_front_s, walk_front_pct=100*walk_front_s/walk_s if walk_s >= 5 else None,
                start_angle_deg=start_angle, shuffle_front_pct=expectation, activity_pass=int(passed), operator=operator)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-repo", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--date", choices=[iso.replace("-", "") for iso in DATES.values()],
                        help="Refresh one day and reuse the saved trial calculations for other dates.")
    args = parser.parse_args()
    inputs = jobs(args.prior_repo)
    current = [j for j in inputs if args.date is None or j[1] == args.date]
    reused = {}
    if args.date:
        for r in decode_csv((REPORT/"data/fixation_recent_trials.csv").read_bytes()):
            if r["date"].replace("-", "") != args.date:
                reused[r["sample"], int(r["trial"])] = r
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        updated = {(r["sample"], r["trial"]):r for r in pool.map(trial_metrics, current)}
    rows = []
    for job in inputs:
        key = (job[3],job[6])
        row = updated.get(key) or reused.get(key)
        if row is None:
            raise ValueError(f"Missing cached row {key}; rebuild without --date.")
        row["operator"] = job[-1]
        rows.append(row)
    write("fixation_recent_trials.csv", rows)
    n_flies = len({r["fly_id"] for r in rows})
    print(f"{len(rows)} ordered trials, {n_flies} flies")
