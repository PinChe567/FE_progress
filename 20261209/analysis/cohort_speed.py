"""Collect the published stimulus-period speeds and activity once per formal test."""
import argparse
import json
import math
from pathlib import Path

from combine import REPORT, pinned_reader


METRICS = {"walk_mm_s": "walk", "turn_deg_s": "turn", "all_turn_deg_s": "turnAll",
           "translation_mm_s": "speed"}


def read_previous(repository):
    source = pinned_reader(repository)("20261202/assets/analysis-data.js")
    text = source.decode("utf-8-sig").split("const FEData=", 1)[1]
    report = json.JSONDecoder().raw_decode(text)[0]
    samples = report["sample-catalog"]["flies"]
    sessions = {}
    for s in report["holder-data"]["sessions"]:
        test = s["test"].rsplit("_", 1)[-1]
        if s["holder"] != "new" or test == "00":
            continue
        sample = samples[s["id"]]
        key = (sample, test, s["cond"] == "grid")
        if key in sessions:
            raise ValueError(f"Ambiguous historical test {key}")
        sessions[key] = (s["n"], [s["valid"], s["walkS"], s["turnS"]],
                         {metric: s[name] for metric, name in METRICS.items()})
    return sessions


def build(repository):
    prior = read_previous(repository)
    cohort = json.loads((REPORT / "data/combined.json").read_text(encoding="utf8"))
    js = (REPORT / "assets/session-speed-data.js").read_text(encoding="utf8")
    current = json.loads(js.split("=", 1)[1].rstrip(";\n"))
    rows = []
    for fly in cohort["flies"]:
        sample, test, condition = fly["sample"], fly["test"], fly["condition"]
        if sample in current:
            s = current[sample]
            n = len(s["trials"])
            durations = [math.fsum(parts) for parts in zip(*(t["times"] for t in s["trials"]))]
            speeds = s["pooled"]
        else:
            n, durations, speeds = prior[sample, test, condition == "grid"]
        valid_s, walk_s, turn_s = durations
        if n != fly["n_trials"] or not (valid_s > 0 and 0 <= min(walk_s, turn_s)
                                       and max(walk_s, turn_s) <= valid_s):
            raise ValueError(f"Trial counts or durations disagree for {sample} test {test}")
        for metric in METRICS:
            values = speeds[metric]
            if len(values) != 3 or any(v is not None and not math.isfinite(v) for v in values):
                raise ValueError(f"Invalid pooled speed {metric} for {sample} test {test}")
        rows.append({"sample": sample, "test": test, "date": fly["date"], "operator": fly["operator"],
                     "condition": condition, "trials": n,
                     "pass": fly["activity_pass"], "valid_s": valid_s, "walk_s": walk_s,
                     "turn_s": turn_s, "speeds": speeds})
    content = json.dumps(rows, separators=(",", ":"), allow_nan=False)
    (REPORT / "assets/cohort-speed-data.js").write_text("window.FECohortSpeed=" + content + ";\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-repo", type=Path)
    build(parser.parse_args().prior_repo)
