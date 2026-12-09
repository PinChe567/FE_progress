"""Fixation controls and random-start time courses for this week's single-bar tests."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys

import numpy as np

from bar import REPORT, WORKSPACE, info, sample_code
from bar_view import rows as csv_rows


def by_bin(angles, ends, dt):
    """Mean absolute bearing in consecutive 5-s windows, splitting crossing intervals."""
    cumulative = np.r_[0, np.cumsum(np.abs(angles) * dt)]
    times = np.r_[0, ends]
    bounds = np.arange(0, 61, 5)
    area = np.diff(np.interp(bounds, times, cumulative))
    width = np.diff(np.minimum(bounds, times[-1]))
    return np.divide(area, width, out=np.full_like(area, np.nan), where=width>0)


def walking_null(q, rng, draws):
    weight = q["dt"]*q["walk"]
    if weight.sum() < 5:
        return None
    # The prior walking-only control restarts at each continuous tracking segment.
    totals = np.zeros(draws,dtype=complex)
    for segment in np.unique(q["seg"]):
        use = q["seg"]==segment
        weights = weight[use]
        if not weights.any():
            continue
        angle = np.unwrap(np.deg2rad(q["bar"][use]))
        t, dt = q["t"][use], q["dt"][use]
        bins = np.floor((t-(t[0]-dt[0]))/2)
        starts = np.r_[0,np.flatnonzero(np.diff(bins))+1]
        ends = np.r_[starts[1:],len(t)]-1
        anchors = np.r_[angle[0], angle[ends[:-1]]]
        z = np.add.reduceat(weights*np.exp(1j*(angle-np.repeat(anchors,ends-starts+1))),starts)
        order = rng.random((draws,len(starts))).argsort(axis=1)
        signs = rng.choice([-1,1],size=order.shape)
        shifts = (angle[ends]-anchors)[order]*signs
        offsets = angle[0]+np.cumsum(shifts,axis=1)-shifts
        rotated = np.where(signs>0,z[order],np.conj(z[order]))*np.exp(1j*offsets)
        totals += rotated.sum(axis=1)
    return float(np.abs(totals).mean()/weight.sum())


def null_summary(job):
    sample, test, path, is_random = job
    sys.path.insert(0, str(WORKSPACE / "AI Outputs/code/core"))
    import traj
    raw = traj.load(path)
    q = traj.state(raw, 1, False, 0.)
    t, dt, angle = (q[key] for key in ("t", "dt", "bar"))
    increments = np.r_[0., (np.diff(angle)+180.)%360.-180.]
    block = np.floor((t-t[0])/2).astype(int)
    starts = np.r_[0, np.flatnonzero(np.diff(block))+1]
    ends = np.r_[starts[1:],len(dt)]
    lengths = ends-starts
    chunks = [np.arange(s,e) for s,e in zip(starts,ends)]
    anchor = np.r_[angle[0],angle[ends[:-1]-1]]
    local = np.exp(1j*np.deg2rad(angle-np.repeat(anchor,lengths)))
    moments = np.add.reduceat(dt*local,starts)
    rotations = np.add.reduceat(increments,starts)
    trial = int(path.stem[-2:])
    date = int(path.name.split("_", 1)[0])
    rng = np.random.default_rng(date*10000+int(test)*100+trial)
    draws = 1000
    order = np.empty((draws,len(starts)),dtype=int)
    signs = np.empty_like(order)
    for n in range(draws):
        order[n] = rng.permutation(len(starts))
        signs[n] = rng.choice([-1,1],len(starts))
    turns = rotations[order]*signs
    base = angle[0]+np.cumsum(turns,axis=1)-turns
    rotate = np.exp(1j*np.deg2rad(base))
    units = moments[order]
    rotated = rotate*np.where(signs>0,units,np.conj(units))
    mean_r = float(np.mean(np.abs(rotated.sum(axis=1))/dt.sum()))
    rec = {"null_r":[mean_r, walking_null(q,rng,draws)]}
    if is_random:
        origin = raw.loc[raw.state==1,"time_s"].iloc[0]
        observed = []
        for k in range(0,60,5):
            weights = traj.clip_weights(t,dt,origin+k,origin+k+5)
            observed.append(float(np.average(np.abs(angle),weights=weights)))
        sim = []
        for block_order, block_signs in zip(order,signs):
            idx = np.concatenate([chunks[i] for i in block_order])
            changes = increments[idx]*np.repeat(block_signs,lengths[block_order])
            rebuilt = (angle[0]+np.cumsum(changes)+180)%360-180
            weights = dt[idx]
            sim.append(by_bin(rebuilt,np.cumsum(weights),weights))
        rec["observed"] = observed
        rec["expected"] = np.mean(sim,axis=0).tolist()
    return sample,trial,rec


def build(report=REPORT):
    jobs = []
    for session in csv_rows("bar_sessions.csv", report):
        date = session["date"].replace("-", "")
        f = WORKSPACE/"data/one dimensional experiment"/date/("one_d_test_"+session["test"])
        meta = (f/"README.txt").read_text("utf-8-sig")
        sample = sample_code(date,meta,f.name.rsplit("_",1)[1])
        random = info(meta,"RANDOM_INITIAL_BAR_ANGLE")=="True"
        for p in sorted(f.glob(f"{date}_trial_[0-9][0-9].csv")):
            jobs.append((sample, f.name.rsplit("_",1)[1], p, random))
    flies = {}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for sample, _, result in pool.map(null_summary,jobs):
            flies.setdefault(sample,[]).append(result)
    out = {}
    for sample, rows in flies.items():
        means = []
        for i in range(2):
            values = [r["null_r"][i] for r in rows if r["null_r"][i] is not None]
            means.append(round(np.mean(values),5) if values else None)
        out[sample] = {"nullR":means}
        if "expected" in rows[0]:
            for var in ("observed","expected"):
                values = np.array([r[var] for r in rows])
                out[sample][var] = [np.round(values.mean(axis=0),3).tolist(),
                                    np.round(values.std(axis=0,ddof=1)/np.sqrt(len(rows)),3).tolist()]
    target = report/"assets"/"bar-control-data.js"
    target.write_text("const BarControls="+json.dumps(out,allow_nan=False,separators=(",",":"))+";\n",encoding="utf8")


if __name__=="__main__":
    build()
