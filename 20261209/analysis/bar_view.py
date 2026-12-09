"""Make the offline single-bar viewer's compact display data from this week's CSVs."""
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def rows(name, report=ROOT):
    with (report / "data" / name).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def rounded(value, digits):
    return round(float(value), digits) if value else None


def build(report=ROOT):
    flies = {}
    for row in rows("bar_states.csv", report):
        fly = flies.setdefault(row["sample"], {"condition": row["condition"], "trials": {}})
        trial = fly["trials"].setdefault(int(row["trial"]), {"states": {}, "windows": {}, "points": []})
        window = "states" if row["window"] == "full" else "windows"
        trial[window][row["state"]] = [
            rounded(row[key], digits) for key, digits in (
                ("valid_s", 4), ("walking_s", 4), ("walking_pct", 2),
                ("R1", 6), ("walking_R1", 6), ("bearing_deg", 4),
                ("walking_bearing_deg", 4), ("front_pct", 2), ("mean_abs_bearing_deg", 2))
        ]
    for row in rows("bar_sessions.csv", report):
        flies[row["sample"]].update(test=row["test"], date=row["date"], operator=row.get("operator",""))
    for row in rows("bar_trials.csv", report):
        trial = flies[row["sample"]]["trials"][int(row["trial"])]
        trial["start"] = rounded(row["start_angle_deg"], 3)
        trial["paired"] = bool(int(row["paired"]))
        trial["walkPaired"] = bool(int(row["walking_pair"]))
    for row in rows("bar_fixation.csv", report):
        flies[row["sample"]]["fixation"] = {k: rounded(row[k], 5) for k in (
            "observed_pct","null_mean_pct","null_low_pct","null_high_pct","p_one_tailed","p_BH","R1","walking_R1")}

    for row in rows("bar_trajectory.csv", report):
        trial = flies[row["sample"]]["trials"][int(row["trial"])]
        # One second-bin center and its plotted coordinates. Use CSVs for full precision.
        stage = 0 if row["state"] == "on" else 1
        trial["points"].append([
            stage, int(row["segment"]), rounded(row["relative_s"], 2),
            rounded(row["x_mm"], 2), rounded(row["y_mm"], 2),
            rounded(row["bearing_deg"], 1), rounded(row["walking_bearing_deg"], 1),
        ])
    for fly in flies.values():
        for trial in fly["trials"].values():
            trial["points"].sort(key=lambda point: (point[2], point[1]))

    target = report / "assets" / "bar-view-data.js"
    target.write_text("const BarViewData=" + json.dumps(flies, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")) + ";\n", encoding="utf8")


if __name__ == "__main__":
    build()
