"""Condense single-bar trials to test-level estimates for the multiday report."""
import argparse
import cmath
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

from combine import DATA, REPORT, pinned_reader, read_new


PHASES = ("full_on", "full_off", "win_on", "win_off")


def optional(value):
    return None if value in (None, "") else float(value)


def archived_trials(repository):
    content = pinned_reader(repository)("20261202/assets/analysis-data.js").decode("utf-8-sig")
    original, _ = json.JSONDecoder().raw_decode(content.split("const FEData=", 1)[1])
    trials = {}
    for session in original["landmark-data"]["sessions"]:
        if session["group"] == "film":
            continue
        sample = original["sample-catalog"]["flies"][f"{session['date']}-{session['sid']}"]
        key = sample, session["key"].rsplit("_", 1)[1]
        trials[key] = session["rows"]
    return trials


def new_trials():
    trials = defaultdict(dict)
    for r in read_new("bar_trials.csv"):
        trials[r["sample"], r["test"]][int(r["trial"])] = {
            "trial": int(r["trial"]), "init": optional(r["start_angle_deg"]), "win": {}, "full": {}}
    for r in read_new("bar_states.csv"):
        t = trials[r["sample"], r["test"]][int(r["trial"])]
        t[r["window"]][r["state"]] = {name: optional(r[k]) for name, k in [
            ("valid", "valid_s"), ("walkS", "walking_s"), ("R", "R1"),
            ("Rwalk", "walking_R1"), ("angle", "bearing_deg"), ("prefWalk", "walking_bearing_deg"),
            ("absAngle", "mean_abs_bearing_deg")]}
    poster, _ = json.JSONDecoder().raw_decode((REPORT / "assets/bar-poster-data.js").read_text("utf8").split("=", 1)[1])
    for (sample, _), group in trials.items():
        for details in poster["flies"][sample]:
            group[details["trial"]]["turning"] = {"circling": details["loop"]}
    return {key: list(items.values()) for key, items in trials.items()}


def eligible(trial, window, state, mode):
    rows = [trial[window][state]] if window == "full" else list(trial["win"].values())
    for row in rows:
        if row["valid"] is None or row["valid"] <= 0 or (window == "win" and row["valid"] < 18):
            return False
        if mode == "walk" and (row["walkS"] is None or row["walkS"] < (3 if window == "win" else 5)):
            return False
        if row["Rwalk" if mode == "walk" else "R"] is None:
            return False
    return True


def concentration(trials, window, state, mode):
    rows = [t[window][state] for t in trials if eligible(t, window, state, mode)]
    if not rows:
        return dict(n=0, mean=None, equal=None, pooled=None, angle=None)
    radius, angle, duration = ("Rwalk", "prefWalk", "walkS") if mode == "walk" else ("R", "angle", "valid")
    vectors, timed = [], 0j
    for r in rows:
        if r[angle] is None and r[radius] > 1e-12:
            raise ValueError("Nonzero circular resultant lacks a preferred angle")
        vector = cmath.rect(r[radius], math.radians(r[angle] or 0))
        vectors.append(vector)
        timed += vector * r[duration]
    result = timed / sum(r[duration] for r in rows)
    return dict(n=len(rows), mean=statistics.mean(r[radius] for r in rows),
                equal=abs(sum(vectors) / len(rows)), pooled=abs(result),
                angle=math.degrees(cmath.phase(result)) if abs(result) > 1e-12 else None)


def session_summary(fly, trials):
    if len(trials) != fly["n_trials"] or len({t["trial"] for t in trials}) != len(trials):
        raise ValueError(f"Unexpected trial count for {fly['sample']}")
    result = {k: fly[k] for k in ("sample","test","date","operator","condition","activity_pass","n_trials","front_pct",
                                  "shuffle_front_pct","front_raw_p","front_bh_p")}
    result["loops"] = sum(t["turning"]["circling"] for t in trials)
    result["phases"] = {}
    for phase in PHASES:
        window, state = phase.split("_")
        result["phases"][phase] = {mode: concentration(trials, window, state, mode) for mode in ("all", "walk")}
    for mode, prior in (("all", "full_pooled_r1"), ("walk", "full_pooled_walking_r1")):
        if not math.isclose(result["phases"]["full_on"][mode]["pooled"], fly[prior], abs_tol=1e-7):
            raise ValueError(f"Mismatch in existing full-ON R1 for {fly['sample']}")
    if fly["condition"] == "random":
        pairs = [(abs((t["init"] + 180) % 360 - 180), t["win"]["on"]["absAngle"]) for t in trials
                 if t["win"]["on"]["valid"] >= 18 and t["init"] is not None and t["win"]["on"]["absAngle"] is not None]
        result["randomStart"] = dict(n=len(pairs), startAbs=statistics.mean(p[0] for p in pairs) if pairs else None,
                                     lateAbs=statistics.mean(p[1] for p in pairs) if pairs else None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-repo", type=Path)
    args = parser.parse_args()
    trials = archived_trials(args.prior_repo)
    trials.update(new_trials())
    flies = json.loads((DATA / "combined.json").read_text("utf8"))["flies"]
    summaries = [session_summary(fly, trials[fly["sample"], fly["test"]]) for fly in flies if fly["condition"] != "grid"]
    payload = json.dumps(summaries, separators=(",", ":"), allow_nan=False)
    (REPORT / "assets/cohort-bars-data.js").write_text("window.FECohortBars=" + payload + ";\n", encoding="utf8")


if __name__ == "__main__":
    main()
