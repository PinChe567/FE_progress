"""Literature comparisons, individual estimates and source notes for the three chapters."""
import csv
import json
from functools import lru_cache
from html import escape
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA = HERE.parent/'data'
LABELS = {'grid':'光柵','light':'亮條','dark':'固定暗條','random':'隨機起始暗條'}
UNITS = {'grid':' °/s','light':'','dark':' 個百分點','random':' 個百分點'}
EFFECTS = {'grid':'實測順向轉速','light':'ON − OFF 行走 R₁','dark':'實測 − 打亂前方佔時','random':'實測 − 打亂前方佔時'}
METHODS = {
    'grid': '每隻 3 個 trial，各有兩個隨機排列的區塊。固定 trial、區塊與速度，在一對方向的 5 秒平均實測轉速間交換正負標記。對 36 對作完整 2³⁶ 種翻轉，取均值達到實測或以上的比例。此零假設要求方向標記可交換，未建模前一刺激的殘留效應。',
    'light': '每隻以同一 trial 的亮條末 20 秒對熄燈初 20 秒。兩窗都須追蹤 ≥18 秒且行走 ≥3 秒。對可配對 trial 的行走 R₁ 差逐一翻正負，計算單尾精確機率。推論假設虛無下各試次差值可獨立翻號。ON 固定先於 OFF，時間與順序效應仍在。',
    'dark':'每隻 10 個 trial，先算每個 trial 全 60 秒在前方 ±30° 的停留比例，再等權平均。各 trial 保留自己的起點、區塊內轉動與時長，把約 2 秒的區塊重排並獨立隨機翻轉。圖中和前期共用原 1,000 次打亂的期望值。這次另為全部 7 隻暗條果蠅各產生 99,999 組，每組均含同隻所有 trial。個體單尾 p =（1＋打亂佔時達到實測的組數）/100,000。',
    'random':'每次只在起始時由 ±90° 取一個角。每隻 10 個 trial 的 60 秒前方佔時與同起點打亂配對，演算法與固定暗條相同。另以起始與末 20 秒的絕對方位看有沒有靠近正前方；此量和整段前方佔時回答不同問題。',
}
BRIDGES = {
    'grid':'以實測順向轉速與 OI 評估追隨。各隻在同一隨機區塊和速率內配對兩個方向，用方向翻轉檢定實測順向轉速。',
    'light':'Green 等人比較有地標與黑暗中的行走航向，並在 60 秒窗內量任意偏好角的穩定性。本批用 20 秒配對窗近似明暗對比。R₁ 不要求朝前；穩定航向、主動回正、角度記憶各需要不同證據。',
    'dark':'原作的前 20 秒 ±10° 與 ±30° 均以下表列出。本批從正前方開始，停止移動就能得到很高的前方佔時，因此本地的判準是超過同起點打亂。',
    'random':'原作用全周隨機起點；本批起點只在前半圈。下表同列原作角窗、當地打亂基準、開始與末段偏角。起始抽角與 trial 中突然移動地標是兩種不同操作。',
}


@lru_cache(maxsize=1)
def audit():
    return json.loads((DATA/'literature_audit.json').read_text(encoding='utf8'))


@lru_cache(maxsize=1)
def paper_curves():
    raw=(HERE.parent/'assets/assay-readouts.js').read_text(encoding='utf8').strip()
    return json.loads(raw.removeprefix('window.FEAssayReadouts=').removesuffix(';'))


def bahl_front10(f):
    trials=paper_curves()['flies'][f['sample']]
    valid=[t['bahl10'] for t in trials if t['bahl10'] is not None]
    return sum(valid)/len(valid) if valid else None


@lru_cache(maxsize=1)
def studies():
    papers = json.loads((HERE/'requested_studies.json').read_text(encoding='utf8'))
    assert [p['id'] for p in papers] == list(range(1,19))
    return papers


@lru_cache(maxsize=1)
def landmark_fits():
    return json.loads((DATA/'landmark_fits.json').read_text(encoding='utf8'))


FIT_LABELS = {'unimodal_pva':'單峰（PVA）','unimodal_fit':'單峰（擬合）','bimodal_fit':'雙峰（擬合）',
              'unclassified':'未分類','uncertain':'擬合邊界','activity':'活動未達門檻','tracking':'追蹤不足'}
FIT_LIMITS = ('參照 Haberkern 等人 Fig. 3 與 STAR Methods。先篩平移 >2 mm/s 占時 >20% 的 trial，用 20° 方位格。'
              '整段有效時間加權的平均向量長度（PVA）>0.5 可直接列入單峰。其餘依序嘗試單一 von Mises、'
              '兩個等權且共用 κ 的 von Mises，要求 κ>0.5 且 KS 擬合 p>0.1。'
              '本地擬合每秒取中點一個有效方位，至少 30 個，κ 上限 20；依模型模擬並重新擬合 399 次，求分箱累積分布最大差的尾端機率。'
              '若模擬誤差的 95% 區間跨 0.1，列為邊界。原文未指定此抽樣及校準方式；此擬合採每秒觀察獨立的模型，'
              '連續行走有時間相關，故此分類只描述角度分布形狀。單峰可出現在側方或後方。')


def model_counts(f):
    trials=landmark_fits()[f['sample']]
    return {key:sum(t['category']==key for t in trials) for key in FIT_LABELS}


def model_table(flies,table,individual=False):
    if not flies or flies[0]['condition']=='grid':
        return ''
    rows=[]
    for f in flies:
        counts=model_counts(f)
        rows.append([f['sample'],*[str(counts[k]) for k in FIT_LABELS]])
    summary=tagged_table(table,['果蠅',*FIT_LABELS.values()],rows,flies)
    if individual:
        rows=[]
        for t in landmark_fits()[flies[0]['sample']]:
            def pars(mode):
                m=t.get(mode)
                if not m:
                    return '—'
                mu=fmt(m['mu'],1)+'°'
                if m['mu2'] is not None:
                    mu+=' 與 '+fmt(m['mu2'],1)+'°'
                return mu+' ／ '+fmt(m['k'],2)+' ／ '+fmt(m['p'],3)
            rows.append([t['trial'],fmt(100*t['moving'],1)+'%',fmt(t['pva'],3),t.get('seconds','—'),
                         pars('uni'),pars('bi'),FIT_LABELS[t['category']]])
        summary+=table(['Trial','移動佔時','全時 PVA','每秒中點數','單峰 μ／κ／p','雙峰 μ₁、μ₂／κ／p','分類'],rows)
    return ('<h5>每次行走的方向分布有一個峰，還是兩個峰？</h5>'+summary
            +f'<p class="report-note">{FIT_LIMITS} <a href="#paper-ref-7">[7] 原文與本批對照</a></p>')


def fmt(x, digits=2, sign=False):
    if x is None:
        return '—'
    return format(x, ('+' if sign else '')+'.'+str(digits)+'f').replace('-', '−')


def prob(x):
    if x is None:
        return '—'
    return f'{x:.3g}'


def decision(f):
    if f['effect'] is None:
        return '無法估計'
    if f['supported']:
        return '同向，通過 Holm'
    if f['effect']>0:
        return '同向，未通過 Holm'
    return '反向' if f['effect']<0 else '無差'


def primary(f):
    kind = f['condition']
    return fmt(f['effect'], 3 if kind=='light' else 2, True) + UNITS[kind]


def links(kind):
    return '、'.join(f'<a href="#paper-ref-{p["id"]}">[{p["id"]}] {escape(p["authors"])}</a>'
                    for p in studies() if kind in p['kinds'])


def readout_table(kind, flies, table):
    secondary = ''
    if kind=='grid':
        head = ['果蠅','實測順向 °/s','OI','1 Hz 早期 °/s','1 Hz 晚期 °/s','靜止 − 移動前進 mm/s']
        rows = [[f['sample'],fmt(f['aligned_raw']),fmt(f['oi'],3),fmt(f['early']),fmt(f['late']),fmt(f['slowing'])] for f in flies]
        note = '前兩欄分別對照 [1] 與 [8]。1 Hz 欄依 [9] 取起動後 0–0.5 與 1–5 秒，皆取原始有號轉速並對齊光柵方向。減速欄依 [5] 的問題重算，每段比相鄰的 5 秒靜止與 5 秒移動，含停步，先在每隻內平均。'
    elif kind=='light':
        head = ['果蠅','60 秒行走 R₁ [2]','60 秒 R₁ 全時／有效行走','合併 R₁ 全時／有效行走','20 秒行走 R₁ ON／OFF','PVA 命中 trial／可分析 [7]']
        rows = [[f['sample'],fmt(f['green_r'],3),fmt(f['all_r'],3)+' ／ '+fmt(f['walk_r'],3),
                 fmt(f['pooled_all_r'],3)+' ／ '+fmt(f['pooled_walk_r'],3),
                 fmt(f['on'],3)+' ／ '+fmt(f['off'],3),f'{f["hab_positive"]}／{f["hab_n"]}'] for f in flies]
        note = '第一個 R₁ 依 [2] 只保留前進 ≥0.5 mm/s 的時點，每 trial 一個向量，取長度後等權平均。其右並列本地全時與有效行走定義（>0.5 mm/s 持續 ≥0.2 秒，完整 trial 走滿 5 秒）。合併 R₁ 另外受各 trial 選角互相抵消影響。[7] 欄使用移動時間的 PVA 分支。'
    else:
        head = ['果蠅','前 20 秒 ±10°（Bahl 20 Hz／原時間加權）','前 20 秒 ±30° [3]','60 秒實測／打亂 ±30°','前／後 30 秒 ±30°','轉向中線 °/s（trial 數）','PVA 命中 trial／可分析 [7]']
        rows = [[f['sample'],fmt(bahl_front10(f),1)+' ／ '+fmt(f['front10'],1)+'%',fmt(f['front30'],1)+'%',
                 fmt(f['front'],1)+' ／ '+fmt(f['shuffle'],1)+'%',fmt(f['first30'],1)+' ／ '+fmt(f['last30'],1)+'%',
                 fmt(f['steer'],1)+f'（{f["steer_n"]}）',f'{f["hab_positive"]}／{f["hab_n"]}'] for f in flies]
        if kind=='random':
            head.append('起始／末段絕對偏角')
            for row, f in zip(rows,flies):
                row.append(fmt(f['start'],1)+' ／ '+fmt(f['late_angle'],1)+'°')
        note = 'Bahl 欄以 20 Hz 在連續追蹤段內作圓周插值再分 5° 方位格。原時間加權欄按有效追蹤秒數。±10° 與 ±30° 在均勻 360° 中各占 5.6%、16.7%。轉向中線只用在走、偏角 10°–90° 時的連續追蹤，量接下來 0.25 秒的有號角位移／時間，朝向起點當下的中線方向為正；每個 trial 需有 ≥1 秒可估，各 trial 等權。這是閉迴路描述，未估計因果增益。'
        partial=[(f['sample'],t) for f in flies for t in f['trials'] if min(t['track_first'],t['track_last'])<27]
        for sample,t in partial:
            note+=f' <span data-audit-fly="{sample}">{sample} trial {t["trial"]:02d} 的前／後 30 秒窗只有 {t["track_first"]:.1f}／{t["track_last"]:.1f} 秒有效追蹤，佔時僅涵蓋這些秒數。</span>'
        strata=[]
        for f in flies:
            s=f['speed_strata'] or {'slow':{},'fast':{}}
            def pair(name):
                return ' ／ '.join(fmt(s[k].get(name),2) for k in ('slow','fast'))
            strata.append([f['sample'],pair('threshold'),pair('seconds'),pair('median_error'),pair('slope')])
        secondary=('<h5>前進較快時，暗條位置更靠近中線嗎？</h5>'
                   +tagged_table(table,['果蠅','下／上三分位門檻 mm/s','慢／快有效秒數','慢／快偏角中位數（°）','慢／快位置–轉速斜率（s⁻¹）'],strata,flies)
                   +'<p class="report-note">參照 <a href="#paper-ref-6">[6] Fig. 5B–D</a>，先保留前進 >1 mm/s。'
                   '在每隻內合併 trial，依時間加權取走速最低與最高三分之一，量 |條位置| 中位數。另在 |偏角| <60° 將左右反應鏡射，計算過原點的角速度對有號偏角斜率。'
                   '每個層級或其前方子集需有 ≥5 秒才報相應指標。兩欄差異是同一隻在不同走速下的描述，條位置本身會隨轉向更新。</p>')
    return tagged_table(table,head,rows,flies)+f'<p class="report-note">{note}</p>'+secondary


def tagged_table(table, headers, rows, flies):
    # Each fly has exactly one data row; keep a stable key for client-side scope filters.
    markup = table(headers,rows)
    for f in flies:
        key = f['sample']
        prefix = f'<tr><th scope="row">{key}'
        if prefix not in markup:
            raise ValueError(f'Missing row for {key}')
        markup = markup.replace(prefix, f'<tr data-audit-fly="{key}"><th scope="row">{key}',1)
    return markup


def precision_table(flies,table):
    if not flies or flies[0]['condition'] not in ('dark','random'):
        return ''
    rows=[]
    for f in flies:
        z=f['front_precision']
        rows.append([f['sample'],fmt(f['shuffle'],2)+' ／ '+fmt(z['null_mean'],2),
                     f'{z["hits"]:,} / {z["draws"]:,}', prob(f['original_front_p'])+' ／ '+prob(f['raw_p']),
                     prob(z['mc_ci'][0])+'–'+prob(z['mc_ci'][1]),
                     prob(f['original_holm20'])+' ／ '+prob(f['holm20'])])
    return ('<h5>同起點打亂次數對個體判讀的影響</h5>'
            +tagged_table(table,['果蠅','打亂期望 %（1,000／99,999 次）','達到實測的打亂組數',
                                 '單尾 p（原／本次）','尾端機率 95% 區間','全體 Holm p（原／本次）'],rows,flies)
            +'<p class="report-note">兩次使用相同的打亂規則與獨立亂數。區間只量化有限打亂次數的抽樣誤差。'
             '主要個體名單採 99,999 次的 p；圖中的前方超額沿用前期實測減原打亂均值，方便核對。</p>')


def trial_rows(f,table):
    kind=f['condition']
    if kind=='grid':
        h=['Trial','順向效應 °/s','OI','1 Hz 早期／晚期 °/s','靜止 − 移動前進 mm/s']
        rows=[[r['trial'],fmt(r['effect']),fmt(r['oi'],3),fmt(r['early'])+' ／ '+fmt(r['late']),fmt(r['slowing'])] for r in f['trials']]
    else:
        h=['Trial','有效行走 s','60 秒 R₁ 全時／行走','行走偏好角','移動 >2 mm/s 佔時','移動時 PVA','前／後 30 秒 ±30°',
           '行走 ΔR₁' if kind=='light' else '60 秒前方超額（百分點）']
        rows=[[r['trial'],fmt(r['walk_s'],1),fmt(r['all_r'],3)+' ／ '+fmt(r['walk_r'],3),
               (fmt(r['walk_angle'],1)+'°') if r['walk_angle'] is not None else '—',
               fmt(r['move_pct'],1)+'%',fmt(r['pva'],3),fmt(r['first30'],1)+' ／ '+fmt(r['last30'],1)+'%',
               fmt(r.get('delta_r') if kind=='light' else r.get('excess'),3 if kind=='light' else 1,True)]
              for r in f['trials']]
    return table(h,rows)


def one_fly(f,table):
    kind = f['condition']
    consistent = f'{f["consistent_trials"]}/{f["effective_trials"]}'
    return (f'<div class="audit-individual"><h4>這隻果蠅與文獻的對照</h4><p><strong>{decision(f)}</strong>　'
            f'{EFFECTS[kind]} {primary(f)}，{consistent} 個可用 trial 同向。單尾 p = {prob(f["raw_p"])}，'
            f'全體 Holm p = {prob(f["holm20"])}。</p><p class="report-note">{BRIDGES[kind]}</p>'
            '<details class="methods"><summary>逐 trial 數值、文獻讀出與個體檢定</summary>'
            +readout_table(kind,[f],table)+precision_table([f],table)+trial_rows(f,table)+model_table([f],table,True)
            +f'<p>{METHODS[kind]}</p><p class="report-note">文獻清單　{links(kind)}</p></details></div>')


def cohort_observation(kind,flies):
    if kind=='grid':
        reversals=[f for f in flies if f['early']>0 and f['late']<0]
        detail='、'.join(f'{f["sample"]}（{fmt(f["early"],1,True)} → {fmt(f["late"],1,True)} °/s）' for f in reversals) or '無'
        return f'在 1 Hz 下，起動後前半秒先順向、末四秒轉為逆向的個體為{detail}。逐段時間曲線可查這個逆轉是否被整段平均掩蓋。'
    if kind=='light':
        f=max(flies,key=lambda x:x['effect'])
        return (f'亮條可見時行走 R₁ 增幅最大的是 {f["sample"]}（{primary(f)}，'
                f'{f["consistent_trials"]}/{f["effective_trials"]} 個配對 trial 同向，個體 Holm p = {prob(f["holm20"])}）。'
                '判讀任意角定向時可看各 trial 的偏好角；把不同方向的軌跡合併會降低集中度。')
    if kind=='dark':
        f=max(flies,key=lambda x:x['front'])
        return (f'{f["sample"]} 在前方的表面停留比例最高（{fmt(f["front"],1)}%），'
                f'同起點打亂也有 {fmt(f["shuffle"],1)}%。這隻的行走比例中位數為 {fmt(f["median_walking_pct"],1)}%。'
                '從正前方起步時，停住就能維持很高的前方佔時。')
    toward=[f for f in flies if f['start'] is not None and f['late_angle'] is not None and f['late_angle']<f['start']]
    pairs=sum(f['start'] is not None and f['late_angle'] is not None for f in flies)
    return (f'比較同批可用 trial 的起始絕對偏角與末 20 秒平均絕對偏角，只有 {len(toward)}/{pairs} 隻末段較靠近前方'
            f'（{"、".join(f["sample"] for f in toward) or "無"}）。全 60 秒超過打亂與 trial 末是否回到前方可有不同結果。')


def cohort_scope(kind,table):
    flies=[f for f in audit()['flies'] if f['condition']==kind]
    g=audit()['groups'][kind]
    heads=['果蠅','日期 · test','活動中位數',EFFECTS[kind],'同向／可用 trial','單尾 p','個體 Holm p','個體判讀']
    rows=[[f['sample'],f['date'][5:].replace('-','/')+' · '+f['test'],fmt(f['median_walking_pct'],1)+'%',
           primary(f),f'{f["consistent_trials"]}/{f["effective_trials"]}',prob(f['raw_p']),prob(f['holm20']),decision(f)] for f in flies]
    extra=''
    if kind!='grid':
        axrows=[]
        for f in flies:
            a,w=f['axial_all'],f['axial_walk']
            axrows.append([f['sample'],fmt(a[0],1)+'° ／ '+fmt(a[1],3),fmt(w[0],1)+'° ／ '+fmt(w[1],3),
                           f'{f["hab_all_positive"]} ／ {f["hab_positive"]} ／ {f["hab_n"]}'])
        extra=(tagged_table(table,['果蠅','全時 FA／FS','行走 FA／FS','PVA 命中：全時／移動／合格 trial'],axrows,flies)
               +'<p class="report-note">FA／FS 沿用原 notebook 的 12 個 30° 方位格，對向合併成 6 軸，依各軸機率平方求最佳軸與強度。同軸的前後兩向會合併，朝前程度仍須讀有方向性的前方佔時。PVA 的兩種算法使用同一批「移動時間 >20%」試次，分別用全部及移動時間計算 20° 格的向量。</p>')
    return ('<div class="audit-cohort"><h4>哪些個體呈現文獻所描述的行為？</h4>'
            f'<p class="report-note">{BRIDGES[kind]}</p><p class="audit-count" aria-live="polite"></p>'
            f'<p class="report-note audit-interval" hidden>全體 {g["positive"]}/{g["n"]} 的同向比例，其二項精確 95% 區間為 '
            f'{100*g["ci95"][0]:.1f}–{100*g["ci95"][1]:.1f}%。群體等權效應為 {fmt(g["mean"],3 if kind=="light" else 2,True)}{UNITS[kind]}，'
            f'以果蠅效應為單位檢定 p = {prob(g["raw_p"])}、四組 Holm p = {prob(g["holm4"])}。'
            '群體檢定使用完整正負翻轉，假設個體獨立、虛無分布以零對稱。</p>'
            +f'<p class="audit-full-note" hidden>{cohort_observation(kind,flies)}</p>'
            +tagged_table(table,heads,rows,flies)
            +'<details class="pop-details"><summary>原文指標、方法與判讀界限</summary>'
            +readout_table(kind,flies,table)+precision_table(flies,table)+extra+model_table(flies,table)+f'<p>{METHODS[kind]}</p>'
            '<p>本次事後指定四種刺激各一個主要個體效應，對全體個體作單尾檢定及 Holm 家族校正。'
            '同向指效應 >0，嚴格支持另需校正 p&lt;0.05。改選活動範圍或略過一隻只更新畫面中的個體與分母。'
            '先前預定的兩項群體檢定、本批單條的 BH 與全體個體 Holm 各有不同假設與家族。</p>'
            f'<p class="report-note">文獻清單　{links(kind)}</p></details></div>')


def notebook_notes():
    return '''<details class="methods"><summary>Notebook 對應方法與重建檔</summary>
<ul><li><b>Light grid</b> 用一秒置中平滑計算轉速與角加速度。移動幀按 50 個刺激箱畫條件熱圖，對箱均值做 OLS 得 R²。逐幀 Pearson／Spearman、前 5% 高轉速、逐 trial 斜率、五秒波形、增益及 ±500 ms 位移相關都有獨立圖。靜止光柵保留於位移相關與原有刺激段分析。<a href="analysis/notebook_grid.py">光柵計算</a></li>
<li><b>One dimension</b> 直接呼叫指定 notebook 讀幀、分段、算 R 的函式。熱圖以真實 dt 加權。有效行走取原始前進速度 &gt;0.5 mm/s 連續 ≥0.2 秒。LOWESS（0.5 秒）用於顯示。新增明暗比值取各階段起點的共同長度，原文獻圖另用 ON 末窗配 OFF 首窗。<a href="analysis/notebook_one.py">單條計算</a></li>
<li><b>共同尺度</b> 跨隻熱圖先用共同的格線。單條先算各隻每格秒數或時間百分比再取平均。光柵在各隻同一刺激箱內正規化，只在實際採到該刺激的果蠅間平均。缺資料保留灰色。其他曲線以每隻一份摘要跨隻平均。</li>
<li><code>one_dimension.ipynb</code>、<code>dark_one_dimension.ipynb</code> 與 data 內的原版使用雷達圖、軌跡、時間加權佔時、角度 × 速度熱圖、行走／全時 R 及早晚窗。本次新增實算 0–30／30–60 秒前方佔時，以及全時和行走的軸角 FA、軸向強度 FS。逐 trial R 再平均可保留各次選擇不同角度的個體。</li>
<li><code>jump_bar_analysis_v2.ipynb</code> 依 trial 內跳動事件對齊，使用跳前偏好、跳後修正及 sham。正式 random initial start 每次只設定起始角，現有分析改量起始到末段方位；途中跳動的指標無適用事件。</li>
<li><code>inverse_upright_training_one_dimension.ipynb</code> 使用同一隻姿態前後配對，並保留雙條軸向 R₂。10 月可比 27° 子集為不同個體，圖中只在同一隻的「全時／行走」之間連線。</li></ul></details>'''


def list_result(label, group, test):
    decisions = [(f['sample'],test(f)) for f in group]
    yes = [name for name,flag in decisions if flag is True]
    no = [name for name,flag in decisions if flag is False]
    na = [name for name,flag in decisions if flag is None]
    return (f'<li>{label}：<b>{len(yes)}/{len(yes)+len(no)}</b>。符合：{"、".join(yes) or "無"}。'
            + (f'其餘：{"、".join(no)}。' if no else '')
            + (f'無法估計：{"、".join(na)}。' if na else '')+'</li>')


def study_results():
    groups={k:[f for f in audit()['flies'] if f['condition']==k] for k in LABELS}
    g,l,d,r=[groups[k] for k in LABELS]
    col=lambda key:lambda f: f[key]>0 if f.get(key) is not None else None
    raw=list_result('全體光柵 · 移動期實測淨順向',g,col('aligned_raw'))
    local=list_result('實測順向轉速通過個體 Holm 校正',g,lambda f:f['supported'])
    front=lambda key,threshold: ''.join(list_result(LABELS[k],groups[k],lambda f:f[key]>threshold) for k in ('dark','random'))
    steering=''.join(list_result(LABELS[k]+' · 轉向中線 >0', groups[k], col('steer')) for k in ('dark','random'))
    def strata_direction(f,key,sign):
        s=f['speed_strata']
        if not s or s['slow'][key] is None or s['fast'][key] is None:
            return None
        return sign*(s['fast'][key]-s['slow'][key])>0
    stratified=''.join(list_result(LABELS[k]+' · 快走組條位置較靠近中線', groups[k],
                                  lambda f:strata_direction(f,'median_error',-1))
                       +list_result(LABELS[k]+' · 快走組位置–轉速斜率較高',groups[k],
                                    lambda f:strata_direction(f,'slope',1)) for k in ('dark','random'))
    hab=''
    for k in ('light','dark','random'):
        animals=groups[k]
        descr='、'.join(f'{f["sample"]} {f["hab_positive"]}/{f["hab_n"]}' for f in animals)
        hab+=list_result(LABELS[k]+' · 至少一次單峰（全時 PVA 或單峰擬合）',animals,
                         lambda f:(model_counts(f)['unimodal_pva']+model_counts(f)['unimodal_fit']>0) if f['hab_n'] else None)
        hab+=list_result(LABELS[k]+' · 至少一次雙峰擬合',animals,
                         lambda f:model_counts(f)['bimodal_fit']>0 if f['hab_n'] else None)
        hab+=list_result(LABELS[k]+' · 至少一次移動時 PVA>0.5',animals,lambda f:f['hab_positive']>0 if f['hab_n'] else None)
        hab+=f'<li>{descr}（移動時 PVA 命中／可分析 trial）。</li>'
    checks=json.loads((DATA/'fig1_checks.json').read_text(encoding='utf8'))
    retention=list_result('同次 ON/OFF 角差小於跨 trial 重配期望',
                          checks['light_retention'],lambda f:f['measured_deg']<f['perm_expected_deg'] if f['n']>=2 else None)
    with (DATA/'fixation_learning_by_test.csv').open(encoding='utf-8-sig',newline='') as source:
        learning={t['sample']:float(t['delta']) for t in csv.DictReader(source) if t['cohort']=='recent_60s' and t['metric']=='excess' and t['delta']}
    repeated=''.join(list_result(LABELS[k]+' · 末三次相對首三次的前方超額增加',groups[k],
                                 lambda f:learning[f['sample']]>0 if f['sample'] in learning else None) for k in ('dark','random'))
    cannot=lambda s:'<li><b>原文主要結論無法逐隻判定。</b>'+s+'</li>'
    return {
        1:raw+local,
        2:list_result('20 秒配對 · 亮條行走 R₁ 高於熄燈',l,col('effect'))+
          list_result('20 秒配對通過 全體 Holm',l,lambda f:f['supported'])+
          cannot('本組各隻都有 60 秒亮條；等長 60 秒黑暗及行走途中跳條的配對個體皆為 0。原文的極座標向量並無單隻通過分數。'),
        3:'<li>原文主圖／補圖的最低試次門檻，本批暗條 <b>0/7 隻</b>具納入資格。七隻皆保留於本地分析。將本批前 20 秒平均前進 ≥4 mm/s 套到每隻 10 個 trial，達速次數為 '
          +'、'.join(f'{f["sample"]} {f["n_fast"]}/10' for f in d+r)+'。</li>'
          '<li>前 20 秒 ±30° 高於均勻角度參照 1/6 的個體如下，這個計數會受起點影響。</li>'+front('front30',100/6),
        4:'<li>本地整場走速採平移速度，合併 trial 檔中的三個階段。先套原文平均走速 ≥1 mm/s、平均有號轉速在 ±10°/s 內，再檢查 20 Hz 插值後的前方佔時。</li>'
          +''.join(list_result(LABELS[k]+' · 通過本地對應的走速與偏轉門檻',groups[k],
                               lambda f:paper_curves()['bahlQuality'][f['sample']]['passed'])
                   +list_result(LABELS[k]+' · 通過門檻後，前 20 秒 ±10° 高於均勻參照 1/18',groups[k],
                               lambda f:bahl_front10(f)>100/18 if paper_curves()['bahlQuality'][f['sample']]['passed'] else None)
                   for k in ('dark','random'))+raw+
          cannot('沒有 T4/T5 阻斷及對照組。光柵與黑條兩項行為可分別對照，這批無法判定神經路徑分離。'),
        5:list_result('光柵移動時平均前進速度較低',g,col('slowing'))+cannot('沒有多空間週期的刺激矩陣可拆開速度與時間頻率調諧。'),
        6:stratified+steering+cannot('未給獨立運動目標、中途突移、P1／aIPg 喚起或通路操弄，無法由這些轉向數值識別可調增益的神經來源。'),
        7:hab+'<li>'+FIT_LIMITS+'</li>'+cannot('本批沒有原文的強化與獎賞對照，無法檢驗制約學習。'),
        8:list_result('逐 trial 平均 OI>0',g,col('oi'))+
          list_result('3/3 trial 的 OI 皆正',g,lambda f:all(t['oi']>0 for t in f['trials']))+
          cannot('神經反應需要同一隻的鈣訊號。OI 只對照原文的行為部分。'),
        9:list_result('1 Hz 早期正且晚期負',g,lambda f:f['early']>0 and f['late']<0)+
          cannot('可數時序同型的果蠅；沒有對比系列，故尚無可判定「受高對比引發逆轉」的個體。'),
        10:cannot('所需單位是有已知轉動真值的儀器測試。正式行為動物不能作為追蹤誤差校準樣本。'),
        11:retention+cannot('沒有 EB 鈣影像，無法估計神經相位或黑暗中的神經積分增益。'),
        12:raw+list_result('前進減速',g,col('slowing'))+cannot('沒有分離移動亮／暗邊緣與 L1/L2/L3 操弄。'),
        13:raw+cannot('此處對照旋轉圖樣有無引出定向，不能就這些果蠅判定偏振定向或儀器間等效。'),
        14:repeated+cannot('兩個未強化的暗條組均無安全區訓練及 probe，不可標作「學會」或「未學會」。'),
        15:cannot('本批及歷史姿態試驗都沒有 P-EN / E-PG 神經相位。能估計的是球上左、右轉動。'),
        16:cannot('缺同隻的單／雙線索訓練及前後神經接受野測繪。雙亮條的軸向 R₂ 為行為描述。'),
        17:cannot('目前單條組沒有同隻、相同影片的開迴路重播及腦區 LFP。0 隻具完整配對。'),
        18:cannot('沒有競爭物體、頻率標記與神經相位，單一 bar 寬不足以測試尺寸偏好。前方 ±30° 佔時可在暗條組查閱。'),
    }


def requested_literature():
    results=study_results()
    entries=[]
    options=[]
    for p in studies():
        n=p['id']
        options.append(f'<option value="paper-ref-{n}">[{n}] {escape(p["authors"])} ({p["year"]})</option>')
        item=(f'<article id="paper-ref-{n}" class="audit-study paper-reference-entry"><h4><b>[{n}] {escape(p["authors"])}'
              f'（{p["year"]}）</b>　<span lang="en">{escape(p["title"])}</span></h4>'
              f'<p class="report-note">{escape(p["journal"])}　·　{escape(p["location"])}</p>'
              f'<p><b>實驗與對照</b>　{escape(p["design"])}</p>'
              f'<p><b>分析與原文結論</b>　{escape(p["finding"])}</p>'
              f'<p><b>套用到這批資料</b>　{escape(p["application"])}</p>'
              f'<ul class="audit-study-results">{results[n]}</ul>'
              f'<p><a href="{p["url"]}">原文與方法</a> · <a href="https://doi.org/{p["doi"]}">DOI {p["doi"]}</a></p></article>')
        entries.append(item)
    return ('<details class="paper-details" id="paper-literature"><summary>指定的 18 篇論文：逐篇方法、結論與逐隻對照</summary>'
            '<p>依來單順序排列。以下固定使用所有正式個體。不同論文常看同一組行為，請勿把符合隻數跨篇相加。'
            '「無法判定」表示缺少判斷該主張所需的條件；原研究公布的群體平均也不構成個體門檻。</p>'
            +'<label class="paper-ref-picker">選擇論文 <select>'+''.join(options)+'</select></label>'+''.join(entries)+'</details>')


def refresh_handoff(report, behavior, primary):
    """Keep the detailed literature notes and manuscript legend beside the reading report."""
    from lxml import html
    from manuscript_caption import captions
    handoff = report / 'HANDOFF.md'
    marker = '## 指定論文的逐篇對照'
    previous = handoff.read_text(encoding='utf8')
    summary = previous.split('\n' + marker, 1)[0].rstrip()
    peak_heading = '## 亮條峰值對齊的逐隻核對'
    summary = summary.split('\n'+peak_heading, 1)[0].rstrip()
    from plate_data import light_peak_rows
    bright = light_peak_rows(report/'data', [f for f in audit()['flies'] if f['condition']=='light'])
    peak_table = ['| 果蠅 | 可配對追蹤窗 | ON 自己峰 ±30° | OFF 自己峰 ±30° | OFF 沿用 ON 峰 ±30° | 峰位差 | 有效行走拆半配對 | ON 維持分數 | OFF 維持分數 |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for f in bright:
        peak_table.append('| '+' | '.join([f['sample'],str(f['paired'])+'/'+str(f['n']),
            *[fmt(f[k],1)+'%' for k in ('on_near','off_near','transferred')],fmt(f['drift'],1)+'°',
            str(f['n_cv'])+'/'+str(f['n']),fmt(f['on'],3),fmt(f['off'],3)])+' |')
    paragraphs = [summary, peak_heading,
                  '亮條 ON 末 20 秒與 OFF 首 20 秒等長配對，各窗需追蹤至少 18 秒。依實際有效秒數選出停最久的 10° 角度箱。並列 ON 自己峰、OFF 自己峰與 OFF 沿用原 ON 峰的平面行走軌跡、逐秒相對角度軌跡、時間 × 角度與平移速率 × 角度熱圖。完整 60 秒 ON 另畫軌跡與熱圖。平面軌跡將峰向轉為正上方，角度圖將峰向設為 0°；兩者保留原始位移尺度與角度差。OFF 使用熄燈後持續追蹤的虛擬方位。',
                  '峰位以所有有效時間估計，包含停步。集中度 R₁ 另列有效行走版本。穩定性用前半窗行走峰位預測後半窗角度，計算平均 cos（角差）。等長窗拆為 10＋10 秒，完整 ON 拆為 30＋30 秒。每半窗需追蹤 ≥90%、有效行走 ≥15%。有效行走為平滑前進速率 >0.5 mm/s 且持續 ≥0.2 秒。已知各自對齊會將峰放在 0°，解讀穩定性時，使用未參與選峰的後半窗與共同 ON 參照。',
                  '\n'.join(peak_table),
                  '上表包含全部亮條紀錄。第二區依主要行走 R₁ 的方向選取個體。保留原 ON 峰的佔時與拆半維持分數回答不同問題，不能直接視為固定正前方、學習或記憶的證據。',
                  marker,
                  '以下依原清單順序列出已核對的原圖與本地可比結果。多篇可能參照相同的果蠅，符合隻數須按各篇的問題解讀。']
    outcomes = study_results()
    for paper in studies():
        n = paper['id']
        paragraphs.extend([f"### {n}. {paper['authors']}（{paper['year']}）",
                           f"**{paper['title']}**　{paper['journal']}。{paper['location']}",
                           f"**實驗與對照**　{paper['design']}", f"**原文結果**　{paper['finding']}",
                           f"**本批怎麼對照**　{paper['application']}"])
        items = html.fragment_fromstring(outcomes[n], create_parent='ul').xpath('./li')
        paragraphs.extend(['\n'.join('- ' + item.text_content().strip() for item in items),
                           f"[原文與方法]({paper['url']}) · [DOI]({ 'https://doi.org/' + paper['doi'] })"])
    paragraphs.append('## Figure 1 英文圖說與裝置註記')
    cap = html.fragment_fromstring(captions(behavior,primary), create_parent='div')
    paragraphs.extend(p.text_content().strip() for p in cap.xpath('.//p'))
    updated = '\n\n'.join(paragraphs) + '\n'
    if updated != previous:
        handoff.write_text(updated,encoding='utf8')
