"""Paper cited next to the two dark-bar assays, outside the per-group results."""

DOI = '10.1038/s41593-019-0444-x'
JOURNAL = 'https://www.nature.com/articles/s41593-019-0444-x'
FIGURE = JOURNAL + '#:~:text=Drosophila%20typically%20orient%20directly%20towards%20or%20away%20from%20a%20tall%20dark%20bar'
OPEN_TEXT = 'https://pmc.ncbi.nlm.nih.gov/articles/PMC7688015/'
TITLE = 'A neural heading estimate is compared with an internal goal to guide oriented navigation'

STYLE = """<style id="dark-literature-style">
.dark-lit{margin:.35rem 0 1rem;padding:.72rem 1rem;border-left:3px solid #50786f;background:#f4f7f5;color:#284641;font-size:.9rem;line-height:1.6}
.dark-lit .dl-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:.1rem 1.15rem}
.dark-lit .dl-head strong{font-weight:660}
.dark-lit .dl-head a{white-space:nowrap}
.dark-lit a{color:#095f56;text-decoration:underline;text-underline-offset:.2em}
.dark-lit a:hover{color:#143a37}
.dark-lit .dl-head span{font-size:.83rem;color:#566e69}
.dark-lit p{margin:.28rem 0 0;max-width:98ch;font-size:.9rem;line-height:1.65}
.dark-lit details{margin:.3rem 0 0;padding:0;border:0;background:none}
.dark-lit summary{font-size:.84rem;cursor:pointer;color:#355e54;font-weight:600}
.dark-lit .dl-body{margin-top:.55rem;padding-top:.35rem;border-top:1px solid #cddcd6}
.dark-lit .dl-body p{margin:.3rem 0}
.dark-lit .dl-source{color:#50645e;font-size:.83rem;overflow-wrap:anywhere}
@media print{.dark-lit{break-inside:avoid}.dark-lit summary{display:none}.dark-lit details>.dl-body{display:block}}
</style>"""

def citation():
    def link(url, label):
        return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>'
    return (
        '<aside class="dark-lit" aria-label="暗條定向行為的原始研究">'
        '<div class="dl-head"><strong>Green et al.（2019）</strong>'
        '<span><i>Nature Neuroscience</i> 22, 1460–1468</span>'
        +link(FIGURE,'補充圖 2a–c 圖說 ↗')+link(OPEN_TEXT,'免費全文 ↗')+'</div>'
        '<p>同一隻果蠅可交替朝向暗條（fixation）和背向暗條（anti-fixation）。本報告的分組只描述這批試驗中的定向偏好。</p>'
        '<details><summary>補充圖 2a–c 的結果與本實驗的差異</summary><div class="dl-body">'
        '<p><b>補充圖 2a–b</b>　果蠅在氣浮球上行走，轉向時暗條的位置隨之改變。圖 2a 顯示單隻果蠅切換方向，圖 2b 的群體分布在前、後方都有集中現象。空白畫面下沒有一致的定向。</p>'
        '<p><b>補充圖 2c</b>　氣流降低到剛好能讓球浮起時，朝向暗條的行為很少，背向暗條的現象仍明顯。比較不同裝置的結果時，球下方的氣流值得留意。</p>'
        '<p><b>角度與時間窗</b>　原研究使用水平 330° 的 LED 顯示器，暗條寬 15°、高 105°，以 15 秒為窗繪製極座標圖。本報告按 270° 場地設定前方 |θ| &lt; 30°、後方 135° ≤ |θ| ≤ 180°，以 60 秒 ON 期計算主要佔時。後方落在顯示器缺口，單靠虛擬暗條的佔時無法判定主動迴避。</p>'
        '<p class="dl-source">Green J, Vijayan V, Mussells Pires P, Adachi A, Maimon G. '
        +link('https://doi.org/'+DOI,TITLE)+f'. <i>Nature Neuroscience</i> 22, 1460–1468 (2019). DOI {DOI}.</p>'
        '</div></details></aside>')

def apply(page):
    """Place a shared reference after each assay heading without editing data plates."""
    if 'id="dark-literature-style"' in page:
        assert page.count('class="dark-lit"')==4
        return page
    for section in ('daily','population'):
        for kind in ('dark','random'):
            anchor=f'id="{section}-{kind}"'
            assert page.count(anchor)==1
            end=page.index('</header>',page.index(anchor))+len('</header>')
            page=page[:end]+citation()+page[end:]
    return page.replace('</head>',STYLE+'</head>',1)
