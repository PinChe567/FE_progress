"""Fly-specific movement bearings relative to stationary gratings in the weekly report."""
from report_paths import subject
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from quality import WORK, roster

STEPS = np.arange(-180, 180)
WIDTH = 10  # circular Gaussian standard deviation in degrees
THRESHOLD = .5   # mm/s, independent of forward direction
STATES = ('still', 'left', 'right')
SPEEDS = np.arange(6,37,6)


def wrap(a):
    return (a+180) % 360 - 180


def read_trial(path):
    """Use the grid report time windows and the body angle from one_dimension.ipynb."""
    cols=['time_s','delta_time_s','state','x_mm','y_mm','z_az_deg']
    d=pd.read_csv(path,usecols=cols)
    t,dt,st,x,y,z=d[cols].to_numpy(float).T
    gap=np.diff(t,prepend=np.nan)
    ok=(st==1)&np.r_[False,(st[:-1]==1)&np.isfinite(z[:-1])]
    ok &= np.isfinite([t,dt,x,y,z,gap]).all(axis=0)
    ok &= (gap>0)&(dt>0)&(gap<=.05)&(dt<=.05)&(np.abs(dt-gap)<=.001)
    plan=pd.read_csv(path.with_name(path.stem+'_schedule.csv'))
    assert list(plan.kind)==['adapt_static']+['pre_static','motion']*24
    assert np.allclose(plan.duration_s,[15]+[5]*48)
    edges=plan.t_start_trial_s.to_numpy()
    assert np.allclose(np.diff(edges),plan.duration_s.to_numpy()[:-1])
    signed=(plan.speed_deg_s*plan.direction).to_numpy()
    np.testing.assert_allclose(signed[1::2],0)
    np.testing.assert_allclose(sorted(signed[2::2]),np.sort(np.tile(np.r_[SPEEDS,-SPEEDS],2)))
    segment=np.searchsorted(edges,t,side='right')-1
    ok &= (segment>=0)&(t<edges[-1]+5)
    idx=segment[ok]
    return dict(t=t[ok],dt=dt[ok],angle=wrap(np.degrees(np.arctan2(x[ok],y[ok]))),
                speed=np.hypot(x[ok],y[ok])/dt[ok],seg=idx,stim=signed[idx],
                elapsed=t[ok]-edges[idx])


def trials(members,cache=None):
    result={}
    for k,day,test,kind in roster():
        if kind!='grid' or k not in members:
            continue
        folder=subject(k)
        rows=[]
        for i in (1,2,3):
            f=folder/f'{day}_trial_{i:02d}.csv'
            key=cache/f'{k}_{i}.npz' if cache else None
            if key and key.exists():
                with np.load(key) as data:
                    r=dict(data)
            else:
                r=read_trial(f)
                if key:np.savez(key,**r)
            rows.append(r)
        result[k]=rows
    assert set(members)==set(result)
    return {k:result[k] for k in members}


def hist(angle,weight):
    # Linear deposition on the 1-degree circular grid keeps the zero bin centred.
    pos=wrap(angle)+180
    base=np.floor(pos).astype(int)
    frac=pos-base
    h=np.bincount(base%360,weights=weight*(1-frac),minlength=360)
    h+=np.bincount((base+1)%360,weights=weight*frac,minlength=360)
    return h*100/h.sum() if h.sum()>0 else np.full(360,np.nan)


def smooth(h,width=WIDTH):
    return gaussian_filter1d(h,width,axis=-1,mode='wrap')


def peak(h,width=WIDTH):
    return STEPS[np.argmax(smooth(h,width),axis=-1)]

def sectors(a,w):
    return np.array([100*np.average(c,weights=w) for c in (np.abs(a)<=30,np.abs(a)<90)])


def mask_of(row,cond,v=THRESHOLD):
    seg,s=row['seg'],row['stim']
    valid=(row['speed']>v)
    if cond=='adapt':
        return valid&(seg==0)
    if cond=='left':
        return valid&(s<0)
    if cond=='right':
        return valid&(s>0)
    return valid&(seg>0)&(s==cond)


def estimate(row,cond=0,v=THRESHOLD):
    use=mask_of(row,cond,v)
    return hist(row['angle'][use],row['dt'][use])


def boot(records,offset):
    # Cluster resampling keeps the serially correlated frames inside each static block.
    rng=np.random.default_rng(12232026)
    h=0
    for r in records:
        blocks=[]
        for seg in range(1,49,2):
            m=(r['seg']==seg)&(r['speed']>THRESHOLD)
            seconds=r['dt'][m].sum()
            blocks.append(hist(r['angle'][m],r['dt'][m])*(seconds/100) if seconds else np.zeros(360))
        counts=rng.multinomial(24,np.ones(24)/24,size=2000)
        b=counts@np.asarray(blocks)
        h=h+b/b.sum(axis=1,keepdims=True)
    diff=wrap(peak(h)-offset)
    return round(float(np.mean(abs(diff)<=15)*100),1)


def baseline(k,records):
    curves=np.stack([estimate(r) for r in records])
    assert np.isfinite(curves).all()
    h=curves.mean(axis=0)
    z=smooth(h)
    maxima=find_peaks(np.tile(z,3))[0]
    maxima=maxima[(maxima>=360)&(maxima<720)]-360
    order=sorted(maxima,key=lambda b:-z[b])
    if not order or (len(order)>1 and np.isclose(z[order[0]],z[order[1]],rtol=1e-10)):
        raise ValueError(f'{k} has no unique dominant peak. Retain raw data and review before applying a rotation.')
    offset=int(STEPS[order[0]])
    assert offset==peak(h)
    alt=next((j for j in order[1:] if abs(wrap(STEPS[j]-offset))>=30),None)
    # Held-out trials are used only for checking stability, never to set individual rotations.
    individual=peak(curves)
    train=peak((curves.sum(axis=0)-curves)/2)
    residual=wrap(individual-train)
    pct=[]; total=[]; held=[]; bins=[]
    for r,pred in zip(records,train):
        m=mask_of(r,0)
        a=r['angle'][m]
        w=r['dt'][m]
        pct.append(sectors(a,w))
        side=(((a+30)%360)//60).astype(int)
        bins.append(np.bincount(side,weights=w,minlength=6)*100/w.sum())
        total.append(w.sum())
        held.append(sectors(wrap(a-pred),w)[0])
        r['aligned']=wrap(r['angle']-offset)
    return dict(id=k,offset=offset,individual=individual.tolist(),prediction=train.tolist(),
                residual=residual.tolist(),stability=boot(records,offset),
                other=int(STEPS[alt]) if alt is not None else None,
                height=round(float(z[alt]/z.max()*100),1) if alt is not None else None,
                raw=np.array(pct).tolist(),held=held,seconds=total,bins=np.mean(bins,axis=0).tolist(),
                bw=[int(peak(h,sig)) for sig in (5,15)],
                speed=[int(peak(np.mean([estimate(r,v=v) for r in records],axis=0))) for v in (1.,2.)])

def summarise(r,cond,shift):
    m=mask_of(r,cond)
    if not m.any():
        return None
    w=r['dt'][m]
    a,b=r['angle'][m],r['aligned'][m]
    dist=hist(a,w)
    aligned=hist(b,w)
    np.testing.assert_allclose(np.roll(dist,-shift),aligned,atol=1e-9)
    v=np.average(np.exp(1j*np.radians(a)),weights=w)
    def stats(x):
        return [round(float(q),5) for q in sectors(x,w)]
    return dict(s=round(float(w.sum()),5),raw=stats(a),cal=stats(b),
                h=np.round(smooth(dist),7).tolist(),mean=round(float(np.angle(v,deg=True)),4),
                R=round(float(abs(v)),6))


def build_data(members,cache=None):
    flies=trials(members,cache)
    report=[]
    for k,records in flies.items():
        f=baseline(k,records)
        f['trials']=[]
        for r in records:
            cols={}
            for c in [0,'left','right',*SPEEDS,*-SPEEDS,'adapt']:
                cols[str(c)]=summarise(r,c,f['offset'])
            assert all(cols[str(c)] for c in [0,'left','right'])
            for sign,phase in [(-1,'left'),(1,'right')]:
                assert abs(sum(t['s'] for s in SPEEDS if (t:=cols[str(sign*s)]))-cols[phase]['s'])<.0001
            f['trials'].append(cols)
        report.append(f)
    return report


def deg(v):
    return (f'{v:+d}' if v else '0').replace('-','−')+'°'


def info(data):
    raw=np.array([r['raw'] for r in data]).mean(axis=1)
    modes=np.array([r['individual'] for r in data])
    pred=np.array([r['residual'] for r in data])
    curves=np.array([[t['0']['h'] for t in r['trials']] for r in data])
    primary=int(STEPS[np.argmax(curves.mean(axis=(0,1)))])
    n=len(data)
    count=lambda a:int(np.count_nonzero(a))
    lo,hi=min(r['offset'] for r in data),max(r['offset'] for r in data)
    good=count(np.abs(pred)<np.abs(modes))
    same=count(np.abs(pred)==np.abs(modes))
    raw30,forward=raw.mean(axis=0)
    check=np.mean([v['held'] for v in data])
    front_count=sum(int(np.argmax(f['bins'])==0) for f in data)
    text=(f'光柵靜止時，{count(raw[:,1]>50)}/{n} 隻在前半圓（偏角小於 90°）的移動時間都超過一半，平均 {forward:.1f}%。'
          f'把整圈分成六個等寬區間，{front_count}/{n} 隻最常往正前方 ±30° 移動。這一區平均佔 {raw30:.1f}%，'
          f'有 {count(raw[:,0]>50)}/{n} 隻超過一半。群體主峰在 {deg(primary)}，各隻主峰介於 {deg(lo)} 至 {deg(hi)}。')
    valid=(f'輪流用另兩個 trial 的靜止段估計偏角，檢查未參與估計的那一次。'
           f'{3*n} 次中有 {good} 次主峰更接近 0°、{same} 次相同、{3*n-good-same} 次更遠。'
           f'峰值的絕對偏角中位數從 {np.median(np.abs(modes)):g}° 降至 {np.median(np.abs(pred)):g}°，'
           f'±30° 佔時從 {raw30:.1f}% 變為 {check:.1f}%。這些重複測量來自 {n} 隻果蠅。')
    return text,valid


def render(data):
    text,valid=info(data)
    n=len(data)
    lines=[]
    review=[]
    flags=[]
    for f in data:
        key=f['id']
        front,half=np.mean(f['raw'],axis=0)
        trials=''.join(f'<td>{deg(v)}</td>' for v in f['individual'])
        error=np.median(np.abs(f['residual']))
        # Flag the least stable example in the commentary, without excluding or refitting it.
        lines.append(f'<tr data-fly="{key}"><th scope="row"><button type="button" data-id="{key}" '
                     f'aria-label="查看 {key} 三次 trial 的方向分布">{key}</button></th>{trials}'
                     f'<td><b>{deg(f["offset"])}</b></td><td>{front:.1f}%</td><td>{half:.1f}%</td>'
                     f'<td>{error:g}°</td></tr>')
        review.append(f'<tr><th scope="row">{key}</th>'+
                      ''.join(f'<td>{deg(v)}</td>' for v in f['bw']+f['speed'])+
                      f'<td>{f["stability"]:.1f}%</td><td>{sum(f["seconds"]):.1f} s</td></tr>')
        flags.append((error,f))
    _,unstable=max(flags,key=lambda item:item[0])
    k=unstable['id']
    caveat=(f'{k} 三次原始主峰為 {"、".join(map(deg,unstable["individual"]))}。'
            f'共同主峰為 {deg(unstable["offset"])}，平移速率門檻改為 1 mm/s 時變成 {deg(unstable["speed"][0])}。')
    if unstable['other'] is not None:
        caveat+=f'另一峰在 {deg(unstable["other"])}，高度為主峰的 {unstable["height"]:.1f}%。'
    caveat+='此個體仍納入群體平均，但偏角在不同 trial 間不穩定。'
    sectors_table=[]
    for label,vals in [(f['id'],f['bins']) for f in data]+[('平均',np.mean([f['bins'] for f in data],axis=0))]:
        assert np.isclose(sum(vals),100)
        cells=''.join(f'<td><b>{v:.1f}%</b></td>' if v==max(vals) else f'<td>{v:.1f}%</td>' for v in np.roll(vals,2))
        sectors_table.append(f'<tr><th scope="row">{label}</th>{cells}</tr>')
    src=Path(__file__).with_name('grid_calibration.html').read_text('utf-8')
    keys=dict(N=n,TRIALS=3*n,RESULT=text,CHECK=valid,CAUTION=caveat,SECTORS=''.join(sectors_table),ROWS=''.join(lines),
              REVIEW=''.join(review),DATA=json.dumps(data,separators=(',',':'),allow_nan=False))
    for key,value in keys.items():
        src=src.replace('{{'+key+'}}',str(value))
    return src


def notes(data):
    text,valid=info(data)
    lines=['## 光柵靜止期的移動方向與個體校正','',
           '[原始與校正後的方向分布](index.html#grid-calibration)','',text,'',valid,'',
           '使用同一批全部個體。角度依 one_dimension.ipynb 的 body_motion_angle，取 atan2(x_mm, y_mm)，+Y 為正前、+X 為正角，環繞至 [−180°, 180°)。'
           '沿用 grid.py 的排程時間和有效追蹤規則。使用 state 1、相鄰幀同狀態、有限值、幀間隔和 dt 均在 (0, 0.05] s 且兩者相差 ≤0.001 s。'
           '取原始平移速率 hypot(x_mm,y_mm)/dt > 0.5 mm/s 的移動幀，保留向側方和後退，不依前進分量篩選。'
           '僅用於附錄的平移方向圖。光柵追隨分析另外採用靜止期平均轉速做基線，未使用平移偏角。','',
           '每次取 24 個移動前 5 s 的 pre_static 段，排除開頭 15 s 適應、移動期與黑暗。依 dt 累加方向，將每幀佔時依線性權重分配到相鄰的兩個 1° 網格點。'
           '每個 trial 的分布先歸一為 100%，三次等權，圓周高斯平滑 σ = 10° 後在整圈找最高點。'
           '每隻只有一個偏角，套用於三次 trial 中整個光柵期的每一幀。新角度 = wrap(原角度 − 共同主峰)。'
           '原始六區以 0°、±60°、±120°、180° 為中心，各取 60°，含左端不含右端，直接按移動秒數統計，不經平滑或旋轉。'
           '圖中左右移動按排程的有號速度分組，每次先按所選時段有效移動秒數歸一，再等權平均 trial、果蠅。'
           '表中 ±30° 含端點，前半圓為 |θ| < 90°，均使用未平滑的幀與原始 dt。群體主峰取群體平均曲線最高點。','',
           '|個體|原始 T1 / T2 / T3|共同偏角|前方 ±30°|前半圓|留一驗證殘差 T1 / T2 / T3|σ 5° / 15°|速率 >1 / >2 mm/s|靜止移動秒數|',
           '|---|---|---:|---:|---:|---|---|---|---:|']
    for f in data:
        front,half=np.mean(f['raw'],axis=0)
        fmt=lambda col:' / '.join(map(deg,f[col]))
        lines.append(f'|{f["id"]}|{fmt("individual")}|{deg(f["offset"])}|{front:.2f}%|{half:.2f}%|{fmt("residual")}|{fmt("bw")}|{fmt("speed")}|{sum(f["seconds"]):.2f}|')
    lines+=['','留一驗證僅作探索性穩定度檢查。每隻輪流以兩次估計共同主峰，從未參與估計的第三次主峰減去此值並環繞。'
           '另於每個 trial 內按完整 5 s 靜止段有放回重抽 24 段，共 2,000 輪，記錄重抽峰值距原主峰 ≤15° 的比例。'
           '更改平滑寬度、平移門檻和重抽只做敏感度檢查，不改主分析或個體名單。'
           '峰值對齊不能區分自發側偏、姿態或量測偏差，也不代表原始轉向跟隨變好。'
           '執行 analysis/grid_calibration.py 可由原始資料更新此區和方法紀錄。頁面內的 CSV 下載包含逐次、分方向和分速度的兩套角度摘要。','']
    return '\n'.join(lines)


def update(folder,members):
    page,log=folder/'index.html',folder/'HANDOFF.md'
    src=page.read_text('utf8')
    original=log.read_text('utf8')
    import grid_response
    from quality import CACHE
    calibration=build_data(members,CACHE)
    data=grid_response.clean(grid_response.evaluate(members))
    out,md=grid_response.apply(src,original,data,render(calibration),notes(calibration))
    if page.read_text('utf8')!=src or log.read_text('utf8')!=original:
        raise RuntimeError('Report changed while the grid analysis was running.')
    for file,value in ((page,out),(log,md)):
        stage=file.with_suffix(file.suffix+'.grid.tmp')
        stage.write_text(value,encoding='utf8')
        stage.replace(file)


if __name__=='__main__':
    report=Path(__file__).resolve().parents[1]
    row=next(l for l in (report/'HANDOFF.md').read_text('utf8').splitlines()
             if '](index.html#population-grid)|' in l)
    update(report,row.split('|')[-2].split('、'))
