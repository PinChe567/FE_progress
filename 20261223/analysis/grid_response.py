"""Light grid. Subtract a single signed stationary yaw rate per animal, shared by all trials."""
from report_paths import subject
from pathlib import Path
import re
import json
from quality import PRIOR, WORK, roster, traj, omega
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from scipy.interpolate import interp1d
from scipy.signal import correlate

SPEEDS=np.r_[-36:-5:6,6:37:6]
TIMES=np.linspace(0,5,100)
LAGS=np.linspace(-.5,.5,41)


def inputs(members):
    folders={k:subject(k)
             for k,day,test,kind in roster() if kind=='grid'}
    for name in members:
        files=sorted(folders[name].glob('*_trial_??.csv'))
        assert [f.stem[-2:] for f in files]==['01','02','03']
        for j,f in enumerate(files,1):
            yield name,j,f


def extract(file):
    """Reproduce the report's LOWESS epoch means and notebook frame masks."""
    d=traj.load(file)
    q=traj.state(d,1,False,0.)
    t,dt,yaw=q['t'],q['dt'],omega(q)
    plan=pd.read_csv(file.with_name(file.stem+'_schedule.csv'))
    assert list(plan.kind)==['adapt_static']+['pre_static','motion']*24
    edges=plan.t_start_trial_s.to_numpy()
    np.testing.assert_allclose(plan.duration_s,[15]+[5]*48)
    np.testing.assert_allclose(np.diff(edges),plan.duration_s[:-1])
    signed=(plan.speed_deg_s*plan.direction).to_numpy()
    np.testing.assert_allclose(signed[1::2],0)
    np.testing.assert_allclose(sorted(signed[2::2]),np.repeat(SPEEDS,2))
    block=np.searchsorted(edges,t,side='right')-1
    assert min(block)>=0 and max(block)==48 and t[-1]<edges[-1]+5
    rel=t-edges[block]
    # The frame analysis follows notebook_grid.py (1 s centred smoothing).
    time=d.time_s
    step=time.diff().fillna(.016).replace(0,.016)
    assert (step>0).all()
    win=max(1,round(1/step.median()))
    head=pd.Series(np.rad2deg(np.unwrap(np.deg2rad(d.z_az_deg))))
    sv=2.25*d.sti_speed*d.sti_dir.where(d.sti_dir.isin([-1,1]),0)
    smooth=lambda values:values.rolling(win,center=True,min_periods=1).mean()
    fv=smooth(head.diff()/step)
    fa=smooth(fv.diff()/step)
    moving=~d.block_id.isin([0,5,9])
    use=moving & d.z_deg.notna() & fv.notna() & fa.notna() & sv.notna()
    static=(d.state==1)&d.segment_idx.isin(plan.segment_idx.iloc[1::2])&d.z_deg.notna()&fv.notna()&sv.notna()
    assert (sv[static]==0).all() and (d.block_id[static]==5).all()
    # Original waveform analysis uses a gradient, unlike the frame analysis.
    wave_v=pd.Series(np.gradient(d.z_az_deg,time)).rolling(win,center=True).mean().fillna(0)
    wave_a=pd.Series(np.gradient(wave_v,time)).rolling(win,center=True).mean().fillna(0)
    waves=[];speeds=[]
    for idx in d.groupby(d.block_id.ne(d.block_id.shift()).cumsum(),sort=False).indices.values():
        if not moving.iloc[idx[0]]:continue
        times=time.iloc[idx].to_numpy()-time.iloc[idx[0]]
        if times[-1]<4.5:continue
        take=times<=5
        waves.append([interp1d(times[take],v.iloc[idx].to_numpy()[take],fill_value='extrapolate')(TIMES)
                      for v in (wave_v,wave_a)])
        speeds.append(round(float(sv.iloc[idx].mean())))
    np.testing.assert_array_equal(sorted(speeds),np.repeat(SPEEDS,2))
    cycle=(d.block_id.ne(0)&d.block_id.shift().eq(0)).cumsum()
    keep=~d.block_id.isin([0,9])&cycle.isin([1,2,3])&fv.notna()
    return dict(yaw=yaw,dt=dt,rel=rel,block=block,sv=signed[block],
                frame=np.stack([sv[use],fv[use],fa[use]]),static=fv[static].to_numpy(),
                waves=np.array(waves),speeds=np.array(speeds),runs=np.stack([sv[keep],fv[keep],step[keep],np.flatnonzero(keep)]))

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
    return np.interp(LAGS,offsets*period,r)


def epochs(record,trial):
    block,dt,rel,yaw,sv=[record[k] for k in ('block','dt','rel','yaw','sv')]
    out=[]
    for i in range(2,49,2):
        select=block==i
        def calc(mask):
            return np.average(yaw[mask],weights=dt[mask])
        out.append([trial,i//2,sv[select][0],calc(block==i-1),calc(select),
                    calc(select&(rel<.5)),calc(select&(rel>=1))])
    return np.array(out)


def corr(x,y):
    a=x-x.mean()
    b=y-y.mean()
    return float((a*b).sum()/np.sqrt((a*a).sum()*(b*b).sum()))


def coefficients(x,y):
    return [corr(x,y),corr(rankdata(x),rankdata(y))]


def fit(x,y):
    means=pd.Series(y).groupby(pd.cut(x,bins=50),observed=True).mean()
    centres=np.array([k.mid for k in means.index])
    values=means.to_numpy()
    assert len(centres)==12
    slope,intercept=np.polyfit(centres,values,1)
    r=corr(centres,values)
    return dict(x=centres.tolist(),y=values.tolist(),slope=float(slope),intercept=float(intercept),r=r,r2=r*r)


def fit_stacked(fits):
    x=np.concatenate([f['x'] for f in fits])
    y=np.concatenate([f['y'] for f in fits])
    slope,intercept=np.polyfit(x,y,1)
    r=corr(x,y)
    return dict(x=x.tolist(),y=y.tolist(),slope=slope,intercept=intercept,r=r,r2=r*r)


def profile(s,y,edges):
    counts=np.histogram2d(s,y,bins=[np.linspace(-36,36,51),edges])[0]
    counts=counts[counts.sum(1)>0]
    assert counts.shape==(12,50) and counts.sum()==len(s)
    p=100*counts/counts.sum(1,keepdims=True)
    np.testing.assert_allclose(p.sum(1),100)
    return p.tolist()


def orientations(x,y,still):
    def classify(v):
        return np.array([(v< -3).sum(),(abs(v)<=3).sum(),(v>3).sum()])
    cnt=np.stack([classify(y[x<0]),classify(still),classify(y[x>0])]).astype(float)
    assert cnt.sum()==len(y)+len(still)
    return dict(givenStim=100*cnt/cnt.sum(axis=1,keepdims=True),givenTurn=100*cnt/cnt.sum(axis=0,keepdims=True))


def response(d,post,ye,ae):
    x,y,a,delta,mask,tr=d['frame']
    fast=mask.astype(bool)
    y=y-post*delta
    e=d['segments']
    t,_,s,st,raw,early,late,base=e.T
    v=raw-post*base
    f=d['fixed']
    still=f[0]-post*f[1]
    directions=orientations(x,y,still)
    left,right=v[s<0],v[s>0]
    tx=tr.astype(int)
    onset=abs(s)==36
    L,R=left.mean(),right.mean()
    repetition=sum(v[(t==j)&(s<0)].mean()<0<v[(t==j)&(s>0)].mean() for j in (1,2,3))
    fsel={'all':np.ones(len(y),bool),'fast':fast,'left':x<0,'right':x>0}
    directional=[np.mean(np.sign(s[abs(s)==h])*v[abs(s)==h]) for h in SPEEDS[6:]]
    pertrial=[]
    for j in (1,2,3):
        m=tx==j
        pertrial.append(dict(corr=coefficients(x[m],y[m]),r2=fit(x[m],y[m])['r2'],
                            slope=np.polyfit(x[m],y[m],1)[0],epoch=coefficients(s[t==j],v[t==j])))
    return dict(L=L,R=R,half=(R-L)/2,mid=(L+R)/2,repeat=repetition,
                nL=(left<0).sum(),nR=(right>0).sum(),nSame=(s*v>0).sum(),
                epoch=coefficients(s,v),segmentFit=fit(s,v),fit=fit(x,y),fitA=fit(x,a),
                correlations={k:coefficients(x[m],y[m])+coefficients(x[m],a[m]) for k,m in fsel.items()},
                heat=profile(x,y,ye),heatA=profile(x,a,ae),
                dist=100*np.histogram(y,bins=ye)[0]/len(y),
                early=np.mean(np.sign(s[onset])*(early-post*base)[onset]),
                late=np.mean(np.sign(s[onset])*(late-post*base)[onset]),
                gain=[np.mean(abs(y[abs(x)==h]))/h for h in SPEEDS[6:]],
                aligned=directional,trials=pertrial,**directions)


def collect(name,records,ref,source):
    seg=np.vstack([epochs(r,i) for i,r in enumerate(records,1)])
    baseline=seg[:,3].mean()
    np.testing.assert_allclose(seg[:,[0,1,2,4]],source[['trial','epoch','grating_deg_s','fly_deg_s']].values,atol=1e-6)
    if source.static_deg_s.notna().all():
        np.testing.assert_allclose(seg[:,3],source.static_deg_s,atol=1e-6)
    x,y,acc=np.hstack([r['frame'] for r in records])
    q95=np.percentile(abs(y),95)
    fast=abs(y)>q95
    if ref is not None:assert len(x)==ref['frames'] and fast.sum()==ref['n_top']
    ids=np.repeat([1,2,3],[r['frame'].shape[1] for r in records])
    frame=np.stack([x,y,acc,np.full(len(x),baseline),fast,ids])
    fixed=np.concatenate([r['static'] for r in records])
    oi=[]
    for r in records:
        m=r['sv']!=0
        signed=np.sign(r['sv'][m])
        pair=[]
        for base in [0,baseline]:
            rotation=(r['yaw'][m]-base)*r['dt'][m]
            pair.append((rotation*signed).sum()/abs(rotation).sum())
        oi.append(pair)
    waves=np.concatenate([r['waves'] for r in records])
    freq=np.concatenate([r['speeds'] for r in records])
    wave=np.stack([waves[freq==h].mean(0) for h in SPEEDS])
    if ref is not None:np.testing.assert_allclose(wave,np.asarray(ref['waves']),atol=.00051)
    runs=[]
    for row in records:
        sv,fv,step,idx=row['runs']
        runs+=list(zip(*[np.split(vec,np.flatnonzero(np.diff(idx)!=1)+1) for vec in [sv,fv,step]]))
    before=lag_curve(runs)
    after=lag_curve([(s,v-baseline,dt) for s,v,dt in runs])
    np.testing.assert_allclose(before,after,atol=1e-7)
    return dict(id=name,segments=np.column_stack([seg,np.full(72,baseline)]),frame=frame,
                fixed=np.stack([fixed,np.full(len(fixed),baseline)]),base=baseline,
                trialBases=seg[:,3].reshape(3,24).mean(1),cut=q95,oi=np.mean(oi,0),
                wave=wave,lag=before)


def mean_tree(items):
    head=items[0]
    if isinstance(head,dict):return {k:mean_tree([v[k] for v in items]) for k in head}
    if isinstance(head,list) and isinstance(head[0],dict):
        return [mean_tree(list(v)) for v in zip(*items)]
    return np.mean(items,axis=0)


def describe(d,ye,ae):
    pair=[response(d,j,ye,ae) for j in (0,1)]
    for key in ('half','early','late','aligned','heatA'):
        np.testing.assert_allclose(pair[0][key],pair[1][key],atol=1e-8)
    assert pair[0]['fitA']==pair[1]['fitA']
    return dict(id=d['id'],n=d['frame'].shape[1],nHigh=int(d['frame'][4].sum()),
                nStatic=d['fixed'].shape[1],base=d['base'],pair=pair)


def evaluate(members,loader=None,*,sweeps=False):
    from weekly_inputs import CACHE
    from dec17 import sessions, notebook, catalog
    fresh=sessions()
    ref=notebook()['flies'] if not sweeps else {}
    published=pd.concat([pd.read_csv(PRIOR.parent/week/'data/grating_epochs.csv') for week in ('20261202','20261209')])
    refs={f['sample']:f for f in json.loads((PRIOR/'data/literature_audit.json').read_text('utf8'))['flies'] if f['condition']=='grid'}
    for k,v in fresh.items():
        if v['fly']['condition']=='grid':refs[k]=v['fly']
    paths={k:path for k,kind,path in catalog() if kind=='sweep'}
    sources=((k,n,path) for k in members for n,path in enumerate(sorted(paths[k].glob('*_trial_??.csv')),1)) if sweeps else inputs(members)
    flies=[];records=[]
    for name,j,path in sources:
        cache=CACHE/f'{name}-{j}.npz'
        if loader is not None:r=loader(name,j)
        elif cache.exists():
            with np.load(cache) as f:r=dict(f)
        else:
            r=extract(path)
            np.savez(cache,**r)
        records.append(r)
        if j==3:
            archive=pd.DataFrame(fresh[name]['grid']['epochs']) if name in fresh else published[published['sample']==name]
            flies.append(collect(name,records,ref.get(name),archive.sort_values(['trial','epoch'])))
            records=[]
    assert [r['id'] for r in flies]==list(members)
    group=dict(id='pool',frame=np.hstack([f['frame'] for f in flies]),
               segments=np.vstack([f['segments'] for f in flies]),fixed=np.hstack([f['fixed'] for f in flies]),
               base=np.mean([f['base'] for f in flies]))
    x,y,acc,base,fast,tr=group['frame']
    ye=np.histogram_bin_edges(np.r_[y,y-base],bins=50)
    ae=np.histogram_bin_edges(acc,bins=50)
    pool=describe(group,ye,ae)
    results=[]
    for f in flies:
        d=describe(f,ye,ae)
        k=f['id']
        raw,post=d['pair']
        for field,keys in [('all',('pearson','spearman')),('fast',('topPearson','topSpearman'))]:
            if not sweeps:np.testing.assert_allclose(raw['correlations'][field],[ref[k][key][0][i] for i in (2,3) for key in keys],atol=5.1e-7)
            np.testing.assert_allclose(raw['correlations'][field],post['correlations'][field],atol=1e-9)
        for field,idx in [('fit',0),('fitA',2)]:
            if not sweeps:np.testing.assert_allclose([raw[field][s] for s in ('r2','slope','intercept')],
                                       [ref[k]['regress'][idx][s] for s in ('r2','slope','intercept')],atol=5.1e-7)
        np.testing.assert_allclose(raw['fit']['r2'],post['fit']['r2'],atol=1e-10)
        np.testing.assert_allclose(raw['epoch'],post['epoch'],atol=1e-10)
        if not sweeps:np.testing.assert_allclose([raw['early'],raw['late'],f['oi'][0]],[refs[k][q] for q in ('early','late','oi')],atol=1e-5)
        d.update({q:f[q] for q in ('segments','trialBases','cut','oi','wave','lag')})
        results.append(d)
    equal=dict(id='equal',pair=[mean_tree([f['pair'][j] for f in results])for j in (0,1)],
               **{k:pool[k] for k in ('n','nStatic','nHigh','base')})
    for d in [equal,pool]:
        d.update({q:mean_tree([f[q] for f in results]) for q in ('oi','wave','lag')})
    for j in (0,1):
        pool['pair'][j]['stacked']=fit_stacked([f['pair'][j]['fit'] for f in results])
    for d in [pool,equal,*results]:
        for v in d['pair']:
            for field in ['heat','heatA','givenStim','givenTurn']:
                np.testing.assert_allclose(np.sum(v[field],axis=0 if field=='givenTurn' else 1),100,atol=1e-7)
    return dict(flies=results,pool=pool,equal=equal,speeds=SPEEDS,ye=ye,ae=ae,lags=LAGS,times=TIMES)


def clean(x):
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
    if isinstance(x,np.ndarray):return clean(x.tolist())
    if isinstance(x,(list,tuple)):return [clean(v)for v in x]
    if isinstance(x,(np.floating,float)):return round(float(x),10)
    if isinstance(x,np.integer):return int(x)
    return x

def methods(data):
    fs=data['flies'];pool=data['pool'];equal=data['equal'];a,z=pool['pair']
    def transition(source,fn,n=4):
        return ' → '.join(f'{fn(r):.{n}f}' for r in source['pair'])
    lines=['## 光柵靜止期轉速基線與校正結果','',
           '[左右配對圖](index.html#grid-sides)　[相關](index.html#grid-correlation)　[迴歸](index.html#grid-regression)　[條件機率](index.html#grid-conditional)','',
           '每隻使用三次試驗內全部 72 個 pre_static 段，每次 24 段，每段 5 s。排除最初 15 s 適應與黑暗。'
           '取與原始逐段轉速相同的有效軌跡、0.5 s LOWESS 與有號角速度，每個靜止段用有效 dt 加權平均，72 段等權平均得一個基線 b，單位 °/s。'
           '每隻三次所有轉速一律扣同一個 b。正值右轉。未用移動期反應來決定基線。角度主峰留作獨立平移方向描述。','',
           '|個體|靜止 T1|靜止 T2|靜止 T3|共用 b|左移前 → 後|右移前 → 後|半差|同向段數 / 72|雙向 trial / 3|',
           '|---|---:|---:|---:|---:|---|---|---:|---|---|']
    for f in fs:
        vals=[f['id'],*[f'{x:+.4f}' for x in f['trialBases']],f'{f["base"]:+.4f}',
              transition(f,lambda r:r['L']),transition(f,lambda r:r['R']),f"{f['pair'][0]['half']:.4f}",
              transition(f,lambda r:r['nSame'],0),transition(f,lambda r:r['repeat'],0)]
        lines.append('|'+'|'.join(vals)+'|')
    lines+=['','每段反應取光柵移動 5 s 的有效時間加權平均。方向同號代表跟隨。雙向要求左移均值 < 0 且右移均值 > 0。校正值表示相對於靜止基線的改變。'
             f'{len(fs)*72} 段、三次 trial 都是重複測量，獨立單位為果蠅。以下為描述性比較，不以段或幀當作獨立樣本做顯著性檢定。','',
             '|光柵有號速度 × 轉速|Pearson r 前 → 後|Spearman ρ 前 → 後|',
             '|---|---|---|']
    for source,kind in [(pool,'全部合併'),(equal,'逐隻後平均')]:
        for key,name in [('epoch','五秒段'),('all','移動幀'),('fast','高速轉向幀'),('left','左移幀'),('right','右移幀')]:
            cells=[transition(source,lambda r:(r['epoch'] if key=='epoch' else r['correlations'][key])[j],6) for j in range(2)]
            lines.append(f'|{kind} · {name}|'+'|'.join(cells)+'|')
    lines+=['',f'逐幀沿用 light grid notebook 的朝向展開、時間差分、1 s 置中平滑與光柵移動遮罩，共 {pool["n"]:,} 幀。'
            f'高速組固定用每隻原始 |轉速| 大於原始第 95 百分位的 {pool["nHigh"]:,} 幀，不因校正重選。'
            '加速度是轉速的時間差分，常數抵消。個體內斜率、含截距的 R²、相關與半差也不變。合併不同個體時保留各隻不同的位移。','',
            '|分箱方式|R² 前 → 後|斜率前 → 後|截距前 → 後|','|---|---|---|---|']
    for source,k,name in [(pool,'stacked','逐隻 12 點後合併'),(pool,'fit','合併逐幀資料後取 12 點'),(pool,'segmentFit',f'合併 {len(fs)*72} 段後取 12 點'),(equal,'fit','逐隻擬合再平均'),(pool,'fitA','轉向加速度')]:
        lines.append('|'+name+'|'+'|'.join(transition(source,lambda r:r[k][field],6) for field in ('r2','slope','intercept'))+'|')
    lines+=['','50 個等寬刺激箱用 pandas.cut 與實際有觀察的 12 個箱中心做含截距線性迴歸。合併各隻各 12 點時仍保留個體間的差異。先合併再取 12 點時，每個速度只剩全組一個均值。'
            '條件熱圖沿用光柵分箱的 12 個有資料箱。縱軸前後版本、全組和單隻共用 50 個等寬箱，包含全部新舊觀察值。每個速度下正規化至 100%。兩圖共用非零值的色階。'
            '方向矩陣納入移動前的靜止期。以 ±3°/s 為停轉界線，分別依刺激、轉向取條件機率。校正後的停轉指轉速與該隻靜止基線相差不超過 3°/s，原始接近零的幀可能被重新分類。','',
            '合併全部移動幀，P(左轉｜左移) 為 '+transition(pool,lambda r:r['givenStim'][0][0],3)+'%，P(右轉｜右移) 為 '+transition(pool,lambda r:r['givenStim'][2][2],3)+'%。','',
            'OI 在每次試驗的移動期，用轉速乘有效時間和刺激正負號，求順向淨轉角後除以總絕對轉角。增益先對每幀取轉速絕對值除以光柵速率。'
            'OI、起動時程、早晚反應及位移相關延續先求各隻再等權平均。轉速密度曲線按各隻的靜止基線水平平移，在共用轉速軸上以原曲線分段線性內插求等權平均。虛線沿用原始高速門檻作參考，校正前後的高速轉向分析使用相同的幀。'
            '校正結果與原始圖表並列。前後相同的指標共用一張圖。各原圖的顯著標記不表示校正前後差異。論文圖、補充圖與下方原始數據紀錄沿用未校正定義。','',
            '執行 analysis/grid_calibration.py 會呼叫 analysis/grid_response.py，從各 trial CSV 和排程檔重新計算並將結果連同 analysis/grid_response.html 嵌入主頁。','']
    return '\n'.join(lines)


def apply(page,log,data,angle,angle_notes):
    # Preserve all original uncorrected figures and tests, without old calibration overlays.
    for tag in ('gr-analysis','yaw-notes'):
        pattern='<!--'+tag+'-->.*?<!--/'+tag+'-->'
        page=re.sub(pattern,'',page,flags=re.S)
        log=re.sub(pattern,'',log,flags=re.S)
    page=re.sub('<!-- grid-calibration:start -->.*?<!-- grid-calibration:end -->','',page,flags=re.S)
    log=re.sub('<!-- grid-calibration:start -->.*?<!-- grid-calibration:end -->\\s*','',log,flags=re.S)
    left=page.index('</header>',page.index('id="population-grid"'))+len('</header>')
    right=page.index('<!--endreadplate-->',left)
    assert right<page.index('id="population-light"',left)
    section=page[left:right]
    start,end='<!--yaw-original-->','<!--/yaw-original-->'
    if start in section:
        original=section.split(start,1)[1].split(end,1)[0]
    else:
        original=section
        original=original.replace('<details class="ga-extra"><summary>原報告的活動資料</summary>','').replace('<!--ga-end--></details>','')
        def archive_figure(m):
            f=m[0]
            if 'Pearson 與 Spearman：全部移動幀和高速轉向幀' in f[:230]:return ''
            return re.sub('id="(grid-(?:regression|conditional|sides))"',r'id="raw-\1"',f)
        original=re.sub(r'<figure\b.*?</figure>',archive_figure,original,flags=re.S)
    template=Path(__file__).with_suffix('.html').read_text('utf8')
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    assert '</script' not in payload
    from grid_layout import figures, simplify
    original=simplify(original)
    plots=re.findall(r'<figure\b.*?</figure>',original,re.S)
    if '同樣是五秒' in plots[3][:160]:
        plots.insert(15,plots.pop(3))
    for idx,label in [(8,'regression'),(9,'conditional')]:
        if 'id="raw-grid-' not in plots[idx][:108]:
            plots[idx]=plots[idx].replace('<figure ',f'<figure id="raw-grid-{label}" ',1)
    original=''.join(plots)
    block=template.replace('@@CHARTS@@',figures(original,data)).replace('@@DATA@@',payload)
    block+='<details class="yg-archive" id="grid-bearing"><summary>靜止期的平移方向與偏角</summary>'+angle+'</details>'
    # Keep a single inert source for rebuilding on top of an existing report.
    block+='<template id="grid-source">'+start+original+end+'</template>'
    page=simplify(page[:left]+block+page[right:])
    for item in ('grid-sides','grid-normalized','grid-correlation','grid-regression','grid-conditional','grid-calibration'):
        assert page.count('id="'+item+'"')==1,item
    heading='## 光柵方向與轉速半差'
    pos=log.index(heading)
    log=log[:pos].rstrip()+'\n\n<!--yaw-notes-->\n\n'+methods(data)+'\n'+angle_notes+'\n<!--/yaw-notes-->\n\n'+log[pos:]
    return page,log
