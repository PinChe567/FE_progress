"""Light-grid notebook readouts from the formal recordings, preserving the fly as group unit."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import correlate
from scipy.stats import gaussian_kde, linregress

ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT.parent/'data/light grid/light grid.ipynb'
ASSET=ROOT/'assets/notebook-grid-data.js'
COLS=['sv','sa','fv','fa']
PAIRS=[('sv','fv'),('sa','fv'),('sv','fa'),('sa','fa')]
SPEEDS=np.r_[-np.arange(36,0,-6),np.arange(6,37,6)]
TIMES=np.linspace(0,5,100)
LAGS=np.linspace(-.5,.5,41)


def clean(x,n=6):
    if isinstance(x,(list,np.ndarray)):return [clean(v,n) for v in x]
    return round(float(x),n) if np.isfinite(x) else None


def read_trial(path):
    wanted=['time_s','z_az_deg','block_id','sti_speed','sti_dir','sti_acc','z_deg']
    d=pd.read_csv(path,usecols=lambda c:c in wanted)
    t=d.time_s;dt=t.diff().fillna(.016).replace(0,.016)
    if (dt<=0).any():raise ValueError(f'Nonmonotonic time: {path}')
    win=max(1,round(1/dt.median()))
    head=pd.Series(np.rad2deg(np.unwrap(np.deg2rad(d.z_az_deg))))
    smooth=lambda s:s.rolling(win,center=True,min_periods=1).mean()
    fly=smooth(head.diff()/dt)
    acc=smooth(fly.diff()/dt)
    stim=2.25*d.sti_speed*d.sti_dir.where(d.sti_dir.isin([-1,1]),0)
    stim_acc=d.sti_acc*2.25 if 'sti_acc' in d else stim.diff()/dt
    allframes=pd.DataFrame(dict(sv=stim,sa=stim_acc.fillna(0),fv=fly,fa=acc))
    moving=~d.block_id.isin([0,5,9])
    frame=allframes[moving & d.z_deg.notna()].dropna()
    # Cell 4 derives cycle_id from rest-to-stimulus transitions before masking.
    cycle=(d.block_id.ne(0)&d.block_id.shift().eq(0)).cumsum()
    keep=~d.block_id.isin([0,9]) & cycle.isin([1,2,3]) & fly.notna()
    runs=[(allframes.sv.iloc[g].to_numpy(),fly.iloc[g].to_numpy(),dt.iloc[g].to_numpy())
          for g in np.split(np.flatnonzero(keep),np.flatnonzero(np.diff(np.flatnonzero(keep))!=1)+1) if len(g)>1]
    # Cell 6 uses gradient and centred rolling means for the resampled waveforms.
    v=pd.Series(np.gradient(d.z_az_deg,t)).rolling(win,center=True).mean().fillna(0)
    va=pd.Series(np.gradient(v,t)).rolling(win,center=True).mean().fillna(0)
    motion_acc=np.gradient(stim,t)
    waves=[]
    for _,idx in d.groupby(d.block_id.ne(d.block_id.shift()).cumsum(),sort=False).indices.items():
        if not moving.iloc[idx[0]]:continue
        rel=t.iloc[idx].to_numpy()-t.iloc[idx[0]]
        if rel[-1]<4.5:continue
        take=rel<=5; times=rel[take]
        if len(times)<2:continue
        from scipy.interpolate import interp1d
        vals=[interp1d(times,y.iloc[idx].to_numpy()[take],fill_value='extrapolate')(TIMES) for y in [v,va]]
        waves.append((round(float(stim.iloc[idx].mean())),float(motion_acc[idx[take]].mean()),vals))
    return frame,runs,waves


def corr(d,method):
    return clean(d[COLS].corr(method=method).to_numpy())


def binned(d,x,y):
    bins=pd.cut(d[x],bins=50)
    group=d.groupby(bins,observed=True)[y]
    g=group.mean()
    xy=[[k.mid,v] for k,v in g.items() if np.isfinite(v)]
    if len(xy)<2:return dict(points=clean(xy),sem=clean(group.sem().to_numpy()),r2=None,slope=None,intercept=None)
    xval,yval=np.array(xy).T
    fit=linregress(xval,yval)
    return dict(points=clean(xy),sem=clean(group.sem().to_numpy()),r2=clean(fit.rvalue**2) if np.ptp(yval)>0 else None,slope=clean(fit.slope),intercept=clean(fit.intercept))


def lag_curve(runs):
    period=np.median(np.concatenate([r[2] for r in runs]))
    lim=max(1,round(.5/period))
    offsets=np.arange(-lim,lim+1)
    terms=np.zeros((6,len(offsets)))
    for x,y,_ in runs:
        cross=correlate(y,x,mode='full',method='fft');n=len(x)
        curs=[np.r_[0,np.cumsum(v)] for v in [x,y,x*x,y*y]]
        good=np.abs(offsets)<n; lag=offsets[good]
        a=np.maximum(0,-lag);b=np.minimum(n,n-lag)
        c=a+lag;e=b+lag
        sx,sy,sxx,syy=curs
        terms[:,good]+=np.array([b-a,sx[b]-sx[a],sy[e]-sy[c],sxx[b]-sxx[a],syy[e]-syy[c],cross[n-1+lag]])
    n,sx,sy,sxx,syy,xy=terms
    denom=np.sqrt(np.maximum(0,sxx-sx*sx/n)*np.maximum(0,syy-sy*sy/n))
    r=np.divide(xy-sx*sy/n,denom,out=np.full(len(n),np.nan),where=denom>0)
    if not np.isfinite(r).any():return dict(curve=[None]*len(LAGS),peak=None)
    peak=np.nanargmax(r)
    return dict(curve=clean(np.interp(LAGS,offsets*period,r)),peak=clean([offsets[peak]*period,r[peak]]))


def hist(d,edges):
    result=[]
    for x,y in PAIRS:
        h=np.histogram2d(d[x],d[y],bins=[edges[x],edges[y]])[0].astype(int).ravel()
        result.append([v for i in np.flatnonzero(h) for v in (int(i),int(h[i]))])
    return result


def accel_landscape(epochs,edges):
    centers=(edges[1:]+edges[:-1])/2
    labels=pd.cut([row[1] for row in epochs],edges,labels=False,include_lowest=True)
    waves=np.full((len(centers),2,len(TIMES)),np.nan)
    for i in range(len(centers)):
        take=[row[2] for row,code in zip(epochs,labels) if code==i]
        if take:waves[i]=np.mean(take,axis=0)
    return dict(waves=clean(waves,3),centers=clean(centers),similarity=[
        clean(pd.DataFrame(waves[:,i,:].T).corr().to_numpy()) for i in range(2)])


def accel_edges(values):
    lo,hi=min(values),max(values)
    if np.isclose(lo,hi):return np.array([lo-.1,hi+.1])
    return np.linspace(lo,hi,21)


def main():
    roster=[f for f in json.loads((ROOT/'data/combined.json').read_text('utf8'))['flies'] if f['condition']=='grid']
    records={};frames={};waveforms={};trial_yaw={};limits={k:[] for k in COLS}
    for f in roster:
        day=f['date'].replace('-',''); folder=BOOK.parent/day/('light_grid_optomotor_test_'+f['test'])
        paths=sorted(folder.glob(day+'_trial_[0-9][0-9].csv'))
        if len(paths)!=f['n_trials']:raise ValueError(str(folder))
        trials=[];parts=[];runs=[];waves=[]
        for path in paths:
            frame,r,wm=read_trial(path);parts.append(frame);runs.extend(r);waves.extend(wm)
            trials.append(dict(trial=int(path.stem[-2:]),pearson=corr(frame,'pearson'),spearman=corr(frame,'spearman'),
                               regress=[binned(frame,x,y)['r2'] for x,y in PAIRS],
                               slope=[clean(linregress(frame[x],frame[y]).slope) if frame[x].nunique()>1 else None for x,y in PAIRS]))
        d=pd.concat(parts,ignore_index=True);frames[f['sample']]=d
        for k in COLS:limits[k].append((d[k].min(),d[k].max()))
        waveforms[f['sample']]=waves
        trial_yaw[f['sample']]=[part.fv.to_numpy() for part in parts]
        cut=np.percentile(abs(d.fv),95)
        top=d[d.fv.abs()>cut]
        by_speed=d.assign(gain=d.fv.abs()/d.sv.abs()).groupby(d.sv.abs().round(6)).gain.agg(['mean','count'])
        aligned=np.array([np.mean([v for level,_,v in waves if level==s],axis=0) for s in SPEEDS])
        if aligned.shape!=(12,2,100):raise ValueError('Incomplete speed grid '+f['sample'])
        counts=np.zeros((3,3),int)
        flycat=np.select([d.fv< -3,d.fv>3],[0,2],default=1)
        stimcat=np.select([d.sv<-.3,d.sv>.3],[0,2],default=1)
        np.add.at(counts,(stimcat,flycat),1)
        local_edges={k:np.histogram_bin_edges(d[k],bins=50) for k in COLS}
        rec=dict(trials=trials,frames=len(d),cut=float(cut),n_top=len(top),pearson=corr(d,'pearson'),spearman=corr(d,'spearman'),
                 topPearson=corr(top,'pearson'),topSpearman=corr(top,'spearman'),
                 regress=[binned(d,x,y) for x,y in PAIRS],gain=clean([by_speed.loc[i,'mean'] if by_speed.loc[i,'count']>10 else np.nan for i in SPEEDS[6:]]),
                 lag=lag_curve(runs),waves=clean(aligned,3),similarity=[clean(pd.DataFrame(aligned[:,i,:].T).corr().to_numpy()) for i in [0,1]],
                 direction=counts.tolist(),ranges={k:clean([a[0],a[-1]]) for k,a in local_edges.items()})
        if f['date']>='2026-12-02':
            rec['native']=hist(d,local_edges)
            rec['accelNative']=accel_landscape(waves,accel_edges([row[1] for row in waves]))
        records[f['sample']]=rec
        print(f['sample'],len(d),'moving frames;',len(waves),'epochs',flush=True)
    common={k:np.linspace(min(a for a,_ in r),max(b for _,b in r),51) for k,r in limits.items()}
    acceleration=accel_edges([row[1] for epochs in waveforms.values() for row in epochs])
    kx=np.linspace(common['fv'][0],common['fv'][-1],161)
    for id_,d in frames.items():
        records[id_]['accelCommon']=accel_landscape(waveforms[id_],acceleration)
        records[id_]['yawKde']=[clean(gaussian_kde(yaw)(kx),8) if np.ptp(yaw)>0 else [None]*len(kx) for yaw in trial_yaw[id_]]
        records[id_]['common']=hist(d,common)
        assert all(sum(h[1::2])==len(d) for h in records[id_]['common'])
    data=dict(notebook_sha256=hashlib.sha256(BOOK.read_bytes()).hexdigest(),speeds=SPEEDS.tolist(),kdeX=clean(kx),ranges={k:clean([v[0],v[-1]]) for k,v in common.items()},flies=records)
    tmp=ASSET.with_suffix('.writing')
    tmp.write_text('window.FENotebookGrid='+json.dumps(data,allow_nan=False,separators=(',',':'))+';\n',encoding='utf8');tmp.replace(ASSET)


if __name__=='__main__':main()
