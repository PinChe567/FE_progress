"""Insert time-by-angle plots into the weekly dashboard without disturbing existing data plates."""
from pathlib import Path
import json,re
from dark_groups import MEMBERS

ROOT=Path(__file__).resolve().parent
TITLE={'front':'Fixation','back':'Anti-fixation'}
COND={'dark':'固定起始','random':'隨機起始'}

def widget(kind,zone,animal=None):
    code=f'{kind}-{zone}'
    title=TITLE[zone]
    ids=[animal] if animal else list(MEMBERS[kind][zone])
    uid=code+'-traces'+('-'+animal if animal else '')
    who=f'{animal} · ' if animal else ''
    count=f'N = {len(ids)} · n = {len(ids)*10}'
    sel='' if animal else '<label>個體 <select class="tp-who" aria-label="選擇果蠅"><option value="">整組</option>'+''.join(f'<option>{k}</option>' for k in ids)+'</select></label>'
    head=(f'<span>{who}{title} · 逐次暗條軌跡</span>' if animal else f'<span class="duo-kind">{title}</span>')
    zoom='' if animal else '<button type="button" class="duo-enlarge" aria-label="放大暗條軌跡">放大</button>'
    return (f'<figure class="read-figure tp-widget {zone}" id="{uid}" data-keys="{",".join(ids)}" data-condition="{kind}" data-zone="{zone}">'
            f'<h5 class="sized">{head}<span class="sample-size">{count}</span>{zoom}</h5>'
            '<div class="tp-controls">'+sel+
            '<label>軌跡 <select class="tp-trial" aria-label="標出單一 trial"><option value="">全部</option></select></label>'
            '<label>時間 <select class="tp-window" aria-label="切換時間範圍"><option value="60">0–60 s</option><option value="20">0–20 s</option><option value="10">0–10 s</option></select></label>'
            '<label title="每秒各 trial 代表角度的圓形標準差"><input type="checkbox" class="tp-spread" checked>±1 SD</label></div>'
            '<div class="tp-svg"></div>'
            '<div class="tp-readout" aria-live="off"></div>'
            '<div class="tp-stats"></div>'
            '<div class="tp-files"><button class="tp-save" type="button">下載軌跡圖 SVG</button><button class="tp-csv" type="button">下載逐秒 CSV</button></div>'
            + ('<div class="tp-daily-note">淺線為各 trial，深色點為每秒圓形平均，橫線為 ±1 圓形標準差。R 越接近 1，方向越集中。數值依完整 60 秒分段，首秒可能缺測。選取單一 trial 只會加深該線。</div>' if animal else '')
            +'</figure>')

def row(kind,records):
    random=kind=='random'
    all_trials=[t for item in records.values() if item['kind']==kind for t in item['trials']]
    n_missing=sum(t['seconds'][0] is None for t in all_trials)
    caption='先暗 3 秒，條紋從 ±90° 內的隨機位置出現。' if random else '先暗 3 秒，條紋從 0° 出現。'
    sections=['<section class="duo-row tp-row" data-analysis="trajectory" id="'+kind+'-trajectory">',
        '<h4>暗條角度隨時間的變化</h4>',
        '<div class="tp-caption">'+caption+'時間從上往下。淺線為各 trial，深色點為每秒圓形平均，橫線為 ±1 圓形標準差。虛線對準各組目標中心。左圖中央為 0°，右圖中央為 180°、兩端為 0°。底色標出各組目標區。</div>',
        '<div class="duo-columns">']
    for z in ['front','back']:
        sections.append(f'<div class="duo-cell {z}" data-trajectory="{kind}-{z}">'+widget(kind,z)+'</div>')
    sections+=['</div>',
       '<p class="tp-caption"><b>判讀收斂</b>　平均角距變小表示更靠近目標，R 上升表示不同 trial 的方向更集中。兩者需一起看，角度平均接近目標也可能是左右抵銷。</p>',
       '<details class="tp-method"><summary>時間對齊、角度統計與起始條件</summary>',
       f'<p>以 CSV 中第一筆 ON（state 1）為 0 秒，採用 60 秒刺激期，含停步。上緣短線標記設定的起始角，實際追蹤從有效資料開始。首秒有 {n_missing}/{len(all_trials)} 次沒有有效紀錄，因此時段摘要從 1 秒開始。最後一秒可能只涵蓋部分時間。缺測不補零，游標移到圖上可查各秒有效次數。</p>',
       '<p>角度沿用主分析的虛擬暗條中心（負航向角，0.5 秒局部線性平滑）。淺線在各連續有效段內以 20 Hz 繪製。跨越圖邊時從另一側接續，Fixation 在 ±180° 換邊，Anti-fixation 在 0° 換邊。逐秒統計用原時間解析度，每次先按有效秒數加權算圓形平均，再把各次代表角度轉成單位向量。每隻內各次等權、組內各隻等權。右圖只移動顯示座標，讀值與匯出的角度保留原符號。</p>',
       '<p>平均向量的方向為平均角度，長度為 R。水平誤差棒為 ±√(−2 ln R) 弧度轉成角度，表示各次的離散程度。跨越邊界的橫線分成兩段，半寬達 180° 時畫滿整圈。R 越接近 0，平均角度越不穩定。這些誤差棒不代表平均值的信賴區間。</p>',
       '<p>角距取各有效時間點到指定目標中心的最短圓周距離，逐秒依時間、trial、果蠅分層平均。表中各段對有效秒等權，選擇單一 trial 只會加深該線。分組曾參考本批資料，結果屬描述性分析。270° 顯示器的缺口內只有虛擬角度。</p>']
    if random:
        sections+=['<p><b>隨機起始與中途跳轉</b>　<a href="https://doi.org/10.1038/nn.3386" target="_blank" rel="noopener noreferrer">Bahl 等人（2013）</a>將暗條起點隨機設於 −180° 到 +180°，再開放 20 秒閉迴路控制。這裡的起點限於 ±90°，起始分布本身偏向 0°。'
                   '<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC7688015/" target="_blank" rel="noopener noreferrer">Green 等人（2019）圖 2</a>在果蠅已定向時移動亮條，檢驗能否回到跳轉前的角度。本實驗可看定向如何建立，無法從起始資料估計回到跳轉前方向所需的時間。</p>']
    sections+=['</details></section>']
    return ''.join(sections)

def apply(page,records):
    expected={key for pair in MEMBERS.values() for ids in pair.values() for key in ids}
    assert set(records)==expected and 'id="tp-data"' not in page
    for kind,pair in MEMBERS.items():
        marker=f'<section class="duo-row" data-analysis="1" id="{kind}-pair-1">'
        assert page.count(marker)==1
        page=page.replace(marker,row(kind,records)+marker,1)
        for z,ids in pair.items():
            for key in ids:
                assert records[key]['zone']==z and records[key]['kind']==kind
                marker=f'<figure class="read-figure sg-daily" id="{kind}-targets-{key}"'
                if marker in page:
                    page=page.replace(marker,widget(kind,z,key)+marker,1)
    # Preserve integrity hashes of the newly expanded plates.
    import hashlib
    def stamp(m):
        return '<!--readplate '+m[1]+' '+hashlib.sha256(m[2].encode()).hexdigest()+'-->'+m[2]+'<!--endreadplate-->'
    page=re.sub(r'<!--readplate ((?:daily-(?:dark|random)-\w+|population-(?:random|dark))) [0-9a-f]+-->(.*?)<!--endreadplate-->',stamp,page,flags=re.S)
    css=(ROOT/'bar_timecourse.css').read_text('utf8')
    js=(ROOT/'bar_timecourse.js').read_text('utf8')
    payload=json.dumps({k:v['trials'] for k,v in records.items()},separators=(',',':'),allow_nan=False)
    return page.replace('</head>','<style id="tp-style">'+css+'</style></head>',1).replace('</body>',f'<script type="application/json" id="tp-data">{payload}</script><script>{js}</script></body>',1)
