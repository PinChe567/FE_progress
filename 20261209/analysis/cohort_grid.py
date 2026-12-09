"""Build one reusable light-grid record per test. Use --refresh-prior to re-read archived frames."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import grid
from combine import DATA, REPORT, REVISION, decode_csv, pinned_reader


OUT = REPORT / "assets/cohort-grid-data.js"
ASSIGNMENT = "window.FCGridTests="
SCHEMA = 2
SPEEDS = (6, 12, 18, 24, 30, 36)


def read_asset(path, assignment):
    text = path.read_text(encoding="utf-8").strip()
    if not text.startswith(assignment) or not text.endswith(";"):
        raise ValueError(f"Unexpected offline asset format: {path}")
    return json.loads(text[len(assignment):-1])


def compact_phase(row):
    return {k: float(row[k]) for k in ("valid_s", "walk_pct", "abs_deg_s")}


def epoch_metrics(meta, epochs):
    trials = epochs.groupby("trial")
    if len(trials) != meta["n_trials"] or not (trials.size() == 24).all():
        raise ValueError(f"Missing stimulus repeats for {meta['sample']}")
    for _, trial in trials:
        if sorted(trial.grating_deg_s) != sorted([d*v for d in (-1, 1) for v in SPEEDS] * 2):
            raise ValueError("Grating conditions are unbalanced")
    result = dict(sample=meta["sample"], test=meta["test"], activity_pass=meta["activity_pass"],
                  n_epochs=len(epochs), aligned_delta_deg_s=float(epochs.aligned_delta_deg_s.mean()))
    x = epochs.grating_deg_s
    for metric, column, curve_key in (("raw", "fly_deg_s", "speeds"),
                                      ("corrected", "delta_deg_s", "corrected_speeds")):
        y = epochs[column]
        corr = grid.correlations(x, y, "")
        same = float(100 * (x * y > 0).mean())
        result[metric] = dict(r=corr["pearson_r"], rho=corr["spearman_rho"], r2=corr["r2"], same_pct=same)
        # All six magnitudes have two left and two right repeats in each trial.
        aligned = np.sign(x) * y
        result[curve_key] = [float(aligned[x.abs() == speed].mean()) for speed in SPEEDS]
    np.testing.assert_allclose([result["raw"]["same_pct"], result["corrected"]["same_pct"],
                                result["aligned_delta_deg_s"]],
                               [meta["raw_same_pct"], meta["adjusted_same_pct"], meta["aligned_delta_deg_s"]])
    return result


def average_trace(groups):
    # Equal weight per segment within trial and equal weight per trial within test.
    trials = [np.nanmean(np.asarray(rows, dtype=float), axis=0) for rows in groups.values()]
    trace = np.nanmean(trials, axis=0)
    if len(trace) != 40 or not np.isfinite(trace).all():
        raise ValueError("Incomplete 10-second response trace")
    return trace.round(4).tolist()


def current_test(meta, epochs, data):
    if data["trace_start_s"] != -5 or data["trace_step_s"] != grid.TRACE_STEP:
        raise ValueError("Unexpected trace bin layout")
    phases = {row["phase"]: row for row in data["phases"] if str(row["trial"]) == "all"}
    by_trial = {}
    for row in data["epochs"]:
        trace = np.array(row["trace"], dtype=float) * np.sign(row["grating_deg_s"])
        by_trial.setdefault(row["trial"], []).append(trace)
    return dict(**epoch_metrics(meta, epochs), static=compact_phase(phases["pre_static"]),
                motion=compact_phase(phases["motion"]), trace=average_trace(by_trial),
                matrix=np.sum(list(data["frame_directions"].values()), axis=0).tolist())


def published_inputs(repo):
    read = pinned_reader(repo)
    table = pd.DataFrame(decode_csv(read("20261202/data/grating_epochs.csv")))
    for k in table.columns.difference(["sample"]):
        table[k] = pd.to_numeric(table[k])
    text = read("20261202/assets/analysis-data.js").decode("utf-8-sig")
    stored = json.JSONDecoder().raw_decode(text.split("const FEData=", 1)[1])[0]
    catalog = stored["sample-catalog"]["flies"]
    traces = {(catalog[f"{row['date']}-{row['fly']}"], row["trial"], row["epoch"]): row["trace"]
              for row in stored["day-data"]["epochs"]}
    return table, traces


def source_files(meta):
    date = meta["date"].replace("-", "")
    directory = REPORT.parent / "data/light grid" / date / ("light_grid_optomotor_test_" + meta["test"])
    return [(directory / f"{date}_trial_{i:02d}.csv", directory / f"{date}_trial_{i:02d}_schedule.csv")
            for i in range(1, meta["n_trials"]+1)]


def file_stamp(files):
    paths = [p for pair in files for p in pair]
    if not all(p.is_file() for p in paths):
        return None
    info = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in paths]
    return hashlib.sha256(json.dumps(info).encode()).hexdigest()


def archived_test(meta, epochs, archived_traces, files):
    sample = meta["sample"]
    rows = epochs.loc[epochs["sample"].eq(sample)]
    trace_groups, phases, matrices = {}, [], []
    for trial, (frame_path, schedule_path) in enumerate(files, 1):
        raw = grid.load(frame_path)
        plan = pd.read_csv(schedule_path)
        static = plan.loc[plan.kind.eq("pre_static")].reset_index(drop=True)
        motion = plan.loc[plan.kind.eq("motion")].reset_index(drop=True)
        trial_rows = rows.loc[rows.trial.eq(trial)].sort_values("epoch")
        if len(static) != 24 or len(motion) != 24 or len(trial_rows) != 24:
            raise ValueError(f"Missing phases: {frame_path}")
        np.testing.assert_array_equal(plan.kind, ["adapt_static"] + ["pre_static", "motion"]*24)
        np.testing.assert_array_equal(static.trial_idx, range(24))
        np.testing.assert_array_equal(motion.trial_idx + 1, trial_rows.epoch)
        np.testing.assert_allclose([static.duration_s, motion.duration_s], 5)
        np.testing.assert_allclose(static.t_start_trial_s+5, trial_rows.start_s)
        np.testing.assert_allclose(motion.t_start_trial_s, trial_rows.start_s)
        np.testing.assert_allclose(motion.speed_deg_s*motion.direction, trial_rows.grating_deg_s)
        # A single pass supplies the old report's missing static bins and absolute phase rates.
        q = grid.state(raw, 1, False, 0.)
        t, dt, walk = q["t"], q["dt"], q["walk"]
        yaw = grid.omega(q)
        matrices.append(grid.notebook_directions(raw, static.segment_idx))
        for kind, scheduled in (("pre_static", static), ("motion", motion)):
            phases.append(grid.stage_summary(trial, kind, scheduled, t, dt, walk, yaw))
        trial_traces = []
        for row in trial_rows.itertuples(index=False):
            # The archived report already published the final static second and all five motion seconds.
            suffix = archived_traces[sample, trial, int(row.epoch)]
            if len(suffix) != 24:
                raise ValueError("Wrong published trace length")
            edges = row.start_s - 5 + np.arange(16) * grid.TRACE_STEP
            prefix = [grid.weighted(yaw, dt, grid.interval(t, edge, edge+grid.TRACE_STEP)) for edge in edges]
            response = np.r_[np.round(prefix, 2), np.asarray(suffix, dtype=float)]
            trial_traces.append(response * np.sign(row.grating_deg_s))
        trace_groups[trial] = trial_traces
    pooled = grid.pooled_phases(pd.DataFrame(phases))
    whole = pooled.loc[pooled.trial.eq("all")].set_index("phase")
    return dict(**epoch_metrics(meta, rows), static=compact_phase(whole.loc["pre_static"]),
                motion=compact_phase(whole.loc["motion"]), matrix=np.sum(matrices,axis=0).tolist(),
                trace=average_trace(trace_groups))


def build(repo, refresh):
    combined = json.loads((DATA/"combined.json").read_text(encoding="utf-8"))
    if combined["revision"] != REVISION:
        raise ValueError("Cohort and published inputs refer to different revisions")
    cached = {} if refresh or not OUT.is_file() else {r["sample"]: r for r in read_asset(OUT, ASSIGNMENT)}
    sessions = read_asset(REPORT / "assets/grid-data.js", "window.FEGridData=")["sessions"]
    epochs = pd.read_csv(DATA / "grating_epochs.csv")
    if set(sessions) != set(epochs["sample"]):
        raise ValueError("Current grating sessions and epoch records do not match")
    records, old_inputs = [], None
    for meta in combined["flies"]:
        if meta["condition"] != "grid":
            continue
        sample = meta["sample"]
        if sample in sessions:
            current = current_test(meta, epochs.loc[epochs["sample"].eq(sample)], sessions[sample])
        else:
            files = source_files(meta)
            stamp = file_stamp(files)
            current = cached.get(meta["sample"], {})
            if (current.get("revision") == REVISION and current.get("schema") == SCHEMA and
                    (stamp is None or current.get("file_stamp") == stamp)):
                current = dict(current, activity_pass=meta["activity_pass"])
            else:
                if stamp is None:
                    raise FileNotFoundError(f"Full static tracking inputs are required for {meta['sample']}")
                if old_inputs is None:
                    old_inputs = published_inputs(repo)
                current = archived_test(meta, *old_inputs, files)
                current.update(revision=REVISION, schema=SCHEMA, file_stamp=stamp)
        records.append(dict(current, date=meta["date"]))
    if set(sessions) - {r["sample"] for r in records}:
        raise ValueError("Some current grating tests are missing from the combined roster")
    payload = ASSIGNMENT + json.dumps(records, allow_nan=False, separators=(",", ":")) + ";\n"
    OUT.write_text(payload, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-repo", type=Path)
    parser.add_argument("--refresh-prior", action="store_true")
    options = parser.parse_args()
    build(options.prior_repo, options.refresh_prior)
