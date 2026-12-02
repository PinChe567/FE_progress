"""Recalculate walking R1 in the report tables from the original single-bar recordings."""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def report_data():
    source = (ROOT / "assets" / "analysis-data.js").read_text(encoding="utf-8")
    return json.JSONDecoder().raw_decode(source.split("const FEData=", 1)[1])[0]


def read_rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_rows(name, rows):
    with (DATA / name).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def walking_shuffle(q, rng, draws=1000):
    """Shuffle 2-s blocks of changes in bearing, carrying walking times with each block.

    A sign flip conjugates the local circular moment. Rotating each block by its
    reconstructed initial angle gives exactly the same sum as replaying its frames.
    Tracking gaps keep their original bearing anchors.
    """
    moments = np.zeros(draws, dtype=complex)
    for seg in np.unique(q["seg"]):
        take = q["seg"] == seg
        angle = np.unwrap(np.deg2rad(q["bar"][take]))
        t, dt = q["t"][take], q["dt"][take]
        weights = dt * q["walk"][take]
        if weights.sum() == 0:
            continue
        block = np.floor((t - (t[0] - dt[0])) / 2).astype(int)
        starts = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
        ends = np.r_[starts[1:], len(angle)] - 1
        anchors = np.r_[angle[0], angle[ends[:-1]]]
        local = angle - np.repeat(anchors, ends - starts + 1)
        z = np.add.reduceat(weights * np.exp(1j * local), starts)
        rotations = angle[ends] - anchors
        order = rng.random((draws, len(starts))).argsort(axis=1)
        sign = rng.choice([-1, 1], size=order.shape)
        delta = rotations[order] * sign
        start_angle = angle[0] + np.cumsum(delta, axis=1) - delta
        oriented = np.where(sign > 0, z[order], z[order].conj())
        moments += (np.exp(1j * start_angle) * oriented).sum(axis=1)
    return np.abs(moments) / q["dt"][q["walk"]].sum()


def refresh(fe_root):
    sys.path.insert(0, str(fe_root / "AI Outputs" / "code" / "core"))
    import traj
    data = report_data()
    states = read_rows("bar_states.csv")
    by_key = {(r["sample"], r["test"], int(r["trial"]), r["window"], r["state"]): r for r in states}
    bins = []
    fixation = read_rows("fixation.csv")
    rng = np.random.default_rng(1202)
    for s in data["landmark-data"]["sessions"]:
        sample = data["sample-catalog"]["flies"][f"{s['date']}-{s['sid']}"]
        test = s["test"].split("_")[-1]
        null, observed, walk_observed = [], [], []
        for r in s["rows"]:
            n = r["trial"]
            path = fe_root / "data" / "one dimensional experiment" / s["date"] / s["test"] / f"{s['date']}_trial_{n:02}.csv"
            raw = traj.load(path)
            switch = raw.loc[raw.state == 2, "time_s"].iloc[0]
            pair = r["paired"] and all(r["win"][st]["walkS"] >= 3 for st in ["on", "off"])
            for state_number, stage in enumerate(["on", "off"], 1):
                q = traj.state(raw, state_number, False, 0.0)
                start = switch - 20 if stage == "on" else switch
                window = traj.clip_weights(q["t"], q["dt"], start, start + 20)
                for tag, weights in [("full", q["dt"]), ("win", window)]:
                    row = by_key[sample, test, n, tag, stage]
                    walk = q["walk"]
                    sec = float(weights[walk].sum())
                    original = traj.R(q["bar"], weights, 1)
                    measured = traj.R(q["bar"][walk], weights[walk], 1)
                    assert np.isclose(original, float(row["R1"]), atol=1e-9, rtol=0), (sample, test, n, tag, stage)
                    eligible = sec >= 5 if tag == "full" else weights.sum() >= 18 and sec >= 3
                    assert eligible == bool(row["walking_R1"])
                    if eligible:
                        assert np.isclose(measured, float(row["walking_R1"]), atol=1e-9, rtol=0)
                    row.update(walking_s=sec, walking_R1_before_min_duration=measured if sec else "",
                               walking_phase_eligible=int(eligible), walking_pair_eligible=int(pair) if tag == "win" else "")
                    if tag == "full" and stage == "on" and s["group"] != "film":
                        observed.append(original)
                        if eligible:
                            walk_observed.append(measured)
                            null.append(walking_shuffle(q, rng))
                for j, (ref_r, ref_pct) in enumerate(r["bins"][stage]):
                    wt = traj.clip_weights(q["t"], q["dt"], start + j*2, start + (j+1)*2)
                    sec = float(wt[q["walk"]].sum())
                    valid = float(wt.sum())
                    rr = traj.R(q["bar"], wt, 1) if ref_r is not None else None
                    if ref_r is not None:
                        assert abs(rr-ref_r) < .000051 and abs(100*sec/valid-ref_pct) < .00051, (sample,test,n,stage,j,rr,ref_r)
                    rw = traj.R(q["bar"][q["walk"]], wt[q["walk"]], 1) if sec and rr is not None else None
                    bins.append(dict(sample=sample, test=test, trial=n, bin_start_s=(j-10 if stage=="on" else j)*2,
                                     valid_s=valid, walking_s=sec, R1=rr, walking_R1=rw, walking_pct=100*sec/valid if valid else None))
        if null:
            row = next(x for x in fixation if (x["sample"], x["test"]) == (sample, test))
            row.update(R1=float(np.mean(observed)), walking_R1=float(np.mean(walk_observed)),
                       walking_R1_n_trials=len(null), walking_R1_shuffle_mean=float(np.mean(null)))
        print(f"{sample} / test {test}", flush=True)
    trials = read_rows("trials.csv")
    for row in trials:
        state = by_key.get((row["sample"], row["test"], int(row["trial"]), "full", "on"))
        if row["R1"]:
            assert state and np.isclose(float(row["R1"]), float(state["R1"]))
        row["walking_R1"] = state["walking_R1"] if row["R1"] else ""
    write_rows("trials.csv", trials)
    write_rows("bar_states.csv", states)
    write_rows("bar_r1_bins.csv", bins)
    write_rows("fixation.csv", fixation)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fe-root", type=Path, required=True, help="FE data folder containing tracking CSVs and AI Outputs/code/core/traj.py")
    refresh(parser.parse_args().fe_root.resolve())
