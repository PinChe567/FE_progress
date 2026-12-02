"""Rebuild historical holder trial and fly metrics from tracking CSVs in FE data."""
import argparse
import csv
import json
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import numpy as np

REPORT = Path(__file__).resolve().parents[1]
METRICS = ("walk", "turn", "turnAll", "speed")


def import_tracking(root):
    code = root / "AI Outputs" / "code"
    sys.path[:0] = [str(code / "quality"), str(code / "core")]
    from check import omega
    from traj import bouts, load, state
    return bouts, load, state, omega


def speed_summary(values, weights):
    """Integrate speed over the fastest fraction of time, splitting the cutoff frame."""
    if not len(values):
        return [None, None, None]
    order = np.argsort(-values)
    values, weights = values[order], weights[order]
    total = weights.sum()
    starts = np.r_[0, np.cumsum(weights[:-1])]
    result = [np.average(values, weights=weights)]
    for fraction in (.50, .20):
        seconds = fraction * total
        result.append(np.dot(values, np.clip(seconds - starts, 0, weights)) / seconds)
    return [float(x) for x in result]


def summarize(parts):
    values = np.concatenate(parts)
    result = {}
    for key, column, mask in (("walk", 1, 4), ("turn", 2, 5), ("turnAll", 2, None), ("speed", 3, None)):
        selected = values if mask is None else values[values[:, mask] > 0]
        result[key] = speed_summary(selected[:, column], selected[:, 0])
    result["walkS"] = float(np.dot(values[:, 0], values[:, 4]))
    result["turnS"] = float(np.dot(values[:, 0], values[:, 5]))
    result["valid"] = float(values[:, 0].sum())
    return result


def process_fly(job):
    root, rows = job
    bouts, load, state, omega = import_tracking(root)
    key = rows[0]
    sid, date = int(key["sid"]), key["date"]
    fly_id = f"{date}-{sid}"
    identity = dict(id=fly_id, sid=sid, date=date, holder="old")
    by_condition = defaultdict(list)
    sessions, trials = [], []
    for record in rows:
        folder = root / record["relative"]
        tracking = sorted(folder.glob(f"{record['date']}_trial_[0-9][0-9].csv"))
        assert len(tracking) == int(record["n_trials"]), folder
        condition = record["condition"]
        parts = []
        for file in tracking:
            q = state(load(file), 1, record["posture"] == "inverted", 0.0)
            abs_yaw = np.abs(omega(q))
            turn = bouts(abs_yaw > 20, q["dt"], q["seg"], .1)
            part = np.column_stack([q["dt"], q["vf"], abs_yaw, q["speed"], q["walk"], turn])
            parts.append(part)
            trials.append(dict(id=fly_id, date=date, fly=sid, holder="old", test=folder.name, cond=condition,
                               trial=int(file.stem.rsplit("_", 1)[1]), **summarize([part])))
        sessions.append(dict(**identity, label=record["alias"], test=folder.name, relative=record["relative"],
                             cond=condition, n=len(parts), **summarize(parts)))
        by_condition[condition].extend(parts)
    all_parts = [p for parts in by_condition.values() for p in parts]
    metrics = {condition: summarize(parts) for condition, parts in by_condition.items()}
    bars = by_condition.get("bright", []) + by_condition.get("dark", [])
    if bars:
        metrics["bars"] = summarize(bars)
    fly = dict(**identity, n=len(trials), all=summarize(all_parts), byCond=metrics)
    return key["sample"], fly, sessions, trials


def summary_for(fly, condition):
    if condition == "all":
        return fly["all"]
    if condition == "bars":
        if condition in fly["byCond"]:
            return fly["byCond"][condition]
        if set(fly["byCond"]) <= {"bright", "dark"}:
            return fly["all"]
        return None
    return fly["byCond"].get(condition)


def update_figure_stats(payload):
    for figure_id, chart in payload["figure-data"].items():
        condition, metric = figure_id.split("-")
        for group in ("new", "old"):
            samples = [summary_for(fly, condition) for fly in payload["holder-data"]["flies"] if fly["holder"] == group]
            vals = np.array([s[metric] for s in samples if s is not None], dtype=float)
            if len(vals) and not np.isfinite(vals).all():
                raise ValueError(f"Missing fly speed in {group}, {figure_id}")
            mean = vals.mean(axis=0).tolist() if len(vals) else None
            sem = (vals.std(axis=0, ddof=1) / np.sqrt(len(vals))).tolist() if len(vals) > 1 else None
            chart["stats"][group] = dict(n=len(vals), mean=mean, sem=sem)


def write_speeds(payload):
    target = REPORT / "data" / "holder_speeds.csv"
    catalog = payload["sample-catalog"]
    cols = ["sample", "holder", "operator", "n_trials"]
    metrics = ("walk_mm_s", "turn_deg_s", "all_turn_deg_s", "translation_mm_s")
    for metric in metrics:
        cols.extend(f"{metric}_{suffix}" for suffix in ("mean", "top50", "top20"))
    with target.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(cols)
        for fly in payload["holder-data"]["flies"]:
            sample = catalog["flies"][fly["id"]]
            flat = [v for m in METRICS for v in fly["all"][m]]
            writer.writerow([sample, fly["holder"], catalog["flyOperators"].get(sample, ""), fly["n"], *flat])


def rebuild(root, workers):
    path = REPORT / "assets" / "analysis-data.js"
    lines = path.read_text(encoding="utf8").splitlines(keepends=True)
    idx = next(i for i, l in enumerate(lines) if l.startswith("const FEData="))
    payload = json.loads(lines[idx].strip()[13:-1])
    holder = payload["holder-data"]
    original = {s["relative"]: s for s in holder["sessions"] if s["holder"] == "old"}
    current = {s["id"] for s in holder["sessions"] if s["holder"] == "new"}
    by_sample = defaultdict(list)
    with (REPORT / "data" / "holder_historical_bar_audit.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            by_sample[row["sample"]].append(row)
    catalog = payload["sample-catalog"]["flies"]
    flies, sessions, trials = [], [], []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for sample, fly, ss, tt in pool.map(process_fly, [(root, rows) for rows in by_sample.values()]):
            if fly["id"] in current or catalog.get(fly["id"], sample) != sample:
                raise ValueError(f"Duplicate sample id {fly['id']} ({sample})")
            catalog[fly["id"]] = sample
            flies.append(fly)
            for session in ss:
                old = original.get(session["relative"])
                if old:
                    for metric in (*METRICS, "walkS", "turnS", "valid"):
                        if not np.allclose(session[metric], old[metric], rtol=1e-8, atol=1e-8):
                            raise ValueError(f"Mismatch against published {session['relative']} {metric}")
                    session = {**old, **session}
                sessions.append(session)
            trials.extend(tt)
            print(f"{sample}: {len(tt)} trials", flush=True)
    holder["flies"] = flies + [f for f in holder["flies"] if f["holder"] == "new"]
    holder["sessions"] = sessions + [s for s in holder["sessions"] if s["holder"] == "new"]
    holder["trials"] = trials + [t for t in holder["trials"] if t["id"] in current]
    update_figure_stats(payload)
    lines[idx] = "const FEData=" + json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + ";\n"
    path.write_text("".join(lines), encoding="utf8")
    write_speeds(payload)
    from holder_walking_trials import export_trials
    export_trials(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fe_root", type=Path, help="Directory containing data and AI Outputs")
    parser.add_argument("--workers", type=int, default=min(os.cpu_count() or 1, 6))
    args = parser.parse_args()
    rebuild(args.fe_root.resolve(), args.workers)
