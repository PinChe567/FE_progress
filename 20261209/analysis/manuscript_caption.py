"""Manuscript legend, apparatus notes and figure references for the weekly report."""

CAD = 'https://pinche567.github.io/Drosophila-Exp-Tool/'
REPO = 'https://github.com/PinChe567/Drosophila-Exp-Tool/blob/cf4966f70c2b410d2346cdae7d3f6cdd4694f376/index.html'
TITLE = 'Walking and visual orientation on a spherical treadmill'


def captions(behavior, primary):
    from pathlib import Path
    from plate_data import light_peak_rows, oi_heatmap_flies, oi_scale
    bright=light_peak_rows(Path(__file__).resolve().parents[1]/'data',behavior['light']['flies'])
    rows = oi_heatmap_flies(behavior['grating']['flies'])
    n_oi = len(rows)
    _,ticks = oi_scale(rows)
    oi_range = f'{ticks[0]:.3f} to {ticks[-1]:.3f}' if ticks else 'no valid observations'
    n_grid = len(behavior['grating']['flies'])
    both = primary['any_bidirectional_by_excursion_deg']
    legend = f'''<div class="paper-caption" id="manuscript-figure-caption" lang="en">
<p><strong>Figure 1 | {TITLE}.</strong></p>
<p><b>a,</b> Assembled holder and section through its ball socket, drawn from the laboratory CAD. The 10-mm scale applies to the assembled view. The CAD specifies a 7-mm ball and a 7.5-mm socket. Acquisition records for the November–December cohort list an 8-mm ball. The diameter actually installed in these recordings remains unresolved. The grayscale image shows a fly on the ball in a separate filming session (1 December, test 00, trial 06, 46.00 s). The arena subtends 270° around the fly. The forward direction is 0°.</p>
<p><b>b,</b> Unwrapped patterns on the 120-column LED display. Light and dark shading indicate commanded on and off states. Triangles mark the forward azimuth. Each stripe spans 18°. The open-loop grating has a 36° period and drifts in either direction. In closed loop the fly’s turn changes the bar bearing. Fixed bars start at 0°. Random-start dark bars start within ±90° once per trial (example, C04 trial 02). Time blocks are schematic. Each fly received three grating trials or ten single-bar trials.</p>
<p><b>c,</b> Locomotion in the 20 s of darkness following each fly’s first three trials ({primary["n_flies"]} flies, {primary["n_trials"]} eligible windows). Each dot is a fly’s median of its window-wise longest walking bouts. The horizontal line indicates the cohort median. Walking required forward speed &gt;0.5 mm/s for ≥0.2 s. Bars count flies producing both a left and a right turn of at least the indicated excursion within the same window. A unidirectional bout required |yaw speed| &gt;20°/s for ≥0.1 s.</p>
<p><b>d,</b> Open-loop optomotor responses. Left, measured yaw during the five stationary and five moving seconds, signed by the ensuing motion direction. The tinted interval indicates motion. Thin lines represent individual flies, the dark line their equal-weight mean (0.25 s bins). Middle, direction-aligned yaw at six temporal frequencies (6–36°/s divided by the 36° spatial period). Clockwise and counterclockwise responses were averaged within fly. Points and bars are the mean ± SEM across {n_grid} flies. Right, optomotor index (OI) by trial for {n_oi} flies after omitting B07 from this heatmap, computed from direction-aligned yaw displacement divided by accumulated absolute yaw displacement. Colors span the OI observed in this panel ({oi_range}). Blue marks the lower end, red the upper end. Positive OI indicates net following. <a href="#paper-ref-1">Loesche &amp; Reiser, Fig. 5</a> · <a href="#paper-ref-8">Seelig et al., Fig. 3</a>.</p>
<p><b>e,</b> Left, one 60 s light-bar trial per polar point. Angle is the preferred virtual landmark bearing, with 0° directly ahead; radius is R₁ (outer ring, 1). The vector uses tracked frames with forward speed ≥0.5 mm/s. Color identifies the fly. Middle, the first 10 s of each matched 20 s window defined a walking occupancy peak (10° bins). The second 10 s supplied the time-weighted mean cosine of angular error to that peak. Each half needed ≥9 s tracking and ≥1.5 s walking. Only complete ON/OFF pairs contributed to the within-fly mean ({sum(f['n_cv'] for f in bright)} trials, {sum(f['n_cv']>0 for f in bright)} flies). Right, R₁ for the last 20 s with the light bar and the first 20 s after offset. All-frame pairs required ≥18 s tracking in each window. Walking pairs also required ≥3 s walking in each. Lines connect estimates for the same fly. Open points in the paired plots and polar plot denote a median trial walking fraction below 30%. <a href="#paper-ref-2">Green et al., Fig. 1</a>.</p>
<p><b>f, g,</b> Fixed (f) and random (g) initial dark-bar bearings. Left, first 20 s occupancy per 10° bin of the virtual bar centre. Trials are averaged within fly. Pale curves show flies, teal their mean, shading the frontal ±30° sector, and the dotted line uniform occupancy. Middle or right, full 60 s measured frontal occupancy paired with each fly’s start-preserving block-shuffle expectation (1,000 surrogates). The last plot in g compares absolute starting bearing with time-weighted absolute bearing in the last 20 s. <a href="#paper-ref-3">Groschner et al., Fig. 5</a> · <a href="#paper-ref-4">Bahl et al., Fig. 1</a>.</p>
<p><b>h,</b> October posture pilot with two opposing 27° light bars. Circles indicate upright flies (n = 3) and triangles indicate inverted flies (n = 2). Left, each fly’s median trial walking fraction. Right, axial heading concentration (R₂), calculated for the full tracked epoch and for walking bouts, then averaged across eligible trials per fly. Each line joins measurements from the same fly. For upright fly B4, all 10 trials contributed to the full-epoch estimate and three met the 5 s walking criterion. These animals are separate from the {behavior["counts"]["all"]["n_flies"]} flies in c–g.</p>
</div>'''
    notes = f'''<div class="fig-notes"><p><b>裝置版本。</b>左圖依目前的 <a href="{CAD}">holder 設計</a> 繪製。中央球窩由上下兩片方板構成。CAD 標示各板厚 5 mm、球 Ø7 mm、球窩 Ø7.5 mm。本批採集紀錄填寫 Ø8 mm。兩項尺寸目前無法核為同一顆實體球。右側影格來自 12/01 的攝影專用場，不另計樣本。</p>
<p><b>行為讀法。</b>c 的 {primary["n_flies"]} 隻中，{both["10"]} 隻曾在同一個暗窗內向兩側各轉至少 10°，{both["20"]} 隻達各 20°。d 依次是刺激起動時程、六種頻率反應與各 trial 的 OI。左、中圖為 {n_grid} 隻，右側熱圖略去 B07，為 {n_oi} 隻。e 左圖每點是一次 trial，半徑越大代表該次行走方位越集中，同色為同隻；中圖與右圖的線才是逐隻配對。f、g 的分布先在每隻內平均，避免走得久的果蠅主導曲線。h 使用 10 月獨立的歷史個體。</p></div>'''
    return legend + notes


SOURCES = f'''<p class="fig-sources">裝置與圖版參考　<a href="{REPO}">Holder CAD，固定版本</a> · <a href="https://doi.org/10.1038/nature10131">Ofstad et al., Nature (2011), Fig. 1a–c</a> · <a href="https://doi.org/10.1126/science.1248955">Muijres et al., Science (2014), Fig. 1A–E</a></p>'''
ALT = '果蠅球座、實拍與 270° LED 實驗。刺激展開圖用方格標示亮暗、三角形標正前方、括號標條寬及起點範圍。c 至 h 畫出暗窗行走與轉向、光柵、亮條、兩種暗條與姿態結果，各面板附符號與線型圖例。'
