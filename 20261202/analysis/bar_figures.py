"""Draw each original single-bar figure with all-time and walking-only R1 together."""
from io import BytesIO

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image, PngImagePlugin

from walking_r1 import ROOT, read_rows, report_data


FIG = ROOT / "figures"
PHASES = ("on", "off")
NAMES = {"light":"單亮條", "dark":"固定起始暗條", "random":"隨機起始暗條", "film":"行為攝影"}
COLORS = {"light":"#3679a3", "dark":"#b86136", "random":"#b86136"}
ALL, WALK, INK, GREY = "#376783", "#007664", "#203137", "#c8cdd1"
plt.rcParams.update({"font.family":["Microsoft JhengHei","DejaVu Sans"],"font.size":10,
                     "axes.unicode_minus":False, "axes.spines.top":False,"axes.spines.right":False,
                     "axes.labelcolor":INK,"axes.titlecolor":INK,"xtick.color":INK,"ytick.color":INK,
                     "axes.edgecolor":"#a7b4b6","figure.facecolor":"white", "savefig.dpi":145})


def sample(s, data):
    return data["sample-catalog"]["flies"][f"{s['date']}-{s['sid']}"]


def walking_pair(r):
    return r["paired"] and all(r["win"][st]["valid"] >= 18 and r["win"][st]["walkS"] >= 3
                               and r["win"][st]["Rwalk"] is not None for st in PHASES)


def group_pairs(groups, dest):
    fig, axs = plt.subplots(2, 3, figsize=(11.1,6.05))
    fig.subplots_adjust(left=.115,right=.98,bottom=.105,top=.815,wspace=.35,hspace=.55)
    fig.suptitle("關燈前後的航向集中度與行走比例",x=.52,y=.98,fontsize=16,weight="bold")
    fig.text(.52,.905,"ON 為刺激末 20 秒，OFF 為全暗首 20 秒。細線為單隻果蠅，粗線為各隻等權平均。",ha="center",color=INK)
    for fly_group, axes in zip(groups, axs):
        for ax, field, title in zip(axes, ["R","Rwalk","walk"], ["全時段 R₁","有效行走 R₁","行走時間 (%)"]):
            by_fly, n_trials = [], 0
            color = COLORS[fly_group[0]["group"]]
            for s in fly_group:
                rows = [r for r in s["rows"] if (walking_pair(r) if field=="Rwalk" else r["paired"])]
                if not rows:
                    continue
                y = [np.mean([r["win"][st][field] for r in rows]) for st in PHASES]
                ax.plot([0,1],y,"o-",markersize=3.5,lw=1,alpha=.52,color=color)
                by_fly.append(y)
                n_trials += len(rows)
            if by_fly:
                ax.plot([0,1],np.mean(by_fly,axis=0),"D-",markersize=4.8,lw=2.1,color=color)
            ax.set_title(f"{title}  ·  {n_trials} 對",fontsize=10.5,pad=6)
            ax.set_xticks([0,1],["ON","OFF"])
            ax.set(xlim=(-.12,1.12),ylim=(-.03,1.03) if field!="walk" else (-3,103))
            ax.set_yticks([0,.25,.5,.75,1] if field!="walk" else [0,25,50,75,100])
            ax.grid(axis="y",lw=.5,alpha=.28)
        axes[0].set_ylabel(NAMES[fly_group[0]["group"]]+f"（{len(fly_group)} 隻）",fontsize=11,weight="bold")
    fig.savefig(dest)
    plt.close(fig)


def headings(groups, dest):
    fig, axs=plt.subplots(1,3,figsize=(12.3,4.6),gridspec_kw={"width_ratios":[1.32,1,1]})
    fig.subplots_adjust(left=.055,right=.975,bottom=.205,top=.795,wspace=.35)
    fig.suptitle("刺激期方位分布與航向集中度",y=.985,fontsize=16,weight="bold")
    x=np.arange(-175,180,10)
    for group_idx, fly_group in enumerate(groups):
        rows=[r["full"]["on"] for s in fly_group for r in s["rows"]]
        occupancy=np.array([r["occupancy"] for r in rows])
        center,sem=np.mean(occupancy,axis=0),np.std(occupancy,axis=0,ddof=1)/np.sqrt(len(rows))
        label=NAMES[fly_group[0]["group"]]; color=COLORS[fly_group[0]["group"]]
        axs[0].plot(x,center,label=label,color=color,lw=1.5)
        axs[0].fill_between(x,center-sem,center+sem,color=color,alpha=.18,linewidth=0)
        offsets=np.linspace(-.15,.15,len(rows))
        for ax,field in zip(axs[1:],["R","Rwalk"]):
            usable=[(offset,r[field]) for offset,r in zip(offsets,rows) if r[field] is not None]
            if usable:
                xs,ys=zip(*usable)
                ax.scatter(group_idx+np.array(xs),ys,s=20,alpha=.72,color=color,edgecolors="white",linewidths=.45)
                ax.hlines(np.median(ys),group_idx-.28,group_idx+.28,colors=INK,linewidths=2)
            ax.text(group_idx,-.16,f"{label}\n{len(usable)}/{len(rows)} trial",ha="center",
                    va="center",fontsize=9,transform=ax.get_xaxis_transform())
    axs[0].set(title="條紋方位",xlabel="條紋方位 (°)",ylabel="每 10° 的停留時間 (%)",xlim=(-180,180),xticks=[-180,-90,0,90,180],ylim=(0,None))
    axs[0].legend(frameon=False,fontsize=9)
    for ax,title in zip(axs[1:],["全時段 R₁","有效行走 R₁"]):
        ax.set(title=title,xlim=(-.48,1.48),ylim=(-.025,1.025),xticks=[],yticks=[0,.25,.5,.75,1])
    for ax in axs:ax.grid(axis="y",lw=.5,alpha=.25)
    fig.savefig(dest)
    plt.close(fig)


def fixation():
    dest=FIG/"comparisons"/"fixation.png"
    # Preserve the published front-time and all-time shuffle panels byte-for-pixel.
    # The saved width also allows running this program repeatedly on the report itself.
    with Image.open(dest) as im:
        source_width=int(im.info.get("base_panel_width",im.width))
        original=im.crop((0,0,source_width,im.height)).convert("RGB")
    rows=sorted(read_rows("fixation.csv"),key=lambda r:r["sample"])
    width=780; height=original.height; dpi=145
    fig,ax=plt.subplots(figsize=(width/dpi,height/dpi),dpi=dpi)
    fig.subplots_adjust(left=.135,right=.95,top=.82,bottom=.22)
    x=np.arange(len(rows))
    ax.plot(x,[float(r["walking_R1"]) for r in rows],"o-",color=WALK,lw=1.4,markersize=4,label="有效行走實測")
    ax.plot(x,[float(r["walking_R1_shuffle_mean"]) for r in rows],"s--",color="#858c90",lw=1,markersize=3.6,label="有效行走打亂對照")
    ax.set(ylabel="有效行走 R₁",ylim=(0,1),yticks=[0,.2,.4,.6,.8,1])
    ax.set_xticks(x,[r["sample"]+"\n"+r["walking_R1_n_trials"]+"/10" for r in rows],fontsize=8.5)
    ax.set_xlabel("樣本與合格 trial 數",fontsize=9)
    ax.set_title("刺激期有效行走 R₁",fontsize=13,weight="bold",pad=12)
    ax.grid(axis="y",alpha=.22,lw=.6)
    ax.legend(frameon=False,loc="upper left",fontsize=8.5)
    buf=BytesIO();fig.savefig(buf,format="png",dpi=dpi);plt.close(fig)
    buf.seek(0)
    with Image.open(buf) as panel:
        result=Image.new("RGB",(source_width+panel.width,height),"white")
        result.paste(original,(0,0));result.paste(panel.convert("RGB"),(source_width,0))
    metadata=PngImagePlugin.PngInfo();metadata.add_text("base_panel_width",str(source_width))
    result.save(dest,pnginfo=metadata,optimize=True)


def scatter(ax, x, y, walking=False):
    ax.scatter(x,y,s=29 if walking else 32,marker="D" if walking else "o",linewidths=1.15,
               facecolors=WALK if walking else "none",edgecolors=WALK if walking else ALL,
               alpha=.86,zorder=4 if walking else 3,clip_on=False)


def posters(s, label, all_bins):
    rows=sorted(s["rows"],key=lambda r:r["trial"])
    pairs=[r for r in rows if r["paired"]]
    walkpairs=[r for r in rows if walking_pair(r)]
    fig,axs=plt.subplots(2,3,figsize=(12.3,6.85))
    fig.subplots_adjust(left=.075,right=.955,bottom=.12,top=.805,wspace=.43,hspace=.72)
    fig.suptitle(f"{label}  ·  {NAMES[s['group']]}  ·  test {s['test'][-2:]}",y=.985,fontsize=16,weight="bold")
    fig.text(.5,.922,f"ON 刺激末 20 秒，OFF 全暗首 20 秒。全時段 {len(pairs)} 對，有效行走 {len(walkpairs)} 對。",ha="center",color=INK)
    handles=[Line2D([],[],linestyle="none",marker="o",markerfacecolor="none",markeredgecolor=ALL,label="全時段 R₁"),
             Line2D([],[],linestyle="none",marker="D",markersize=5,color=WALK,label="有效行走 R₁")]
    fig.legend(handles=handles,loc="upper center",bbox_to_anchor=(.5,.906),ncol=2,frameon=False,fontsize=9.5)
    ax,walking,ratio=axs[0]
    for cohort,field,iswalking in [(pairs,"R",False),(walkpairs,"Rwalk",True)]:
        on=np.array([r["win"]["on"][field] for r in cohort]);off=np.array([r["win"]["off"][field] for r in cohort])
        scatter(ax,on,off,iswalking)
        y=np.array([np.log2((r["win"]["on"]["walk"]+1)/(r["win"]["off"]["walk"]+1)) for r in cohort])
        keep=(on>0)&(off>0)
        scatter(ratio,np.clip(np.log2(on[keep]/off[keep]),-3,3),np.clip(y[keep],-8,8),iswalking)
    walking.scatter([r["win"]["on"]["walk"] for r in pairs],[r["win"]["off"]["walk"] for r in pairs],s=24,color=ALL)
    for a,limit,label_x,label_y in [(ax,1,"ON R₁","OFF R₁"),(walking,100,"ON 行走 (%)","OFF 行走 (%)")]:
        a.plot([0,limit],[0,limit],"--",color="#999",lw=.8)
        a.set(xlim=(0,limit),ylim=(0,limit),xlabel=label_x,ylabel=label_y,xticks=[0,limit/2,limit],yticks=[0,limit/2,limit])
    ratio.add_patch(Rectangle((0,-8),3,8,color="#f3eaf1",zorder=0,lw=0))
    ratio.axvline(0,color="#aaa",lw=.8);ratio.axhline(0,color="#aaa",lw=.8)
    ratio.set(xlim=(-3,3),ylim=(-8,8),xlabel="log₂ (ON / OFF) R₁",ylabel="log₂ (ON / OFF) 行走",xticks=[-3,0,3],yticks=[-8,-4,0,4,8])
    for a,title in zip(axs[0],["A   航向集中度","B   行走時間","C   集中度與行走的變化"]):a.set_title(title,loc="left",fontsize=11,weight="bold")
    cs=[("#f5f8f8","#80b9b7","#14546b"),("#f5edf5","#b478bb","#50105b")]
    positions=np.arange(-20,20,2)
    for a,field,title,colors,vmin,vmax in zip(axs[1],["walking_pct","R1","walking_R1"],
         ["D   行走時間 (%)","E   全時段 R₁","F   有效行走 R₁"],[cs[0],cs[1],cs[1]],[0,.5,.5],[100,1,1]):
        values=[[all_bins[(label,s["test"][-2:],r["trial"],int(edge))][field] for edge in positions] for r in rows]
        m=np.array([[float(x) if x else np.nan for x in line] for line in values])
        cm=LinearSegmentedColormap.from_list(field,colors);cm.set_bad(GREY)
        im=a.imshow(m,aspect="auto",cmap=cm,vmin=vmin,vmax=vmax,extent=(-20,20,len(rows)+.5,.5),interpolation="nearest")
        a.axvline(0,color="white",lw=1.2)
        a.set_xticks([-20,-10,0,10,20]);a.set_yticks(range(1,len(rows)+1),[r["trial"] for r in rows],fontsize=8)
        a.set(xlabel="相對關燈時間 (s)",ylabel="Trial")
        a.set_title(title,fontsize=11,weight="bold",loc="left",pad=7)
        c=fig.colorbar(im,ax=a,pad=.025,fraction=.045,ticks=[vmin,(vmin+vmax)/2,vmax])
        if field!="walking_pct":c.ax.set_yticklabels(["≤0.5","0.75","1"])
        c.ax.tick_params(labelsize=8)
    fig.text(.075,.022,"每列一個 trial，每格 2 秒。灰格為資料不足或該格無有效行走。E、F 共用色階。C 的行走百分比在取比值前各加 1。",fontsize=9,color=INK)
    dest=FIG/"landmark"/label/("test-"+s["test"][-2:])/"on-off.png"
    fig.savefig(dest);plt.close(fig)


def main():
    data=report_data()
    sessions=data["landmark-data"]["sessions"]
    screening=data["screen-data"]["bar"]
    for kind in ["dark","random"]:
        for scope in ["all","active"]:
            groups=[[s for s in sessions if s["group"]==group and (scope=="all" or screening[s["key"]]["tier"]=="pass")]
                    for group in ["light",kind]]
            base=FIG/"comparisons"
            group_pairs(groups,base/f"pairs-{kind}-{scope}.png")
            headings(groups,base/f"heading-{kind}-{scope}.png")
    bins={(r["sample"],r["test"],int(r["trial"]),int(r["bin_start_s"])):r for r in read_rows("bar_r1_bins.csv")}
    for s in sessions:posters(s,sample(s,data),bins)
    fixation()


if __name__=="__main__":
    main()
