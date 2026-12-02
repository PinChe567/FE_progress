"""Audit historical tracking runs outside the verified bar and grating cohorts.

Run with the FE data root as argument. The same state-1 tracking, walking and
turning definitions as the holder report are used on post-calibration traces.
The optional Numba fast path implements the same local-linear tricube LOWESS
(no residual reweighting); --reference uses the original statsmodels evaluator.
"""
import argparse
import csv
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import re
import sys

import numpy as np

try:
    from numba import njit
except ImportError:
    njit = None

REPORT = Path(__file__).resolve().parents[1]
TRACE = re.compile(r".+_trial_\d+\.csv$", re.I)
APRIL_BOOK = "data/device test/temp and activity 20260426-29.xlsx"


def local_linear(t, v):
    n = len(t)
    if n < 5 or t[-1] <= t[0]:
        return v.copy()
    fraction = min(1., max(5. / n, .5 / (t[-1] - t[0])))
    k = max(2, min(n, int(n * fraction + 1e-10)))
    result = np.empty_like(v)
    left = 0
    for i in range(n):
        x = t[i]
        while left + k < n and x > (t[left] + t[left+k]) * .5:
            left += 1
        radius = max(x - t[left], t[left+k-1] - x)
        sw = sx = sy = sxx = sxy = 0.
        nonzero = 0
        for j in range(left, left+k):
            dx = t[j] - x
            w = (1. - (abs(dx) / radius)**3)**3
            if w > 1e-12:
                nonzero += 1
            sw += w
            sx += w * dx
            sy += w * v[j]
            sxx += w * dx * dx
            sxy += w * dx * v[j]
        if nonzero < 2:
            result[i] = v[i]
        else:
            xm, ym = sx/sw, sy/sw
            result[i] = ym - xm * (sxy/sw - xm*ym) / max(1e-12, sxx/sw - xm*xm)
    return result


if njit is not None:
    local_linear = njit(local_linear)


def classify(assay, date, test, n):
    """Use the day-level experimental records, never a test number as an animal ID."""
    number = int(test.rsplit("_", 1)[-1]) if test.rsplit("_", 1)[-1].isdigit() else None
    day = f"data/{assay}/{date}/README.txt"
    session = f"data/{assay}/{date}/{test}/README.txt"
    if assay == "lightsheet":
        return "imaging", "", "", "imaging", "影像採集，無同場浮球軌跡 CSV。", ""
    if not n:
        return "no_trace", "", "", "", "無逐 trial 浮球追蹤 CSV。", ""
    if assay == "test":
        manual = (date == "20260113" and number == 10 or date in ("20260202", "20260310", "20260314")
                  or date == "20260421" and number == 3)
        if manual:
            return "bench", "", "", "", "無果蠅或人工轉球／去噪／震動測試。", day if date != "20260421" else "handoff.md"
        if date == "20261027":
            return ("pilot", "single_partial", "Oct27-sample1", "EPP 接觸浮球，holder 型號未填",
                    "CS 雌、sample 1，雙亮條；排定 10 個 trial，僅 trial 01 有軌跡，ON 前段缺錄。", session)
        return "test_unverified", "", "", "", "測試資料夾；缺少該次為真實果蠅並可歸入舊 holder 的佐證。", "handoff.md"
    if date < "20260423":
        return "uncalibrated", "", "", "", "早於 4/23 的 DIS 尺度未釐清。不可用固定 mm/s 門檻或速度與後期直接比較。", "handoff.md"
    if date == "20260426":
        tier = ("good", "low", "medium")[(number-1)//5]
        return ("prototype", "known_fly", f"Apr26-{tier}", "上下蓋＋風扇",
                "同一活力層的一隻果蠅連續做五場，每場三個 trial；三層共三隻。", f"{day} | {APRIL_BOOK}")
    if date in ("20260429", "20260430"):
        lid = number in ((3, 4) if date == "20260429" else (1, 4, 5, 8))
        fan = date == "20260429" or number >= 5
        fixture = ("上下蓋" if lid else "無蓋") + ("＋風扇" if fan else "、無風扇")
        return ("prototype", "session_only", "", fixture,
                "早期 holder 型式切換；無各 test 是否更換果蠅的對照表。", f"{day} | {APRIL_BOOK}")
    if date == "20260529":
        return ("pilot", "session_only", "", "型號未記錄", "日誌記錄 CS 雌，亮條 300 秒；與同日暗條場的個體關係未記錄。", day)
    if date == "20260623":
        return ("pilot", "session_only", "", "腦科 holder" if number == 3 else "原本 holder",
                "日誌 01/05 為原本 holder、實驗室燈關/開，03 為腦科 holder；各場個體關係未明。", day)
    return ("unidentified", "session_only", "", "型號未記錄", "有刺激期軌跡，個體身分與 holder 型號無可回查紀錄。", session)


def metrics(job):
    root, folder, reference = job
    code = root / "AI Outputs" / "code"
    sys.path[:0] = [str(code / "core"), str(code / "quality")]
    import traj
    from check import omega
    if not reference and njit is not None:
        traj._lw = local_linear
    results = []
    for f in sorted(folder.iterdir()):
        if not TRACE.fullmatch(f.name):
            continue
        d = traj.load(f)
        if "state" not in d or not np.any(d["state"] == 1):
            continue
        on = d.loc[d["state"] == 1, "time_s"]
        state = traj.state(d, 1, False, 0.)
        w = state["dt"]
        if not len(w) or w.sum() == 0:
            continue
        walking = state["walk"]
        yaw = np.abs(omega(state))
        turns = traj.bouts(yaw > 20., w, state["seg"], .1)
        results.append((float(w.sum()), float(w[walking].sum()), float(w[turns].sum()),
                        float(np.sum(state["vf"][walking]*w[walking])), float(np.sum(yaw[turns]*w[turns])),
                        float(on.min()), float(on.max())))
    return results


def summarize(parts):
    if not parts:
        return {}
    valid, walk, turn, length, angle, start, end = np.asarray(parts).T
    return dict(n_measured_trials=len(parts), valid_s_total=sum(valid), walk_s_total=sum(walk),
                mean_walk_s_trial=walk.mean(), mean_walk_pct=np.mean(100*walk/valid),
                mean_walk_mm_s=sum(length)/sum(walk) if sum(walk) else "",
                mean_turn_deg_s=sum(angle)/sum(turn) if sum(turn) else "",
                min_observed_on_start_s=min(start), max_observed_on_end_s=max(end))


def export(root, workers, reference):
    with (root / "AI Outputs/20261104_verified/tables/verified_trials.csv").open(encoding="utf-8-sig") as f:
        verified = {r["folder"].replace("\\", "/") for r in csv.DictReader(f)}
    rows, jobs, included = [], [], []
    for exp in sorted((root / "data").iterdir()):
        if not exp.is_dir() or exp.name in ("light grid", "device test"):
            continue
        for day in sorted(exp.iterdir()):
            if not day.is_dir() or not day.name.isdigit() or day.name >= "20261104":
                continue
            for folder in sorted(s for s in day.iterdir() if s.is_dir()):
                ref = folder.relative_to(root / "data").as_posix()
                if ref in verified:
                    continue
                count = sum(bool(TRACE.fullmatch(f.name)) for f in folder.iterdir())
                status, unit, subject, fixture, note, source = classify(exp.name, day.name, folder.name, count)
                row = dict(relative="data/"+ref, assay=exp.name, date=day.name, test=folder.name, n_trials=count,
                           status=status, subject_unit=unit, sample=subject, fixture=fixture, note=note, evidence=source)
                rows.append(row)
                if status in ("prototype", "pilot", "unidentified"):
                    jobs.append((root, folder, reference))
                    included.append(row)
    grouped = defaultdict(list)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for row, parts in zip(included, pool.map(metrics, jobs)):
            row.update(summarize(parts))
            print(row["relative"], row.get("n_measured_trials", 0), flush=True)
            if row["sample"]:
                grouped[row["sample"]].extend(parts)
    summary = []
    for sample, parts in grouped.items():
        ss = [r for r in rows if r["sample"] == sample]
        summary.append(dict(sample=sample, n_sessions=len(ss), fixture=ss[0]["fixture"],
                            status=ss[0]["status"], **summarize(parts)))
    for name, records in (("holder_early_sessions.csv", rows), ("holder_early_summary.csv", summary)):
        with (REPORT / "data" / name).open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(dict.fromkeys(k for row in records for k in row)))
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fe_root", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--reference", action="store_true")
    args = parser.parse_args()
    export(args.fe_root.resolve(), args.workers, args.reference)
