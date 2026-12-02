"""Draw holder walking duration and proportion from per-fly and permutation-test tables."""
from collections import defaultdict
import csv
import math
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
LABELS = {"all": "全部刺激", "bars": "單條合計", "bright": "單亮條",
          "dark": "單暗條", "grid": "光柵"}
GROUPS = (("new", "新 holder", "#087568", 173), ("old", "舊 holder", "#a9532e", 380))


def element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})


def label(parent, x, y, value, size=13, anchor="middle", **attrs):
    text = element(parent, "text", x=x, y=y, text_anchor=anchor, font_size=size, **attrs)
    text.text = value


def read_csv(filename):
    with (ROOT / "data" / filename).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def axis_scale(high):
    target_step = max(high, 1) / 4
    magnitude = 10 ** math.floor(math.log10(target_step))
    step = next(magnitude * factor for factor in (1, 2, 2.5, 5, 10) if magnitude * factor >= target_step)
    return step, max(1, math.ceil(max(high, 1) / step))


def spread_dots(observations):
    """Keep nearby observations distinguishable without using horizontal position as data."""
    offsets = [0] + [sign * k * 9 for k in range(1, len(observations)) for sign in (-1, 1)]
    placed = []
    for y, row in sorted(observations, key=lambda item: (item[0], item[1]["sample"])):
        offset = next(dx for dx in offsets if all(math.hypot(x - dx, old_y - y) >= 8.5 for x, old_y in placed))
        placed.append((offset, y))
        yield offset, y, row


def group_marks(g, test, rows, group, name, color, center, scale, unit, *, overlay_mean=False):
    value_field = f"mean_walk_{unit}"
    suffix = "%" if unit == "pct" else " 秒"
    observations = [(scale(float(row[value_field])), row) for row in rows]
    point_center = center if overlay_mean else center - 16
    for offset, y, row in spread_dots(observations):
        dot = element(g, "circle", cx=point_center + offset, cy=round(y, 4), r=3.8,
                      fill=color, fill_opacity=".44" if overlay_mean else ".77", stroke="#fff", stroke_width=".8")
        value = float(row[value_field])
        n_trials = row.get("n_proportion_trials", row["n_trials"]) if unit == "pct" else row["n_trials"]
        element(dot, "title").text = f"{name} · {row['sample']} · {n_trials} 個 trial · 平均 {value:.2f}{suffix}"
    mean = float(test[f"{group}_mean_{unit}"])
    raw_sem = test[f"{group}_sem_{unit}"]
    sem = float(raw_sem) if raw_sem else None
    x, y = (center if overlay_mean else center + 32), scale(mean)
    if sem is not None:
        top, bot = scale(mean + sem), scale(mean - sem)
        element(g, "path", d=f"M{x} {top} V{bot} M{x-4} {top} h8 M{x-4} {bot} h8",
                stroke=color, stroke_width=1.6, fill="none")
    if overlay_mean:
        # Keep hover details on the underlying flies accessible through the mean bar.
        bar = element(g, "g", data_mean=group, pointer_events="none", stroke_linecap="round")
        element(bar, "line", x1=x-32, x2=x+32, y1=y, y2=y, stroke="white", stroke_width=6)
        element(bar, "line", x1=x-32, x2=x+32, y1=y, y2=y, stroke=color, stroke_width=4.4)
    else:
        element(g, "line", x1=x-11, x2=x+11, y1=y, y2=y, stroke=color, stroke_width=3.4)
    return mean, sem


def format_p(p):
    if p < .0001:
        return f"{p:.2g}"
    return f"{p:.4f}" if p < .1 else f"{p:.3f}"


def draw_chart(test, inputs, metric="time"):
    condition = test["condition"]
    proportion = metric == "proportion"
    unit = "pct" if proportion else "s"
    value_field = f"mean_walk_{unit}"
    data = defaultdict(list)
    for row in inputs:
        data[row["holder"]].append(row)
    svg = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "viewBox": "0 0 520 330",
                            "width": "520", "height": "330", "role": "img",
                            "aria-labelledby": "chart-title chart-desc"})
    title = LABELS[condition] + (" · 平均有效行走比例" if proportion else " · 平均有效行走時間")
    element(svg, "title", id="chart-title").text = title
    observation = ("每點是一隻果蠅各 trial 的行走比例平均。每個 trial 以有效行走秒數除以有效追蹤秒數再乘以 100。"
                   if proportion else "散點是一隻果蠅在刺激期每個 trial 的平均有效行走秒數。")
    detail = observation + "粗橫線為組平均，誤差線為 ±1 SEM。"
    element(svg, "desc", id="chart-desc").text = detail
    element(svg, "rect", x=0, y=0, width=520, height=330, fill="#ffffff")
    g = element(svg, "g", font_family="Arial,Microsoft JhengHei,PingFang TC,sans-serif", fill="#263936")
    label(g, 260, 24, title, size=19, font_weight="bold")
    label(g, 260, 45, "每點為一隻果蠅的 trial 平均，粗橫線為組平均，誤差線為 ±1 SEM。", size=13)

    if test["raw_p"]:
        raw, adjusted = float(test["raw_p"]), float(test["holm_p"])
        raw_marker = "***" if raw < .001 else "**" if raw < .01 else "*" if raw < .05 else "ns"
        label(g, 274, 66, f"Holm {test['marker']} · p={format_p(adjusted)}", font_weight="bold", fill="#193e35")
        label(g, 274, 82, f"原始 {raw_marker} · p={format_p(raw)}", size=12)
        element(g, "path", d="M173 95 V89 H380 V95", fill="none", stroke="#667970")
    else:
        label(g, 260, 75, "舊光柵的光流量尺待核對，本圖缺少可用相同門檻判定行走的舊組個體。", size=12)

    if proportion:
        step, nticks = 25, 4
    else:
        peak = max(float(r[value_field]) for r in inputs)
        for group, _, _, _ in GROUPS:
            if data[group]:
                peak = max(peak, float(test[group + "_mean_s"]) + float(test[group + "_sem_s"] or 0))
        step, nticks = axis_scale(peak)
    def scale(value):
        return 239 - 133 * value / (step * nticks)
    if proportion:
        label(g, 12, 95, "行走 (%)", anchor="start", size=12)
    else:
        label(g, 12, 104, "秒 / trial", anchor="start", size=12)
    for i in range(nticks + 1):
        y = scale(i * step)
        element(g, "line", x1=51, x2=501, y1=y, y2=y, stroke="#adbcb8" if i == 0 else "#dee6e3")
        label(g, 44, y + 4, f"{i * step:g}", anchor="end", size=12)

    for group, name, color, center in GROUPS:
        rows = data[group]
        label(g, center, 260, f"{name}（n = {len(rows)}）", fill=color, font_weight="bold")
        if not rows:
            label(g, center, 178, "無同尺度個體", size=13, fill="#687773")
            continue
        mean, sem = group_marks(g, test, rows, group, name, color, center, scale, unit, overlay_mean=True)
        if proportion:
            number = f"{mean:.2f}% ± {sem:.2f} 個百分點" if isinstance(sem, float) else f"{mean:.2f}%"
        else:
            number = f"{mean:.2f} ± {sem:.2f} 秒" if isinstance(sem, float) else f"{mean:.2f} 秒"
        label(g, center, 278, number, size=12)

    if proportion:
        label(g, 260, 301, "每個 trial 的比例 = 有效行走秒數 ÷ 有效追蹤秒數 × 100%。", size=12)
    else:
        valid_labels = []
        for group, name, _, _ in GROUPS:
            if data[group]:
                valid = sum(float(r["mean_valid_s"]) for r in data[group]) / len(data[group])
                valid_labels.append(f"{name} {valid:.1f} 秒")
        label(g, 260, 301, "每 trial 有效追蹤時間的組平均：" + "、".join(valid_labels) + "。", size=12)
    foot = {"all": "兩組合計的刺激與時長不同。本圖納入可換算為相同速度單位的紀錄。",
            "grid": "新組取 255 秒光柵刺激期，含靜止與移動。舊組 22 場另做方向反應分析。"}
    label(g, 260, 320, foot.get(condition, "每個 trial 取單條刺激呈現期，包含追蹤有效但行走時間為零的 trial。"), size=12)
    path = ROOT / "figures" / "holder" / f"{condition}-walking-{metric}.svg"
    ET.ElementTree(svg).write(path, encoding="utf-8", xml_declaration=True)


def render_matched():
    tests = {r["condition"]: r for r in read_csv("holder_matched_activity_tests.csv")}
    inputs = defaultdict(list)
    for row in read_csv("holder_matched_activity_inputs.csv"):
        inputs[row["condition"], row["holder"]].append(row)
    panels = [("bright_fixed", "固定起始單亮條"), ("dark_fixed", "固定起始單暗條"),
              ("dark_random", "隨機起始單暗條")]
    svg = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "viewBox": "0 0 900 390",
                            "width": "900", "height": "390", "role": "img",
                            "aria-labelledby": "chart-title chart-desc"})
    title = "相同單條刺激設定下的有效行走比例"
    element(svg, "title", id="chart-title").text = title
    element(svg, "desc", id="chart-desc").text = "三欄依條紋明暗及起始方式比對。各組的散點代表每隻果蠅的 trial 平均。粗橫線為組平均，誤差線為 ±1 SEM。"
    element(svg, "rect", x=0, y=0, width=900, height=390, fill="white")
    g = element(svg, "g", font_family="Arial,Microsoft JhengHei,PingFang TC,sans-serif", fill="#263936")
    label(g, 450, 25, title, size=20, font_weight="bold")
    label(g, 450, 48, "各場皆採 3 秒起始期、60 秒刺激期、20 秒全暗期，bar 寬設定相符。每點為一隻果蠅。", size=14)
    label(g, 13, 131, "行走 (%)", anchor="start", size=12)

    def scale(percent):
        return 293 - 149 * percent / 100

    for i, (condition, panel_name) in enumerate(panels):
        test = tests[condition]
        left = 50 + 281 * i
        center = left + 129
        label(g, center, 77, panel_name, size=16, font_weight="bold")
        if test["raw_p"]:
            label(g, center, 99, f"Holm {test['marker']} · p={format_p(float(test['holm_p']))}",
                  font_weight="bold", fill="#193e35")
            label(g, center, 118, f"原始 p={format_p(float(test['raw_p']))}", size=12)
            element(g, "path", d=f"M{left+68} 133 V127 H{left+190} V133", fill="none", stroke="#667970")
        else:
            label(g, center, 107, "此條件缺少組間對照", size=13)

        for tick in [0, 25, 50, 75, 100]:
            y = scale(tick)
            element(g, "line", x1=left, x2=left + 258, y1=y, y2=y, stroke="#adbcb8" if tick == 0 else "#dee6e3")
            if i == 0:
                label(g, left-6, y+4, str(tick), anchor="end", size=12)
        for (group, name, color, _), x_offset in zip(GROUPS, [68, 190]):
            x = left + x_offset
            rows = inputs[condition, group]
            label(g, x, 316, f"{name}（n = {len(rows)}）", fill=color, font_weight="bold")
            if not rows:
                label(g, x, 228, "無符合條件資料", size=12, fill="#687773")
                continue
            mean, _ = group_marks(g, test, rows, group, name, color, x, scale, "pct")
            label(g, x, 336, f"平均 {mean:.2f}%", size=12)

    label(g, 450, 358, "每個 trial 以刺激期的有效行走秒數 ÷ 有效追蹤秒數 × 100% 計算，再平均同隻果蠅的 trial。", size=13)
    label(g, 450, 380, "粗橫線為組平均，誤差線為 ±1 SEM。Holm 校正涵蓋圖中有新舊組對照的正式單條條件。", size=13)
    path = ROOT / "figures" / "holder" / "matched-walking-proportion.svg"
    ET.ElementTree(svg).write(path, encoding="utf-8", xml_declaration=True)


def render_all():
    for metric in ("time", "proportion"):
        inputs = read_csv(f"holder_walking_{metric}_inputs.csv")
        for test in read_csv(f"holder_walking_{metric}_tests.csv"):
            draw_chart(test, [r for r in inputs if r["condition"] == test["condition"]], metric)
    render_matched()


if __name__ == "__main__":
    render_all()
