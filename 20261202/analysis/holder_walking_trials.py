"""Refresh the portable holder trial durations using the FE data source directory."""
import argparse
from collections import defaultdict
import csv
from math import isclose
from pathlib import Path

from quantify import holder_data, write_table


def export_trials(fe_root):
    payload = holder_data()
    holder = payload["holder-data"]
    catalog = payload["sample-catalog"]["flies"]
    current = defaultdict(list)
    for trial in holder["trials"]:
        current[trial["id"], trial["test"]].append((trial["trial"], trial["walkS"], trial["valid"]))
    historical = defaultdict(list)
    archive = fe_root / "AI Outputs" / "20261104_verified" / "tables" / "verified_trials.csv"
    with archive.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            historical["data/" + row["folder"].replace("\\", "/")].append(
                (int(row["trial"]), float(row["full_walk_s"]), float(row["full_valid_s"])))
    rows = []
    for session in holder["sessions"]:
        if session["holder"] == "old":
            durations = historical[session["relative"]]
        else:
            durations = current[session["id"], session["test"]]
        assert sorted(n for n, _, _ in durations) == list(range(1, session["n"] + 1))
        assert isclose(sum(w for _, w, _ in durations), session["walkS"], abs_tol=1e-8)
        assert isclose(sum(v for _, _, v in durations), session["valid"], abs_tol=1e-8)
        for trial, walked, valid in sorted(durations):
            rows.append(dict(sample=catalog[session["id"]], test=session["test"], condition=session["cond"],
                             holder=session["holder"], trial=trial, walk_s=walked, valid_s=valid))
    write_table("holder_walking_time_trials.csv", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fe_root", type=Path, help="Folder containing the original data and AI Outputs directories")
    export_trials(parser.parse_args().fe_root.resolve())
