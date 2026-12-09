"""Build the offline, per-session walking and turning speed explorer.

Pool the original state-1 velocity samples before finding the fastest durations.
The pooled percentiles cannot be recovered from the per-trial CSV summaries.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from bar import speed_metrics
from bar_view import rows as read_rows


REPORT = Path(__file__).resolve().parents[1]
FE = REPORT.parent
METRICS = ("walk_mm_s", "turn_deg_s", "all_turn_deg_s", "translation_mm_s")
STATISTICS = ("mean", "top50", "top20")


def summaries(vectors):
    return {metric: speed_metrics(*vectors[metric]) for metric in METRICS}


def trial_inputs(source, trial_rows):
    for row in trial_rows:
        trial = int(row["trial"])
        path = source / f"{source.parent.name}_trial_{trial:02d}.csv"
        yield trial, path, row


def check_summary(row, summary):
    for metric in METRICS:
        for suffix, value in zip(STATISTICS, summary[metric]):
            key = f"{metric}_{suffix}"
            if row.get(key) and not np.isclose(float(row[key]), value):
                raise ValueError(f"Derived speed disagrees with {row['sample']} trial {row['trial']}: {key}")


def session(args):
    sample, source, trial_rows = args
    sys.path[:0] = [str(FE / "AI Outputs/code/core"), str(FE / "AI Outputs/code/quality")]
    from check import omega
    from traj import bouts, load, state

    vectors = {metric: [] for metric in METRICS}
    trials = []
    for trial, path, expected in trial_inputs(source, trial_rows):
        q = state(load(path), 1, False, 0.)
        dt, walk = q["dt"], q["walk"]
        yaw = omega(q)
        absolute = np.abs(yaw)
        turn = bouts(absolute > 20, dt, q["seg"], .1)
        v = dict(walk_mm_s=(q["vf"][walk], dt[walk]), turn_deg_s=(absolute[turn], dt[turn]),
                 all_turn_deg_s=(absolute, dt), translation_mm_s=(q["speed"], dt))
        speeds = summaries(v)
        check_summary(expected, speeds)
        times = [float(dt.sum()), float(dt[walk].sum()), float(dt[turn].sum())]
        np.testing.assert_allclose(times, [float(expected[k]) for k in ("valid_s", "walk_s", "turn_s")], rtol=1e-7)
        trials.append(dict(trial=trial, times=times, **speeds))
        for metric in METRICS:
            vectors[metric].append(v[metric])
    pooled_vectors = {metric: tuple(np.concatenate(parts) for parts in zip(*pairs))
                      for metric, pairs in vectors.items()}
    return sample, dict(trials=trials, pooled=summaries(pooled_vectors))


def main(report=REPORT):
    jobs = []
    for sessions_file, trials_file, directory, prefix in (
        ("grating_session.csv", "grating_by_trial.csv", "light grid", "light_grid_optomotor_test_"),
        ("bar_sessions.csv", "bar_trials.csv", "one dimensional experiment", "one_d_test_"),
    ):
        trials = list(read_rows(trials_file, report))
        for record in read_rows(sessions_file, report):
            sample = record["sample"]
            date = record["date"].replace("-", "")
            path = FE / "data" / directory / date / (prefix + record["test"])
            rows = sorted((r for r in trials if r["sample"] == sample), key=lambda r: int(r["trial"]))
            if [int(r["trial"]) for r in rows] != list(range(1, int(record["n_trials"])+1)):
                raise ValueError(f"Missing or repeated trial in {sample}")
            jobs.append((sample, path, rows))
    jobs.sort(key=lambda job: job[0])
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = dict(pool.map(session, jobs))
    target = report / "assets/session-speed-data.js"
    content = json.dumps(results, separators=(",", ":"), allow_nan=False)
    target.write_text("window.FESessionSpeeds=" + content + ";\n", encoding="utf-8")
    print(f"{len(results)} sessions, {sum(len(s['trials']) for s in results.values())} trials")


if __name__ == "__main__":
    main()
