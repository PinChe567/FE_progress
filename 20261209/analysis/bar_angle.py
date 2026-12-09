"""Build compact per-test figures from daily recordings with the previous notebook methods."""
import ast
import argparse
import contextlib
import io
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from bar import sample_code
from bar_view import rows

REPORT = Path(__file__).resolve().parents[1]
FE = REPORT.parent
sys.path[:0] = [str(FE / "AI Outputs/code/core"), str(FE / "AI Outputs/analysis_tools")]
import traj
from run_20261104_complete import LocalOnly, execute

OLD_NOTEBOOK = FE / "data/dark-one dimensional experiment/dark_one_dimention.ipynb"
PHASES = ("on", "off")
METRICS = ("speed_mm_s", "speed_deg_s", "speed_ratio")


def units(values, scale):
    return np.rint(np.asarray(values) * scale).astype(int).tolist()


def sparse(values, scale):
    """Sorted nonempty flattened bins as index-delta, scaled value pairs."""
    flat = np.asarray(values).ravel()
    idx = np.flatnonzero(flat > 0)
    return np.column_stack((np.diff(idx, prepend=0), np.maximum(1, np.rint(flat[idx]*scale)))).astype(int).ravel().tolist()


def legacy(folder, state, trials, destination):
    # Execute the source cell through accumulation only. No notebook outputs are generated.
    source = "".join(json.loads(OLD_NOTEBOOK.read_text(encoding="utf8"))["cells"][11]["source"])
    tree = ast.parse(source)
    stop = next(i for i,node in enumerate(tree.body) if isinstance(node,ast.If) and ast.unparse(node.test) == "len(all_plot_data) == 0")
    tree.body = tree.body[:stop]
    opts = dict(date=folder.parent.name,test_num=folder.name[-2:],trial_list=trials,state=state,
                input_folder_path=str(folder),output_folder_path=destination)
    tree = LocalOnly(opts,colab=True).visit(tree)
    env = {"__name__":"bar_probability"}
    with contextlib.redirect_stdout(io.StringIO()):
        execute(tree,env,str(OLD_NOTEBOOK))
    if len(env["all_plot_data"]) != len(trials):
        raise ValueError(f"Incomplete notebook input in {folder} phase {state}")
    frame = pd.concat(env["all_plot_data"],ignore_index=True)
    if not np.isfinite(frame[["delta_time_s","azimuth_deg",*METRICS]]).all().all() or not (frame.delta_time_s>0).all():
        raise ValueError("Invalid notebook data")
    return frame


def probability_stage(frames):
    result = {s:{} for s in PHASES}
    xe = np.linspace(-180,180,73)
    for s, f in frames.items():
        sec = f.delta_time_s.sum()
        marg = 100*np.histogram(f.azimuth_deg,bins=xe,weights=f.delta_time_s)[0]/sec
        assert np.isclose(marg.sum(),100)
        result[s].update(seconds=round(sec,3),occupancy=units(marg,10000))
    for key, fallback in zip(METRICS,[10.,10.,5.]):
        ymax = float(np.percentile(np.concatenate([f[key] for f in frames.values()]),98)) or fallback
        ye = np.linspace(0,ymax,51)
        for s,f in frames.items():
            seconds = f.delta_time_s.sum()
            matrix = 100*np.histogram2d(f[key],f.azimuth_deg,bins=(ye,xe),weights=f.delta_time_s)[0]/seconds
            outside = float(100*f.loc[f[key]>ymax,"delta_time_s"].sum()/seconds)
            assert np.isclose(matrix.sum()+outside,100)
            result[s][key] = dict(high=round(ymax,6),outside=round(outside,3),cells=sparse(matrix,100000))
    return result


def radar(raw, q, state, start):
    angle = q["bar_raw"]
    edges = np.arange(-180,181,15)
    pct = 100*np.histogram(angle,bins=edges,weights=q["dt"])[0]/q["dt"].sum()
    assert np.isclose(pct.sum(),100)
    idx = np.searchsorted(raw.time_s.to_numpy(),q["t"])
    heading = raw.z_az_deg.to_numpy()[idx]
    theta = np.deg2rad(heading)
    dx,dy = raw.x_mm.to_numpy()[idx],raw.y_mm.to_numpy()[idx]
    dx,dy = dx*np.cos(theta)-dy*np.sin(theta),dx*np.sin(theta)+dy*np.cos(theta)
    paths = []
    for segment in np.unique(q["seg"]):
        use = np.flatnonzero(q["seg"]==segment)
        t = q["t"][use]-start
        x, y = np.cumsum(dx[use]),np.cumsum(dy[use])
        xs,ys = traj._lw(t,x),traj._lw(t,y)
        # Decimate the two display traces together after full-frame calculations. Retain both endpoints.
        take = np.unique(np.r_[0,np.searchsorted(t,np.arange(t[0],t[-1],.2)),len(t)-1])
        paths.append(np.column_stack((units(t[take],100),units(traj.wrap(heading[use][take]),10),
                      units(traj.wrap(q["hs"][use][take]),10),units(x[take],100),units(y[take],100),
                      units(xs[take],100),units(ys[take],100))).tolist())
    return dict(pct=units(pct,1000),paths=paths)


def initialize_seconds():
    return dict(total=np.zeros((21,36)),trials=np.zeros((21,36)),curve=[],angle_seconds=np.zeros(36))


def seconds_trial(agg,angle,speed,w):
    """Raw frame timing for descriptive heatmap; curves use equal-weight eligible trials."""
    positive = w>0
    w,angle,speed = w[positive],traj.wrap(angle[positive]),speed[positive]
    angleidx=np.clip(np.floor((angle+180)/10).astype(int),0,35)
    spidx=np.clip(np.floor(speed).astype(int),0,20)
    mat=np.bincount(spidx*36+angleidx,weights=w,minlength=756).reshape(21,36)
    counts=mat.sum(axis=0)
    means=np.divide(np.bincount(angleidx,weights=w*speed,minlength=36),counts,out=np.full(36,np.nan),where=counts>=.2)
    agg["total"]+=mat
    agg["trials"]+=mat>0
    agg["angle_seconds"]+=counts
    agg["curve"].append(means)


def seconds_finish(a):
    mat=a["total"]
    curves=np.asarray(a["curve"]);n=np.isfinite(curves).sum(axis=0)
    vals=np.divide(np.nansum(curves,axis=0),n,out=np.full(36,np.nan),where=n>=3)
    return dict(cells=sparse(mat,1000),nt=sparse(a["trials"],1),seconds=round(mat.sum(),3),
                curve=[round(v,3) if np.isfinite(v) else None for v in vals],counts=n.tolist(),
                angleSeconds=units(a["angle_seconds"],1000))


def compute(folder):
    meta=(folder/"README.txt").read_text("utf-8-sig")
    date=folder.parent.name
    sample=sample_code(date,meta,folder.name.rsplit("_",1)[1])
    paths=sorted(folder.glob(f"{date}_trial_[0-9][0-9].csv"))
    trials=[p.stem[-2:] for p in paths]
    assert len(paths)==10
    pmap={}; hist={}
    origin=traj.origin_deg(folder)
    for trial,p in zip(trials,paths):
        raw=traj.load(p)
        trialradar={}
        off_time=float(raw.time_s[raw.state==2].iloc[0])
        for number,s in enumerate(PHASES,1):
            q=traj.state(raw,number,False,origin)
            start=float(raw.time_s[raw.state==number].iloc[0])
            trialradar[s]=radar(raw,q,number,start)
            left=off_time-20 if s=="on" else off_time
            for window,ww in (("full",q["dt"]),("win",traj.clip_weights(q["t"],q["dt"],left,left+20))):
                for axis,angle in [("bearing",q["bar"]),("heading",q["hs"])]:
                    k=f"{window}-{axis}-{s}"
                    if k not in hist: hist[k]=initialize_seconds()
                    seconds_trial(hist[k],angle,q["speed"],ww)
        pmap[int(trial)]=trialradar
    with tempfile.TemporaryDirectory() as dest:
        f={s:legacy(folder,n,trials,dest) for n,s in enumerate(PHASES,1)}
        probability=probability_stage(f)
    return sample,dict(radar=pmap,probability=probability,seconds={k:seconds_finish(a) for k,a in hist.items()})


def main(report=REPORT, day=None):
    base=FE/"data/one dimensional experiment"
    roster=list(rows("bar_sessions.csv", report))
    folders=[base/r["date"].replace("-", "")/("one_d_test_"+r["test"]) for r in roster if not day or r['date']==day]
    out=report/"assets/bar-angle-data.js"
    data=json.loads(out.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';')) if day else {}
    with ProcessPoolExecutor(max_workers=3) as pool:
        data.update(pool.map(compute,folders))
    assert set(data)=={r['sample'] for r in roster}
    out.write_text("const BarAngleData="+json.dumps(data,separators=(",",":"),allow_nan=False)+";\n",encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument('--date')
    main(day=parser.parse_args().date)
