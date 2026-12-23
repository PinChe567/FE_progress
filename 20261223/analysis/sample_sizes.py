"""Label the sampling unit of each analysis without changing any measurements."""
import csv
import json
import re
from html import escape
from pathlib import Path

HEADER = ('<p class="size-key"><b>N</b> 果蠅數　<b>n</b> trial 數。'
          '同一隻的重複試次只算一隻。分圖取樣不同時，依分圖標示。</p>')
NOTES = """## 圖上的樣本數

**N** 為不同果蠅數，**n** 為 trial 數。主分析以果蠅為獨立單位。各圖標出該圖使用的資料，分圖另有標示時以分圖為準。時間窗的範圍表示各窗可計算該指標的最小至最大數量，不影響主分析的納入。早晚期各取每隻 3 次，同一批果蠅配對。逐一移除分析分別標示全組與每次重算的樣本數。

Figure 1c 和 S1d–f 取各隻前三次的末段全暗窗。Figure 1d 的 OI 熱圖與其餘光柵分析採相同個體。S3 的歷史儀器測試若缺少可靠個體識別，按原始批次、場次、檔案或讀值列數量。S4 的早晚期按每期標示。歷史雙亮條的全時、行走和 ON/OFF 配對各用實際資料量。"""

CSS = """<style id="sample-size-style">
.size-key{margin:.85rem 0 0;color:#49645b;font-size:.87rem;line-height:1.55}
.size-key b{color:#165c53;font-variant-numeric:tabular-nums}
.read-figure>h5.sized,.read-panel h6.sized{display:flex;align-items:baseline;flex-wrap:wrap;gap:.12rem 1rem;justify-content:space-between;break-after:avoid}
.sample-size{font-family:"Segoe UI","Microsoft JhengHei","PingFang TC",sans-serif;font-size:.89rem;letter-spacing:.005em;color:#21635a;font-weight:600;font-variant-numeric:tabular-nums;display:inline-flex;flex-wrap:wrap;column-gap:.8em;align-items:baseline}
.sample-size>span{white-space:nowrap}.sample-size .subcount{color:#526861;font-size:.93em;font-weight:500}
.read-panel h6.sized{column-gap:.6em}.read-panel h6 .sample-size{font-size:.78rem;font-weight:550}
.read-panel h6 .same-count{color:#536e67;font-weight:450}
@media(max-width:700px){.read-figure>h5 .sample-size{font-size:.84rem}.read-figure>h5.sized{gap:.16rem .65rem}}
@media print{.sample-size{font-size:9pt}}
</style>"""

def count(N,n):
    return f'N = {N} · n = {n}'

def badge(label, extra='', same=False):
    kind = 'sample-size same-count' if same else 'sample-size'
    sub = f'<span class="subcount">{escape(extra)}</span>' if extra else ''
    return f'<span class="{kind}"><span>{escape(label)}</span>{sub}</span>'

def fmt_range(xs):
    lo,hi=min(xs),max(xs)
    return str(lo) if lo==hi else f'{lo}–{hi}'

def samples_by_window(windows):
    cells=[(sum(v>0 for v in w),sum(w)) for w in windows if sum(w)]
    if not cells:return None
    return count(*(fmt_range(x) for x in zip(*cells)))

def notebook_counts(title, caption, sources):
    """Use the exact notebook pair mask, including the denominator test on ratios."""
    if title.startswith('從 ON、OFF 各自的起點算起'):
        metric={'全時 R₁':0,'軸向 R₂':1,'行走 R₁':2,'行走比例':3,'平移速率':4}
        k=metric[caption.split(' · ')[0]]
        ratio=caption.endswith('OFF/ON')
        amounts=[sum(t['on'][k] is not None and t['off'][k] is not None
                     and (not ratio or t['on'][k]>1e-6) for t in f['matched']) for f in sources]
        return count(sum(v>0 for v in amounts),sum(amounts))
    if caption in ('有效行走方向集中度','行走 R₁') and title in (
            '熄燈前後：每隻果蠅的十秒時程','刺激到熄燈的十秒窗','同一階段的前、後三十秒'):
        field='half' if title.startswith('同一階段') else 'ten'
        windows=[]
        for phase in ('on','off'):
            sets=[f['states'][phase]['trials'] for f in sources]
            num=max(len(t[field]) for ts in sets for t in ts)
            for j in range(num):
                windows.append([sum(j<len(t[field]) and t[field][j] is not None
                                    and t[field][j][2] is not None for t in ts) for ts in sets])
        return samples_by_window(windows)
    if title=='偏好角、集中度與有效行走比例' and caption.startswith('有效行走'):
        phase='on' if 'ON' in caption else 'off'
        return samples_by_window([[sum(t['metrics'][2] is not None for t in f['states'][phase]['trials']) for f in sources]])
    if title=='把 trial 合在一起，集中度改變多少？':
        phase='on' if 'ON' in caption else 'off'
        n=samples_by_window([[sum(t['metrics'][2] is not None for t in f['states'][phase]['trials']) for f in sources]])
        if n and n!=count(len(sources),sum(len(f['states'][phase]['trials']) for f in sources)):
            return '行走 '+n
    return None

def annotate(page,audit,book,posters):
    if 'id="sample-size-style"' in page:
        raise ValueError('Sample sizes already rendered')
    kept={k for k,q in audit['qc'].items() if q['keep']}
    members={k:[f for f in audit['flies'] if f['condition']==k and f['sample'] in kept]
             for k in ('grid','light','dark','random')}
    daily={f['sample']:f for f in audit['flies']}
    def size(rows):return len(rows),sum(f['n_trials'] for f in rows)
    full=count(*size(audit['flies']))
    main=count(*size([daily[k] for k in kept]))
    # Interleave scope changes with figures. No changes to plots, event handlers or data.
    token=re.compile(r'<details class="test" id="daily-\w+-(\w+)"|<div role="tabpanel" id="population-(\w+)"|<section id="paper-figure1"|<figure\b.*?</figure>',re.S)
    rows=None
    paper=False
    def annotate_one(m):
        nonlocal rows,paper
        src=m[0]
        if m[1]:
            rows=[daily[m[1]]]
            return src
        if m[2]:
            rows=members[m[2]]
            return src
        if src.startswith('<section'):
            paper=True
            return src
        if 'stimulus-guide' in src:return src
        title=re.search(r'<h5>(.*?)</h5>',src)[1]
        extra=''
        if paper:
            if 'paper-oi' in src:
                label=count(*size(members['grid']))
            elif 'id="supp-s1"' in src:label='a–c　'+full
            elif 'id="supp-s2"' in src:label='示例　'+count(1,1)
            elif 'id="supp-s3"' in src:label='a–b　'+full
            elif 'id="supp-s4"' in src:label='a–h　'+main
            else:label='主分析　'+main
        else:
            N,n=size(rows)
            label=count(N,n)
            group=rows[0]['condition']
            if 'leave-one' in src:
                sizes={n-f['n_trials'] for f in rows}
                extra='每次略去一隻　'+count(N-1,fmt_range(sizes))
            elif title=='重複 trial 後的前方定位':
                extra=f'首、末各 n = {3*N}'
            elif title=='逐刺激段的光柵速度 × 果蠅轉速':
                extra=f'{24*n} 個移動段'
            elif title=='三次 trial 的速度追隨':
                extra=f'每個序位 n = {N}'
            sources=[book[f['sample']] for f in rows] if group!='grid' else []
            many=src.count('<h6>')>1
            def subpanel(match):
                caption=match[1]
                specific=notebook_counts(title,caption,sources) if sources else None
                if title=='熄燈前後：每兩秒的行走與方位':
                    k={'全時方向集中度':3,'有效行走方向集中度':4,'有效行走比例':2}[caption]
                    cells=[t['cells'] for t in posters[rows[0]['sample']]]
                    windows=[[sum(c[0]>=1.8 and c[k] is not None for c in col)]
                             for col in zip(*cells,strict=True)]
                    specific=samples_by_window(windows)
                if not many and not specific:return match[0]
                same=specific in (None,label)
                tag=specific or label
                if not same and '–' in tag:tag='各窗 '+tag
                return '<h6 class="sized"><span>'+caption+'</span>'+badge(tag,same=same)+'</h6>'
            src=re.sub(r'<h6>(.*?)</h6>',subpanel,src)
        return src.replace('<h5>'+title+'</h5>','<h5 class="sized"><span>'+title+'</span>'+badge(label,extra)+'</h5>',1)
    text=token.sub(annotate_one,page)
    assert text.count('<h5 class="sized">')==text.count('<figure ')-text.count('class="read-figure stimulus-guide"')
    text=text.replace('</head>',CSS+'</head>',1).replace('</nav></header>','</nav>'+HEADER+'</header>',1)
    return text

def add_notes(md):
    end=md.index('## 12/15')
    return md[:end]+NOTES+'\n\n'+md[end:]

def posture_sizes(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:
        rows=[r for r in csv.DictReader(stream) if r['matched_27']=='1']
    result={}
    for key in ('n_trials','n_walking_R2','n_walking_pairs'):
        v=[int(r[key]) for r in rows]
        result[key]=(sum(x>0 for x in v),sum(v))
    return result


def label_main_figure(fig, data):
    """Attach counts to the actual axes, before exporting both vector formats."""
    data=Path(data)
    def load(name):
        return json.loads((data/name).read_text(encoding='utf8'))
    samples=load('literature_audit.json')['flies']
    dark=load('fig1_motor.json')['summary']['primary']
    inv=posture_sizes(data/'fig1_inverted.csv')
    def size(kind,omit=()):
        rows=[r for r in samples if r['condition']==kind and r['sample'] not in omit]
        return len(rows),sum(r['n_trials'] for r in rows)
    headings=[
        ('Locomotion in darkness','Dark locomotion',(dark['n_flies'],dark['n_trials'])),
        ('Grating-evoked turning','Grating-evoked turning',size('grid')),
        ('Orientation to a single','Orientation to a single light bar',size('light')),
        ('Dark bar · fixed','Dark bar · fixed start',size('dark')),
        ('Dark bar · random','Dark bar · random initial bearing',size('random')),
        ('Posture ·','Posture',inv['n_trials'])]
    for prefix,title,(N,n) in headings:
        target,=[t for t in fig.texts if t.get_text().startswith(prefix)]
        target.set_text(f'{title}    N = {N}, n = {n}')
    for ax in fig.axes:
        title=ax.get_title(loc='left')
        if title.startswith('Trial OI'):
            N,n=size('grid')
            ax.set_title(f'OI   N={N}, n={n}',fontsize=5.35,loc='left',pad=3.5)
        elif title.startswith('Peak stability'):
            ax.set_title('Peak stability',fontsize=5.9,loc='left',pad=3.5)
        elif title=='Walk bouts':
            ax.set_xticks([0],['Flies'])
        elif title=='Axis strength':
            ax.set_xticks([0,1],[f'All\nn={inv["n_trials"][1]}',f'Walk\nn={inv["n_walking_R2"][1]}'])
        elif title=='27° dual bars':
            ax.set_xticks([0,1],['Up\nN=3, n=30','Inv.\nN=2, n=40'],fontsize=4.75)

