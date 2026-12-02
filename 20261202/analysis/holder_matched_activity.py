"""Compare walking in the single-bar cohorts matched for the recorded stimulus protocol."""
from collections import defaultdict
import math

import numpy as np

from quantify import adjust_holder_tests, read_table, walking_outcome_row, write_table


# Session README files and tracking CSVs were checked for a single closed-loop
# bar, no within-trial jump, 3 s initialization, 60 s ON, 20 s OFF and 2 s rest.
# Use full assay identity to exclude the separate A01/B01 filming sessions.
# All sessions used the same bar geometry. Later records explicitly report 18
# degrees (8 columns); the earliest records report only the geometry settings.
# The two random-start groups use the same +/-90 degree range.
COHORTS = {
    "bright_fixed": {
        "new": {"B03": "one_d_test_03", "B06": "one_d_test_06"},
        "old": {"S1": "one_d_test_01", "S3": "one_d_test_01", "S4": "one_d_test_02"},
    },
    "dark_fixed": {
        "new": {"B02": "one_d_test_02", "B05": "one_d_test_05"},
        "old": {
            "D1": "one_d_test_01", "D2": "one_d_test_02", "D3": "one_d_test_01",
            "D4": "one_d_test_01", "D6": "one_d_test_03", "D7": "one_d_test_04",
            "D10": "one_d_test_03",
        },
    },
    "dark_random": {
        "new": {"B01": "one_d_test_01", "B04": "one_d_test_04"},
        "old": {"D8": "one_d_test_01", "D9": "one_d_test_02", "D11": "one_d_test_04"},
    },
}


def matched_activity_tests():
    """Write per-fly means and the separate three-test Holm family for walking percentage."""
    trials = defaultdict(dict)
    for row in read_table("holder_walking_time_trials.csv"):
        key = row["sample"], row["test"], row["holder"], row["condition"]
        number = int(row["trial"])
        walked, valid = float(row["walk_s"]), float(row["valid_s"])
        if number in trials[key] or not (0 <= walked <= valid and math.isfinite(valid)):
            raise ValueError(f"Invalid walking data for {key}, trial {number}")
        trials[key][number] = walked, valid

    rng = np.random.default_rng(1201)
    inputs, tests = [], []
    for condition, cohorts in COHORTS.items():
        stimulus = condition.split("_")[0]
        percents = {"new": [], "old": []}
        seconds = {"new": [], "old": []}
        for holder, members in cohorts.items():
            for sample, test in members.items():
                key = sample, test, holder, stimulus
                durations = trials[key]
                if set(durations) != set(range(1, 11)):
                    raise ValueError(f"Expected all ten recorded trials for {key}")
                valid_percents = [100 * walked / valid for walked, valid in durations.values() if valid > 0]
                if not valid_percents:
                    raise ValueError(f"No tracked stimulus time for {key}")
                mean_percent = float(np.mean(valid_percents))
                mean_seconds = float(np.mean([walked for walked, valid in durations.values()]))
                percents[holder].append(mean_percent)
                seconds[holder].append(mean_seconds)
                inputs.append(dict(condition=condition, sample=sample, test=test, holder=holder,
                                   n_trials=len(durations), n_proportion_trials=len(valid_percents),
                                   mean_walk_pct=mean_percent, mean_walk_s=mean_seconds))
        row = walking_outcome_row(condition, percents, "pct", "pp", rng)
        row.update(new_mean_s=float(np.mean(seconds["new"])), old_mean_s=float(np.mean(seconds["old"])))
        tests.append(row)

    adjust_holder_tests(tests)
    write_table("holder_matched_activity_inputs.csv", inputs)
    write_table("holder_matched_activity_tests.csv", tests)
    return tests


if __name__ == "__main__":
    matched_activity_tests()
