"""Rebuild the grating gallery figures from the published stimulation intervals."""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from quantify import grating_fit

ROOT = Path(__file__).resolve().parents[1]
STYLES = {"A02": ("#4f595d", "o", "-"), "A03": ("#935f42", "D", "--"), "B07": ("#315f91", "^", ":")}
METRICS = {"y": ("fly_deg_s", "移動時的果蠅轉速"), "delta": ("delta_deg_s", "相對移動前的轉速變化")}
COEFFICIENTS = [("pearson_r", "Pearson r"), ("spearman_rho", "Spearman ρ"), ("r2", "線性迴歸 R²")]


def render(path, data, sample, trial, metric, view):
    column, description = METRICS[metric]
    if sample != "all":
        data = data[data["sample"] == sample]
    if trial != "all":
        data = data[data.trial == int(trial)]
    data = data.dropna(subset=["grating_deg_s", column])
    groups = list(data.groupby("sample", sort=True))
    epoch_plot = view == "epochs"
    fig, axes = plt.subplots(1, 1 if epoch_plot else 3, squeeze=False, figsize=(10.5, 5.4))
    axes = axes[0]
    fig.subplots_adjust(left=.085, right=.985, top=.78, bottom=.255, wspace=.32)
    scope = "全部樣本" if sample == "all" else sample
    period = "全部 trial" if trial == "all" else f"trial {int(trial):02}"
    fig.text(.048, .935, f"{scope}  ·  {period}  ·  {description}", color="#173b39", weight="bold", fontsize=17)
    fig.text(.048, .875, "每點為一段 5 秒光柵刺激，直線為各隻的線性迴歸。" if epoch_plot
             else "每點為一個 trial，每個係數使用該 trial 內的刺激段。", fontsize=10, color="#536b67")
    for ax in axes:
        ax.spines[["right", "top"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#a1b1ad")
        ax.tick_params(labelsize=9, length=3, color="#7d8e88")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e0e7e3", lw=.7)
    if epoch_plot:
        ax = axes[0]
        ax.axvline(0, color="#bac9c5", lw=.75)
        ax.axhline(0, color="#9daba6", lw=.8)
        ax.set(xlim=(-40, 40), xticks=range(-36, 37, 6), xlabel="光柵設定速度（°/s）", ylabel=description+"（°/s）")
    else:
        for ax, (field, name) in zip(axes, COEFFICIENTS):
            lower = 0 if field == "r2" else -1
            ax.set(xlim=(.62,3.38), ylim=(lower-.03,1.03), xticks=[1,2,3],
                   xticklabels=["01","02","03"], yticks=np.arange(lower,1.01,.5), xlabel="trial 編號")
            ax.set_title(name, loc="left", fontsize=12, weight="bold", color="#173b39", pad=8)
    for i, (fly, batch) in enumerate(groups):
        color, marker, line = STYLES[fly]
        style = dict(marker=marker, facecolors="white" if marker=="D" else color,
                     edgecolors=color, linewidths=1.15, zorder=3)
        x,y = batch.grating_deg_s.to_numpy(), batch[column].to_numpy()
        fit = grating_fit(x,y)
        if epoch_plot:
            ax.scatter(x,y,s=26,alpha=.78,**style)
            if len(x)>=2 and np.ptp(x)>0:
                m,b = np.polyfit(x,y,1)
                ends = np.array([min(x),max(x)])
                ax.plot(ends,m*ends+b,ls=line,color=color,lw=1.2)
        else:
            offset = (list(STYLES).index(fly)-1)*.10
            for t, subset in batch.groupby("trial"):
                values = grating_fit(subset.grating_deg_s, subset[column])
                for ax, (field, _) in zip(axes, COEFFICIENTS):
                    if values[field] is not None:
                        ax.scatter(t+offset,values[field],s=43,**style)
        legend_x = .055+i*.327
        fig.add_artist(plt.Line2D([legend_x], [.103], transform=fig.transFigure, color=color, marker=marker,
                                 markerfacecolor="white" if marker=="D" else color, markersize=5, ls="none"))
        fig.text(legend_x+.014,.092,f"{fly}   ·   {len(batch)} 段",color=color,weight="bold",fontsize=10)
        values = ["—" if fit[k] is None else f"{fit[k]:.3f}" for k,_ in COEFFICIENTS]
        fig.text(legend_x-.005,.048,f"r  {values[0]}     ρ  {values[1]}     R²  {values[2]}",color=color,fontsize=9.5)
    fig.savefig(path,format="svg",metadata={"Date": None, "Title": f"{scope} {period} {description}"})
    plt.close(fig)


if __name__ == "__main__":
    fonts=[f for f in ["Microsoft JhengHei", "Noto Sans CJK TC", "DejaVu Sans"] if f in font_manager.get_font_names()]
    plt.rcParams.update({"font.family":fonts,"svg.fonttype":"none","svg.hashsalt":"grating-correlation"})
    epochs=pd.read_csv(ROOT/"data"/"grating_epochs.csv")
    figures=pd.read_csv(ROOT/"figures"/"figure-index.csv")
    for filename in figures.loc[figures.figure_type=="光柵速度相關","path_from_repository_root"]:
        match=re.fullmatch(r"figures/grating/([^/]+)/correlation/(all|\d+)-(y|delta)-(epochs|trials)\.svg",filename)
        if not match:
            raise ValueError(f"Unrecognized grating gallery filename: {filename}")
        render(ROOT/filename,epochs,*match.groups())
