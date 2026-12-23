"""Motor QC v2. Membership does not use fixation, R, stimulus direction, sample rank or p."""
from pathlib import Path
import os,sys,math,json,csv
from statistics import median,mean
from concurrent.futures import ProcessPoolExecutor
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
PRIOR=WORK.parent/'cclo lab material sheet/FE_progress/20261209'
CACHE=HERE/'_final'
sys.path[:0]=[str(WORK/'AI Outputs/code/core'),str(WORK/'AI Outputs/code/quality')]
import traj
from check import omega
import fast_local
fast_local.install(traj)

# Global thresholds for the entire 1-D and grating series. Applied at test level.
MIN_WALK_PCT=20
FLAG_WALK_PCT=30
MIN_TRACKED=.90
MIN_COMPLETE=2/3
STRONG=(4.,.90,180.)
WATCH=(2.,.80,90.)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
from report_paths import roster, subject

def turn_gate(row,threshold):
    seconds,proportion,angle=threshold
    if not row['ok']:return 0
    plus,minus=row['pos'],row['neg']
    if plus+minus<seconds:return 0
    sign=1 if plus>minus else -1
    if max(plus,minus)/(plus+minus)>=proportion and sign*row['net']>=angle:
        return sign
    return 0

def classify(rows,walking):
    n=len(rows); good=sum(t['ok'] for t in rows)
    def count(criteria):
        signs=[turn_gate(t,criteria) for t in rows]
        return max(signs.count(1),signs.count(-1))
    high,alert=count(STRONG),count(WATCH)
    need=math.ceil(MIN_COMPLETE*n)
    # Secondary sensitivity flag after reviewing whole revolutions. Never changes primary membership.
    laps=max(sum(t['ok'] and sign*t['net']>=360 for t in rows) for sign in (-1,1))
    reasons=[]
    if good<need: reasons.append('追蹤不足')
    if walking<MIN_WALK_PCT: reasons.append('行走量低')
    if high>=need:reasons.append('反覆單側旋轉')
    flags=[]
    if MIN_WALK_PCT<=walking<FLAG_WALK_PCT:flags.append('活動偏低')
    if alert>=need and high<need:flags.append('轉向偏側')
    if laps>=need:flags.append('多次同側繞圈')
    return dict(n=n,laps=laps,good=good,high=high,alert=alert,need=need,walk=walking,flags=flags,reasons=reasons,
                keep=not reasons,strict=not reasons and not flags)

def coverage(raw):
    # Same valid-frame criteria as traj.state before the optional LOWESS step.
    t=raw.time_s.values;dt=raw.delta_time_s.values;st=raw.state.values
    gap=np.diff(t,prepend=np.nan)
    mask=(st==1)&np.r_[False,st[:-1]==1]&np.isfinite(dt)&(dt>0)&(dt<=traj.MAX_GAP_S)
    mask &= np.isfinite(gap)&(gap>0)&(gap<=traj.MAX_GAP_S)&(np.abs(dt-gap)<=.001)
    mask &= np.isfinite(raw[['time_s','state','z_az_deg','x_mm','y_mm']].values).all(axis=1)
    mask &= np.r_[False,np.isfinite(raw.z_az_deg.values[:-1])]
    return float(dt[mask].sum())

def examine(meta):
    key,day,test,kind=meta
    from report_paths import archive
    saved=archive(key)
    if saved:return key,saved['quality']
    isgrid=kind in ('grid','sweep')
    path=subject(key)
    duration=255 if isgrid else 60
    records=[]
    for i,p in enumerate(sorted(path.glob(day+'_trial_??.csv')),1):
        assert int(p.stem[-2:])==i
        raw=pd.read_csv(p,usecols=['time_s','state','z_az_deg','x_mm','y_mm','delta_time_s'])
        stim=coverage(raw)
        q=traj.state(raw,2,False,0.)
        dt=traj.clip_weights(q['t'],q['dt'],duration+3,duration+23)
        speed=omega(q)
        signed=[]
        for sign in (1,-1):
            take=traj.bouts((dt>0)&(sign*speed>20),dt,q['seg'],.1)
            signed.append(float(dt[take].sum()))
        # Use net signed displacement across valid segments, including slow reversals.
        net=float(np.dot(dt,speed))
        out=dict(trial=i,stim=stim,dark=float(dt.sum()),ok=bool(stim>=duration*MIN_TRACKED and dt.sum()>=20*MIN_TRACKED),
                 pos=signed[0],neg=signed[1],net=net)
        # Record duration for diagnostics only. Never use it to select trials.
        if not isgrid:
            off=float(raw.loc[raw.state==2,'time_s'].iloc[0])
            for name,qq,begin in [('on',traj.state(raw,1,False,0.),off-20),('off',q,off)]:
                w=traj.clip_weights(qq['t'],qq['dt'],begin,begin+20)
                out[name]=[float(w.sum()),float(w[qq['walk']].sum())]
        records.append(out)
    assert len(records)==(3 if isgrid else 10)
    return key,records

def motor_records():
    dst=CACHE/'quality.json'
    if dst.is_file():
        data=load(dst)
        if set(data)=={r[0] for r in roster()} and all('on' in t for k,_,_,kind in roster() if kind!='grid' for t in data[k]):return data
    CACHE.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        full={}
        for k,v in pool.map(examine,roster()):
            full[k]=v
            print('Checked',k,len(v),flush=True)
    dst.write_text(json.dumps(full,allow_nan=False),encoding='utf8')
    return full

def apply_quality(audit):
    detailed=motor_records()
    qc={}
    for r in audit['flies']:
        k=r['sample']
        rows=detailed[k]
        assert r['effective_trials']==r['n_trials']==len(r['trials'])==len(rows), k
        assert all(np.isfinite(t[{'light':'delta_r','grid':'effect','dark':'excess','random':'excess'}[r['condition']]]) for t in r['trials'])
        qc[k]=classify(rows,r['median_walking_pct'])
    return qc,detailed


KINDS=['grid','light','dark','random']
LABELS=['光柵','單亮條','固定起始暗條','隨機起始暗條']
def gstats(audit,kind,mode):
    rows=[r for r in audit['flies'] if r['condition']==kind]
    if mode!='all':rows=[r for r in rows if audit['qc'][r['sample']][mode]]
    e=[r['effect'] for r in rows]
    loo=[(sum(e)-v)/(len(e)-1) for v in e] if len(e)>1 else e
    return dict(n=len(e),trials=sum(r['n_trials'] for r in rows),
        yes=sum(v>0 for v in e),tr_yes=sum(r['consistent_trials'] for r in rows),
        positive=sum(r['supported'] for r in rows),effect=mean(e),lo=min(loo),hi=max(loo))

def fmt(kind,x):
    return (f'{x:+.3f}' if kind=='light' else f'{x:+.2f}').replace('-','−')

def window_notes(audit):
    from all_trials import light_summary
    z=light_summary(audit)
    lines=['### 個體篩選與總 trial 數','',
        '四組均先按整隻果蠅的狀態決定是否保留。保留後，全部 trial 納入主分析。停步屬於行為的一部分。每隻先平均所有 trial，再將果蠅等權平均。方向符合指差值大於零，等於零的 trial 仍計入分母。','',
        '光柵用左右光柵移動時的有號轉速半差。兩種暗條用前方 ±30° 佔時減同起點打亂期望。亮條從原先的行走 R₁ 改成含停步的全時段 R₁，取 ON 末 20 秒減 OFF 首 20 秒。取消每窗最低行走秒數和每隻最低配對數。每次 trial 各自計算方向向量長度，偏好角無須一致。','',
        f'單亮條全時段 ON {z["on"]:.4f}、OFF {z["off"]:.4f}，符合方向 {z["positive"]}/{z["total"]}。另看有效行走片段，ON {z["won"]:.4f}、OFF {z["woff"]:.4f}，方向為正 {z["walk_positive"]}/{z["walk_n"]}。這項補充量僅取行走幀，短時行走的 R₁ 容易偏高。沒有行走幀的時窗不填零，仍保留全時段資料。','',
        '單亮條峰位穩定性也用全時段，在每窗前半段選峰、後半段檢驗。原 notebook 的起始窗從 ON 和 OFF 各自開頭取樣，與主分析的熄燈對齊窗分開。單條的峰形分類沿用原分箱及擬合，移除逐 trial 活動門檻。']
    return '\n'.join(lines)


def overview(audit):
    css='''<style>
    .qsummary{max-width:1030px;margin:.8rem 0 1.35rem;line-height:1.64;color:#273c36}
    .loo-wrap{display:grid;align-items:center;grid-template-columns:1.35fr 1fr;gap:1.8rem}.loo-wrap svg{display:block;width:100%}.leave-one .loo-wrap figcaption{margin:0}.wide-plot{overflow-x:auto}.wide-plot svg{display:block}.read-result strong{color:#056c61}@media(max-width:890px){.loo-wrap{display:block}}
    .qsummary table{border-collapse:collapse;width:100%;font-size:.92rem;font-variant-numeric:tabular-nums}
    .qsummary th,.qsummary td{text-align:center;padding:.48rem .28rem;border-bottom:1px solid #d8e4df}
    .qsummary th:first-child{text-align:left}.qsummary thead{background:#edf4f1;font-size:.84rem;color:#34594f}
    .qsummary td b,.qsummary strong{color:#126358}.qsummary p{font-size:.88rem;margin:.65rem 0}
    .qsummary small{display:block;font-size:.84rem;color:#49645b}
    .qsummary td span{color:#536d63}.qsummary th,.qsummary td{line-height:1.5}
    @media(max-width:650px){.qsummary table,.qsummary thead{font-size:.73rem}
    .qsummary th,.qsummary td{padding:.38rem .08rem;font-size:.7rem}.qsummary th:first-child{width:4.7em}
    .qsummary td span{display:block}.qsummary .qmean{display:none}}
    </style>'''
    out=[css,'''<div id="repetitions" class="qsummary"><table aria-label="四種實驗的品質篩選與重複次數">
      <thead><tr><th>實驗</th><th>果蠅<br>保留／全部</th><th>符合方向<br>隻數／保留</th><th>Holm 顯著<br>隻數</th><th>符合方向 trial／總 trial</th><th class="qmean">個體差值的平均<br>全體 → 保留</th></tr></thead><tbody>''']
    for k,n in zip(KINDS,LABELS):
        base,main=[gstats(audit,k,sel) for sel in ('all','keep')]
        unit=' °/s' if k=='grid' else ' R₁' if k=='light' else ' pp'
        out.append(f'<tr><th scope="row">{n}</th><td><b>{main["n"]} / {base["n"]}</b></td><td>{main["yes"]} / {main["n"]}</td><td>{main["positive"]}</td><td><b>{main["tr_yes"]} / {main["trials"]}</b></td><td class="qmean">{fmt(k,base["effect"])} → <b>{fmt(k,main["effect"])}</b>{unit}</td></tr>')
    out.append('''</tbody></table><p><strong>以果蠅為單位篩選，保留後所有 trial 都計入，包含停步。</strong>刺激期行走比例中位數低於 20% 的 B02（3.3%）與 D01（11.4%）整隻排除。</p>
    <small>符合方向指差值大於 0。光柵看左右轉速半差，單亮條看全時段 R₁（ON − OFF），暗條看各組目標區佔時減打亂對照（pp 為百分點）。<strong>光柵半差為正有 8/8 隻，雙向都跟隨有 5/8 隻。</strong><br>每隻先平均全部 trial，再對果蠅等權平均。原四組主分析對 33 隻做 Holm 校正，暗條分組另對 17 隻 × 2 個方向校正。開迴路亮條另列描述統計。</small>
    <p><strong>追蹤與轉向。</strong>至少 2/3 個 trial 的刺激期、末段全暗期都要追蹤到 90%。末段全暗 20 秒內，若轉向合計 ≥4 秒、同側佔轉向時間 ≥90%、同向淨轉 ≥180°，記為重度偏側。至少 2/3 次都發生在同一側才剔除，開迴路亮條 I01 達到此門檻。</p>
    <small>本批門檻為回溯訂定。另檢查活動偏低、轉向偏側、反覆繞圈的影響。<a href="#supp-s1">逐隻狀態</a>　<a href="HANDOFF.md">完整規則及名單</a></small></div>''')
    return ''.join(out)

def directional_rows(audit):
    """Complete, balanced blocks. Zero is the sign boundary. The 3 deg/s check is separate."""
    epochs=[]
    for week in ('20261202','20261209'):
        with (PRIOR.parent/week/'data/grating_epochs.csv').open(encoding='utf-8-sig') as file:
            epochs.extend(csv.DictReader(file))
    out=[]
    from dec17 import sessions
    for row in sessions().values():
        if row['fly']['condition']=='grid':epochs.extend(row['grid']['epochs'])
    for r in sorted(audit['flies'],key=lambda f:f['sample']):
        if r['condition']!='grid' or not audit['qc'][r['sample']]['keep']:continue
        k=r['sample']
        rows=[(int(t['trial']),float(t['grating_deg_s']),float(t['fly_deg_s'])) for t in epochs if t['sample']==k]
        assert len(rows)==72 and all(sum(i==t and speed==s for i,s,v in rows)==2 for t in [1,2,3] for speed in range(-36,37,6) if speed)
        L=[v for t,s,v in rows if s<0];R=[v for t,s,v in rows if s>0]
        l=mean(L);u=mean(R)
        pairs=[(mean(v for t,s,v in rows if s<0 and i==t),mean(v for t,s,v in rows if s>0 and i==t)) for i in [1,2,3]]
        effect=(u-l)/2
        assert abs(effect-r['effect'])<.0001
        out.append(dict(name=k,L=l,R=u,effect=effect,bias=(u+l)/2,left=sum(v<0 for v in L),right=sum(v>0 for v in R),
                        both=l<0<u,strong=l<-3 and u>3,repeat=sum(a<0<b for a,b in pairs),repeat3=sum(a<-3 and b>3 for a,b in pairs),
                        category='左右皆跟隨' if l<0<u else '兩側均右轉' if min(l,u)>0 else '兩側均左轉' if max(l,u)<0 else '兩側皆反向' if u<0<l else '含零轉速'))
    return out

def draw_directions(audit):
    rows=directional_rows(audit)
    svg = direction_plot(rows)
    return f"""<figure class="read-figure" id="grid-sides"><h5>光柵換方向，果蠅也跟著換方向嗎？</h5>
    <div class="wide-plot"><div style="min-width:750px">{svg}</div></div>
    <figcaption><p class="read-result"><b>結論</b><strong>8/8 隻的轉速半差為正，5/8 隻左右都跟隨。</strong>A02 兩側反應最強，三次 trial 都能換向。E01、E03、E04 在兩個方向下平均都右轉。以 E03 為例，Pearson r = 0.56，左移時仍平均向右轉 14.77°/s。</p>
    <p class="read-method"><b>做法</b>藍圓為光柵左移，橘方為右移。每個移動段取 5 秒平均轉速，負值左轉、正值右轉。雙向要求左移平均 &lt; 0、右移平均 &gt; 0。另以兩側都超過 3°/s 複查，A02、C01、E02 達標，其中僅 A02 三次都達標。這項檢查不影響納入名單。</p></figcaption></figure>"""

def direction_plot(rows):
    labels=['左移時','右移時','半差','同向段數','雙向 trial','方向判讀']
    def txt(x,y,s,c='#253a3a',size=14,w=450,align='middle'):
        return f'<text x="{x}" y="{y}" dy=".34em" text-anchor="{align}" font-size="{size}" fill="{c}" font-weight="{w}">{s}</text>'
    height=77+34*len(rows)
    g=[f'<svg viewBox="0 0 1000 {height}" role="img" aria-label="各隻在左右光柵時的實際平均轉速與兩側跟隨次數" width="100%" xmlns="http://www.w3.org/2000/svg">']
    blue='#25588d';red='#b14c21';green='#056c61';muted='#586e6b'
    g.append(txt(26,18,'果蠅',w=650))
    g.append(txt(218,18,'果蠅平均轉速（°/s）',w=650))
    for x,v,color in zip([440,523,601,707,818,930],labels,[blue,red,green,muted,muted,muted]):g.append(txt(x,18,v,color,14,650))
    g.append(txt(707,41,'左 · 右，各 36 段',muted,12))
    g.append(txt(818,41,'共 3 次',muted,12))
    g.append(txt(603,41,'(右 − 左) / 2',muted,12))
    g.append(txt(475,41,'°/s',muted,12))
    g.append(txt(930,41,'看左、右均值正負',muted,12))
    extent=max(60,30*math.ceil(max(abs(r[key]) for r in rows for key in ['L','R'])/30))
    def pos(v):return round(218+v*158.4/extent,2)
    for i in range(0,len(rows),2):g.append(f'<rect x="0" y="{55+i*34}" width="999" height="34" fill="#f1f6f5"/>')
    for tick in (-extent,-extent//2,0,extent//2,extent):
        x=pos(tick);ink='#869e97' if tick==0 else '#dce6e3'
        g.extend([txt(x,41,str(tick),muted,12),f'<path d="M{x} 54V{height-22}" stroke="{ink}" stroke-width="1.3"/>'])
    for i,r in enumerate(rows):
        y=72+34*i
        l,u=pos(r['L']),pos(r['R'])
        g.append(txt(26,y,r['name'],w=700))
        g.append(f'<path d="M{l} {y} H{u}" stroke="#8aa6a1" stroke-width="2.4"/><circle cx="{l}" cy="{y}" r="5.4" fill="{blue}"/><rect x="{u-5}" y="{y-5}" width="10" height="10" fill="{red}"/>')
        for x,field,c in [(440,'L',blue),(523,'R',red),(601,'effect',green)]:g.append(txt(x,y,f'{r[field]:+.2f}'.replace('-','−'),c,14,600))
        g.extend([txt(686,y,r['left'],blue),txt(707,y,'·',muted),txt(728,y,r['right'],red),txt(818,y,f'{r["repeat"]}/3'),txt(930,y,r['category'],green if r['both'] else muted,14,600)])
    g.extend([txt(59,height-10,'← 果蠅左轉',muted,12,500,'start'),txt(377,height-10,'果蠅右轉 →',muted,12,500,'end'),'</svg>'])
    return ''.join(g)


def direction_notes(audit):
    out=['## 光柵方向與轉速半差','',
        '同一隻的每次 trial 各含 12 段左移和 12 段右移，均為 5 秒。每種速度與方向各重複 2 次。令 L、R 為光柵分別向左、向右時的平均有號轉速，正號為果蠅右轉。原始順向指標等於 (R − L)/2。方向中點 (R + L)/2 描述整體轉向偏移，無法據此確定固定角度或自發轉向。採用移動期原始值，未扣靜止基線。','',
        '|果蠅|左移 L|右移 R|半差|方向中點|左同向段|右同向段|雙向 trial|兩側均逾 3°/s 且同向的 trial|判讀|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---|']
    for r in directional_rows(audit):
        out.append(f'|{r["name"]}|{r["L"]:+.3f}|{r["R"]:+.3f}|{r["effect"]:+.3f}|{r["bias"]:+.3f}|{r["left"]}/36|{r["right"]}/36|{r["repeat"]}/3|{r["repeat3"]}/3|{r["category"]}|')
    rows=directional_rows(audit)
    out+=['',f"轉速單位為 °/s。三次合併後左右皆跟隨 {sum(r['both'] for r in rows)}/{len(rows)} 隻，每次都雙向跟隨 {sum(r['repeat']==3 for r in rows)}/{len(rows)} 隻。",'', 
          '各實驗先算個體內差值，再對保留個體等權平均。單亮條採全時段 R₁ 的 ON − OFF，單暗條採前方佔時減同起點打亂，單位為百分點。逐隻移除圖以其餘 N−1 隻重算平均，呈現單隻的影響。']
    return '\n'.join(out)

def comparison(audit,k):
    q=audit['qc']
    sub=sorted((f for f in audit['flies'] if f['condition']==k and q[f['sample']]['keep']),key=lambda f:f['sample'])
    flags=[f['sample'] for f in sub if not q[f['sample']]['strict']]
    base,strict=[gstats(audit,k,sel) for sel in ('keep','strict')]
    unit='°/s' if k=='grid' else 'ΔR₁' if k=='light' else '百分點'
    n=base['n']
    score=base['effect']
    key=audit['main_groups'][k]
    drops=[(f['sample'],mean(r['effect'] for r in sub if r!=f)) for f in sub]
    flips=[name for name,v in drops if v*score<0]
    labels={'grid':'左右轉速半差','light':'全時段集中度差','dark':'前方佔時差','random':'前方佔時差'}
    bounds={'grid':(0,24,6),'light':(0,.16,.04),'dark':(-6,6,3),'random':(-6,6,3)}
    left,right,step=bounds[k]
    if any(not left<=v<=right for _,v in drops+[('',score)]):
        step=max(abs(v) for _,v in drops+[('',score)])*.55
        step=math.ceil(step*100)/100
        left,right=-2*step,2*step
    assert left<=min(v for _,v in drops+[('',score)])<=max(v for _,v in drops+[('',score)])<=right
    end=68+n*26
    drawing=[f'<svg viewBox="0 0 580 {end+4}" style="max-width:100%;height:auto" role="img" aria-label="個體差值和拿掉該個體後的群體平均" font-size="14" fill="#233d3b" xmlns="http://www.w3.org/2000/svg">',
             '<text x="5" y="15">果蠅</text><text x="107" y="15" text-anchor="middle" fill="#265987" font-weight="bold">這隻的差值</text>',
             f'<text x="365" y="15" text-anchor="middle" font-weight="bold">拿掉這隻後，其餘 {n-1} 隻的平均（{unit}）</text>',
             f'<rect x="0" y="26" width="580" height="28" fill="#ebf4f1"/>',
             f'<text x="7" y="45" font-size="13">全組 {n} 隻平均</text>',
             f'<text x="573" y="45" text-anchor="end" font-weight="bold" fill="#126f67">{fmt(k,score)}</text>']
    def sx(v):return round(178+(v-left)*310/(right-left),2)
    for i in range(5):
        v=left+i*step
        x=sx(v)
        ink='#8b9e99' if v==0 else '#d4e0dc'
        drawing.append(f'<path d="M{x} 54 V{end-12}" stroke="{ink}"/><text x="{x}" y="45" font-size="12" fill="#465d5d" text-anchor="middle">{v:g}</text>')
    drawing.append(f'<path d="M{sx(score)} 54 V{end-12}" stroke="#19766d" stroke-width="1.5" stroke-dasharray="3 3"/>')
    for j,(name,v) in enumerate(drops):
        x=sx(v);y=70+26*j
        color='#ae4319' if name in flips else '#056c61'
        drawing.append(f'<text x="8" y="{y+5}">{name}</text><text x="107" y="{y+5}" text-anchor="middle" font-weight="bold" fill="#265987">{fmt(k,sub[j]["effect"])}</text><path d="M{sx(score)} {y} H{x}" stroke="{color}" stroke-width="2" opacity=".52"/>')
        if name in flips:drawing.append(f'<path d="M{x} {y-6} l6 6 -6 6 -6 -6 z" fill="{color}"/>')
        else:drawing.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{color}"/>')
        drawing.append(f'<text x="573" y="{y+5}" font-weight="600" text-anchor="end" fill="{color}">{fmt(k,v)}</text>')
    drawing.append('</svg>')
    result=('平均效應可能翻轉。' if flips else '平均效應維持正向。')
    note=('分別略去 '+ '、'.join(flips)+' 中任一隻，平均值就會換方向。' if flips else f'每次略去一隻，平均值介於 {fmt(k,base["lo"])} 和 {fmt(k,base["hi"])}。')
    if k=='grid':
        result='A02 的個體半差最大（+52.15°/s）。'
        note='全組平均 +16.41°/s。拿掉 A02 後，其餘 7 隻平均 +11.30°/s。'
    change=(f'另同時略去所有需複查個體（{"、".join(flags)}），剩 {strict["n"]} 隻，平均為 {fmt(k,strict["effect"])}。' if flags else '')
    return (f'<figure class="read-figure leave-one"><h5>{labels[k]}｜這隻的數值和拿掉牠後的平均</h5><div class="loo-wrap"><div>{"".join(drawing)}</div>'
            f'<figcaption><p class="read-result"><b>結論</b><strong>{result}</strong>{note}{change}</p>'
            f'<p class="read-method"><b>做法</b>藍字看個體，圖中圓點看其餘 {n-1} 隻的平均。虛線為全組平均。橘色菱形表示正負翻轉，僅用來檢查穩定性。</p></figcaption></div></figure>')

def light_trial_figure(audit):
    from all_trials import light_summary
    zstats=light_summary(audit)
    rows={f['sample']:f['trials'] for f in audit['flies'] if f['condition']=='light' and audit['qc'][f['sample']]['keep']}
    names=sorted(rows)
    import matplotlib as mpl
    from matplotlib import pyplot as plt
    import io,base64
    with mpl.rc_context({'font.family':'DejaVu Sans','font.size':8,'svg.fonttype':'path','svg.hashsalt':'paircheck','axes.grid':False}):
        fig=plt.figure(figsize=(10,3.15),facecolor='white')
        cmap=mpl.colors.LinearSegmentedColormap.from_list('walk',['#235690','#75acc3','#fff5db','#ec945b','#a52831'])
        values=[r[side+'_r'] for k in names for r in rows[k] for side in ('on','off')]
        norm=mpl.colors.TwoSlopeNorm(vmin=min(values),vcenter=float(np.median(values)),vmax=max(values))
        ticks=[norm.vmin,norm.vcenter,norm.vmax]
        for j,side in enumerate(['on','off']):
            z=np.array([[r[side+'_r'] for r in rows[k]] for k in names])
            ax=fig.add_axes([.055+.50*j,.165,.365,.68])
            im=ax.imshow(z,cmap=cmap,norm=norm,aspect='auto',interpolation='nearest')
            ax.set_xticks(range(10),labels=range(1,11));ax.set_yticks(range(len(names)),labels=names)
            ax.tick_params(length=0,pad=4);ax.set_xlabel('Trial',labelpad=2)
            for sp in ax.spines.values():sp.set_visible(False)
            ax.set_title(['ON   /   final 20 s','OFF   /   first 20 s'][j],loc='left',pad=10,color='#14463d',fontsize=10,fontweight='bold')
            for (r,t),val in np.ndenumerate(z):
                ax.text(t,r,f'{val:.2f}',ha='center',va='center',color='white' if im.norm(val)<.19 or im.norm(val)>.82 else '#162b29',fontsize=7.5)
        cb=fig.colorbar(im,cax=fig.add_axes([.933,.165,.011,.68]))
        cb.set_ticks(ticks,labels=[f'{x:.2f}' for x in ticks])
        cb.ax.tick_params(labelsize=7,length=2);cb.ax.set_title('R₁',fontsize=8)
        b=io.BytesIO();fig.savefig(b,format='svg',metadata={'Date':None});plt.close(fig)
    src=base64.b64encode(b.getvalue()).decode('ascii')
    return f'''<figure class="read-figure" id="light-coverage"><h5>熄燈前後的朝向集中度｜全部 trial</h5>
    <img style="width:100%;height:auto;display:block" width="1000" height="315" src="data:image/svg+xml;base64,{src}" alt="兩張全時段 R₁ 熱圖。每列一隻，每欄一次，左為 ON，右為 OFF。">
    <figcaption><p class="read-result"><b>結論</b><strong>{zstats["positive"]}/{zstats["total"]} 次在 ON 時更集中。</strong>全時段 R₁ 平均為 ON {zstats["on"]:.3f}、OFF {zstats["off"]:.3f}。</p>
    <p class="read-method"><b>做法</b>每列一隻，左右同一格對應同一次 trial。ON 取末 20 秒，OFF 取首 20 秒，包含停步。兩圖共用 R₁ 色階（{norm.vmin:.3f}–{norm.vmax:.3f}），米白色為兩圖合併的中位數 {norm.vcenter:.3f}。越接近 1 越集中。</p></figcaption></figure>'''


def notes_qc(audit):
    q=audit['qc']
    out=[window_notes(audit),'','## 行為品質規則 v2','',
        '本批已看過視覺反應，屬回溯性品質分析。後續批次先固定同一份 quality.py 的判定規則。門檻為本系統的操作定義，尚非驗證過的異常辨識器。','',
        '- 每隻為一個實驗單位。先檢查每次的刺激與末段全暗 20 秒是否均至少有 90% 有效追蹤。每隻至少 2/3 次符合，即光柵 2/3、單條 7/10。原四組 274 次中有 273 次符合。I05 的第 5 次末暗期有效追蹤 17.35 s，該隻 9/10 次合格，按原本的整隻門檻保留。逐次主分析仍取各段有效資料。','- 取刺激期有效行走比例的逐次中位數。速度 >0.5 mm/s 連續至少 0.2 秒算行走。沿用舊分析的 20% 與 30% 分級，低於 20% 排除，20% 至不足 30% 保留但標記。','- 轉速向同一側超過 20°/s 且持續至少 0.1 秒算轉向。末暗窗內兩側轉向時間合計 ≥4 秒、同側佔比 ≥90%、該方向整窗淨轉 ≥180°，且至少 2/3 次為同一側才剔除。角度由分段展開的平滑朝向速度積分，未跨追蹤缺口。未依絕對朝向、R、是否顯著或刺激反應方向挑選。','- 敏感度分析另外移除活動偏低者，以及至少 2/3 次同側轉向偏重（合計 ≥2 秒、同側 ≥80%、同向淨轉 ≥90°）者。看過本批全暗轉向後，另加入至少 2/3 次同側淨轉 ≥360° 的複查標記，只影響敏感度分析。末暗窗可能有刺激殘效，無法單憑此判定固定角度有誤。','- 個體採單尾檢定，對原四組完整 33 隻做 Holm 校正。群體以每隻的平均差值做單尾精確符號翻轉檢定，再對四種實驗做 Holm 校正。trial 次數僅描述方向，不能當成獨立果蠅數。','',
        '|代號|行走中位|追蹤合格|重度偏側|偏側複查|同向整圈|判定|','|---|---:|---:|---:|---:|---:|---|']
    for k,z in sorted(q.items()):
        reason='、'.join(z['reasons'] or z['flags'])
        out.append(f'|{k}|{z["walk"]:.1f}%|{z["good"]}/{z["n"]}|{z["high"]}|{z["alert"]}|{z["laps"]}|{"保留" if z["keep"] else "排除"} {reason}|')
    out+=['','### 平均效應與敏感度','',
          '|實驗|全體 n／平均|主要 n／平均|移除複查 n／平均|每次略去一隻的平均範圍|方向符合|符合方向 trial／總 trial|群體 Holm p|',
          '|---|---:|---:|---:|---:|---:|---:|---:|']
    for k,name in zip(KINDS,LABELS):
        x,y,z=[gstats(audit,k,mode) for mode in ('all','keep','strict')]
        txt='|'.join(str(r['n'])+' / '+fmt(k,r['effect']) for r in [x,y,z])
        out.append(f'|{name}|{txt}|{fmt(k,y["lo"])} 至 {fmt(k,y["hi"])}|{y["yes"]}/{y["n"]}|{y["tr_yes"]}/{y["trials"]}|{audit["main_groups"][k]["holm4"]:.5f}|')
    out+=['','逐一移除一隻後重新計算其餘個體的平均，範圍描述個體影響，不用來估計信賴區間。光柵單位 °/s，亮條為 R₁ 差，暗條為百分點。','',
        '上表列出各組逐一移除一隻果蠅後的平均值範圍。','',
        '### 單亮條逐隻結果（保留組）','',
        '|果蠅|全時段 ON|全時段 OFF|全時段差|符合方向 trial／總 trial|行走 R₁ 差（補充）|',
        '|---|---:|---:|---:|---:|---:|']
    for f in audit['flies']:
        if f['condition']=='light' and q[f['sample']]['keep']:
            out.append(f'|{f["sample"]}|{f["on"]:.4f}|{f["off"]:.4f}|{f["effect"]:+.4f}|{f["consistent_trials"]}/{f["n_trials"]}|{f["paired_walking_delta"]:+.4f}|')
    return '\n'.join(out)

if __name__=='__main__':motor_records()

