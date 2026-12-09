"""Rebuild combined.json from the pinned GitHub report and this week's new CSVs.

python analysis/combine.py [--prior-repo path/to/FE_progress]

Reads individual Git blobs from an existing checkout of the pinned repository, or
from raw.githubusercontent.com if a checkout is unavailable. No prior tables or
figures are copied to this report.
"""
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
import shutil
import statistics as stats
import subprocess
import urllib.request
from collections import defaultdict
from pathlib import Path


REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / "data"
REPOSITORY = "PinChe567/FE_progress"
REVISION = "c756cad2fceade35764bef43f4d9d943effb4c40"
PREVIOUS = "20261202/data"
DATES = {"A": "2026-11-30", "B": "2026-12-01", "C": "2026-12-02", "D": "2026-12-03", "E":"2026-12-07", "F":"2026-12-08"}
BAR_CONDITIONS = ("light", "dark", "random")
CONDITIONS = (*BAR_CONDITIONS, "grid")


def decode_csv(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def read_new(filename):
    return decode_csv((DATA / filename).read_bytes())


def pinned_reader(repository=None, fingerprints=None):
    """Read a published blob by repository-relative path at REVISION."""
    if repository is None:
        candidates = [REPORT.parent, REPORT.parent.parent / "cclo lab material sheet" / "FE_progress"]
        repository = next((p for p in candidates if (p / ".git").exists() and (p / "20261202").is_dir()), None)
    if repository:
        git_file = Path("C:/Program Files/Git/cmd/git.exe")
        git = str(git_file) if git_file.is_file() else shutil.which("git")
        if not git:
            raise RuntimeError("Git is required to read the specified previous checkout.")
        base = [git, "--git-dir=" + str(repository.resolve() / ".git")]
        origin = subprocess.check_output(base + ["config", "--get", "remote.origin.url"], text=True).strip()
        if not origin.removesuffix(".git").endswith((f"github.com/{REPOSITORY}", f"github.com:{REPOSITORY}")):
            raise ValueError(f"Unexpected source repository: {origin}")
    def read_blob(path):
        if repository:
            raw = subprocess.check_output(base + ["show", f"{REVISION}:{path}"])
        else:
            with urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPOSITORY}/{REVISION}/{path}", timeout=30) as response:
                raw = response.read()
        if fingerprints is not None:
            fingerprints[path] = hashlib.sha256(raw).hexdigest()
        return raw
    return read_blob


def prior_tables(repository):
    filenames = ["sessions.csv", "bar_states.csv", "fixation.csv", "grating_epochs.csv"]
    tables, fingerprints = {}, {}
    read_blob = pinned_reader(repository, fingerprints)
    for name in filenames:
        tables[name] = decode_csv(read_blob(f"{PREVIOUS}/{name}"))
    # Walking preferred headings were published in the prior interactive report,
    # but only full-tracking preferred headings were also written to bar_states.csv.
    text = read_blob("20261202/assets/analysis-data.js").decode("utf-8-sig")
    prior = json.JSONDecoder().raw_decode(text.split("const FEData=", 1)[1])[0]
    walking_angles = {}
    for session in prior["landmark-data"]["sessions"]:
        sample = prior["sample-catalog"]["flies"][f"{session['date']}-{session['sid']}"]
        test = session["key"].rsplit("_", 1)[1]
        for trial in session["rows"]:
            for window in ("full", "win"):
                for state in ("on", "off"):
                    walking_angles[sample, test, int(trial["trial"]), window, state] = trial[window][state]["prefWalk"]
    for row in tables["bar_states.csv"]:
        row["walking_bearing_deg"] = walking_angles[row["sample"], row["test"], int(row["trial"]), row["window"], row["state"]]
    return tables, fingerprints


def average(values):
    present = [v for v in values if v is not None]
    return stats.mean(present) if present else None


def effect_summary(flies, field):
    values = [fly[field] for fly in flies if fly[field] is not None]
    return dict(n=len(values), mean=average(values),
                sem=stats.stdev(values) / math.sqrt(len(values)) if len(values) > 1 else None)


def multiple_testing(p_values, method):
    count = len(p_values)
    ordered = sorted(range(count), key=lambda i: p_values[i])
    adjusted = [0.0] * count
    if method == "holm":
        bound = 0.0
        for rank, idx in enumerate(ordered):
            bound = max(bound, min(1.0, (count - rank) * p_values[idx]))
            adjusted[idx] = bound
    elif method == "BH":
        bound = 1.0
        for rank in reversed(range(count)):
            idx = ordered[rank]
            bound = min(bound, count * p_values[idx] / (rank + 1))
            adjusted[idx] = bound
    else:
        raise ValueError(method)
    return adjusted


def pooled_heading(rows, radius, angle, duration):
    x = y = total = 0.
    for row in rows:
        seconds = float(row[duration])
        if row[radius] == "" or seconds <= 0:
            continue
        length = float(row[radius])
        if length > 1e-12 and row[angle] in ("", None):
            raise ValueError("A trial with nonzero concentration lacks its preferred heading.")
        radians = math.radians(float(row[angle] or 0))
        x += seconds * length * math.cos(radians)
        y += seconds * length * math.sin(radians)
        total += seconds
    return math.hypot(x, y) / total if total else None


def summarize_bar(states, fixation, expected_trials):
    trials = defaultdict(dict)
    for row in states:
        key = row["window"], row["state"]
        trial = trials[int(row["trial"])]
        if key in trial:
            raise ValueError(f"Duplicate trial state {row}")
        trial[key] = row
    if len(trials) != expected_trials:
        raise ValueError("Missing bar trials")
    full = [trial["full", "on"] for trial in trials.values()]
    walking_on = [r for r in full if r["walking_R1"] != "" and float(r["walking_s"]) >= 5]
    pairs = []
    n_tracking_pairs = 0
    for trial in trials.values():
        on, off = trial["win", "on"], trial["win", "off"]
        if not all(float(r["valid_s"]) >= 18 for r in (on, off)):
            continue
        n_tracking_pairs += 1
        if all(float(r["walking_s"]) >= 3 and r["walking_R1"] != "" for r in (on, off)):
            pairs.append((on, off))
    values = dict(n_full_trials=len(full), n_full_walking_trials=len(walking_on),
                  full_trial_r1=average(float(r["R1"]) for r in full if r["R1"] != ""),
                  full_trial_walking_r1=average(float(r["walking_R1"]) for r in walking_on),
                  full_pooled_r1=pooled_heading(full, "R1", "bearing_deg", "valid_s"),
                  full_pooled_walking_r1=pooled_heading(walking_on, "walking_R1", "walking_bearing_deg", "walking_s"),
                  n_tracking_pairs=n_tracking_pairs, n_walking_pairs=len(pairs))
    for prefix, column in (("paired", "R1"), ("paired_walking", "walking_R1")):
        on = average(float(pair[0][column]) for pair in pairs)
        off = average(float(pair[1][column]) for pair in pairs)
        values.update({prefix + "_on": on, prefix + "_off": off,
                       prefix + "_delta": on - off if pairs else None})
    observed, null = float(fixation["observed_pct"]), float(fixation["null_mean_pct"])
    values.update(front_pct=observed, shuffle_front_pct=null, front_excess_pp=observed - null,
                  front_raw_p=float(fixation["p_one_tailed"]))
    return values


def summarize_grid(epochs, expected_trials):
    trials = defaultdict(list)
    for row in epochs:
        trials[int(row["trial"])].append(row)
    if len(trials) != expected_trials:
        raise ValueError("Missing grid trials")
    same, adjusted_same, effects, measured = [], [], [], []
    ids = set()
    for number, rows in sorted(trials.items()):
        raw_matches = adjusted_matches = 0
        aligned = []
        for r in rows:
            key = number, int(r["epoch"])
            if key in ids:
                raise ValueError(f"Duplicate grid epoch {key}")
            ids.add(key)
            stimulus, fly, baseline = [float(r[k]) for k in ("grating_deg_s", "fly_deg_s", "pre_deg_s")]
            if not all(map(math.isfinite, (stimulus, fly, baseline))) or not stimulus:
                raise ValueError("Invalid moving epoch")
            direction = 1 if stimulus > 0 else -1
            delta = (fly - baseline) * direction
            if not math.isclose(delta, float(r["aligned_delta_deg_s"]), abs_tol=1e-7):
                raise ValueError(f"Baseline/axis mismatch {key}")
            raw_matches += fly * direction > 0
            adjusted_matches += delta > 0
            aligned.append(delta)
        same.append(100 * raw_matches / len(rows))
        adjusted_same.append(100 * adjusted_matches / len(rows))
        effects.append(average(aligned))
        measured.append(average(float(r["fly_deg_s"])*math.copysign(1,float(r["grating_deg_s"])) for r in rows))
    return dict(n_epochs=len(ids), raw_same_pct=average(same), adjusted_same_pct=average(adjusted_same),
                aligned_raw_deg_s=average(measured), aligned_delta_deg_s=average(effects))


def combined_flies(sessions, states, fixation, epochs):
    by_bar = defaultdict(list)
    by_grid = defaultdict(list)
    fix = {(r["sample"], r["test"]): r for r in fixation}
    for row in states:
        by_bar[row["sample"], row["test"]].append(row)
    for row in epochs:
        by_grid[row["sample"]].append(row)
    flies = []
    seen = set()
    for session in sessions:
        condition = session["condition"]
        if condition == "film":
            continue
        if condition not in CONDITIONS:
            raise ValueError(f"Unknown formal condition {condition}")
        sample, test = session["sample"], session["test"]
        if sample in seen:
            raise ValueError(f"Repeated test code in formal cohort: {sample}")
        seen.add(sample)
        n_trials = int(session["n_trials"])
        median_walking = float(session["median_walking_pct"])
        # A–C use historical specimen codes. Later summaries supply explicit specimen identities.
        animal = session.get("independent_id") or (sample if sample[0] in "ABC" else None)
        date = session.get("date") or DATES[sample[0]]
        fly = dict(sample=sample, test=test, date=date, condition=condition, n_trials=n_trials,
                   operator=session.get("operator") or None, independent_id=animal,
                   median_walking_pct=median_walking, activity_pass=median_walking >= 30)
        if (session["activity"] == "pass") != fly["activity_pass"]:
            raise ValueError(f"Activity classifier disagrees for {sample}")
        if condition == "grid":
            fly.update(summarize_grid(by_grid[sample], n_trials))
        else:
            fly.update(summarize_bar(by_bar[sample, test], fix[sample, test], n_trials))
        flies.append(fly)
    bars = [f for f in flies if f["condition"] in BAR_CONDITIONS]
    for fly, p in zip(bars, multiple_testing([f["front_raw_p"] for f in bars], "BH")):
        fly["front_bh_p"] = p
    return sorted(flies, key=lambda x: x["sample"])


def grouped(flies, scope):
    eligible = [f for f in flies if scope == "all_formal" or f["activity_pass"]]
    groups = []
    for condition in CONDITIONS:
        group = [f for f in eligible if f["condition"] == condition]
        animals = {f["independent_id"] for f in group}
        stats_row = dict(scope=scope, condition=condition, samples=[f["sample"] for f in group],
                         n_tests=len(group), n_flies=len(animals) if None not in animals else None,
                         n_trials=sum(f["n_trials"] for f in group),
                         median_walking_pct=effect_summary(group, "median_walking_pct"))
        if condition == "grid":
            stats_row.update(n_epochs=sum(f["n_epochs"] for f in group),
                             n_reach_80=sum(f["raw_same_pct"] >= 80 for f in group),
                             n_aligned_positive=sum(f["aligned_raw_deg_s"] > 0 for f in group))
            fields = ["raw_same_pct", "aligned_raw_deg_s"]
        else:
            stats_row.update(n_tracking_pairs=sum(f["n_tracking_pairs"] for f in group),
                             n_walking_pairs=sum(f["n_walking_pairs"] for f in group),
                             n_full_walking_trials=sum(f["n_full_walking_trials"] for f in group),
                             n_above_shuffle=sum(f["front_excess_pp"] > 0 for f in group),
                             n_front_bh=sum(f["front_excess_pp"] > 0 and f["front_bh_p"] < .05 for f in group))
            fields = ["full_trial_r1", "full_trial_walking_r1", "full_pooled_r1", "full_pooled_walking_r1",
                      "paired_on", "paired_off", "paired_delta",
                      "paired_walking_on", "paired_walking_off", "paired_walking_delta", "front_pct",
                      "shuffle_front_pct", "front_excess_pp"]
        for key in fields:
            stats_row[key] = effect_summary(group, key)
        groups.append(stats_row)
    return groups


def direction_tests(flies):
    """Two directional expectations, tested only in the activity-qualified cohort."""
    results = []
    for condition, field in (("light", "paired_walking_delta"), ("grid", "aligned_raw_deg_s")):
        valid = [f for f in flies if f["condition"] == condition and f["activity_pass"] and f[field] is not None]
        per_animal = defaultdict(list)
        for f in valid:
            if f["independent_id"] is not None:
                per_animal[f["independent_id"]].append(f[field])
        effects = [average(measured) for measured in per_animal.values()]
        total = sum(effects)
        count = 2 ** len(effects)
        at_least = sum(sum(v * s for v, s in zip(effects, signs)) >= total - 1e-12
                       for signs in itertools.product((-1, 1), repeat=len(effects)))
        results.append(dict(condition=condition, field=field, n_flies=len(effects),
                            positive_flies=sum(v > 0 for v in effects),
                            sample_ids=[f["sample"] for f in valid if f["independent_id"] is not None],
                            unconfirmed_tests=[f["sample"] for f in valid if f["independent_id"] is None],
                            mean_fly_effect=average(effects), sign_assignments=count if effects else 0,
                            raw_p=at_least / count if effects else None, holm_p=None))
    valid_tests = [r for r in results if r["raw_p"] is not None]
    for result, adjusted in zip(valid_tests, multiple_testing([r["raw_p"] for r in valid_tests], "holm")):
        result["holm_p"] = adjusted
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-repo", type=Path)
    args = parser.parse_args()
    old, source_hashes = prior_tables(args.prior_repo)
    sessions = old["sessions.csv"] + read_new("bar_sessions.csv") + read_new("grating_session.csv")
    flies = combined_flies(sessions, old["bar_states.csv"] + read_new("bar_states.csv"),
                           old["fixation.csv"] + read_new("bar_fixation.csv"),
                           old["grating_epochs.csv"] + read_new("grating_epochs.csv"))
    result = dict(prior_repository=REPOSITORY, revision=REVISION, prior_files_sha256=source_hashes,
                  flies=flies, groups=grouped(flies, "activity_pass") + grouped(flies, "all_formal"),
                  tests=direction_tests(flies))
    (DATA / "combined.json").write_text(json.dumps(result, ensure_ascii=False, allow_nan=False,
                                                   separators=(",", ":")) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
