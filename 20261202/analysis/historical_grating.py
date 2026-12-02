"""January light-grid tracking. Summarize by session because fly identities are unlinked.

With the original FE data tree: python analysis/historical_grating.py --from-raw
With the portable report alone: python analysis/historical_grating.py
Flag --epochs instead builds nominal 5-second analyses for the random protocols.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


REPORT = Path(__file__).resolve().parents[1]
TABLES = REPORT / "data"
TRIALS = TABLES / "historical_grating_trials.csv"
SESSIONS = TABLES / "historical_grating_sessions.csv"
EPOCHS = TABLES / "historical_grating_5s_epochs.csv"
EPOCH_TRIALS = TABLES / "historical_grating_5s_by_trial.csv"
RATE_HZ = 50
SMOOTH_POINTS = 25


def tracking_signals(path):
    # Match the original archive's resampling, gap masking and centered smoothing.
    data = pd.read_csv(path, usecols=["time", "z_az", "sti_speed", "sti_dir", "block_id"])
    data = data[np.isfinite(data.time) & np.isfinite(data.z_az)]
    time = data.time.to_numpy()
    if len(time) < 2 or np.any(np.diff(time) < 0):
        raise ValueError(f"Missing or out-of-order tracking time in {path}")
    grid = np.arange(time[0], time[-1], 1 / RATE_HZ)
    source = np.clip(time.searchsorted(grid, side="right") - 1, 0, len(time) - 1)
    heading = np.interp(grid, time, data.z_az.to_numpy())
    smoothed = np.convolve(heading, np.ones(SMOOTH_POINTS) / SMOOTH_POINTS, mode="same")
    yaw = np.gradient(smoothed, 1 / RATE_HZ)
    direction = data.sti_dir.to_numpy()[source]
    velocity = np.where(np.isin(direction, [-1, 1]), direction, 0) * data.sti_speed.to_numpy()[source] * 2.25
    block = data.block_id.to_numpy()[source]
    valid = np.isfinite(velocity) & np.isfinite(yaw)
    valid[:SMOOTH_POINTS] = False
    valid[-SMOOTH_POINTS:] = False
    for gap in np.flatnonzero(np.diff(time) > 0.05):
        first = grid.searchsorted(time[gap], side="right")
        last = grid.searchsorted(time[gap + 1], side="left")
        valid[first:last] = False
    return grid, block, velocity, yaw, valid, time[-1] - time[0]


def trial_record(path):
    grid, block, velocity, yaw, valid, duration = tracking_signals(path)
    moving = np.isin(block, [1, 2, 3, 4]) & (velocity != 0) & valid
    x = velocity[moving]
    y = yaw[moving]
    if x.size < RATE_HZ * 10 or np.ptp(x) == 0 or np.ptp(y) == 0:
        raise ValueError(f"Insufficient moving-stimulus samples for correlation: {path}")
    r = float(np.corrcoef(x, y)[0, 1])
    ranked_x = pd.Series(x).rank(method="average").to_numpy()
    ranked_y = pd.Series(y).rank(method="average").to_numpy()
    rho = float(np.corrcoef(ranked_x, ranked_y)[0, 1])
    # A zero yaw does not agree with either moving stimulus direction.
    same_sign = int(np.count_nonzero(np.sign(x) == np.sign(y)))
    return dict(trial=int(path.stem.split("_")[-1]), tracking_s=float(duration),
                moving_samples=len(x), moving_s=len(x) / RATE_HZ,
                mean_abs_command_deg_s=float(np.mean(np.abs(x))),
                pearson_r=r, spearman_rho=rho, r2=r*r, same_sign_samples=same_sign,
                sign_agreement_pct=100 * same_sign / len(x))


def read_raw(raw_root):
    sessions = sorted(p for p in raw_root.glob("202601*/*opto_test_[0-9][0-9]") if p.is_dir())
    if not sessions:
        raise ValueError(f"No January light-grid sessions in {raw_root}")
    records = []
    for number, session in enumerate(sessions, start=1):
        files = sorted(session.glob("*_trial_[0-9][0-9].csv"))
        if not files:
            raise ValueError(f"Missing raw trial files: {session}")
        protocol = session.name.split("_opto_")[0] if session.name.startswith("random_") else "opto"
        for path in files:
            records.append(dict(session_id=f"HG{number:02d}", date=session.parent.name,
                                session=session.name, protocol=protocol, **trial_record(path)))
    return pd.DataFrame(records)


def summarize(trials):
    if trials.duplicated(["date", "session", "trial"]).any():
        raise ValueError("Repeated trial within a session")
    groups = trials.groupby(["session_id", "date", "session", "protocol"], sort=True, as_index=False)
    return groups.agg(n_trials=("trial", "size"), n_positive_r=("pearson_r", lambda x: int((x > 0).sum())),
                      mean_pearson_r=("pearson_r", "mean"), mean_spearman_rho=("spearman_rho", "mean"),
                      mean_r2=("r2", "mean"), mean_sign_agreement_pct=("sign_agreement_pct", "mean"),
                      mean_abs_command_deg_s=("mean_abs_command_deg_s", "mean"))


def epoch_records(path, protocol):
    grid, block, velocity, yaw, valid, _ = tracking_signals(path)
    boundaries = np.r_[0, np.flatnonzero(np.diff(block)) + 1, len(block)]
    movement_id = 1 if protocol == "random_speed" else 2
    number = 0
    for i in range(1, len(boundaries) - 1):
        previous, start, stop = boundaries[i - 1:i + 2]
        if block[start] != movement_id:
            continue
        number += 1
        before_s, duration_s = (start - previous) / RATE_HZ, (stop - start) / RATE_HZ
        row = dict(epoch=number, start_s=float(grid[start]), prior_block=int(block[previous]),
                   prior_s=before_s, move_s=duration_s)
        pre = slice(max(previous, start - int(RATE_HZ)), start)
        move = slice(start, stop)
        row["pre_valid_s"] = valid[pre].sum() / RATE_HZ
        row["move_valid_s"] = valid[move].sum() / RATE_HZ
        if block[previous] != 5 or not (4.5 <= before_s <= 5.5 and 4.5 <= duration_s <= 5.5):
            yield dict(row, status="timing")
            continue
        if row["pre_valid_s"] < 0.9 or row["move_valid_s"] < 0.9 * duration_s:
            yield dict(row, status="tracking")
            continue
        x = velocity[move][valid[move]]
        if len(np.unique(np.sign(x[x != 0]))) != 1 or np.any(velocity[pre][valid[pre]] != 0):
            yield dict(row, status="stimulus")
            continue
        command = float(np.mean(x))
        response = float(np.mean(yaw[move][valid[move]]))
        baseline = float(np.mean(yaw[pre][valid[pre]]))
        yield dict(row, status="included", command_deg_s=command, yaw_old_scale_deg_s=response,
                   pre_yaw_old_scale_deg_s=baseline, delta_yaw_old_scale_deg_s=response-baseline,
                   same_recorded_sign=int(command*response > 0))


def read_epochs(raw_root):
    trials = pd.read_csv(TRIALS, dtype={"date": str})
    rows = []
    for trial in trials[trials.protocol.isin(["random_acc", "random_speed"])].itertuples():
        path = raw_root / trial.date / trial.session / f"{trial.date}_trial_{trial.trial:02d}.csv"
        for row in epoch_records(path, trial.protocol):
            rows.append(dict(session_id=trial.session_id, date=trial.date, session=trial.session,
                             protocol=trial.protocol, trial=trial.trial, **row))
    return pd.DataFrame(rows)


def summarize_epochs(epochs):
    from quantify import grating_fit

    keys = ["session_id", "date", "session", "protocol", "trial"]
    rows = []
    for identity, candidates in epochs.groupby(keys, sort=True):
        selected = candidates[candidates.status == "included"]
        row = dict(zip(keys, identity))
        row.update(n_candidates=len(candidates), n_included=len(selected),
                   n_timing=int((candidates.status == "timing").sum()),
                   n_tracking=int((candidates.status == "tracking").sum()),
                   n_stimulus=int((candidates.status == "stimulus").sum()),
                   same_recorded_sign=int(selected.same_recorded_sign.sum()),
                   same_recorded_sign_pct=selected.same_recorded_sign.mean() * 100)
        for prefix, field in [("raw", "yaw_old_scale_deg_s"), ("delta", "delta_yaw_old_scale_deg_s")]:
            fitted = grating_fit(selected.command_deg_s, selected[field])
            row.update({f"{prefix}_{k}": v for k, v in fitted.items()})
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-raw", action="store_true", help="also regenerate the published trial rows")
    parser.add_argument("--epochs", action="store_true", help="build 5 s movement comparisons from random protocols")
    parser.add_argument("--raw-root", type=Path, default=REPORT.parent / "data" / "light grid")
    args = parser.parse_args()
    if args.epochs:
        if args.from_raw:
            epoch_rows = read_epochs(args.raw_root)
            epoch_rows.to_csv(EPOCHS, index=False, encoding="utf-8-sig")
        else:
            epoch_rows = pd.read_csv(EPOCHS, encoding="utf-8-sig", float_precision="round_trip")
        summarize_epochs(epoch_rows).to_csv(EPOCH_TRIALS, index=False, encoding="utf-8-sig")
    else:
        if args.from_raw:
            trial_rows = read_raw(args.raw_root)
            trial_rows.to_csv(TRIALS, index=False, encoding="utf-8-sig")
        else:
            trial_rows = pd.read_csv(TRIALS, encoding="utf-8-sig", float_precision="round_trip")
        summarize(trial_rows).to_csv(SESSIONS, index=False, encoding="utf-8-sig")
