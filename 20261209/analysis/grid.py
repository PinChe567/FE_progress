"""Build the weekly open-loop grating tables and the offline per-test explorer."""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd


REPORT = Path(__file__).resolve().parents[1]
FE = REPORT.parent
GRID_ROOT = FE / "data/light grid"
REPORT_DAYS = {"20261202": "C", "20261207": "E"}
SAMPLE = "C01"
TRACE_STEP = 0.25

sys.path[:0] = [str(FE / "AI Outputs/code/quality"), str(FE / "AI Outputs/code/core")]
from check import omega
from traj import bouts, load, state
from bar import speed_metrics


def interval(time, start, stop):
    return (time >= start) & (time < stop)


def weighted(values, dt, mask):
    if not np.any(mask):
        return np.nan
    return float(np.average(values[mask], weights=dt[mask]))


def correlations(x, y, prefix):
    x, y = pd.Series(x, dtype=float), pd.Series(y, dtype=float)
    valid = x.notna() & y.notna()
    x, y = x[valid], y[valid]
    if len(x) < 2 or x.nunique() < 2 or y.nunique() < 2:
        return {prefix + k: np.nan for k in ("pearson_r", "spearman_rho", "r2")}
    r = float(x.corr(y))
    rho = float(x.rank(method="average").corr(y.rank(method="average")))
    return {prefix + "pearson_r": r, prefix + "spearman_rho": rho, prefix + "r2": r*r}


def response_metrics(epochs):
    x = epochs.grating_deg_s
    raw = epochs.fly_deg_s
    corrected = epochs.delta_deg_s
    same, same_delta = int((x * raw > 0).sum()), int((x * corrected > 0).sum())
    return dict(n_epochs=len(epochs), same_direction=same, same_direction_pct=100*same/len(epochs),
                baseline_adjusted_same_direction=same_delta, baseline_adjusted_same_direction_pct=100*same_delta/len(epochs),
                aligned_delta_deg_s=float(epochs.aligned_delta_deg_s.mean()),
                **correlations(x, raw, "raw_"), **correlations(x, corrected, "delta_"))


def acknowledged_speed(frames):
    """Software-reported display shifts (160 LED columns/cycle), not optical confirmation."""
    shown = frames.loc[frames.display_mode_shown.eq(2), ["time_s", "grating_shift_shown_col"]].dropna()
    if len(shown) < 2:
        return np.nan
    delta = (np.diff(shown.grating_shift_shown_col) + 80) % 160 - 80
    span = shown.time_s.iloc[-1] - shown.time_s.iloc[0]
    return float(delta.sum() * 2.25 / span) if span > 0 else np.nan


def notebook_directions(raw, static_ids):
    """Keep the original moving rows and classify frames from the interleaved static periods."""
    t = pd.to_numeric(raw.time_s, errors="coerce")
    dt = t.diff().fillna(.016).replace(0, .016)
    window = max(1, round(1 / dt.median()))
    heading = pd.Series(np.rad2deg(np.unwrap(np.deg2rad(raw.z_az_deg))), index=raw.index)
    yaw = (heading.diff() / dt).rolling(window, center=True, min_periods=1).mean()
    velocity = raw.sti_speed * raw.sti_dir.where(raw.sti_dir.isin([-1, 1]), 0) * 2.25
    block = raw.block_id
    cycle = (block.ne(0) & block.shift().eq(0)).cumsum()
    valid = np.isfinite(yaw) & np.isfinite(velocity) & np.isfinite(raw.z_deg)
    keep = ~block.isin([0, 5, 9]) & cycle.isin([1, 2, 3]) & valid
    fixed = raw.state.eq(1) & raw.segment_idx.isin(static_ids) & valid
    if not fixed.any() or not (velocity[fixed].eq(0) & block[fixed].eq(5)).all():
        raise ValueError("Static frame labels disagree with the recorded schedule")
    def classify(values, threshold):
        return np.where(values > threshold, 2, np.where(values < -threshold, 0, 1))
    cell = 3 * classify(velocity[keep], .3) + classify(yaw[keep], 3.)
    matrix = np.bincount(cell, minlength=9).reshape(3, 3)
    matrix[1] = np.bincount(classify(yaw[fixed], 3.), minlength=3)
    return matrix.tolist()


def phase_row(trial, name, count, nominal, valid, walk, signed, absolute, sample=SAMPLE):
    if valid <= 0:
        raise ValueError(f"No tracking in trial {trial}, phase {name}")
    return dict(sample=sample, trial=trial, phase=name, n_segments=count, nominal_s=nominal,
                valid_s=valid, walk_s=walk, walk_pct=100 * walk / valid,
                signed_deg_s=signed, abs_deg_s=absolute)


def stage_summary(trial, phase, scheduled, t, dt, walk, yaw, sample=SAMPLE):
    # Assign each valid dt to its frame timestamp, using the same half-open windows as the motion analysis.
    mask = np.zeros(len(t), dtype=bool)
    for s in scheduled.itertuples(index=False):
        mask |= interval(t, s.t_start_trial_s, s.t_start_trial_s + s.duration_s)
    return phase_row(trial, phase, len(scheduled), float(scheduled.duration_s.sum()), float(dt[mask].sum()),
                     float(dt[mask & walk].sum()), weighted(yaw, dt, mask), weighted(abs(yaw), dt, mask), sample)


def pooled_phases(frame):
    totals = []
    for phase, rows in frame.groupby("phase", sort=False):
        totals.append(phase_row("all", phase, int(rows.n_segments.sum()), rows.nominal_s.sum(),
                                rows.valid_s.sum(), rows.walk_s.sum(),
                                np.average(rows.signed_deg_s, weights=rows.valid_s),
                                np.average(rows.abs_deg_s, weights=rows.valid_s), rows["sample"].iloc[0]))
    return pd.concat([frame, pd.DataFrame(totals)], ignore_index=True)


def one_trial(file, trial, sample=SAMPLE):
    raw = load(file)
    schedule = pd.read_csv(file.with_name(file.stem + "_schedule.csv"))
    segments = schedule.loc[schedule.kind.eq("motion")]
    static = schedule.loc[schedule.kind.eq("pre_static")].set_index("trial_idx", drop=False)
    adapt = schedule.loc[schedule.kind.eq("adapt_static")]
    signed_speeds = sorted(segments.speed_deg_s * segments.direction)
    expected = sorted([direction*v for direction in (-1,1) for v in (6,12,18,24,30,36)]*2)
    if (signed_speeds != expected or not np.allclose(segments.duration_s, 5) or
            list(schedule.kind) != ["adapt_static"] + ["pre_static", "motion"] * 24 or
            list(static.index) != list(range(24)) or list(segments.trial_idx) != list(range(24)) or
            not np.allclose(static.duration_s, 5) or not np.allclose(adapt.duration_s, 15) or
            not np.allclose(schedule.t_start_trial_s.to_numpy()[1:],
                            (schedule.t_start_trial_s + schedule.duration_s).to_numpy()[:-1])):
        raise ValueError(f"Unexpected grating schedule in {file.name}")
    q = state(raw, 1, False, 0.0)
    t, dt, walk = q["t"], q["dt"], q["walk"]
    yaw = omega(q)
    turn = bouts(np.abs(yaw) > 20, dt, q["seg"], .1)
    records = []
    for segment in segments.itertuples(index=False):
        start = float(segment.t_start_trial_s)
        stop = start + float(segment.duration_s)
        fixed_start = float(static.loc[segment.trial_idx, "t_start_trial_s"])
        fixed = interval(t, fixed_start, start)
        pre, move = interval(t, start-1, start), interval(t, start, stop)
        pre_valid, motion_valid = float(dt[pre].sum()), float(dt[move].sum())
        static_valid = float(dt[fixed].sum())
        if min(static_valid, pre_valid, motion_valid) <= 0:
            raise ValueError(f"No valid tracking in trial {trial}, segment {segment.segment_idx}")
        command = float(segment.speed_deg_s * segment.direction)
        frames = raw.loc[raw.state.eq(1) & raw.segment_idx.eq(segment.segment_idx)]
        if frames.empty or not np.allclose(frames.grating_velocity_deg_s, command):
            raise ValueError(f"Command mismatch in trial {trial}, segment {segment.segment_idx}")
        actual, base = weighted(yaw, dt, move), weighted(yaw, dt, pre)
        difference = actual-base
        bins = [weighted(yaw, dt, interval(t, edge, edge+TRACE_STEP))
                for edge in np.arange(fixed_start, stop, TRACE_STEP)]
        motion_bins = bins[round((start-fixed_start)/TRACE_STEP):]
        # The earlier report gave each quarter-second bin equal weight within a half.
        def aligned_half(values):
            valid = [v for v in values if np.isfinite(v)]
            return (np.mean(valid) - base) * np.sign(command) if valid else np.nan
        records.append(dict(sample=sample, trial=trial, epoch=int(segment.trial_idx)+1,
                            start_s=start, grating_deg_s=command, fly_deg_s=actual, pre_deg_s=base,
                            delta_deg_s=difference, aligned_delta_deg_s=difference*np.sign(command),
                            pre_valid_s=pre_valid, motion_valid_s=motion_valid,
                            aligned_first_half_deg_s=aligned_half(motion_bins[:10]),
                            aligned_second_half_deg_s=aligned_half(motion_bins[10:]),
                            block=int(segment.block_rep)+1, segment=int(segment.segment_idx),
                            tf_hz=float(segment.tf_hz), motion_walk_pct=100*dt[move & walk].sum()/motion_valid,
                            motion_forward_mm_s=weighted(q["vf"], dt, move & walk), ack_deg_s=acknowledged_speed(frames),
                            static_start_s=fixed_start, static_valid_s=static_valid,
                            static_walk_s=float(dt[fixed & walk].sum()),
                            static_walk_pct=100*dt[fixed & walk].sum()/static_valid,
                            static_deg_s=weighted(yaw, dt, fixed), static_abs_deg_s=weighted(abs(yaw), dt, fixed),
                            motion_walk_s=float(dt[move & walk].sum()), motion_abs_deg_s=weighted(abs(yaw), dt, move),
                            trace=[round(v, 2) if np.isfinite(v) else None for v in bins]))
    df = pd.DataFrame(records)
    valid, walk_s = float(dt.sum()), float(dt[walk].sum())
    desc = dict(sample=sample, trial=trial, **response_metrics(df),
                valid_s=valid, walk_s=walk_s, walking_pct=100*walk_s/valid, turn_s=float(dt[turn].sum()),
                moving_walk_mm_s=weighted(q["vf"], dt, walk), turning_deg_s=weighted(np.abs(yaw), dt, turn))
    for key, values, weights in (("walk_mm_s", q["vf"][walk], dt[walk]),
                                 ("turn_deg_s", np.abs(yaw[turn]), dt[turn]),
                                 ("all_turn_deg_s", np.abs(yaw), dt),
                                 ("translation_mm_s", q["speed"], dt)):
        for level, value in zip(("mean", "top50", "top20"), speed_metrics(values, weights)):
            desc[f"{key}_{level}"] = value
    phases = [stage_summary(trial, name, schedule[schedule.kind.eq(name)], t, dt, walk, yaw, sample)
              for name in ("adapt_static", "pre_static", "motion")]
    if not np.isclose(sum(r["valid_s"] for r in phases), valid):
        raise ValueError(f"Scheduled phases do not account for state 1 in trial {trial}")
    # State 2 is the 20-s commanded blackout in the session README. The display
    # acknowledgment can lag the command, so time windows always use the planned states.
    dark_commands = raw.loc[raw.state.eq(2), "display_mode_cmd"]
    if dark_commands.empty or not dark_commands.eq(0).all():
        raise ValueError(f"Missing or inconsistent end-darkness command in trial {trial}")
    dark = state(raw, 2, False, 0.0)
    dark_yaw, dark_dt = omega(dark), dark["dt"]
    phases.append(phase_row(trial, "post_dark", 1, 20., float(dark_dt.sum()),
                            float(dark_dt[dark["walk"]].sum()), np.average(dark_yaw, weights=dark_dt),
                            np.average(abs(dark_yaw), weights=dark_dt), sample))
    return df, desc, notebook_directions(raw, static.segment_idx), phases


def read_session(source, prefix):
    fields = dict(line.split(": ", 1) for line in (source/"README.txt").read_text("utf-8-sig").splitlines() if ": " in line)
    date_key = fields["Date"]
    if date_key != source.parent.name or fields["Experiment name"] != source.name:
        raise ValueError(f"Folder and README identities disagree: {source}")
    raw_sample = int(fields["Sample ID / number"])
    sample = f"{prefix}{raw_sample:02d}"
    test = source.name.rsplit("_", 1)[1]
    day = date.fromisoformat(date_key).isoformat()
    files = sorted(source.glob(f"{date_key}_trial_[0-9][0-9].csv"))
    planned = int(fields["Planned trials"])
    if [int(f.stem[-2:]) for f in files] != list(range(1, planned+1)):
        raise ValueError(f"Incomplete original grating trials in {source}")
    epochs, trials, directions, phases = [], [], {}, []
    for file in files:
        trial = int(file.stem[-2:])
        e, m, directions[trial], trial_phases = one_trial(file, trial, sample)
        epochs.append(e)
        trials.append(m)
        phases.extend(trial_phases)
    frame, trial_frame = pd.concat(epochs, ignore_index=True), pd.DataFrame(trials)
    if frame.duplicated(["trial", "epoch"]).any() or len(frame) != planned*24:
        raise ValueError("Grating epoch identities disagree with the recorded schedule")
    metrics = response_metrics(frame)
    walking = float(trial_frame.walking_pct.median())
    session = dict(sample=sample, test=test, date=day, condition="grid", n_trials=len(trials),
                   raw_sample=raw_sample, independent_id=sample,
                   operator=fields.get("Operator", "").replace("(not recorded)", ""),
                   genotype=fields["Genotype / strain"], sex=fields["Sex"], age=fields["Age"],
                   wings=fields["Wing condition"], starvation=fields["Starvation duration"],
                   median_walking_pct=walking, activity="pass" if walking >= 30 else "borderline" if walking >= 20 else "low",
                   raw_r=metrics["raw_pearson_r"], same_direction_segments=metrics["same_direction"],
                   baseline_adjusted_same_direction_segments=metrics["baseline_adjusted_same_direction"],
                   n_segments=metrics["n_epochs"], **metrics)
    phase_table = pooled_phases(pd.DataFrame(phases))
    for table in (frame, trial_frame, phase_table):
        table["date"] = day
        table["test"] = test
    obj = dict(sample=sample, test=test, date=day,
               epochs=json.loads(frame.to_json(orient="records", double_precision=10)),
               frame_directions=directions, phases=json.loads(phase_table.to_json(orient="records", double_precision=10)),
               trace_start_s=-5, trace_step_s=TRACE_STEP)
    return session, frame.drop(columns="trace"), trial_frame, phase_table, obj


def main():
    sessions, epochs, trials, phases, charts = [], [], [], [], {}
    for day, prefix in REPORT_DAYS.items():
        sources = sorted((GRID_ROOT/day).glob("light_grid_optomotor_test_[0-9][0-9]"))
        if not sources:
            raise FileNotFoundError(f"No grating sessions for {day}")
        for source in sources:
            summary, segment_rows, trial_rows, phase_rows, chart = read_session(source, prefix)
            if summary["sample"] in charts:
                raise ValueError(f"Duplicate grating fly: {summary['sample']}")
            sessions.append(summary)
            epochs.append(segment_rows)
            trials.append(trial_rows)
            phases.append(phase_rows)
            charts[summary["sample"]] = chart
    for folder in ("data", "assets"):
        (REPORT/folder).mkdir(parents=True, exist_ok=True)
    for name, frames in (("epochs", epochs), ("by_trial", trials), ("phases", phases)):
        pd.concat(frames, ignore_index=True).to_csv(REPORT/f"data/grating_{name}.csv", index=False)
    pd.DataFrame(sessions).to_csv(REPORT/"data/grating_session.csv", index=False)
    payload = json.dumps({"sessions":charts}, separators=(",", ":"), allow_nan=False)
    (REPORT/"assets/grid-data.js").write_text("window.FEGridData=" + payload + ";\n", encoding="utf8")
    print(pd.DataFrame(sessions)[["sample", "date", "test", "n_trials", "median_walking_pct", "n_epochs", "raw_r"]].to_string(index=False))


if __name__ == "__main__":
    main()
