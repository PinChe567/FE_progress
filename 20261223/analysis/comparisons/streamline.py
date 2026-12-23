"""Curate the Dec 23 report after all analysis panels have been assembled."""
import json,re,struct,base64
from pathlib import Path
CACHE=Path(__file__).resolve().parents[1]/'_final'
def span(s,mark,offset=0):
    i=s.index(mark,offset);i=s.rfind('<',0,i+1)
    name=re.match(r'<([a-z0-9]+)\b',s[i:i+100]).group(1)
    tag=re.compile(r'</?'+name+r'(?=[\s>])[^>]*>')
    n=0
    for m in tag.finditer(s,i):
        n+=-1 if m[0].startswith('</')else 1
        if not n:return i,m.end()
    raise ValueError(mark)

def replace(s,edits):
    out=[];last=0
    for a,b,piece in sorted(edits,key=lambda r:r[0]):
        assert a>=last
        out.extend((s[last:a],piece));last=b
    return ''.join(out)+s[last:]

def take(g,mark,keep,expected):
    pos=0;edits=[]
    for j in range(expected):
        a,b=span(g,mark,pos)
        if j not in keep:edits.append((a,b,''))
        pos=b
    assert mark not in g[pos:],mark
    return replace(g,edits)

def speeds(obj,caption,marked=0):
    def cells(vals):
        return ''.join(f'<td>{v:.2f}</td>' for v in vals)
    h='<div class="ivtbl"><table class="ivstats" aria-label="'+caption+'"><thead><tr><th rowspan="2" scope="col">Trial</th><th colspan="3" scope="colgroup">平移速率（mm/s）</th><th colspan="3" scope="colgroup">絕對轉向速率（°/s）</th></tr><tr>'+('<th>全期</th><th>最快 50%</th><th>最快 20%</th>'*2)+'</tr></thead><tbody>'
    for row in obj['rows']:
        k=row['trial'];sel=' class="sel"' if k==marked else ''
        lab=f'{k:02d}'+(' · 影片' if sel else '')
        h+=f'<tr{sel}><td>{lab}</td>'+cells(row['values'])+'</tr>'
    return h+'</tbody><tfoot><tr><th scope="row">等權平均</th>'+cells(obj['mean'])+'</tr></tfoot></table></div>'

def inverted(g,cache):
    ranks=json.loads((cache/'inverted_speeds.json').read_text('utf8'))
    selected=ranks['video'];assert selected==1
    rows=ranks['bar'];q=rows['rows'][selected-1]
    motion=json.loads((cache/'motion22.json').read_text('utf8'))[selected-1]
    assert all(abs(x-y)<.000006 for x,y in zip(motion['avg'],q['values'][::3]))
    assert max(u[0] or 0 for u in motion['series'])<5 and max(u[1] or 0 for u in motion['series'])<150
    g=g.replace('class="chapter" aria-labelledby="inv-title"','aria-labelledby="inv-title"')
    g=g.replace('<header class="chapter-head">','<header class="ivtitle">').replace('<h2 id="inv-title">倒立行走觀察</h2>','<h3 id="inv-title">倒立行走 · test 01</h3>')
    g=g.replace('margin:38px auto 72px','margin:20px auto 42px')
    g=g.replace('</style>',"""#inverted-M06 .ivtitle p{margin:4px 0 8px;font-size:.91rem;color:#516d65}
#inverted-M06 .ivtitle .period{font:600 .78rem Arial,sans-serif;letter-spacing:.09em;color:#147068}
#inverted-M06 table.ivstats{margin:.55em 0 .8em;line-height:1.45;min-width:595px}
#inverted-M06 table.ivstats th{text-align:center;color:#20443d}
#inverted-M06 table.ivstats tr:first-child th:nth-child(2){color:#126ca1;background:#e6f2f9}
#inverted-M06 table.ivstats tr:first-child th:nth-child(3){color:#a24b1f;background:#fbefe6}
#inverted-M06 .ivstats td:nth-child(5),#inverted-M06 .ivstats thead tr:last-child th:nth-child(4){border-left:1px solid #d7e5e1}
#inverted-M06 .ivstats tfoot{background:#eef4f2;font-weight:700;border-top:2px solid #89b1a5}
#inverted-M06 .ivstats tr.sel{background:#f4f9f7;color:#076c60}
#inverted-M06 .ivbar{justify-content:space-between;margin:.9rem 0 .44rem;font-size:.93rem}
#inverted-M06 .ivgrid .ivpair{margin-bottom:1.2rem}
#daily-inverted{scroll-margin-top:1rem}
</style>""")
    start=g.index('<div class="ivnumbers">');end=g.index('<div class="ivlabels">')
    g=g[:start]+speeds(rows,'閉迴路單亮條倒立速率',selected)+f"""<p class="ivsmall">每次取亮條期 60 秒內的有效追蹤時間，包含停步。平移取左右及前後速度的合成大小，轉向取平滑航向變化率的絕對值。兩種速率各自由快到慢排列，依持續時間取最快 50% 或 20% 加權平均，再將各次等權平均。</p>
<div class="ivbar"><strong>代表影片 · Trial {selected:02d}</strong><span>有效追蹤 {q['valid']:.1f} / 60 s（{q['valid']/60:.1%}）</span></div>
<p class="ivsmall">五次追蹤覆蓋率均超過 95%，選平均平移速率最高的一次示範。雙鏡頭以時間戳對齊至 30 fps，缺幀沿用前一格。</p>"""+g[end:]
    start=g.index('<div class="ivtbl">',g.index('<video'));end=g.index('<div class="ivgrid">',start)
    g=g[:start]+'<p class="ivsmall">曲線為影片中這一次的每秒時間加權平均，有效追蹤不足 0.5 秒處留白。</p>'+g[end:]
    pos=g.index('<div class="ivpair">',g.index('<div class="ivgrid">'))
    g=g[:pos]+speeds(ranks['grid'],'開迴路光柵倒立速率')+'<p class="ivsmall">光柵的速率統計沿用上表算法，每次取實驗期 255 秒，包含適應、靜止及移動。下圖的追隨反應只取 24 段移動期。</p>'+g[pos:]
    g=g[:g.index(',data=')]+',data='+json.dumps(motion['series'],separators=(',',':'))+g[g.index(",clock=root"):]
    g=g[:g.index(',buttons=')]+g[g.index(',lines='):]
    g=g[:g.index('let idx=')]+g[g.index('function chart'):]
    g=g.replace('data[idx].series.forEach','data.forEach').replace("'Trial '+pad(idx)+'　'","'Trial 01　'")
    g=g[:g.index('function select(i)')]+"lines.forEach(chart);"+g[g.index("video.addEventListener('timeupdate'"):]
    g=g.replace(';select(0)',';refresh()')
    return '<div role="tabpanel" id="daily-inverted" aria-labelledby="tab-daily-inverted" data-assay-pane="inverted" hidden>'+g+'</div>'

def gallery():
    styles="""<style>
#protocols{margin:1.5rem 0 2.6rem;color:#203a34;scroll-margin-top:16px;font-variant-numeric:tabular-nums}
#protocols header{display:flex;justify-content:space-between;align-items:baseline;gap:.5rem 1.4rem;flex-wrap:wrap;margin-bottom:.85rem}
#protocols h3{margin:0;font-size:1.32rem;letter-spacing:.025em;font-weight:700}
#protocols .pr-key{font-size:.87rem;color:#49655c}
#protocols .pr-key i{display:inline-block;width:.92em;height:.75em;margin:0 .3rem 0 .5rem;background:#d5ece0;border:1px solid #73988b}
#protocols .pr-key i:last-of-type{background:#23322f}
#protocols .pr-group{display:flex;align-items:baseline;flex-wrap:wrap;gap:.15rem 1rem;padding:.52rem .8rem;background:#edf4f1;border-top:1px solid #abc8bf}
#protocols h4{color:#116858;font-size:.99rem;font-weight:700;margin:0}
#protocols .pr-group span{font-size:.86rem;color:#415f56;line-height:1.55}
#protocols .pr-row{display:grid;grid-template-columns:18% 31% minmax(0,1fr);align-items:center;gap:2%;padding:.72rem .8rem;border-bottom:1px solid #dbe6e1;line-height:1.5}
#protocols .pr-row.ctrl{background:#f8fafb}
#protocols .pr-row strong{display:block;font:650 1.03rem/1.3 Arial,sans-serif;color:#183e38}
#protocols .pr-row.ctrl strong{color:#445d77}
#protocols .pr-row small,#protocols .pr-note{display:block;font-size:.84rem;color:#4a625c;margin:.23rem 0 0}
#protocols svg{width:100%;display:block;max-width:none;max-height:none;overflow:visible}
#protocols .pr-line{display:grid;grid-template-columns:1fr 4.5fr 1.65fr;column-gap:2px;font-size:.83rem;text-align:center;font-weight:600}
#protocols .ol{grid-template-columns:1fr 1.75fr 4.7fr 1.5fr}
#protocols .pr-line span{display:flex;justify-content:center;align-items:center;color:#fff;background:#23322f;padding:.3rem .1rem;line-height:1.28}
#protocols .pr-line .on{background:#136f65}
#protocols .pr-line .adapt{background:#d7ece6;color:#164a43}
#protocols .pr-line .lit{background:#d5ece0;color:#1c493e;box-shadow:inset 0 0 0 1px #a0c5b6}
#protocols .pr-note{margin-top:.5rem}
@media(max-width:1050px){#protocols .pr-row{grid-template-columns:31% minmax(0,1fr);gap:.2rem 1rem}#protocols .pr-row>div:last-child{grid-column:1/-1}#protocols .pr-row>svg{justify-self:end;max-width:390px}#protocols .pr-group{display:block}}
@media(max-width:540px){#protocols .pr-row{display:block;padding:.75rem .25rem}#protocols .pr-row strong,#protocols .pr-row>div:first-child small{display:inline-block;margin-right:.7rem}#protocols .pr-row>svg{margin:.24rem auto .47rem}#protocols .pr-line{font-size:.76rem}#protocols .pr-group{padding:.45rem .3rem}}
@media print{#protocols .pr-row{break-inside:avoid}#protocols *{print-color-adjust:exact}}
</style>"""
    def led(k,alt):
        dark='#23322f';light='#d5ece0'
        base=light if k in ('dark','random','bright') else dark
        coords={'grid':[22.4+44.8*i for i in range(7)],'light':[156.8],'sweep':[156.8],'dark':[156.8],'random':[254.24]}.get(k,[])
        shapes=''.join(f'<rect x="{v:.2f}" y="6" width="22.4" height="24" fill="{dark if base==light else light}"/>' for v in coords)
        return f"""<svg viewBox="0 0 336 54" role="img" aria-label="{alt}"><title>{alt}</title><rect y="6" width="336" height="24" fill="{base}"/>{shapes}<rect y="6" width="336" height="24" stroke="#718e85" fill="none"/><path d="M168 31l-3.4 5h6.8Z" fill="#1c4d44"/><g font-size="13" fill="#49645c" font-family="Arial,Microsoft JhengHei,sans-serif"><text y="50">−135°</text><text x="168" y="50" text-anchor="middle">0° 正前方</text><text x="336" y="50" text-anchor="end">+135°</text></g></svg>"""
    def row(key,title,sub,note,alt):
        ol=key in ('grid','sweep')
        ctrl=key in ('black','bright')
        if ol:mid='<span class="adapt">靜止 15 s</span><span class="on">（靜止 5 s ＋ 移動 5 s）× 24</span>'
        else:mid={'black':'<span>全暗 60 s</span>','bright':'<span class="lit">全亮 60 s</span>'}.get(key,'<span class="on">閉迴路條紋 60 s</span>')
        return f"""<div class="pr-row{' ctrl' if ctrl else ''}" data-protocol="{key}"><div><strong>{title}</strong><small>{sub}</small></div>{led(key,alt)}<div><div class="pr-line{' ol' if ol else ''}"><span>暗 3 s</span>{mid}<span>全暗 20 s</span></div><small>{note}</small></div></div>"""
    def group(title,note):return f'<div class="pr-group"><h4>{title}</h4><span>{note}</span></div>'
    return styles+"""<section id="protocols" aria-label="刺激時序總覽"><header><h3>刺激外觀與時間軸</h3><span class="pr-key">LED 展開圖 · 270° 視野　<i></i>亮<i></i>暗</span></header>"""+group('開迴路 · 每隻 3 次','實驗期 255 s。左右各 6 種速率，6、12、18、24、30、36 °/s，每個條件各兩次。')+row('grid','Light grid','光柵 · 週期 36°','每段單向移動。以起動為 0 s，比較前後各 5 s 的轉速。','週期 36° 的明暗光柵')+row('sweep','Light bar · open loop','開迴路 · 寬 18°','每段先重設起點，移動 2.5 s 時通過正前方（如圖）。重設跳動不計入轉速。','開迴路亮條移動至正前方的瞬間')+group('閉迴路亮條與全暗對照 · 每隻 10 次','比較完整 60 s、末段 20 s 和同次末暗 20 s 的方向集中度。')+row('light','Light bar · closed loop','閉迴路 · 寬 18°','從正前方開始。果蠅右轉時亮條左移，每次獨立估計偏好角。','正前方 18° 亮條，暗背景')+row('black','All dark ctrl','全暗對照 · 無條紋','全程維持黑暗。虛擬方位從 0° 起算，以果蠅的轉向更新。','全暗對照，所有 LED 關閉')+group('閉迴路暗條與全亮對照 · 每隻 10 次','分開分析正前方 0° ± 30° 與正後方 180° ± 45° 兩組。')+row('dark','Dark bar','固定起點 · 寬 18°','從正前方開始，依果蠅轉向反向移動。比較前 20 s 的方位及全期目標佔時。','亮背景與正前方 18° 暗條')+row('random','Dark bar · random start','隨機起點 · 寬 18°','在 ±90° 內只抽一次起點，再進入閉迴路。圖示為 C04 第 2 次的 +78.3°。','隨機起始暗條，範例起點 +78.3°')+row('bright','All bright ctrl','全亮對照 · 無條紋','兩種暗條共用。固定起點用 0°，隨機起點依相同條件重播虛擬方位。','全亮對照，270° LED 均勻亮起')+'<p class="pr-note">時間軸依試驗順序排列，段寬為示意。無條紋對照的虛擬方位只用於分析，螢幕上沒有條紋。</p></section>'

# Only drop repeated displays. Keep each projection referenced by live controls.
DROP_PAIRS=set('X Z AC＋AL AK BD BE BH BI BK BX CD CE CI CJ CL CY'.split())
DROP_OPEN={'C','D','N'}
DROP_DAILY=('每個 trial 有自己的偏好方向嗎','相對角度隨時間的軌跡','逐 trial 平均的方向集中度','本次紀錄的主要反應','刺激開始後五秒的轉向時程','不同光柵速度下的原始波形',
    '各次目標區佔時超過打亂對照多少','不同方位與速率一共觀察了幾秒','原版 Bin10 航向熱圖',
    '條紋方位與平移速率的明暗比較','有效觀察時間落在哪些航向與速率','刺激到熄燈的十秒窗',
    '同一階段的前、後三十秒','不同角度下的行走速度與觀察時長','平移與轉動的原始、平滑時程')
def daily(s):
    changes=[]
    for m in re.finditer(r'<figure class="read-figure[^"]*"[^>]*>',s):
        prefix=s[m.end():m.end()+152]
        if 'stimulus-guide' in m[0] or any(key in prefix for key in DROP_DAILY):
            a,b=span(s,m[0],m.start())
            assert 'data-stim=' not in s[a:b] and 'tp-widget' not in s[a:b]
            changes.append((a,b,''))
    for m in re.finditer(r'<details class="phase-detail">',s):
        changes.append((*span(s,m[0],m.start()),''))
    s=replace(s,changes)
    assert '刺激外觀與時間軸' not in s
    inv=span(s,'<section id="inverted-M06"')
    return s[:inv[0]],s[inv[0]:inv[1]],s[inv[1]:]

def opengraph(g,k):
    if k in DROP_OPEN:return ''
    if k=='F':
        g=take(g,'<div class="rv-matrix">',[1],2)
    if k=='I':
        g=take(g,'<div class="rv-matrix">',[0],2).replace('上排每一欄加總 100%，下排每一列加總 100%。','每一欄加總 100%。')
    if k=='K':
        # One equal-fly regression and one equal-fly conditional distribution.
        g=take(g,'<div class="rv-matrix">',[4,6],7)
        g=take(g,'<div class="rv-legend">',[],1)
        g=g.replace('每排色條','右側色條')
    if k in ('G','Q'):
        g=take(g,'<div class="rv-card">',[1,2],3)
    if k in ('G','Q'):
        g=g.replace('--rv-n:3','--rv-n:2').replace('class="rv-row "','class="rv-row fe-two"')
    return g

def paired(g,k,cache):
    if k in DROP_PAIRS:return ''
    a,b=span(g,'<details class="pa-raw">')
    raw=g[a:b]
    orig='展開條紋組原圖、逐隻資料與統計細節'
    if k in ('DC','DD'):
        raw=raw.replace(orig,'互動檢視 · 切換時間窗、前進門檻與色階')
    elif k in ('BA','CA'):
        raw=raw.replace(orig,'互動軌跡 · 逐隻選取試次與下載逐秒資料')
    elif k in ('BB','CB'):
        links=re.findall(r'<a download="[^"]+"[^>]*>[^<]+</a>',raw)
        assert len(links)==4
        raw='<details class="pa-raw"><summary>下載逐次佔時資料與圖檔</summary>'+''.join('<p>'+name+'　'+'　'.join(links[i:i+2])+'</p>' for i,name in [(0,'Fixation'),(2,'Anti-fixation')])+'</details>'
    elif k=='DF':
        ab=span(raw,'<details class="gh-info"')
        raw=raw[ab[0]:ab[1]]
    elif k not in ('V','W','AB','Y'):raw=''
    g=g[:a]+g[b:]
    if k=='AD–AH':
        g=take(g,'<div class="pa-row">',[0,1,4,5,6,7],8)
    if k in ('BL＋BM＋BQ＋BR','CM＋CN＋CR＋CS'):
        g=take(g,'<div class="pa-row">',range(3,12),12)
        g=g.replace('方位、行走速度與轉向','方位與平移、轉向速率')
    if k in ('BU＋BW','CV＋CX'):
        g=take(g,'<div class="pa-row">',[4,5],6)
        g=g.replace('明暗期起點、目標區內外的停留與位移','目標區內外的停留與位移').replace('前五項用兩階段起始等長窗比較。','')
    if k=='AP':
        path=cache.parent/'comparisons'/'pics'/'light_ap_smooth.png'
        if not path.exists():
            from smooth_ap import draw_ap
            draw_ap(path)
        png=path.read_bytes()
        w,h=struct.unpack('>II',png[16:24])
        a=g.index('src="data:image/png;base64,')
        b=g.index(' decoding=',a)
        g=g[:a]+'src="data:image/png;base64,'+base64.b64encode(png).decode()+f'" alt="AP　平移與轉向速率 · Light bar 和 All dark" width="{w}" height="{h}"'+g[b:]
        g=take(g,'<div class="ct-single">',[2,3],4).replace('--ct:4','--ct:2')
        g=g.replace('原始速率由位移和轉角計算，平滑版使用 0.5 秒的軌跡估計。','軌跡以 0.5 秒窗平滑。').replace('精確置換檢定 · Holm 校正','精確置換檢定 · 沿用原始及平滑速率共 4 項的 Holm 校正')
    z=g.rindex('</')
    return g[:z]+raw+g[z:]

def simplify(s,cache=CACHE):
    if 'id="protocols"' in s:return s
    start=s.index('<section id="daily"')
    end=s.index('<section id="population"')
    dailybody,inv,tail=daily(s[start:end])
    pos=dailybody.rindex('</section>')
    tab='<button type="button" role="tab" id="tab-daily-inverted" aria-controls="daily-inverted" aria-selected="false" tabindex="-1" data-assay-tab="inverted">倒立行走</button>'
    dailybody=dailybody[:pos]+inverted(inv,cache)+dailybody[pos:]+tail
    i=dailybody.index('</div>',dailybody.index('id="tab-daily-control"'))
    dailybody=dailybody[:i]+tab+dailybody[i:]
    changes=[(start,end,dailybody),(*span(s,'<svg class="stimulus-defs"'),'')]
    ins=s.index('</header>',end)+len('</header>')
    changes.append((ins,ins,gallery()))
    for m in re.compile(r'<(?:section|details) id="rv-(?:yg|sw)-([A-Z])"[^>]*>').finditer(s,end):
        a,b=span(s,m[0],m.start())
        changes.append((a,b,opengraph(s[a:b],m[1])))
    for m in re.compile(r'<(?:article|details) class="pa-box" id="compare-([^"]+)"[^>]*>').finditer(s,end):
        a,b=span(s,m[0],m.start())
        changes.append((a,b,paired(s[a:b],m[1],cache)))
    for m in re.compile(r'<a href="#compare-([^"]+)"[^>]*>[^<]+</a>').finditer(s,end):
        if m[1] in DROP_PAIRS:changes.append((m.start(),m.end(),''))
    # Only the current main and supplementary plates. Preserve the independent OI plot.
    old=s.index('早期正倒立比較、OI 與行為圖版')
    for k in ['<figure class="read-figure paper-whole">','id="supp-s4"','id="supp-s5"']:
        changes.append((*span(s,k,old),''))
    s=replace(s,changes)
    s=s.replace('平移與轉向的原始、平滑時程','平移與轉向速率時程')
    s=s.replace('早期正倒立比較、OI 與行為圖版（歷史樣本數，最新亮條見 S6、S7）','補充檢視 · 光柵逐次視動指數 OI')
    s=s.replace('圖 1d 局部 · 各 trial 的視動指數','各 trial 的視動指數')
    s=s.replace('倒立 M06 另列於上方。','<a href="#daily-inverted">倒立 M06 見逐 test 分析</a>。')
    s=s.replace('<a href="#inverted-M06">倒立 M06 · 影片</a>','<a href="#daily-inverted">倒立行走 · M06</a><a href="#protocols">刺激時序</a>')
    s=s.replace('function show(key){','''function show(key){
    if(key!=="inverted")document.getElementById("ivvideo")?.pause();''',1)
    s=s.replace('</head>',"""<style>
#population .rv-panel .rv-main .rv-row.fe-two{grid-template-columns:repeat(2,minmax(0,1fr));max-width:980px;margin-inline:auto}
#population .rv-panel .rv-main .rv-row.fe-two:has(image){grid-template-columns:1fr 1.146154fr}
@media(max-width:760px){#population .rv-panel .rv-main .rv-row.fe-two,#population .rv-panel .rv-main .rv-row.fe-two:has(image){grid-template-columns:1fr}}
#daily .assay-tabs{column-gap:1.08rem}
#daily-inverted[hidden]{display:none!important}
</style></head>""")
    for key,new in [('BU＋BW','BW'),('CV＋CX','CX'),('BL＋BM＋BQ＋BR','BM＋BQ＋BR'),('CM＋CN＋CR＋CS','CN＋CR＋CS'),('AD–AH','AD＋AF＋AG＋AH')]:
        s=s.replace('>'+key+'<','>'+new+'<')
    s=s.replace('title="明暗期起點、目標區內外的停留與位移"','title="目標區內外的停留與位移"')
    s=s.replace('title="方位、行走速度與轉向"','title="方位與平移、轉向速率"')
    assert s.count('data-pair="')==45-len(DROP_PAIRS)
    assert s.count('data-protocol="')==7 and s.count('刺激外觀與時間軸')==1
    assert s.count('<video ')==1 and 'data-i="' not in s[s.index('id="inverted-M06"'):s.index('<section id="population"')]
    return s
