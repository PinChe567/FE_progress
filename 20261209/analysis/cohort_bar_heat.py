"""Build test bearing distributions and cache missing test-level speed × bearing bins."""
import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from combine import BAR_CONDITIONS, REPORT, REPOSITORY, REVISION, pinned_reader

SPEED_SCHEMA = 1
ASSET = REPORT/"assets/cohort-bar-heat-data.js"


def missing_speed(job):
    import numpy as np
    sys.path.insert(0, str(REPORT.parent/"AI Outputs/code/core"))
    import traj
    from bar_angle import initialize_seconds, seconds_trial, sparse
    sample, folder, date, trials = job
    origin = traj.origin_deg(folder)
    matrices = {state: initialize_seconds() for state in ("on","off")}
    for trial in trials:
        raw = traj.load(folder/f"{date}_trial_{trial:02}.csv")
        for number, state in enumerate(("on","off"), start=1):
            q = traj.state(raw,number,False,origin)
            seconds_trial(matrices[state],q["bar"],q["speed"],q["dt"])
    return sample, {s:sparse(matrix["total"],1000) for s,matrix in matrices.items()}


def unpack(cells):
    index = 0
    matrix = [0.] * (21 * 36)
    for jump, milliseconds in zip(cells[::2],cells[1::2]):
        index += jump
        matrix[index] = milliseconds / 1000
    return matrix


def prior_test(session):
    phases = {}
    for window in ("full", "win"):
        for state in ("on", "off"):
            rows = [trial[window][state] for trial in session["rows"]]
            seconds = [0.] * 36
            total = 0.
            for row in rows:
                duration = row["valid"]
                if not duration:
                    continue
                hist = row["occupancy"]
                if len(hist) != 36 or not math.isclose(sum(hist), 100, abs_tol=.002):
                    raise ValueError(f"Invalid bearing occupancy in {session['key']}")
                seconds = [a + duration * pct / 100 for a, pct in zip(seconds, hist)]
                total += duration
            if total <= 0 or not math.isclose(total, sum(seconds), abs_tol=.01):
                raise ValueError(f"Missing bearing times in {session['key']}")
            phases[f"{window}-{state}"] = [round(v, 3) for v in seconds]
    return phases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-repo", type=Path)
    parser.add_argument("--refresh-speed", action="store_true",
                        help="Rebuild the six historical test speed matrices from their original CSVs.")
    args = parser.parse_args()
    blob = pinned_reader(args.prior_repo)("20261202/assets/analysis-data.js").decode("utf-8-sig")
    source = json.JSONDecoder().raw_decode(blob.split("const FEData=", 1)[1])[0]
    landmark = source["landmark-data"]
    sample_ids = source["sample-catalog"]["flies"]
    cohort = json.loads((REPORT/"data/combined.json").read_text("utf8"))
    if cohort["revision"] != REVISION:
        raise ValueError("The combined report and bearing sources have different revisions.")
    fields = ("sample", "condition", "test", "date", "operator")
    tests = {fly["sample"]: {k: fly[k] for k in fields}
             for fly in cohort["flies"] if fly["condition"] in BAR_CONDITIONS}
    cached = {}
    if ASSET.is_file() and not args.refresh_speed:
        existing = json.JSONDecoder().raw_decode(ASSET.read_text("utf8").split("=",1)[1])[0]
        if existing["revision"] == REVISION and existing.get("speedSchema") == SPEED_SCHEMA:
            cached = existing["tests"]
    jobs = []
    for session in landmark["sessions"]:
        if session["group"] not in BAR_CONDITIONS:
            continue
        sample = sample_ids[f"{session['date']}-{session['sid']}"]
        test = tests[sample]
        if test["condition"] != session["group"] or test["test"] != session["key"].rsplit("_", 1)[1]:
            raise ValueError(f"Expected a unique condition and test number for {sample}.")
        test["phases"] = prior_test(session)
        if sample in cached and "speedCells" in cached[sample]:
            test["speedCells"] = cached[sample]["speedCells"]
        else:
            jobs.append((sample, REPORT.parent/session["relative"], session["date"],
                         [int(r["trial"]) for r in session["rows"]]))
    if jobs:
        with ProcessPoolExecutor(max_workers=min(3,len(jobs))) as pool:
            for sample,speed in pool.map(missing_speed,jobs):
                tests[sample]["speedCells"] = speed
    for condition in BAR_CONDITIONS:
        members = [t for t in tests.values() if t["condition"] == condition and "phases" in t]
        for window in ("full", "win"):
            for state in ("on", "off"):
                key = f"{window}-{state}"
                expected = landmark["heat"][f"{condition}-{window}-{state}-bearing"]["angleSeconds"]
                merged = list(map(sum, zip(*(t["phases"][key] for t in members))))
                if len(merged) != len(expected) or max(abs(a-b) for a,b in zip(merged, expected)) > .01:
                    raise ValueError(f"Binned test durations disagree with the published {condition} {key}.")
        for state in ("on","off"):
            expected = landmark["heat"][f"{condition}-full-{state}-bearing"]["seconds"]
            matrices = [unpack(test["speedCells"][state]) for test in members]
            total = map(sum,zip(*matrices))
            if max(abs(a-b) for a,b in zip(total,(v for row in expected for v in row))) > .004:
                raise ValueError(f"Speed bins disagree with published {condition} {state}.")
    # The individual and cohort views share the current week's angle asset.
    js = (REPORT/"assets/bar-angle-data.js").read_text("utf8")
    bins = json.JSONDecoder().raw_decode(js.split("=",1)[1])[0]
    current = {sample for sample,test in tests.items() if "phases" not in test}
    if current != set(bins):
        raise ValueError(f"Weekly angle data and cohort roster differ: {current ^ set(bins)}")
    bundle = dict(repo=REPOSITORY, revision=REVISION, speedSchema=SPEED_SCHEMA, tests=tests)
    output = json.dumps(bundle, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    ASSET.write_text("window.CohortBarBearings="+output+";\n", encoding="utf8")


if __name__ == "__main__":
    main()
