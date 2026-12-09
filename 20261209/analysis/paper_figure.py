"""Render the manuscript figure, fly-level readouts and original-study comparisons."""
import csv
import json
from html import escape
from pathlib import Path
from statistics import mean

from manuscript_caption import ALT, SOURCES, captions
from audit_views import audit, requested_literature


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
LABELS = {'grid': '開迴路光柵', 'light': '固定起始亮條', 'dark': '固定起始暗條', 'random': '隨機起始暗條'}
REQUESTED = {1:8, 2:1, 3:5, 5:9, 11:2, 12:4, 13:17, 17:18, 18:11}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def fly_name(f):
    return f['sample'] if f['activity_pass'] else f['sample'] + '（低活動）'


def refs(*numbers):
    return '、'.join(f'<a href="#paper-ref-{REQUESTED[n]}">[{REQUESTED[n]}]</a>' if n in REQUESTED else
                    f'<a href="#paper-extra-{n}">[延伸 {n}]</a>' for n in numbers)


def literature():
    here = Path(__file__).resolve().parent
    papers = read_json(here/'fig1_motion_lit.json') + read_json(here/'fig1_bar_lit.json')
    if len({p['doi'] for p in papers}) != len(papers):
        raise ValueError('Duplicate Figure 1 reference')
    items = []
    for i, p in enumerate(papers, 1):
        if i in REQUESTED:
            continue
        p = {key: escape(str(value), quote=True) for key, value in p.items()}
        items.append(f'<li id="paper-extra-{i}"><strong>延伸 {i}　{p["authors"]}（{p["year"]}）</strong>'
                     f'<p class="citation-title" lang="en">{p["title"]}. {p["journal"]}.</p>'
                     f'<p>{p["assay"]}{p["readout"]}</p><p><b>原文結果</b>　{p["result"]}</p>'
                     f'<p><b>與本圖的關係</b>　{p["application"]}</p>'
                     f'<p><a href="{p["url"]}">閱讀原文 · {p["figure"]}</a></p></li>')
    return (requested_literature() + f'<details class="paper-details"><summary>原報告的其他參考文獻（{len(items)} 篇）</summary>'
            '<p>每篇列出原圖位置、量測方式與觀察結果。球上行走、自由行走與繫留飛行的實驗條件分別標在各條目內。</p>'
            '<ul class="paper-refs">'+''.join(items)+'</ul></details>')


def holder_result(motor):
    s = motor['summary']['primary']
    bouts = s['longest_walk_s']
    return (f'{s["n_flies"]} 隻中，{s["any_bidirectional_n"]} 隻至少有一個暗窗在同一窗內向兩個方向轉動。'
            f'每隻的典型最長連走時間，中位數 {bouts["median"]:.2f} 秒'
            f'（四分位數 {bouts["q1"]:.2f}–{bouts["q3"]:.2f} 秒）。')


def holder_details(motor, table):
    summary = motor['summary']
    primary = summary['primary']
    def number(v, places=1):
        return '—' if v is None else f'{v:.{places}f}'
    individuals = []
    for fly in motor['flies']:
        f = fly['primary']
        individuals.append([escape(fly['sample']), f'{f["n_trials"]}/3',
                            number(f['valid_s']), number(f['longest_walk_s']),
                            number(f['walk_speed_mm_s'],2), number(f['positive_turn_s']),
                            number(f['negative_turn_s']), f'{f["bidirectional_n"]}/{f["n_trials"]}',
                            f'{f["both_directions_by_excursion_deg"]["20"]}/{f["n_trials"]}'])
    scopes = []
    for label, key in [('前三次 · 末暗全窗','primary'),('前三次 · 熄燈後第 10–20 秒','late_half'),
                       ('全部試次 · 末暗全窗','all_trials')]:
        s = summary[key]
        denom = s['n_flies']
        at = s['any_bidirectional_by_threshold']
        scopes.append([label, str(s['n_trials']), number(s['longest_walk_s']['median'])+' 秒',
                       *(f'{at[str(t)]}/{denom}' for t in (10,20,40))])
    return ''.join([
        '<h4>Holder · 在相同的暗窗內能連走多久、能否向兩邊轉？</h4>',
        '<p>所有果蠅都取前三個 trial，使用刺激結束後的 20 秒全暗。有效追蹤至少 18 秒才納入。'
        '每隻都有相同的觀察時長與次數，包含刺激期走得少的個體。末暗之前的刺激經驗仍可能影響運動。</p>',
        '<p><b>前進連續性：</b>平滑前進速度超過 0.5 mm/s 並連續至少 0.2 秒算一次行走。找每窗最長的一段，再取每隻前三窗的中位數。'
        '追蹤中斷處切開，不把前後兩段接起來。<b>雙向轉動：</b>正、負角速度各超過 20°/s 並連續至少 0.1 秒，兩個方向都在同一個暗窗出現才計一次。'
        '只要求兩個方向都能做出，不要求轉向時間左右相等。</p>',
        table(['果蠅','有效暗窗','總有效秒數','典型最長連走（秒）','行走期前進速度（mm/s）',
               '正向轉動（秒/窗）','反向轉動（秒/窗）','有雙向轉動','雙向各連轉 ≥20°'],individuals),
        '<p>速度先在每個有行走的窗內取平均，再對該隻的窗等權。正、反向轉動秒數為有效窗的平均。最後兩欄的分母皆為該隻的有效窗數。最後一欄另要求在同一窗中，兩個方向各有一個連續轉動段的累計角度達 20°。</p>',
        f'<p>主分析共有 {primary["n_trials"]} 個有效暗窗，其中 {primary["n_bidirectional_trials"]} 個在同一窗內出現雙向轉動。'
        f'有行走可估速的 {primary["walk_speed_mm_s"]["n"]} 隻，行走期前進速度的個體中位數為 {primary["walk_speed_mm_s"]["median"]:.2f} mm/s。'
        '這些數值描述果蠅在此裝置上實際做出的運動。球面追蹤單獨無法判定一次停頓來自主動停步、腳打滑或球被卡住。</p>',
        '<h4>同一批果蠅 · 改變時間窗與轉向門檻</h4>',
        table(['觀察範圍','有效窗數','典型最長連走中位數','雙向 ≥1 窗 · 10°/s','20°/s','40°/s'],scopes),
        '<p>0°/s 左右的小幅擺動容易被誤讀為轉向。另把每個單向轉動段的角速度按時間積分，要求同一暗窗內兩個方向各有實際轉角。'
        f'以 10° 為門檻，有 {primary["any_bidirectional_by_excursion_deg"]["10"]}/{primary["n_flies"]} 隻（{primary["n_trials_bidirectional_by_excursion_deg"]["10"]}/{primary["n_trials"]} 窗）符合；'
        f'提高至 20° 有 {primary["any_bidirectional_by_excursion_deg"]["20"]}/{primary["n_flies"]} 隻（{primary["n_trials_bidirectional_by_excursion_deg"]["20"]}/{primary["n_trials"]} 窗）符合。</p>',
        '<p>後半窗用來檢查刺激剛熄滅的影響。完整的所有 trial 分析仍給每隻相同權重，但單條有 10 次、'
        '光柵有 3 次，觀察到至少一次雙向轉動的機會不同，故以每隻前三窗作為圖 C 的主要比較基準。</p>'
    ])


def panel_results(b, inv, motor, table):
    dark = b['dark']['summary']
    light = b['light']['summary']
    tests = {r['condition']: r['holm_p'] for r in b['prespecified_tests']}
    light_flies = b['light']['flies']
    pass_light = [fly for fly in light_flies if fly['activity_pass']]
    grid_raw = b['grating']['summary']['all']['aligned_raw']
    grid_mean = mean(grid_raw['mean'])
    grid_test = next(r for r in b['prespecified_tests'] if r['condition']=='grid')
    fix = dark['dark']['pass']
    rand = dark['random']['all']
    hist = [r for r in inv if r['posture']=='inverted']
    invert_r = '、'.join(f'{float(r["mean_R2_walking"]):.3f}' for r in hist)
    invert_fi = '、'.join(f'{float(r["axis_excess_walking_pp"]):+.1f}' for r in hist)
    return table(['面板與問題', '分析與文獻對照', '本次結果'], [
        ['A–B　裝置與流程',
         '左圖依實驗室的 holder CAD 畫出組裝外觀與球窩剖面，右圖為 12/01 攝影場 test 00、trial 06 第二相機在試次 46.00 秒的實拍，以及 270° LED arena 的俯視示意。'+refs(1,2),
         'B 由左至右為明暗相間的光柵（每條 18°，一個週期 36°）、暗底單亮條、亮底單暗條、及隨機起始暗條（圖示 C04 trial 02 的 +78.3°）。一維閉迴路由果蠅轉動更新單條位置，每隻 10 次。光柵依排程左右移動，每隻 3 次，每次含 24 組靜止 5 秒及移動 5 秒。兩個流程均以 20 秒全暗結束。'],
        ['C　球上能否連走、向兩側轉動',
         '所有果蠅使用前三個 trial 的末段 20 秒全暗，量每個窗內的最長連走段與正反向轉動。每隻等權。文獻以逐足量測另行檢驗步態。'+refs(8,9,18),
         holder_result(motor)],
        ['d　不同光柵頻率下，果蠅是否順著光柵轉？',
         f'依 Loesche 與 Reiser Fig. 5C–D，在每隻內分別平均左移與右移時的轉速，將兩方向對齊後等權平均。橫軸為光柵時間頻率，每點為 {len(b["grating"]["flies"])} 隻在移動 5 秒內的平均轉速，誤差棒為跨隻 SEM。正值表示順著光柵轉。'+refs(2),
         f'六種頻率等權平均為 {grid_mean:+.1f}°/s。最高測至 1 Hz，這批資料無法定位完整頻率範圍的反應峰值。在活動達標組， {grid_test["n_flies"]} 隻的實測順向轉速平均為 {grid_test["mean_fly_effect"]:+.2f}°/s（單尾原始 p = {grid_test["raw_p"]:.4g}，Holm 校正 p = {grid_test["holm_p"]:.4g}）。'],
        ['E　亮條是否穩定航向',
         '先算每個 trial 的 R₁，再在每隻內平均。比較亮條最後 20 秒與熄燈最初 20 秒，R₁ 越高代表這段時間內方位越集中。熄燈後用球轉動重建原地標的虛擬方位。'+refs(11,18,19),
         f'達標 {len(pass_light)} 隻共有 {sum(f["n_pairs"] for f in pass_light)} 對有效行走窗，R₁ 由 {light["pass"]["on_r"]["mean"]:.3f} 降至 {light["pass"]["off_r"]["mean"]:.3f}，{sum(f["delta_on_minus_off"]>0 for f in pass_light)} 隻同方向，Holm p = {tests["light"]:.3f}。含低活動共 {len(light_flies)} 隻、{sum(f["n_pairs"] for f in light_flies)} 對，平均 {light["all"]["on_r"]["mean"]:.3f} 對 {light["all"]["off_r"]["mean"]:.3f}。'],
        ['F　固定暗條是否朝前',
         '暗條從正前方開始。每條線比較同一隻果蠅在前方 ±30° 的實測停留比例與保留相同起始角的打亂對照。'+refs(11,12,13,16),
         f'達標 3 隻的實測前方時間 {fix["front_pct"]["mean"]:.1f}%，打亂 {fix["shuffle_front_pct"]["mean"]:.1f}%。全部 4 隻平均差 {dark["dark"]["all"]["excess_pp"]["mean"]:+.1f} 個百分點。低活動 B02 的暗條大多停在前方，配對對照也有相同現象。'],
        ['G　改變起始角是否仍朝前',
         '每個 trial 開始時在 ±90° 抽一次暗條位置。比較同起點打亂，也檢查起始與最後 20 秒的絕對方位偏角。文獻另有在 trial 途中瞬移條紋後量修正轉向的設計。'+refs(11,12,13),
         f'3 隻的前方停留皆高於打亂，平均 {rand["front_pct"]["mean"]:.1f}% 對 {rand["shuffle_front_pct"]["mean"]:.1f}%（+{rand["excess_pp"]["mean"]:.1f} 個百分點）。本批單條檢定經 BH 校正後僅 B01 達 0.05。平均絕對偏角由 {rand["start_abs_deg"]["mean"]:.1f}° 到 {rand["late_abs_deg"]["mean"]:.1f}°，末段未一致靠近正前方。'],
        ['H　倒立時的行走與定向',
         '10/05–10/07 使用兩條相隔 180° 的 27° 亮條。R₂ 把相反方向視為同一條軸，另比較亮條軸 ±30° 與垂直軸 ±30° 的行走佔時。'+refs(10,15),
         f'倒立 I1、I2 的試次行走比例中位數為 25.5%、23.9%，行走 R₂ 為 {invert_r}。兩軸佔時差為 {invert_fi} 個百分點，方向一負一正。同寬的正立對照有 3 隻。']
    ])


def dark_readout(condition, flies, table):
    selected = [f for f in flies if f['condition']==condition]
    front = [[fly_name(f),f'{f["front_pct"]:.1f} / {f["shuffle_front_pct"]:.1f}',
              f'{f["excess_pp"]:+.1f}',f'{f["walk_front_pct"]:.1f}（{f["n_walking_trials"]} 次）',
              f'{f["bh"]:.3f}',f'{f["front10"]["first20"]["mean_trial_pct"]:.2f}%',
              f'{f["front10"]["full60"]["mean_trial_pct"]:.2f}%'] for f in selected]
    if condition=='dark':
        title = '固定起始暗條 · 從正前方開始，停在前方多久？'
        interpretation = ('B02 的起始角為 0°，活動量低。即使前方停留達 81.1%，保留相同起點的打亂值也有 86.0%。'
                          '這個例子說明，單看前方停留會把留在起點的時間一起算入。')
    else:
        title = '隨機起始暗條 · 從不同方位開始，是否仍出現前方偏向？'
        interpretation = ('前三欄回答整個刺激期是否偏向前方。最後兩欄採 Bahl 等人的窄角窗。三隻果蠅先各自平均試次，再對個體平均。'
                          f'前 20 秒為 {mean(f["front10"]["first20"]["mean_trial_pct"] for f in selected):.2f}%，'
                          f'全 60 秒為 {mean(f["front10"]["full60"]["mean_trial_pct"] for f in selected):.2f}%。'
                          '圖 G 另畫起始角與末 20 秒時間加權絕對偏角，可檢查條紋是否在末段更接近前方。')
    return (f'<h4>{title}</h4>'
            +table(['果蠅','前方 ±30° 實測／打亂 %','差（百分點）','行走前方 %','BH 校正 p',
                    '前 20 秒 ±10°','全 60 秒 ±10°'],front)
            +f'<p>{interpretation}</p>')


def details(b, c, inv, motor, table):
    grid = {r['sample']:r for r in b['grating']['flies']}
    grid_summary = b['grating']['summary']['all']
    test_sizes = {r['condition']:r['n_flies'] for r in b['prespecified_tests']}
    epochs_per_speed = sum(r['n_epochs'] for r in grid.values()) // len(b['grating']['speed_deg_s'])
    raw = grid_summary['aligned_raw']
    by_frequency = [
        [f'{speed/36:.2f}',str(speed),str(raw['n'][i]),
         f'{raw["mean"][i]:+.2f} ± {raw["sem"][i]:.2f}']
        for i,speed in enumerate(b['grating']['speed_deg_s'])
    ]
    gt = []
    for x in c['display']:
        g = grid[x['sample']]
        active_oi = '—' if g['oi_active_trials'] is None else f'{g["oi_active_trials"]:+.3f}'
        gt.append([fly_name(g), g['date'][5:].replace('-', '/'), f'{g["oi"]:+.3f}', f'{active_oi}（{g["n_active_trials"]}/{g["n_trials"]}）',
                   f'{g["raw_same_pct"]:.1f}%',
                   f'{x["one_hz_early"]:+.1f}', f'{x["one_hz_late"]:+.1f}'])
    lights = {r['sample']:r for r in b['light']['flies']}
    lt = []
    for x in c['light_retention']:
        g = lights[x['sample']]
        lt.append([fly_name(g), str(g['n_pairs']), f'{g["on_r"]:.3f} → {g["off_r"]:.3f}',
                   f'{g["all_on_r"]:.3f} → {g["all_off_r"]:.3f}', f'{x["measured_deg"]:.1f}°', f'{x["perm_expected_deg"]:.1f}°'])
    light_r = [[fly_name(g),f'{g["full_on_trial_r"]:.3f}',f'{g["full_on_trial_walk_r"]:.3f}',
                f'{g["full_on_pooled_r"]:.3f}',f'{g["full_on_pooled_walk_r"]:.3f}',
                str(g["full_on_trial_walk_n"])] for g in b['light']['flies']]
    history = ''.join(f'<li>{LABELS[r["condition"]]}，舊 holder {len(r["historical"])} 隻的平均行走比例為 '
                      f'{mean(r["historical"].values()):.1f}%，本批 {len(r["recent"])} 隻為 '
                      f'{mean(r["recent"].values()):.1f}%。</li>' for r in c['matched_activity'])
    hist = [[r['sample'], '倒立' if r['posture']=='inverted' else '正立', str(r['n_trials']),
             f'{float(r["median_walking_pct"]):.1f}%',f'{float(r["mean_R2_all"]):.3f}',
             f'{float(r["mean_R2_walking"]):.3f}（{r["n_walking_R2"]} 次）',
             f'{float(r["axis_excess_walking_pp"]):+.1f}'] for r in inv if r['matched_27']=='1']
    matches = sum(r['direction_match'] for r in c['display'])
    segs = sum(r['n'] for r in c['display'])
    ratios = [r['gain_median'] for r in c['display']]
    return ''.join([
        '<details class="paper-details paper-measures" id="paper-readouts"><summary>各面板的逐隻數據、分析窗與對照</summary>',
        '<details id="paper-holder"><summary>c　球上行走、轉向與同步影片</summary>',holder_details(motor,table),
        '<p>12/01 的同步影片另保留三段實例。trial 06 的 46–61 秒可見持續前進，trial 09 的 35.45–45.45 秒可見轉向；同一個 trial 的 12.5–27.5 秒曾標記為「疑似卡住」。最後一段在 15–20 秒球面運動較慢。三段出自同一攝影場，當時沒有逐幀標記足部是否持續施力，因此不能據此估計全部動物的卡頓率。<a data-prior-movies href="../20261202/index.html#movies">查看雙鏡頭同步影片</a></p>',
        '<details><summary>相同刺激設定下的歷史新舊 holder 紀錄</summary>'
        '<p>舊批次與本批次的日期、操作條件不同。以下僅在同一種刺激內比對兩批；每隻先平均各 trial 的行走比例，再對該批個體等權。</p><ul>',history,'</ul></details></details>',
        '<details><summary>d　光柵頻率與轉向速度</summary>',
        '<h4 id="paper-grating-frequencies">光柵 · 各頻率的群體轉向反應</h4>'
        f'<p>時間頻率等於光柵角速度除以空間週期（36°）。每隻做 3 個 trial，每個 trial 內同一速度向左、向右各呈現 2 次。先算每段移動 5 秒的時間加權轉速，再在每隻內平均同條件的重複刺激。每種速度共有 {epochs_per_speed} 段，生物樣本數為 {len(grid)} 隻。圖 d 使用下表的移動期轉速。末欄為依刺激方向對齊的跨隻平均 ± SEM。'+refs(2)+'</p>',
        table(['時間頻率（Hz）','光柵速度（°/s）','果蠅數','移動期轉速（°/s）'],by_frequency),
        '<h4>光柵 · 個體方向性與反應時序</h4><p>下表的字母與數字為週報樣本代號，每列對應一隻果蠅。參照 Seelig 等人 Fig. 3d，以 optomotor index（OI）描述個體方向性。在 5 秒移動段把逐幀轉角乘上刺激方向後加總，除以同段逐幀絕對轉角總和。每個 trial 算一次，再對每隻平均。+1 為全順向，−1 為全逆向。另列只取行走比例 &gt;30% 的 trial。'
        f'兩項單尾符號翻轉檢定使用活動達標組，光柵移動期的實測順向轉速納入 {test_sizes["grid"]} 隻，亮條 ON − OFF 行走 R₁ 納入 {test_sizes["light"]} 隻。兩項一起做 Holm 校正。'+refs(1)+'</p>',
        table(['果蠅','日期','OI · 全試次','OI · 活動試次','同向段','1 Hz 早段 °/s','1 Hz 晚段 °/s'],gt),
        f'<p>Seelig 等人的兩套程序平均 OI 為 0.48 和 0.45。本批 {grid_summary["oi"]["n"]} 隻等權平均為 {grid_summary["oi"]["mean"]:.2f}，活動達標組 {b["grating"]["summary"]["pass"]["oi"]["n"]} 隻為 {b["grating"]["summary"]["pass"]["oi"]["mean"]:.2f}。原研究的刺激時間、速度及裝置不同，這些文獻數字可供比較效應量，未建立本系統的合格分數。'+refs(1)+'</p>',
        '<p>0.17–1 Hz 對應 36° 空間週期與 6–36°/s。最後兩欄取相同的 1 Hz 子集，每隻 12 個刺激段。以刺激方向對齊實測轉速，對起動後 0–0.5 秒和 1–5 秒取平均。Mano 等人在特定對比與空間週期看到相似時序，這裡未操弄對比，無法指定機制。'+refs(1,2,5)+'</p>',
        f'<p>顯示程式回報的位移方向在 {matches}/{segs} 段符合排程。逐隻的顯示回報速度／命令速度比值中位數為 {min(ratios):.3f}–{max(ratios):.3f}。這項核對量到軟體回報方向及速度。先前相機校驗的迴路延遲為 10–30 ms，本批未逐場量亮度或光學對比。'+refs(2)+'</p>',
        '</details><details><summary>e　亮條呈現與熄滅後的航向集中度</summary>',
        '<h4>亮條 · 集中度和角度保留分開量</h4><p>走動欄的每個 ON、OFF 窗都須追蹤滿 18 秒並走滿 3 秒；全時段欄使用兩窗皆追蹤滿 18 秒的試次。R₁ 為時間加權單位方向向量的平均長度。每隻可以在不同 trial 選不同方位，跨 trial 合併的 R₁ 可在週報的條紋分析另查。</p>',
        table(['果蠅','行走配對數','走動 R₁ · ON → OFF','全時段 R₁ · ON → OFF','同次角差','打亂配對期望角差'],lt),
        '<p>最後兩欄限同一批合格行走窗。將 ON 與 OFF 的行走偏好角取最短圓周距離，並與同一隻內所有 OFF 試次等機率重配的期望比較。這是角度連續性的描述；熄燈後的角度來自球轉動推算，動作慣性也會保留相近角度。'+refs(11,19,20)+'</p>',
        '<h4>亮條呈現的完整 60 秒 · 不同 trial 是否維持同一偏好角？</h4>',
        table(['果蠅','逐 trial 全時 R₁ 平均','逐 trial 行走 R₁ 平均','合併全時 R₁','合併行走 R₁','行走合格 trial 數'],light_r),
        '<p>每次走滿 5 秒才納入逐 trial 行走平均。B03 十次皆合格，逐次行走 R₁ 平均為 0.465，合併行走向量後為 0.180。單次呈現內的集中程度、各次偏好角能否互相抵消，以及各次行走秒數，都會影響這兩種算法的差距。'+refs(11)+'</p>',
        '</details><details><summary>f、g　固定與隨機起始暗條的前方停留</summary>',
        dark_readout('dark',b['dark']['flies'],table),
        dark_readout('random',b['dark']['flies'],table),
        '<p>前方時間先逐 trial 算，再對每隻平均。每次打亂保留起始角，將約 2 秒的轉向片段重排、隨機翻轉方向，共 1,000 次。走動欄只用走滿 5 秒的 trial。BH 使用本批全部正式單條 test 的檢定家族。週報單條分析的角度分布依每隻在各角度的實際追蹤時間累積。'+refs(12,13)+'</p>',
        '<p>兩張暗條表最後兩欄沿用 Bahl Fig. 1 的窄角窗。原研究在灰底呈現 10° 黑條，起始位置在 ±180° 內隨機抽取，閉迴路行走 20 秒。本批依逐幀的虛擬條中心量測相同的前 20 秒及 ±10° 佔時，另列完整 60 秒。條寬 18°，隨機起始範圍 ±90°，固定條從 0° 起始。'+refs(12)+'</p>',
        '</details><details><summary>h　正立與倒立時的行走與軸向集中度</summary>',
        table(['果蠅','姿態','試次','行走比例','全時 R₂','行走 R₂','條紋軸 − 垂直軸（百分點）'],hist),
        '<p>每個 trial 的 R₂ = |平均 exp(2iθ)|，有效追蹤時間加權，再逐隻平均。倍角只保留軸向，需搭配最後一欄判斷是否朝實際條紋軸。每次行走滿 5 秒可估行走 R₂。I1 有 28/30 次、I2 有 10/10 次、正立 B4 只有 3/10 次。I1 在兩窗均有足夠行走的 17 次中，亮條末 20 秒與熄燈初 20 秒的行走 R₂ 為 0.698 與 0.696。I2 拍攝時開室燈，未用於黑暗比較。B1 的儀器設定為 18°，未納入圖 H。'+refs(10,15)+'</p></details>'
        '</details>'
    ])


def paper_layout(markup):
    from bs4 import BeautifulSoup
    doc = BeautifulSoup(markup, 'html.parser')
    # Keep only one disclosure level. Each inner subsection keeps its anchor and content.
    for block in reversed(doc.select('details details')):
        block.name = 'section'
        title = block.find('summary', recursive=False)
        if title:
            title.name = 'h4'
    for tab in doc.select('table'):
        if tab.find_parent('details'):
            continue
        container = tab.parent if 'overview-scroll' in tab.parent.get('class', []) else tab
        wrapper = doc.new_tag('details', attrs={'class':'numeric-table'})
        caption = doc.new_tag('summary')
        caption.string = '逐組數值與 Holm 校正結果'
        container.wrap(wrapper)
        wrapper.insert(0, caption)
    return str(doc)


def paper_section(table):
    b = read_json(DATA/'fig1_behavior.json')
    checks = read_json(DATA/'fig1_checks.json')
    motor = read_json(DATA/'fig1_motor.json')
    with (DATA/'fig1_inverted.csv').open(encoding='utf-8-sig',newline='') as f:
        inv = list(csv.DictReader(f))
    totals = b['counts']['all']
    dates = sorted(f['date'][5:].replace('-', '/') for f in b['flies'])
    prim = motor['summary']['primary']
    grating = b['grating']
    rates = grating['summary']['all']['aligned_raw']['mean']
    fly_rates = [mean(f['aligned_raw']) for f in grating['flies']]
    forward = sum(v > 0 for v in fly_rates)
    backward = sum(v < 0 for v in fly_rates)
    matches = sum(r['direction_match'] for r in checks['display'])
    segments = sum(r['n'] for r in checks['display'])
    sizes = {key:sum(f['condition']==key for f in b['flies']) for key in LABELS}
    return paper_layout(''.join([
        '<figure class="paper-sheet"><a href="figures/paper/figure1.svg" aria-label="放大 Figure 1">',
        f'<img src="figures/paper/figure1.svg" loading="lazy" width="1830" height="2020" alt="{ALT}"></a>',
        f'<figcaption class="paper-opening"><strong>Figure 1｜球上行走與視覺導引</strong>　'
        f'a–b 為裝置與流程。c–g 採用 {dates[0]}–{dates[-1]} 的 {totals["n_flies"]} 隻果蠅、{totals["n_trials"]} 個 trial。'
        f'光柵 {sizes["grid"]} 隻、亮條 {sizes["light"]} 隻、固定起始暗條 {sizes["dark"]} 隻、隨機起始暗條 {sizes["random"]} 隻。'
        'h 為 10 月的歷史正立與倒立實驗。</figcaption></figure>',
        '<p class="paper-links"><a href="figures/paper/figure1.svg">放大原圖（SVG）</a><a href="figures/paper/figure1.pdf" download>下載單頁 PDF</a></p>',
        '<h3>四項行為的個體證據</h3>',
        table(['刺激','方向相符','通過個體檢定（Holm）','通過的果蠅'],[
            [LABELS[k], f'{v["positive"]}/{v["n"]}', f'{v["strict"]}/{v["n"]}',
             '、'.join(f['sample'] for f in audit()['flies'] if f['condition']==k and f['supported']) or '無']
            for k,v in audit()['groups'].items()]),
        '<p class="report-note">分母為全部正式個體。光柵看移動期實測順向轉速，亮條看配對 20 秒行走 R₁，兩種暗條各看超過同起點打亂的前方佔時。全體個體檢定共用一次 Holm 校正。'
        '各隻數值見<a href="#population">跨果蠅總整理</a>；各篇可重現的條件見<a href="#paper-literature">18 篇逐篇對照</a>。</p>',
        '<details class="paper-details" id="paper-legend"><summary>Figure 1 完整圖說與裝置規格</summary>',
        captions(b, prim), SOURCES,'</details>',
        '<details class="paper-details" id="paper-interpretation"><summary>面板 a–h 的結果與解讀</summary>',
        '<h3>這組實驗可以驗證什麼？</h3>',
        f'<ol><li><b>果蠅能在 holder 上持續前進，而且向兩側轉動嗎？</b> 要求同一個 20 秒暗窗內兩個方向各有一段連續轉動達 10°，'
        f'{prim["any_bidirectional_by_excursion_deg"]["10"]}/{prim["n_flies"]} 隻曾做到。提高到各 20° 仍有 {prim["any_bidirectional_by_excursion_deg"]["20"]}/{prim["n_flies"]} 隻。'
        '圖 C 同時呈現每隻典型最長連走時間的分布。若要估計機械卡頓率，需另辨認足部持續踏動但球沒有相應移動的時段。'+refs(8,9)+'</li>',
        f'<li><b>果蠅有隨視覺刺激改變行為嗎？</b> {len(rates)} 種光柵頻率中，{sum(v > 0 for v in rates)} 種的群體平均順著光柵移動方向。每隻跨頻率平均後，{forward} 隻順向、{backward} 隻逆向。三隻隨機起始暗條的前方佔時都高於各自的打亂值。達標亮條組中，{sum(f["activity_pass"] and f["delta_on_minus_off"]>0 for f in b["light"]["flies"])}/{sum(f["activity_pass"] for f in b["light"]["flies"])} 隻在呈現期的行走 R₁ 較高。固定暗條仍缺一致的主動朝前證據。單條方位按虛擬 360° 空間計算，後方 90° 為面板缺口。</li>',
        f'<li><b>系統能正確送出刺激並量到反應嗎？</b> 本批光柵的 {segments} 段移動命令中，{matches} 段的方向與軟體顯示回報相符。先前已做人工推球方向檢查，並以相機量得視覺迴路延遲約 10–30 ms。該次校驗的硬體版本與本批場次的對應尚未逐場記錄。</li></ol>',
        '<h3>各面板的分析與結果</h3><div class="paper-measures">',panel_results(b,inv,motor,table),'</div>',
        '<details><summary>下一批的收數與實驗參數</summary><p>先保留 18° 單條、60 秒呈現、20 秒末暗、10 個 trial。光柵保留每隻 3 個 trial、靜 5 秒與動 5 秒。兩程序 trial 間另設 2 秒休息。這批只測一種單條寬度，也沒有操弄休息時間。以相同設定補獨立果蠅，現有資料仍可直接合併。隨機起始暗條目前僅 3 隻，可優先補樣本以檢查控制起點後的前方偏向。'+refs(2,5,12,14)+'</p>',
        '<p>擴樣前固定主要指標及方向（光柵用每隻移動期順刺激方向的實測轉速，暗條用每隻實測減同起點打亂的前方佔時），按果蠅報效應與信賴區間。若固定暗條的研究問題是「改變寬度能否增強朝前」，才另設同條件的 18° 與較寬暗條對照。若要量瞬移後的修正時間，另做 trial 途中瞬移。倒立若納入主結論，應在相同 holder、條寬、照明及日程下交錯收正立與倒立。</p>',
        '</details></details>',details(b,checks,inv,motor,table),literature(),
        '<details class="paper-details"><summary>Figure 1 繪圖資料與重建方法</summary><p class="paper-links"><a href="data/fig1_motor.json" download>共同暗窗逐隻與逐次數據</a><a href="data/fig1_behavior.json" download>視覺實驗逐隻繪圖數據</a><a href="data/fig1_checks.json" download>時序、角差與歷史 holder 對照數據</a><a href="data/fig1_inverted.csv" download>倒立與正立摘要</a><a href="HANDOFF.md">重建步驟</a></p></details>'
    ]))
