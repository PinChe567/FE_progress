"""Rebuild the older single-, double- and jump-bar inventory from the verified archive."""
import csv
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
ARCHIVE = WORKSPACE / "AI Outputs/20261104_verified/tables/verified_trials.csv"
OUTPUT = ROOT / "data/holder_historical_bar_audit.csv"

# Same date and ID in the two raw READMEs. P2/P3 are explicitly the same
# fly in their date-level README. Other P identities follow handoff A16.1.
REPEATED = {"J4": "S4", "W2": "W1", "P3": "P2"}
PILOT_SIDS = {"P1": 1, "P2": 1, "P4": 2, "P5": 1, "P6": 1, "P7": 1, "P8": 4}
STRICT_FIXED_BRIGHT = {"S1", "S3", "S4"}
STRICT_RANDOM_DARK = {"D8", "D9", "D11"}


def category(alias):
    if alias.startswith("D"):
        return "dark"
    if alias.startswith("S") or alias == "J0":
        return "bright"
    if alias == "J6":
        return "bright_jump_aroused"
    return {"P": "dark_pilot", "W": "bright_wind", "J": "bright_jump",
            "B": "bright_double", "I": "bright_inverted", "M": "bright_aroused"}[alias[0]]


CONDITIONS = {
    "bright": "正立單亮條。J0 的跳轉功能關閉。",
    "dark": "正立單暗條，依原始起始規則區分。",
    "dark_pilot": "早期正立單暗條，刺激 120 秒。原始參數與動物欄位紀錄較少。",
    "bright_wind": "正立 9° 單亮條與風喚醒，刺激 300 秒。",
    "bright_double": "正立 27° 雙亮條。",
    "bright_inverted": "倒立 27° 雙亮條，重建軌跡時需校正前後、左右兩軸。",
    "bright_aroused": "雄性，試驗前前腳接觸雌性，60 秒單亮條。",
    "bright_jump": "正立單亮條，刺激期間有 45° 跳轉。",
    "bright_jump_aroused": "雌性，先接觸雄性，單亮條刺激期間有 45° 跳轉。",
}


def field(readme, label):
    match = re.search(r"^" + re.escape(label) + r":[ \t]*(.*)$", readme, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else ""


def read_older_bars():
    grouped = defaultdict(list)
    with ARCHIVE.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            # The verified archive's audit/decisions.json records the explicit D5 exclusion.
            if row["date"] != "20261104" and row["id"] != "D5":
                grouped[row["id"]].append(row)

    audit = []
    for alias, trials in grouped.items():
        first = trials[0]
        relative = Path("data") / first["folder"]
        folder = WORKSPACE / relative
        date = first["date"]
        numbers = {int(r["trial"]) for r in trials}
        raw = {int(p.stem.split("_")[-1]) for p in folder.glob(f"{date}_trial_[0-9][0-9].csv")}
        if raw != numbers or len(numbers) != len(trials):
            raise ValueError(f"Raw trials and archived trials disagree for {alias}")
        valid = [float(row["full_valid_s"]) for row in trials]
        walk = [float(row["full_walk_s"]) for row in trials]
        if not all(0 <= seconds <= total and total > 0 for seconds, total in zip(walk, valid)):
            raise ValueError(f"Unusable stimulus-period tracking in {alias}")
        session_readme = folder / "README.txt"
        content = session_readme.read_text(encoding="utf-8-sig", errors="replace") if session_readme.exists() else ""
        source_id = field(content, "Sample ID / number")
        sample = REPEATED.get(alias, alias)
        cond = category(alias)
        if cond == "dark_pilot":
            sid = PILOT_SIDS[sample]
            source = "handoff.md A16.1"
            if alias in {"P2", "P3", "P4"}:
                source += " | data/dark-one dimensional experiment/20260521/README.txt"
            identity = "沿用交接的單隻紀錄；sid 為分析索引，原始場次未填 fly ID。"
            if sample == "P2":
                identity = "當日紀錄明載 test 01 與 02 同一隻；sid 為分析索引。"
        else:
            sid = int(source_id)
            source = (relative / "README.txt").as_posix()
            identity = "依原始日期及 sample ID 辨認個體。"
            if sample == "S4":
                identity = "J4 與 S4 日期和 sample ID 相同，保守合併；不重複增加隻數。"
            if sample == "W1":
                identity = "W1 與 W2 日期和 sample ID 相同，保守合併；不重複增加隻數。"
        matched = ""
        if alias in STRICT_FIXED_BRIGHT:
            matched = "bright_fixed"
        elif cond == "dark":
            matched = "dark_random" if alias in STRICT_RANDOM_DARK else "dark_fixed"
        note = CONDITIONS[cond] if cond != "bright" or alias == "J0" else "正立單亮條。"
        if alias in {"J0", "S2"}:
            note += "刺激 60 秒，結束期 2 秒。"
        audit.append(dict(alias=alias, sample=sample, date=date, sid=sid, source_sample_id=source_id,
                          relative=relative.as_posix(), condition=cond, posture=first["posture"],
                          n_trials=len(trials), matched_condition=matched, identity_note=identity,
                          identity_source=source, protocol_note=note,
                          mean_valid_s=mean(valid), mean_walk_s=mean(walk),
                          mean_walk_pct=mean(100 * w / v for w, v in zip(walk, valid))))
    return audit


if __name__ == "__main__":
    rows = read_older_bars()
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
