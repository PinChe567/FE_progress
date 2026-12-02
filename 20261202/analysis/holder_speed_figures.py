"""Draw each holder speed figure from the same per-fly inputs used for inference."""
from math import sqrt
from statistics import mean, stdev
from xml.etree import ElementTree as ET

from holder_walking_time_figures import ROOT, LABELS, axis_scale, element, label, read_csv


METRICS = (("mean", "平均"), ("top50", "最快 50%"), ("top20", "最快 20%"))
WINDOWS = {
    "walk": ("行走速率", "mm/s"),
    "turn": ("轉向段的轉向速率", "°/s"),
    "turnAll": ("全程轉向速率", "°/s"),
}
GROUPS = (("old", "舊 holder", "#a9532e", -12), ("new", "新 holder", "#087568", 12))
FLY_COLORS = {"old": "#D8B6A6", "new": "#A1C9BF"}
CENTERS = (100, 205, 310)


def render_chart(condition, window, inputs):
    groups = {holder: [] for holder, *_ in GROUPS}
    for row in inputs:
        if row["condition"] == condition:
            values = [row[f"{window}_{metric}"] for metric, _ in METRICS]
            if all(v != "" for v in values):
                groups[row["holder"]].append((row["sample"], list(map(float, values))))
    speed_name, unit = WINDOWS[window]
    svg = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": "360pt", "height": "248.4pt",
                            "viewBox": "0 0 360 248.4", "role": "img", "aria-labelledby": "title description"})
    element(svg, "title", id="title").text = f"{LABELS[condition]} · {speed_name}"
    element(svg, "desc", id="description").text = "淺色細線連接同一隻果蠅的三個點。各組的深色粗線連接三欄的組平均，垂直誤差線為 ±1 SEM。"
    element(svg, "rect", x=0, y=0, width=360, height=248.4, fill="white")
    g = element(svg, "g", font_family="Arial,Microsoft JhengHei,sans-serif", fill="#263936")
    summaries = {}
    peak = 0
    for holder, flies in groups.items():
        if flies:
            summary = []
            for column in zip(*(values for _, values in flies)):
                average = mean(column)
                sem = stdev(column) / sqrt(len(column)) if len(column) > 1 else 0
                peak = max(peak, max(column), average + sem)
                summary.append((average, sem))
            summaries[holder] = summary
    tick_step, ticks = axis_scale(peak)

    def y(value):
        return round(201 - 179 * value / (tick_step * ticks), 3)

    for tick in range(ticks + 1):
        value = tick_step * tick
        line_y = y(value)
        element(g, "line", x1=54, x2=350, y1=line_y, y2=line_y, stroke="#dae1df", stroke_width=".65")
        label(g, 48, line_y + 3, f"{value:g}", anchor="end", size=9)
    label(g, 14, 113, f"{speed_name}（{unit}）", size=10, transform="rotate(-90 14 113)")
    for x, (_, name) in zip(CENTERS, METRICS):
        label(g, x, 219, name, size=10)

    for holder, name, color, shift in GROUPS:
        flies = sorted(groups[holder])
        for i, (sample, values) in enumerate(flies):
            # One constant offset per fly keeps its three measurements connected.
            offset = 9 * (i / (len(flies) - 1) - .5) if len(flies) > 1 else 0
            points = [(round(x + shift + offset, 3), y(v)) for x, v in zip(CENTERS, values)]
            fly = element(g, "g", id="fly-" + sample, data_sample=sample, data_holder=holder)
            element(fly, "title").text = f"{name} · {sample} · " + " / ".join(f"{v:.2f}" for v in values) + " " + unit
            element(fly, "polyline", points=" ".join(f"{x},{v}" for x, v in points), fill="none",
                    stroke=FLY_COLORS[holder], stroke_opacity=".55", stroke_width=".7")
            for x, v in points:
                element(fly, "circle", cx=x, cy=v, r=2.05, fill=FLY_COLORS[holder], fill_opacity=".88",
                        stroke="white", stroke_width=".35")
    for holder, name, color, shift in GROUPS:
        if holder in summaries:
            points = " ".join(f"{x + shift},{y(average)}"
                              for x, (average, _) in zip(CENTERS, summaries[holder]))
            trend = element(g, "g", data_mean_line=holder, fill="none", stroke_linejoin="round", stroke_linecap="round")
            element(trend, "title").text = f"{name} · 各欄組平均"
            element(trend, "polyline", points=points, stroke="white", stroke_width=4.4)
            element(trend, "polyline", points=points, stroke=color, stroke_width=2.8)
    for holder, name, color, shift in GROUPS:
        for center, (average, sem) in zip(CENTERS, summaries.get(holder, [])):
            x = center + shift
            summary = element(g, "g", data_summary=holder)
            element(summary, "title").text = f"{name} · {average:.2f} ± {sem:.2f} {unit}"
            top, bottom, center_y = y(average + sem), y(average - sem), y(average)
            element(summary, "path", d=f"M{x} {top} V{bottom} M{x-3} {top} h6 M{x-3} {bottom} h6",
                    fill="none", stroke=color, stroke_width=1.5)
            element(summary, "line", x1=x-6, x2=x+6, y1=center_y, y2=center_y, stroke=color,
                    stroke_width=3.8, stroke_linecap="round")
        x = 132 if holder == "new" else 243
        element(g, "line", x1=x-36, x2=x-22, y1=235, y2=235, stroke=color, stroke_width=3.1,
                stroke_linecap="round")
        label(g, x+3, 238, f"{name}（n={len(groups[holder])}）", size=8.7, fill=color)
    ET.ElementTree(svg).write(ROOT / "figures" / "holder" / f"{condition}-{window}.svg",
                              encoding="utf-8", xml_declaration=True)


def render_speeds():
    walking = read_csv("holder_walking_inputs.csv")
    turning = read_csv("holder_turning_inputs.csv")
    for condition in LABELS:
        for window in WINDOWS:
            render_chart(condition, window, walking if window == "walk" else turning)
