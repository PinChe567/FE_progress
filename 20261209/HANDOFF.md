# 2026/12/09 浮球行為進度報告

開啟 [2026/12/09 週報](index.html)。報告分成三區。

1. [逐 test 分析](index.html#daily) 收錄 12/02 起的 12 筆紀錄、85 個 trial。各 test 預設收合，點日期與 test 可展開，同時可開啟多隻。包含光柵 5 隻、亮條 4 隻、固定暗條 2 隻、隨機起始暗條 1 隻。
2. [跨果蠅總整理](index.html#population) 收錄 11/30 起主要效應大於零的 16 隻、111 個 trial。各種刺激的所有圖、熱圖、曲線與文字均按該組入選名單重新彙整。光柵 7 隻（21 次）、亮條 5 隻（50 次）、固定暗條 1 隻（10 次）、隨機起始暗條 3 隻（30 次）。
3. [Paper Figure 1](index.html#paper-figure1) 包含 a–h 全圖及 [1d 的 OI 熱圖放大圖](index.html#figure-1d-oi)。英文圖說、逐隻檢定和指定 18 篇論文的對照保存在本交接文件。

第二區的入選條件為移動五秒的實測順向轉速 >0（光柵）、ON 末 20 秒減 OFF 首 20 秒的行走 R₁ >0（亮條）、前方 ±30° 佔時超過同起點打亂值（兩種暗條）。入選名單為光柵 A02、A03、C01、E01、E02、E03、E04；亮條 B03、B06、C02、D03、F01；固定暗條 B05；隨機起始暗條 B01、B04、C04。圖與平均量描述這些入選個體。完整 21 隻的方向、檢定與文獻對照留在本交接文件；Figure 1 沿用各面板註明的樣本。

果蠅個體檢定以本期 21 隻為同一 Holm 校正家族。四組達到校正後 p < 0.05 的個體數為 7、0、0、1。另一套活動門檻為行走比例中位數 ≥30%，各條件達標 6、4、3、3 隻，共 118 個 trial。Holm 校正按同一家族的 p 值排序，控制多次檢定中至少出現一次假陽性的機率。

## 前兩區的 notebook 圖

原始檔為 `../data/light grid/light grid.ipynb` 與 `../data/one dimensional experiment/one_dimension.ipynb`。第一區依 test，第二區在同一種刺激內以獨立果蠅為單位。教師建議的全時 R、有效行走 R、逐 trial R 平均與合併軌跡 R 均可在單條圖直接並排比較。原本的靜止段、單點 hover、文獻指標、打亂對照、重複 trial 趨勢及 Figure 1 保留。

- **光柵**。來源有 8 隻、24 個 trial。第二區使用入選的 7 隻、21 個 trial。50 × 50 條件機率熱圖按每隻、每個光柵箱正規化。相關矩陣並排呈現 Pearson、Spearman、全體與高轉速幀，另畫兩種條件方向分布。分箱 R² 是箱平均對箱中心的線性迴歸，原本的逐刺激段 R² 另圖顯示。速度與角加速度另可看三次 trial 的差異、五秒時程、波形相似度、速度增益及連續靜止／移動段的位移相關。轉速密度依 trial 使用 Scott 頻寬的 Gaussian KDE。刺激變數只用光柵速度，反應變數用果蠅轉速與轉向加速度。兩個條件方向矩陣共用完整靜止／移動的 3 × 3 幀計數。波形以實測 12 個有號速度標示，跨隻只平均共同刺激條件。
- **單條**。來源有 13 隻、130 個 trial，分開讀取閉迴路及全暗。第二區三種單條合計納入 9 隻、90 個 trial。Notebook 原函式依有效 dt、連續追蹤段與實際階段計算，原始身體前進速率 >0.5 mm/s 持續 ≥0.2 秒為有效行走。既有報告的活動門檻使用平滑後的前進速度。平移速率用兩軸合速。角度每格 20°，速率 40 格，顏色為有效秒數。兩種暗條的熱圖並列虛擬航向、條方位、身體移動角及三種速率。亮條使用各 trial 峰值對齊的熱圖。各隻的角度條件速率要求每 trial 每箱 ≥0.2 秒且至少三個 trial 支持。全暗的條方位指虛擬參考。
- **群體尺度**。熱圖分別顯示平均有效秒數／隻與每隻標準化的時間比例。跨隻速率共同格線末格收納 ≥20 mm/s、≥600°/s、≥2 mm/deg；逐 test 的 notebook 比較也使用相同的速率箱，讓明暗兩期直接對照。明暗配對由兩階段各自起點截到共同時間，輸出 OFF/ON 及 OFF−ON。原主要亮條檢定取 ON 末 20 秒對 OFF 首 20 秒。80 秒切點的晚窗在本批為缺值。FA 用倍角圓周統計，FS 為軸向強度。跨隻按各隻摘要等權，逐幀、trial 及時間箱均不增加生物樣本數。
- **重建**。更新原始幀或 notebook 後，在週報目錄依序執行 `python -B analysis/notebook_grid.py`、`python -B analysis/notebook_one.py` 與 `python -B analysis/build_report.py`。只更新文字及排版可直接執行最後一項。兩個資料檔內保留來源 notebook 的 SHA-256。週報使用小型分箱／曲線摘要，可離線閱覽。每幅熱圖印出實際映色刻度，含平方根映色的原數值中點。

## 前兩區的原文對照圖

第一區每隻果蠅的圖依序往下排列，第二區對該刺激的入選個體先算每隻、再等權彙整。文獻對照圖附原文連結。[18 篇逐篇對照](#指定論文的逐篇對照) 列出各篇原圖位置、分析與本批結果。

- 光柵依 Loesche & Reiser Fig. 5B–D。取 1 Hz 的兩方向，各顯示 12 次刺激中屬於該方向的 6 條原始有號轉速（每隻 3 trial），橫軸從起動前 1 秒到起動後 5 秒。調諧圖取 6 個實測時間頻率的順向轉速。另畫 Mano 的 0–0.5／1–5 秒窗口，以及 Seelig 的逐 trial／逐隻 OI。
- 亮條依 Green Fig. 1d 與補圖的窗長分析，保留前進 ≥0.5 mm/s 的時點。60 秒 ON 每 trial 有一個完整 60 秒窗。5、10、20、40、60 秒窗以 1 秒前移，按有效時間積分，零行走的窗不進入行走平均。兩區都並列全時／行走，OFF 最長 20 秒。原先本地需每窗行走 ≥3 秒的 20 秒 ON/OFF 配對繼續另列。
- 單暗條的前 20 秒一律 5° 分箱。並列 Groschner 的有效時間佔比（含每次平均前進 ≥4 mm/s 的子曲線）與 Bahl 的 20 Hz 角度插值與試次平均。插值沿最短圓弧，遇斷訊中斷。兩個角窗各另列前方 ±30° 與 ±10°。60 秒的 2 秒區塊打亂是本地對照。
- Bahl 的獨立門檻要求全場平均走速 ≥1 mm/s，在靜止背景的閉迴路另要求平均有號轉速介於 ±10°/s。這裡合併每個 trial 可追蹤的三個階段，以時間加權計算。主欄為平移速度，另列有號前進速度，這批兩種定義給出相同名單。固定暗條 B05、D02（2/4）及隨機暗條 B01、B04、C04（3/3）通過，B02 平移 0.40 mm/s，C03 有號轉速 +12.72°/s。D02 通過這個收案條件，前方停留仍低於自身打亂，顯示論文收案門檻與結果方向可給出不同名單。Groschner 主圖要求每隻至少 50 次達速，這七隻最多 10 次，全部不具完整主圖資格。

`analysis/assay_readouts.py` 讀取固定 Git 版光柵時序、本期摘要與原始單條追蹤，寫入一份兩區共用的離線曲線 `assets/assay-readouts.js`。`assets/assay-figures.js` 於重建報告時產生各 test 與各條件的靜態圖。新增場次後先更新逐場、跨日及 `literature_audit.json`，再執行 `python -B analysis/assay_readouts.py` 與 `python -B analysis/build_report.py`。

## 18 篇文獻逐篇對照與本批個體判讀

每篇均註明原圖、原始刺激與對照、測量、原文結論、本地對應讀出，以及可估／無法估計的項目。可計數的行為均列個體名稱。全篇用 11/30–12/08 的 21 隻正式果蠅為母體；第一區有 12/02 起的 12 隻逐 trial 明細。10 月姿態測試另列，另用歷史樣本。方向、個體統計支持、群體推論、原文納入門檻為四種不同判讀。

| 條件 | 本地主要效應為正 | 個體 Holm p < 0.05 | 其餘個體 |
| --- | --- | --- | --- |
| 光柵 | A02、A03、C01、E01、E02、E03、E04（7/8） | A02、A03、C01、E01、E02、E03、E04（7/8） | B07 逆向 |
| 亮條 | B03、B06、C02、D03、F01（5/6） | 0/6 | D01 反向，兩個可配對 trial |
| 固定起始暗條 | B05（1/4） | 0/4 | B02、C03、D02 低於同起點打亂 |
| 隨機起始暗條 | B01、B04、C04（3/3） | B01（1/3） | B04、C04 同向但未達門檻 |

21 個事後個體檢定共用 Holm。光柵在同 trial、同區塊、同速度的兩方向之間交換標記；亮條是同 trial 末 20 秒 ON 減初 20 秒 OFF 的行走 R₁，固定順序限制因果解讀。暗條採 60 秒前方 ±30° 超過同起點打亂的程度。原圖保留 1,000 次打亂的期望值；兩種暗條共 7 隻皆另跑 99,999 組以估計上尾機率，原與新 p 及 Monte Carlo 區間可在個體檢定資料檔核對。B01 有 136 組達到實測，單尾 p = 0.00137，21 隻 Holm p = 0.01918。四個實驗的群體檢定各以果蠅為單位，光柵的 Holm p = 0.046875，亮條為 0.500。

原文對照可從 [Green Fig. 1](https://doi.org/10.1038/s41593-019-0444-x) 追溯亮條任意航向的 60 秒向量；[Groschner Fig. 5](https://doi.org/10.1038/s41586-022-04428-3) 的主圖則要求每隻至少 50 個達速試次，7 隻暗條果蠅各只有 10 次，完整達門檻為 0/7。Haberkern Fig. 3 的活動、PVA 與單／雙峰擬合以各條件的分類圖呈現；本地以每秒中點、399 次參數自助抽樣校準擬合，與作者分析的實作差異已明列。光柵也列 1 Hz 起動前半秒與末四秒、走速變化、逐 trial OI。單條區另有每隻的方向軸 FA／FS、前後半段固定角窗、走速分層及往中線的 250 ms 轉動，參考原目錄的 notebooks。無獎懲探測、配對重播、神經訊號或追蹤真值時，對應原文主張標為無法檢驗。

## 新資料

12/08 test 01（F01）是固定起始單亮條，10 個 trial。原週報有效走比例的 trial 中位數為 53.14%。10 對均通過原週報明暗配對門檻，行走 R₁ 的 ON − OFF 為 +0.0623。

12/07 的四場 [light grid 逐段分析](index.html?grid=E01#daily-grid) 對應 E01–E04（test 01–04，README Sample ID 1–4）。四隻都是 5–7 日齡剪翅 CS 雌蠅，PTFE holder，28.5°C，依次禁食 3.5、4.5、5、5.5 小時。操作者欄均未記錄。每隻做 3 個 trial，每次有 24 個移動段，各速度、各方向各出現 2 次。排程為 3 秒全暗、15 秒靜止適應、24 對各 5 秒靜止及 5 秒移動、20 秒全暗。原始檔位於 `data/light grid/20261207/light_grid_optomotor_test_01` 至 `_04`。本期逐場光柵 CSV 與互動資料涵蓋 C01、E01–E04，跨日整合另含 A02、A03、B07。

12/03 三場可在[單條逐隻分析](index.html#daily-light)與 12/02 三場一起查看。D01（test 01，曾學弟）為固定起始亮條，D02（test 02，蔡學弟）為固定起始暗條，D03（test 03，蔡學弟）為固定起始亮條。操作者依實驗者補記，衍生表使用 `operator` 欄。原始檔位於 `data/one dimensional experiment/20261203`。每場有 10 個 trial，條寬 18°、起始角 0°、呈現 60 秒、隨後全暗 20 秒。三份 README 皆記為 4–6 日齡剪翅 CS 雌蠅、PTFE holder、實驗溫度 28.5°C；各場禁食時間依序為 2、5、5 小時。

12/02 的光柵 test 01 為 C01。單條 test 01、02、03 對應 C02 固定起始亮條、C03 固定起始暗條、C04 隨機起始暗條。代號 C 對應紀錄日期，尾碼沿用原始 README 的動物編號。C04 未剪翅。原始幀檔在 FE data 的 `data/light grid/20261202` 和 `data/one dimensional experiment/20261202`。

## 逐場圖與指標

本期逐場圖參照 [20261202 報告與分析程式](https://github.com/PinChe567/FE_progress/tree/c756cad2fceade35764bef43f4d9d943effb4c40/20261202)。下一期可沿用下列比較方式。

每張直角與極座標熱圖以該圖可估的格值決定色階，列出單位與原始數值刻度。白色獨立表示零佔時的圖用非零格的最小與最大值當色條端點。灰色為缺值。跨零的有號量將零對到米白；同號量以藍到紅表示圖內由低到高。平方根映色的中點以原單位標示。格值全相同時顯示單色。跨圖比較使用刻度數值。Figure 1d 的網頁、SVG 與 PDF 共用同一組 OI 格值與端點。

- 單條每隻保留完整刺激期、完整全暗期、刺激末 20 秒與全暗首 20 秒。依老師的建議，全時段 R₁ 旁列有效行走 R₁。每個 trial 先算 R₁ 再取平均，可回答該隻在單次試驗中是否維持航向。先合成向量再取長度，則同時反映各 trial 的偏好角是否一致。分別列出各 trial 等權及按有效秒數加權的兩種合成結果。
- 固定及隨機起始暗條使用該隻的前方停留打亂對照，隨機起始另比較每次的起始角與末段方位。固定亮條比較關燈前後配對窗的 R₁，保留各 trial 的方向及有效秒數。
- 單條有兩種速度熱圖。「時間百分比」沿用原 notebook 的 Bin10（每 10 幀為一組）和兩階段 0.5 秒 LOWESS。「有效秒數」按 10° × 1 mm/s 分格，分別看條紋方位或虛擬航向。平均速率曲線的一個角度格需有至少 3 個 trial，且每個 trial 在格內至少 0.2 秒。
- 光柵逐次配對完整的 5 秒靜止與其後 5 秒移動，保留兩期的果蠅轉速與行走資料。順向轉速為移動 5 秒的平均有號轉速乘以光柵方向。用有方向的移動段計算跟隨比例、Pearson r、Spearman ρ 和含截距線性迴歸 R²。方向矩陣的「光柵靜止」列使用 5 秒 `pre_static` 的畫格，沿用果蠅逐幀轉速約 1 秒置中平滑、±3°/s 的停轉判準。
- 排程見 FE data 的 `light grid random speed final/parameter.py` 與各 trial 原始 `*_schedule.csv`。檔案時間 0–3 秒全暗、3–18 秒靜止適應，18–23 秒為第一個 5 秒靜止、23–28 秒為第一段移動。最後一次移動為 253–258 秒，258–278 秒全暗。相鄰兩次移動中間的停頓在下一段列為 `pre_static`，每次只算一遍。15 秒適應以 `adapt_static` 獨立呈現。
- 12/02 C01 的三份逐幀檔中，排程內 72 個 `pre_static` 段的 71,527 個記錄畫格皆為零光柵速度，顯示模式回報為光柵。適應期開頭的顯示模式曾回報全暗，首次回報光柵的檔案時間依序為 4.759、5.102、5.261 秒。跨日光柵比較同時列出 A02、A03、B07、C01、E01–E04 的完整 5 秒靜止摘要。
- 逐段結果見 `data/grating_epochs.csv`。靜止全 5 秒的平均有號轉速為 `static_deg_s`，最後 1 秒為 `pre_deg_s`，移動 5 秒為 `fly_deg_s`。每一階段按有效追蹤秒數加權的摘要見 `data/grating_phases.csv`。末段全暗取程式的 state 2；各階段時程按排程對齊。
- 速度按實驗的刺激呈現期（state 1）計算。每個 trial 對行走段前進速度、轉向段絕對轉速、全部有效時間絕對轉速及平移速度，各列平均、最快 50% 時間平均和最快 20% 時間平均。單條取 60 秒 ON。光柵取 255 秒，包含 15 秒靜止適應及 24 次各 5 秒的靜止與移動。

## 11/30 至 12/08 完整來源與原始檢定

跨日圖以一個正式 test 為單位。樣本代碼 A/B/C/D/E/F 對應 11/30、12/01、12/02、12/03、12/07、12/08。識別一場需同時保留日期、實驗類別與原始 test 編號，同日的光柵與單條可各有一場 test 01。12/03 的 D01–D03 依當日原始 Sample ID 命名，與歷史暗條的 D1–D13 使用不同的紀錄鍵。兩種暗條各自保有前方停留與重複試次分析。單暗條逐 trial 趨勢依指定範圍只取 11/30–12/03 的正式單暗條。

實驗者在現場確認 12/03 三場各使用一隻不同的果蠅。採集時 test 02、03 沿用了 test 01 的編號，已在兩場原始 README 的 `Sample ID / number` 欄分別更正為 2、3。test 01、02、03 現分別對應 Sample 1（D01）、2（D02）、3（D03）。12/03 的兩場亮條皆低於原訂活動門檻，固定暗條 D02 達標。

- 21 個正式 test 共 21 隻果蠅、154 個 trial。依每個 test 的行走比例中位數 ≥30% 篩選，活動達標組有 16 隻、16 個 test、118 個 trial。12/03 的 D01、D02、D03 行走比例中位數依序為 11.37%、73.19%、24.50%，其中 D02 達標。12/07 的 E01–E04 中位數依序為 33.68%、26.64%、55.36%、59.99%。A03、B02、D01、D03、E02 均列入全體樣本的圖。兩場攝影 test 00 另供單日行為示例。
- 亮條 6 個 test 為 B03、B06、C02、D01、D03、F01。固定暗條為 B02、B05、C03、D02。隨機起始暗條為 B01、B04、C04。光柵 8 個 test 為 A02、A03、B07、C01、E01–E04。11/30 沒有正式單條 test，12/03 僅新增單條。單條樣本中只有 C04 未剪翅。圖中的條件平均在各 test 內彙整後再對 test 等權平均。
- 單條保留 ON/OFF、全時段與有效行走、三種 R₁ 彙整、條紋偏好方位、前方停留與打亂。隨機起始圖每個 test 以同一批有起始角且末 20 秒有效追蹤達 18 秒的 trial，比較平均起始絕對角距及末段的時間加權平均絕對角距。近 0° 代表接近正前方。12/02、12/03 的單日前方停留各在當日 3 個 test 內做 BH 校正，跨日總表則同時校正 13 個正式單條 test；兩項群體方向性檢定以活動達標的獨立個體做單尾精確符號翻轉，再做 Holm 校正。
- 單條的平移速率 × 條紋方位使用固定的 10° 與 1 mm/s 格。先算每個 test 在每格的有效時間百分比，再依條件對 test 等權平均。前期六場的逐 test 速度格為本次新增的摘要，可從 `assets/cohort-bar-heat-data.js` 沿用。前期已發布的原圖仍連回固定版本。
- 光柵的相關與 R² 各自在一個 test 的移動段內計算。完整靜止、移動、各速度及方向反應都以 test 層級比較。靜止窗使用移動前完整 5 秒。
- 活動速度按正式 test 的所有有效時間計算平均、最快 50%、最快 20%。行走比例用總行走秒數除以有效追蹤秒數；秒／trial 則用同場總行走秒數除以該場試次數。比較速度時先選相同的刺激條件。淺線表示個體，粗線及點為條件平均。附有誤差棒的圖依其圖例標示 SEM。

前期來源固定到 [FE_progress 的 c756cad2 版本](https://github.com/PinChe567/FE_progress/tree/c756cad2fceade35764bef43f4d9d943effb4c40/20261202)。沿用已發布的逐場、時間窗、打亂、光柵刺激段及互動圖數據。後續週報可直接取用本期的 [單條 test 摘要](assets/cohort-bars-data.js)、[方位與速度格](assets/cohort-bar-heat-data.js)、[光柵 test 摘要](assets/cohort-grid-data.js) 及 [活動與速度 test 摘要](assets/cohort-speed-data.js)。報告可離線使用；重新產生 HTML 只需本期已儲存的衍生結果。如果更正了前期原始資料，可用 `cohort_bar_heat.py --refresh-speed` 與 `cohort_grid.py --refresh-prior` 分別重建對應摘要。

**11/30–12/03 的試驗間隔與收數紀錄。** 先沿用目前刺激，多收不同果蠅；若重點是重複試次後能否學會定位，優先補隨機起始暗條。正式單條每隻 10 個 trial、18° 寬、呈現 60 秒、末段全暗 20 秒。每隻先平均前 3 次和末 3 次的有效行走比例，全 12 隻等權為 50.5% → 48.3%；活動達標 9 隻為 60.3% → 61.2%。本批沒有可單獨估計單條寬度效果的對照。兩種程序的額外 trial 間休息都設 2 秒；依相鄰檔案球相機時間戳對齊各自的刺激排程，兩刺激期之間的中位間隔為單條 35.0 秒（108 個間隔）、光柵 34.9 秒（8 個間隔）。該估計含末段與下次起始全暗、寫檔和重新初始化。

光柵沿用每條 18°、完整空間週期 36°、6–36°/s 六檔速度、每段靜止 5 秒和移動 5 秒、每隻 3 個 trial。先前 11/30–12/02 達標的 A02、B07、C01 第 1 次與第 3 次同向段數分別為 22 → 19、8 → 7、14 → 22（各 24 段），後段變化方向不一致。B07 在光柵兩個方向的原始同向段分別為 10/36 和 11/36。三份逐幀檔的 LED 控制器相位回報在 72/72 個移動段均與排程方向一致；該場未錄影，影像無法獨立核對 LED 與球的物理方向。可在下一批開跑前做一次左右方向校驗。下一批可輪替各條件的收數順序並盡量固定禁食時窗。若日後另測寬度或時長，保留同批現行參數作對照，原有紀錄仍屬原條件。

### 單暗條逐 trial 趨勢（11/30–12/03）

[固定起始暗條](index.html#population-dark)與[隨機起始暗條](index.html#population-random)的逐 trial 趨勢 僅取 2026/11/30–12/03 的正式單暗條。11/30 沒有正式單暗條。12/01–12/03 的固定起始組為 B02、B05、C03、D02（4 隻），隨機起始組為 B01、B04、C04（3 隻）。一隻一個 test，每隻 10 個 trial，共 70 個 trial。兩組分開計算。隨機起始組只在每次開始時於 ±90° 內抽取一次起始方位。

- 每次以刺激期 60 秒內暗條位在正前方 ±30° 的有效時間，占該次有效追蹤時間的比例計算。每個 trial 至少要有 54 秒有效追蹤。行走版另要求有效行走至少 5 秒。同圖組另畫「實測減同起點打亂」，其基準為同一 trial 的 1,000 次打亂平均。
- 前、中、晚期分別是 trial 1–3、4–7、8–10。先在每隻內計算各期平均與晚期減早期的差，再對果蠅等權。全場至少 3 個有效值，早、晚期各有至少一半預定 trial 可用。以果蠅為單位做雙尾精確符號檢定；「全部正式 test／全時段」的固定、隨機兩項主比較使用 Holm 校正。整合區的「活動達標」使用每隻 trial 行走比例中位數 ≥30% 篩選，固定組剩 3 隻、隨機組仍為 3 隻。
- 全部正式 test 的固定組三期前方停留為 27.0%、43.2%、38.7%，平均早晚差 +11.7 個百分點（3/4 隻增加）。隨機組為 32.8%、22.1%、41.9%，平均早晚差 +9.1 個百分點（2/3 隻增加）。兩組 Holm p 均為 1.000。固定組的 B02 在最後三次均停在前方，但每次僅行走約 1.5–2.0 秒。固定組只看活動達標的三隻，早晚差為 −5.4 個百分點。這批樣本無法確認經過多次試驗而學會 fixation。

[四日逐 trial 資料](data/fixation_recent_trials.csv) 與週報保存的 `data/combined.json` 對應正式樣本。[逐 test 三期估計](data/fixation_learning_by_test.csv) 和互動圖的群體統計由 `python -B analysis/fixation_learning.py` 產生，再執行 `python -B analysis/build_report.py` 更新主頁。只有本批原始追蹤變更時才需要重跑 `analysis/fixation_recent.py`。

## Paper Figure 1 · 球上行走與視覺導引行為驗證

週報第三區直接刊出 [Figure 1](index.html#paper-figure1)，圖版為 183 × 202 mm。1d 的 OI 熱圖依指定移除 B07，為 7 隻 × 3 個 trial。B07 的資料保留於 1d 起動與頻率曲線、整體檢定及完整逐隻判讀。圖版編排參照 [Ofstad et al., Nature, Fig. 1](https://doi.org/10.1038/nature10131) 與 [Muijres et al., Science, Fig. 1](https://doi.org/10.1126/science.1248955)。

a 的組裝圖與球窩剖面依[實驗室 holder CAD 固定版本](https://github.com/PinChe567/Drosophila-Exp-Tool/blob/cf4966f70c2b410d2346cdae7d3f6cdd4694f376/index.html) 重畫。上下板各為 49.5 × 49.5 × 5 mm，CAD 標稱球徑 7 mm、球窩直徑 7.5 mm。11/30–12/07 採集紀錄填寫球徑 8 mm，本批實際安裝的球徑仍待核對。灰階實拍取自 12/01 一維實驗攝影場 one_d_test_00、trial 06 的第二相機（LED camera）。依該場 `20261201_trial_06_cam_video_time.csv`，第 4964 格對應試次時間 45.9964494 秒，圖說取 46.00 秒。攝影場未計入正式樣本。

b 依正式 test 的 README 和控制程式呈現 270° 面板上的命令。120 × 32 個實體 LED 位置，每欄 2.25°。36° 週期光柵由 8 欄亮與 8 欄暗組成。單條全高 32 列、寬 8 欄。C04 trial 02 的暗條起始命令為 +78.3493°，對應第 94 欄附近。亮、暗僅表示命令開關。裝置、流程與資料圖由 `analysis/plate_holder.py`、`analysis/fig1_art.py`、`analysis/plate_data.py` 繪製。

C 以 11/30 至 12/08 全部 21 隻果蠅各自頭三個 trial 的刺激後全暗 20 秒為主，先按窗再按果蠅彙整（63/63 窗達 18 秒有效追蹤），不依刺激或活動門檻分組。每窗找最長連走段（前進 >0.5 mm/s 持續 ≥0.2 秒），再取每隻試次中位數。跨隻中位為 3.22 秒，四分位距 1.66–3.83 秒。轉向需同方向 >20°/s 持續 ≥0.1 秒，58/63 窗內有兩個方向。各方向另要求單段累計 ≥10°／≥20° 時，各有 21/21、19/21 隻至少一窗符合。程式另檢查熄燈後半窗、全 154 個試次與不同速度門檻。末暗前的刺激可能有殘效，這些資料無法單獨估計機械卡頓率。12/01 攝影場的既存同步示例可在前期週報查看。專案交接記載曾人工推球檢查 DIS 方向，並曾用相機量到約 10–30 ms 的延遲，未逐場對應本批硬體版本。

D–G 四種視覺實驗各自回答不同問題，保留活動較低的個體。跨日速度視圖以果蠅等權彙整，單條頁一次呈現一種實驗。圖、逐隻表與小節記錄光柵順逆向轉速、optomotor index、早晚時間窗、固定亮條逐 trial 的全時段與有效行走 R₁、同次 ON／OFF 角差與錯配期望，以及兩種暗條的前方佔時及同起點打亂。隨機條件只在 trial 開始時抽取起始角。角度分布和前方佔時分別以有效追蹤時間和 trial 為加權單位。跨日樣本的推論以每隻果蠅為單位。13 場單條的歷史比較另做 BH 校正。新名單另對 21 隻的個體主要效應一起作 Holm 校正。

圖 d 參照 [Loesche & Reiser (2021), Fig. 5C–D](https://doi.org/10.3389/fnbeh.2021.689573) 的群體光柵分析。橫軸是光柵速度（6、12、18、24、30、36°/s）除以 36° 空間週期後的時間頻率。縱軸取移動 5 秒內的平均轉速。每隻在每個速度各有 3 個 trial，每個 trial 左右各做 2 次。在每隻內平均各方向的重複，將逆向命令的轉速乘以 −1，再對兩方向取平均。每點使用全部 8 隻等權平均，誤差棒為跨隻 SEM。六個頻率平均為 +16.4°/s，個體跨頻率平均有 7 隻順向、1 隻逆向。12/07 當天四隻的平均皆順向，等權平均為 +16.11°/s。本批只量到 1 Hz，無法定位反應峰值。

圖 d 的起動時程使用逐段實測轉速，靜止與移動各五秒。頻率曲線讀取 `data/fig1_behavior.json` 的 `grating.summary.all.aligned_raw`。全部 8 隻的實測順向轉速平均 +16.41°/s。四個實驗共同做 Holm 校正後，光柵群體方向翻轉檢定 p = 0.046875。個體檢定對本批 21 隻一起校正，光柵 7/8 隻達 p < 0.05。

依 Bahl Fig. 1 另算暗條啟動後 20 秒、正前方 ±10° 佔時，並依 Groschner Fig. 5 量 ±30°，使用每幀虛擬條中心方位，每個 trial 先算比例，再對 trial、果蠅依序等權平均。完整 60 秒版及逐隻資料也收錄於 fig1_behavior.json。原文 10° 黑條、±180° 隨機起點與本批 18°、±90° 隨機起點有別。

h 限 10 月的歷史雙亮條。27° 同寬正立 B2–B4、倒立 I1–I2 共 5 隻，右圖每隻一條配對線。B4 的全時段 R₂ 為 0.734813（10 個 trial），有效行走 R₂ 為 0.670757（3 個 trial 各走滿 5 秒）。B1 儀器記錄為 18°，僅保留在下載表。I2 拍攝時開了室燈，只呈現刺激期。兩條相隔 180°，故用軸向 R₂ 和相對於正交軸的條紋軸停留差（百分點）。R₂ 與線性迴歸 R² 是兩種指標。

此次指定 18 篇的書目、原圖號、方法、結果與可比條件在 `analysis/requested_studies.json`。逐篇適用的個體名單由 `analysis/audit_views.py` 讀數值即時產生。早期書目仍在 `analysis/fig1_motion_lit.json` 與 `analysis/fig1_bar_lit.json`，本交接文件依指定的 18 篇順序列出。更新 Figure 1 時，先依下節更新跨日整合和條紋逐 trial 摘要，再依序執行：

```sh
python -B analysis/fig1_behavior.py
python -B analysis/fig1_motor.py
python -B analysis/fig1_inverted.py
python -B analysis/fig1_checks.py
python -B analysis/literature_audit.py
python -B analysis/landmark_fits.py
python -B analysis/assay_readouts.py
python -B analysis/fig1_art.py
python -B analysis/build_report.py
```

逐隻資料在 [共同暗窗行走與轉向](data/fig1_motor.json)、[跨日行為](data/fig1_behavior.json)、[顯示回報／亮條角差／歷史 holder](data/fig1_checks.json)、[倒立與正立](data/fig1_inverted.csv)。重畫圖另需 [文獻讀出及個體檢定](data/literature_audit.json) 與隨報告附的實拍影格；HTML 的單條角分布模型另讀 [逐 trial 單峰／雙峰擬合](data/landmark_fits.json)。頁面由 `analysis/build_report.py` 組成，逐篇對照由 `analysis/audit_views.py` 彙整；只改文字可直接執行 `build_report.py`。SVG、PDF 各保留一份於 `figures/paper/`。

## 更新步驟

在本資料夾執行以下指令。單條程式共用 12/02、12/03、12/08 共七個單條 test，直接寫入同一組 `data/bar_*.csv` 與 `assets/` 圖表資料。每場保留自己的日期、原始樣本編號與操作者。光柵原始資料有變動時，依序重跑 grid.py、session_speed.py、combine.py、cohort_grid.py、cohort_speed.py，再更新 Figure 1 和 HTML。若已保存前期結果，fig1_behavior.py、fig1_motor.py 與 fig1_checks.py 可用 `--date 2026-12-07` 只重算該日並重新彙整。若只更新某日的暗條跨 trial 指標，可執行 `python -B analysis/fixation_recent.py --date 20261203`，再執行 `python -B analysis/fixation_learning.py`；最後用 `python -B analysis/build_report.py` 更新同一份 HTML。

```sh
python -B analysis/bar.py
python -B analysis/grid.py
python -B analysis/bar_view.py
python -B analysis/bar_session.py
python -B analysis/bar_angle.py
python -B analysis/bar_poster.py
python -B analysis/session_speed.py
python -B analysis/combine.py
python -B analysis/cohort_bars.py
python -B analysis/cohort_bar_heat.py
python -B analysis/cohort_grid.py
python -B analysis/cohort_speed.py
python -B analysis/build_report.py
```

單日計算使用本機 FE data 的原始追蹤 CSV 與既有的 `AI Outputs/code` 分析工具，以及 NumPy、pandas、SciPy、statsmodels。重建速度機率熱圖時，`bar_angle.py` 會讀取 `data/dark-one dimensional experiment/dark_one_dimention.ipynb` 的原始運算與 `AI Outputs/analysis_tools` 的執行工具。只更新跨日數值時，從 `combine.py` 開始。只更新主頁文字與摘要時，可直接執行 `build_report.py`。`combine.py` 可使用既有的 FE_progress checkout（`--prior-repo <目錄>`），也可從固定 GitHub 版本讀取。文獻主圖現已直接內嵌在兩區的 HTML，停用 JavaScript 時四種實驗均依序顯示。重建時會比對資料與繪圖程式的指紋，僅在曲線或繪圖程式變更時需要 Python Playwright 及 Chrome 或 Chromium 重新繪圖。改純文字會重用同一頁的圖。報告生成後，圖、逐段互動與整合分析可從本機 HTML 離線開啟。前期原圖與來源連結需連網。

### 圖例與實驗示意

逐 test 和跨果蠅分析共用 `analysis/assay_diagrams.py` 的四幅 LED 展開圖及分析時間軸。第一區每個實驗在紀錄之前顯示刺激外觀與時間軸。展開圖以 120 欄、270°、每條 8 欄（18°）作圖，光柵一週期 16 欄（36°）。隨機暗條的圖例使用 C04 trial 02 的記錄起點 +78.3493°，範圍標為 ±90°。亮條的小向量用來解釋角度與半徑，各隻的實際觀測值在其下的資料圖。
  
線、點、誤差線和圖上的區域均配有實際圖例。`assets/reading-figures.js` 將熱圖本體與量尺繪入每個子圖，`assets/flow.css` 使色條緊接在該圖下方。Figure 1 的圖例直接繪在 SVG 和 PDF 中。修改圖版後先執行 `python -B analysis/fig1_art.py`，再執行 `python -B analysis/build_report.py`。

## 亮條峰值對齊的逐隻核對

亮條 ON 末 20 秒與 OFF 首 20 秒等長配對，各窗需追蹤至少 18 秒。依實際有效秒數選出停最久的 10° 角度箱。並列 ON 自己峰、OFF 自己峰與 OFF 沿用原 ON 峰的平面行走軌跡、逐秒相對角度軌跡、時間 × 角度與平移速率 × 角度熱圖。完整 60 秒 ON 另畫軌跡與熱圖。平面軌跡將峰向轉為正上方，角度圖將峰向設為 0°；兩者保留原始位移尺度與角度差。OFF 使用熄燈後持續追蹤的虛擬方位。

峰位以所有有效時間估計，包含停步。集中度 R₁ 另列有效行走版本。穩定性用前半窗行走峰位預測後半窗角度，計算平均 cos（角差）。等長窗拆為 10＋10 秒，完整 ON 拆為 30＋30 秒。每半窗需追蹤 ≥90%、有效行走 ≥15%。有效行走為平滑前進速率 >0.5 mm/s 且持續 ≥0.2 秒。已知各自對齊會將峰放在 0°，解讀穩定性時使用獨立後半窗與共同 ON 參照。

| 果蠅 | 可配對追蹤窗 | ON 自己峰 ±30° | OFF 自己峰 ±30° | OFF 沿用 ON 峰 ±30° | 峰位差 | 有效行走拆半配對 | ON 維持分數 | OFF 維持分數 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B03 | 10/10 | 59.8% | 45.8% | 14.2% | 68.0° | 8/10 | 0.454 | −0.032 |
| B06 | 10/10 | 81.9% | 71.1% | 57.4% | 31.0° | 4/10 | 0.891 | 0.773 |
| C02 | 10/10 | 63.9% | 49.2% | 30.9% | 59.0° | 10/10 | 0.496 | 0.480 |
| D01 | 10/10 | 81.5% | 65.8% | 42.7% | 64.0° | 0/10 | — | — |
| D03 | 10/10 | 79.0% | 76.4% | 53.1% | 44.0° | 2/10 | 0.377 | 0.564 |
| F01 | 10/10 | 77.1% | 63.7% | 35.1% | 46.0° | 6/10 | 0.666 | 0.519 |

上表包含全部亮條紀錄。第二區依主要行走 R₁ 的方向選取個體。保留原 ON 峰的佔時與拆半維持分數回答不同問題，不能直接視為固定正前方、學習或記憶的證據。

## 指定論文的逐篇對照

以下依原清單順序列出已核對的原圖與本地可比結果。多篇可能參照相同的果蠅，符合隻數須按各篇的問題解讀。

### 1. Loesche & Reiser（2021）

**An Inexpensive, High-Precision, Modular Spherical Treadmill Setup Optimized for Drosophila Experiments**　Frontiers in Behavioral Neuroscience。Fig. 1、4、5A–F

**實驗與對照**　球上行走，開迴路左右移動光柵。改變時間頻率，另在固定頻率改變空間週期。以已知運動和顯示量測另做儀器驗證。

**原文結果**　Fig. 5B 先畫單隻多次刺激對齊的轉速時程，再對齊左右方向、跨隻平均，畫調諧曲線。對稱刺激引出近似對稱的轉向，反應隨頻率上升至約 4 Hz，最快刺激受顯示刷新限制。

**本批怎麼對照**　前兩區顯示 1 Hz 兩個方向的刺激對齊有號轉速與六個頻率的移動期間的實測順向轉速。原文 3 秒、90° 空間週期，本地 5 秒、36°、0.17–1 Hz，未涵蓋其完整調諧。在同試次、同速度、同隨機區塊內比對順逆向刺激，檢定實測轉速。

- 全體光柵 · 移動期實測淨順向：7/8。符合：A02、A03、C01、E01、E02、E03、E04。其餘：B07。
- 實測順向轉速通過個體 Holm 校正：7/8。符合：A02、A03、C01、E01、E02、E03、E04。其餘：B07。

[原文與方法](https://www.frontiersin.org/journals/behavioral-neuroscience/articles/10.3389/fnbeh.2021.689573/full) · [DOI](https://doi.org/10.3389/fnbeh.2021.689573)

### 2. Green et al.（2019）

**A neural heading estimate is compared with an internal goal to guide oriented navigation**　Nature Neuroscience。Fig. 1b–d、2、3；Supplementary Fig. 1

**實驗與對照**　球上步行時可控制單一亮條。比較地標可見與黑暗中的航向，並在另一些試次中瞬移地標，檢查是否主動回到先前航向。

**原文結果**　將前進速度至少 0.5 mm/s 的航向投為單位向量，60 秒窗每秒滑動，向量方向和長度同畫於極座標。可見地標時能在任意角直行；位移後的修正轉向則另以跳前角度、角誤差與轉速量化。

**本批怎麼對照**　逐 trial 取 60 秒行走向量。另在 5、10、20、40、60 秒窗每秒滑動，排除前進 <0.5 mm/s 的時點，先試次、後果蠅等權。OFF 僅 20 秒，另列本地 20 秒 ON/OFF 配對與偏好角差。

- 20 秒配對 · 亮條行走 R₁ 高於熄燈：5/6。符合：B03、B06、C02、D03、F01。其餘：D01。
- 20 秒配對通過 全體 Holm：0/6。符合：無。其餘：B03、B06、C02、D01、D03、F01。
- 原文主要結論無法逐隻判定。本組各隻都有 60 秒亮條；等長 60 秒黑暗及行走途中跳條的配對個體皆為 0。原文的極座標向量並無單隻通過分數。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC7688015/) · [DOI](https://doi.org/10.1038/s41593-019-0444-x)

### 3. Groschner et al.（2022）

**A biophysical account of multiplication by a single neuron**　Nature。Fig. 5g–i、Extended Data Fig. 10；Methods, Behavioural experiments

**實驗與對照**　T4 細胞生理、模型與基因干預之外，行為測試另設 10° 暗條、全周隨機起點、閉迴路 20 秒。主實驗 180 試次，略去前 40 次。

**原文結果**　每試次以 5° 分箱，前方中央 60°（±30°）加總後在每隻內平均。合格試次前進至少 4 mm/s，主圖每隻至少 50 次，特定補圖至少 20 次，另排除平均有號轉速偏差 >10°/s 的果蠅。對照組朝前，特定 T4/T5 GluClα 下調組接近機率基準。

**本批怎麼對照**　前兩區按各 trial 前 20 秒的逐幀方位累積 5° 分箱，畫全部試次及平均前進 ≥4 mm/s 試次的分布，另列前方 ±30° 與本地 60 秒同起點打亂。條寬 18°、每隻 10 次；起點為 0° 或 ±90°，無隻數可完整符合原作主圖的試次門檻。

- 原文主圖／補圖的最低試次門檻，本批暗條 0/7 隻具納入資格。七隻皆保留於本地分析。將本批前 20 秒平均前進 ≥4 mm/s 套到每隻 10 個 trial，達速次數為 B02 0/10、B05 4/10、C03 8/10、D02 7/10、B01 9/10、B04 0/10、C04 1/10。
- 前 20 秒 ±30° 高於均勻角度參照 1/6 的個體如下，這個計數會受起點影響。
- 固定暗條：3/4。符合：B02、B05、D02。其餘：C03。
- 隨機起始暗條：3/3。符合：B01、B04、C04。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC8891015/) · [DOI](https://doi.org/10.1038/s41586-022-04428-3)

### 4. Bahl et al.（2013）

**Object tracking in motion-blind flies**　Nature Neuroscience。Fig. 1b–i、2–5；Online Methods

**實驗與對照**　分別做大視野運動與單一黑條追蹤。閉迴路用灰背景、10° 黑條，從全周隨機位置開始，控制 20 秒；另用開迴路把位置反應與局部運動反應拆開。

**原文結果**　Fig. 1 畫條中心的方位分布與前方 ±10° 的比例（均勻時 5.6%）。原文將資料降至 20 Hz，以 5° 分箱，並依整場走速與偏轉門檻納入。阻斷 T4/T5 使視動轉向消失，黑條 fixation 減弱但仍可出現，支持位置和運動兩種輸入。

**本批怎麼對照**　將每個 trial 前 20 秒的有效方位作 20 Hz 圓周插值、5° 分箱，積分 ±10°，再逐隻等權。另列全場平均平移速度 ≥1 mm/s 且平均有號轉速在 ±10°/s 內的本地納入名單，並提供改用有號前進速度時的敏感度。固定起點與 ±90° 起點均與原作不同。

- 本地整場走速採平移速度，合併 trial 檔中的三個階段。先套原文平均走速 ≥1 mm/s、平均有號轉速在 ±10°/s 內，再檢查 20 Hz 插值後的前方佔時。
- 固定暗條 · 通過本地對應的走速與偏轉門檻：2/4。符合：B05、D02。其餘：B02、C03。
- 固定暗條 · 通過門檻後，前 20 秒 ±10° 高於均勻參照 1/18：2/2。符合：B05、D02。無法估計：B02、C03。
- 隨機起始暗條 · 通過本地對應的走速與偏轉門檻：3/3。符合：B01、B04、C04。
- 隨機起始暗條 · 通過門檻後，前 20 秒 ±10° 高於均勻參照 1/18：3/3。符合：B01、B04、C04。
- 全體光柵 · 移動期實測淨順向：7/8。符合：A02、A03、C01、E01、E02、E03、E04。其餘：B07。
- 原文主要結論無法逐隻判定。沒有 T4/T5 阻斷及對照組。光柵與黑條兩項行為可分別對照，這批無法判定神經路徑分離。

[原文與方法](https://d-nb.info/1333191847/34) · [DOI](https://doi.org/10.1038/nn.3386)

### 5. Creamer, Mano & Clark（2018）

**Visual Control of Walking Speed in Drosophila**　Neuron。Fig. 1；時空頻率與速度調諧分析

**實驗與對照**　在球上量前進和轉向，跨越多種光流方向、空間週期與時間頻率，檢查同一角速度在不同紋理下是否有相似效應。

**原文結果**　比較刺激對齊的走速變化及調諧曲線。視覺運動可造成減速，前進減速較受圖樣速度調諧；旋轉轉向具有不同的調諧。

**本批怎麼對照**　額外計算每段前 5 秒靜止減去後 5 秒移動的有號前進速度，保留停步時間。正值表示減速。本批只有單一空間週期的旋轉光柵，無法把時間頻率與角速度的效應分開。

- 光柵移動時平均前進速度較低：5/8。符合：A02、A03、C01、E03、E04。其餘：B07、E01、E02。
- 原文主要結論無法逐隻判定。沒有多空間週期的刺激矩陣可拆開速度與時間頻率調諧。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC6405217/) · [DOI](https://doi.org/10.1016/j.neuron.2018.10.028)

### 6. Collie et al.（2026）

**Specialized parallel pathways for adaptive control of visual object pursuit**　Neuron。Fig. 1D–E、3、5A–D、6

**實驗與對照**　開／閉迴路物體追逐，雄蠅刺激 P1、雌蠅刺激 aIPg。Fig. 1 以 >1 mm/s 取行走時段。Fig. 5 在追逐時比較前進速度最高與最低三分之一，另以 ±60° 途中跳位測修正。

**原文結果**　快跑時目標更靠近中線，前方視野內旋轉速度對目標偏角的斜率增加。整合方向、視野位置與神經操弄後，原作區分了中央視野可調增益與周邊路徑。

**本批怎麼對照**　逐隻重算慢／快走時的絕對條位置中位數與 |偏角|<60° 位置–轉速斜率，並看其後 250 ms 的轉向。本批雌蠅控制單條，沒有追逐目標擾動或喚起操弄，因此這些是可比較的運動量。

- 固定暗條 · 快走組條位置較靠近中線：2/4。符合：B05、C03。其餘：B02、D02。
- 固定暗條 · 快走組位置–轉速斜率較高：2/4。符合：C03、D02。其餘：B02、B05。
- 隨機起始暗條 · 快走組條位置較靠近中線：2/3。符合：B01、C04。其餘：B04。
- 隨機起始暗條 · 快走組位置–轉速斜率較高：3/3。符合：B01、B04、C04。
- 固定暗條 · 轉向中線 >0：1/4。符合：B05。其餘：B02、C03、D02。
- 隨機起始暗條 · 轉向中線 >0：2/3。符合：B01、C04。其餘：B04。
- 原文主要結論無法逐隻判定。未給獨立運動目標、中途突移、P1／aIPg 喚起或通路操弄，無法由這些轉向數值識別可調增益的神經來源。

[原文與方法](https://wilson.hms.harvard.edu/publication/specialized-parallel-pathways-adaptive-control-visual-object-pursuit) · [DOI](https://doi.org/10.1016/j.neuron.2026.01.001)

### 7. Haberkern et al.（2019）

**Visually Guided Behavior and Optogenetically Induced Learning in Head-Fixed Flies Exploring a Virtual Landscape**　Current Biology。Fig. 2、3D–G、S3；STAR Methods

**實驗與對照**　比較 1D 條紋與 2D 地標環境。在 VR 以平移速度 >2 mm/s 判為移動，一個 trial 有 >20% 時間移動才進入定向分析；另以熱感覺或糖感覺神經元的活化研究經驗效應。

**原文結果**　相對角以 20° 分箱。先作單峰 von Mises 擬合（KS p>0.1、κ>0.5），PVA 長度 >0.5 亦可列入單峰；再對剩餘者檢查雙峰。暗條常在前方，亮條的選角散佈較廣。

**本批怎麼對照**　實算移動門檻、20° 方位分布、全時及移動時 PVA，另對單峰／雙峰作本地擬合。逐隻列各類試次數，逐 test 可查峰角、κ 與擬合 p。60 秒的本地試次短於原作，擬合的每秒取樣、重抽校準與邊界處理均明列。

- 亮條 · 至少一次單峰（全時 PVA 或單峰擬合）：5/6。符合：B03、B06、C02、D03、F01。其餘：D01。
- 亮條 · 至少一次雙峰擬合：2/6。符合：B03、C02。其餘：B06、D01、D03、F01。
- 亮條 · 至少一次移動時 PVA>0.5：5/6。符合：B03、B06、C02、D03、F01。其餘：D01。
- B03 3/10、B06 8/8、C02 7/10、D01 0/1、D03 2/5、F01 9/9（移動時 PVA 命中／可分析 trial）。
- 固定暗條 · 至少一次單峰（全時 PVA 或單峰擬合）：3/3。符合：B05、C03、D02。無法估計：B02。
- 固定暗條 · 至少一次雙峰擬合：3/3。符合：B05、C03、D02。無法估計：B02。
- 固定暗條 · 至少一次移動時 PVA>0.5：3/3。符合：B05、C03、D02。無法估計：B02。
- B02 0/0、B05 10/10、C03 3/10、D02 7/10（移動時 PVA 命中／可分析 trial）。
- 隨機起始暗條 · 至少一次單峰（全時 PVA 或單峰擬合）：3/3。符合：B01、B04、C04。
- 隨機起始暗條 · 至少一次雙峰擬合：2/3。符合：B01、B04。其餘：C04。
- 隨機起始暗條 · 至少一次移動時 PVA>0.5：3/3。符合：B01、B04、C04。
- B01 6/10、B04 2/10、C04 8/9（移動時 PVA 命中／可分析 trial）。
- 參照 Haberkern 等人 Fig. 3 與 STAR Methods。先篩平移 >2 mm/s 占時 >20% 的 trial，用 20° 方位格。整段有效時間加權的平均向量長度（PVA）>0.5 可直接列入單峰。其餘依序嘗試單一 von Mises、兩個等權且共用 κ 的 von Mises，要求 κ>0.5 且 KS 擬合 p>0.1。本地擬合每秒取中點一個有效方位，至少 30 個，κ 上限 20；依模型模擬並重新擬合 399 次，求分箱累積分布最大差的尾端機率。若模擬誤差的 95% 區間跨 0.1，列為邊界。原文未指定此抽樣及校準方式；此擬合採每秒觀察獨立的模型，連續行走有時間相關，故此分類只描述角度分布形狀。單峰可出現在側方或後方。
- 原文主要結論無法逐隻判定。本批沒有原文的強化與獎賞對照，無法檢驗制約學習。

[原文與方法](https://bahanonu.com/publications/pdf/Haberkern_2019_1-s2.0-S0960982219304312-main.pdf) · [DOI](https://doi.org/10.1016/j.cub.2019.04.033)

### 8. Seelig et al.（2010）

**Two-photon calcium imaging from head-fixed Drosophila during optomotor walking behavior**　Nature Methods。Fig. 3a–d；Data analysis: Optomotor behavior

**實驗與對照**　頭部固定行走，交替顯示左右移動的圖樣，同步量球的旋轉和運動敏感神經元的鈣反應，另以對照排查腦運動造成的螢光變化。

**原文結果**　以左右刺激時有號轉速之差，除以兩條件絕對轉速總和，得到 OI。先看個體重複反應，再看跨隻分布。兩套程序平均 OI 約 0.48、0.45；原文沒有以這兩個群體平均定義合格個體。

**本批怎麼對照**　依逐幀轉角實算 3 個 trial 的 OI，再給各隻等權。OI>0 僅表示淨順向。列出各 trial 的 OI，與隨機排程配對檢定並讀；目前只有球運動，無同步鈣訊號。

- 逐 trial 平均 OI>0：7/8。符合：A02、A03、C01、E01、E02、E03、E04。其餘：B07。
- 3/3 trial 的 OI 皆正：7/8。符合：A02、A03、C01、E01、E02、E03、E04。其餘：B07。
- 原文主要結論無法逐隻判定。神經反應需要同一隻的鈣訊號。OI 只對照原文的行為部分。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC2945246/) · [DOI](https://doi.org/10.1038/nmeth.1468)

### 9. Mano et al.（2023）

**Long-timescale anti-directional rotation in Drosophila optomotor behavior**　eLife。Fig. 1a–c、2a–b

**實驗與對照**　比較漂移 5 秒的正弦光柵，操弄對比、空間週期及時間頻率。先把順逆時針反應對齊，再比較起動後前 0.5 秒與末 4 秒。

**原文結果**　在部分高對比、慢速條件下，早期順向反應數秒後減弱或反向。晚段逆轉依刺激條件而變，並非所有果蠅都應始終順向。

**本批怎麼對照**　本批在 1 Hz（36°/s、36° 週期）取相同兩窗的實測順向轉速。逐隻列出早期正、晚期負的時序。顯示對比未在本批校光或系統性改變，無法歸因於原作的適應機制。

- 1 Hz 早期正且晚期負：1/8。符合：B07。其餘：A02、A03、C01、E01、E02、E03、E04。
- 原文主要結論無法逐隻判定。可數時序同型的果蠅；沒有對比系列，故尚無可判定「受高對比引發逆轉」的個體。

[原文與方法](https://elifesciences.org/articles/86076/figures) · [DOI](https://doi.org/10.7554/eLife.86076)

### 10. Moore et al.（2014）

**FicTrac: A visual method for tracking spherical motion and generating fictive animal paths**　Journal of Neuroscience Methods。追蹤方法、已知運動驗證與虛擬軌跡比較

**實驗與對照**　以相機影像和球表面圖樣估計三維旋轉，轉換到動物座標、重建路徑，並比較追蹤方法。另以視覺定向展示系統用途。

**原文結果**　在其測試條件，FicTrac 的路徑重建比光學滑鼠方式準確。球的已知運動與獨立參照用於驗證量測誤差。

**本批怎麼對照**　本批記錄 DIS 推估的球位移。可檢查追蹤時間、左右可轉及顯示回報；缺同一段球運動的獨立真值，不以果蠅行為判定 DIS 精度或與 FicTrac 等效。

- 原文主要結論無法逐隻判定。所需單位是有已知轉動真值的儀器測試。正式行為動物不能作為追蹤誤差校準樣本。

[原文與方法](https://pubmed.ncbi.nlm.nih.gov/24491637/) · [DOI](https://doi.org/10.1016/j.jneumeth.2014.01.010)

### 11. Seelig & Jayaraman（2015）

**Neural dynamics for landmark orientation and angular path integration**　Nature。Fig. 1–3；地標與黑暗條件

**實驗與對照**　行走果蠅看視覺地標並經歷黑暗，同步量橢球體環狀神經群體活動與球轉角，追蹤群體活動峰的位置。

**原文結果**　比較地標角、神經群體相位、兩者的相對位移；黑暗中再以累積自我轉角檢查漂移。群體活動可結合地標與自我運動訊息，在黑暗中追蹤航向。

**本批怎麼對照**　可列亮條 ON/OFF 的行為偏好角差與隨機重配比較。關燈後的虛擬條角由球轉動推算，無神經群體相位。行為 R₁ 無法代替神經活動峰的讀出。

- 同次 ON/OFF 角差小於跨 trial 重配期望：6/6。符合：B03、B06、C02、D01、D03、F01。
- 原文主要結論無法逐隻判定。沒有 EB 鈣影像，無法估計神經相位或黑暗中的神經積分增益。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC4704792/) · [DOI](https://doi.org/10.1038/nature14446)

### 12. Silies et al.（2013）

**Modular Use of Peripheral Input Channels Tunes Motion-Detecting Circuitry**　Neuron。Fig. 5–6、8–9

**實驗與對照**　分別改變亮、暗邊緣與運動刺激，對 L1、L2、L3 輸入作基因操弄，分別量行走果蠅的轉向和前進速度。

**原文結果**　亮、暗邊緣依賴不同組合的輸入。轉向與走速調節亦可依賴不同輸入組合，因此兩項行為需分讀。

**本批怎麼對照**　同一隻光柵果蠅並列順向轉速和移動前後的前進速度。這批無邊緣極性分離與基因型對照，因此可比較行為讀出，無法為單隻判定通路機制。

- 全體光柵 · 移動期實測淨順向：7/8。符合：A02、A03、C01、E01、E02、E03、E04。其餘：B07。
- 前進減速：5/8。符合：A02、A03、C01、E03、E04。其餘：B07、E01、E02。
- 原文主要結論無法逐隻判定。沒有分離移動亮／暗邊緣與 L1/L2/L3 操弄。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC3713415/) · [DOI](https://doi.org/10.1016/j.neuron.2013.04.029)

### 13. Mathejczyk & Wernet（2020）

**Modular assays for the quantitative study of visually guided navigation in both flying and walking flies**　Journal of Neuroscience Methods。模組化 arena 與視覺刺激驗證實驗

**實驗與對照**　建立可配置的飛行 arena 和球上步行裝置，分別展示移動條紋與改變線性偏振紫外光方向的刺激。

**原文結果**　兩類裝置能誘出可量化的視覺定向反應。文章以具體刺激與行為驗證裝置用途，沒有通用的單隻行走正常值。

**本批怎麼對照**　本地僅以移動光柵順向反應作功能對照。裝置圖、顯示命令回報、轉向讀出分開呈現。缺偏振光程序與飛行紀錄。

- 全體光柵 · 移動期實測淨順向：7/8。符合：A02、A03、C01、E01、E02、E03、E04。其餘：B07。
- 原文主要結論無法逐隻判定。此處對照旋轉圖樣有無引出定向，不能就這些果蠅判定偏振定向或儀器間等效。

[原文與方法](https://pubmed.ncbi.nlm.nih.gov/32339523/) · [DOI](https://doi.org/10.1016/j.jneumeth.2020.108747)

### 14. Dan et al.（2024）

**A neural circuit architecture for rapid learning in goal-directed navigation**　Neuron。Fig. 1C–K、3；訓練與探測

**實驗與對照**　繫留飛行，視野兩個對向區域在訓練期有熱懲罰，另外兩區安全。比較訓練前、訓練期，以及移除懲罰後的偏好，並結合模型與神經操弄。

**原文結果**　看停留於安全方位的時間與個體偏好強度。頭方向系統及可塑的目標表徵支持快速學會避開受罰方位。

**本批怎麼對照**　現有重複暗條試次可做前、中、後期與每隻的斜率。缺安全區指派、條件性增強與無增強 probe，重複 trial 間的改變只作經驗趨勢。

- 固定暗條 · 末三次相對首三次的前方超額增加：2/4。符合：B02、C03。其餘：B05、D02。
- 隨機起始暗條 · 末三次相對首三次的前方超額增加：2/3。符合：B01、B04。其餘：C04。
- 原文主要結論無法逐隻判定。兩個未強化的暗條組均無安全區訓練及 probe，不可標作「學會」或「未學會」。

[原文與方法](https://doi.org/10.1016/j.neuron.2024.04.036) · [DOI](https://doi.org/10.1016/j.neuron.2024.04.036)

### 15. Green et al.（2017）

**A neural circuit architecture for angular integration in Drosophila**　Nature。Fig. 2–3；轉向起點與相位分析

**實驗與對照**　在單條或黑暗中量球的角速度、左右橋區 P-EN 神經活動及 E-PG 相位。將左、右轉向起點對齊並比較神經訊號的先後。

**原文結果**　左右活動差隨有號轉速改變。P-EN1 與 P-EN2 的活動峰對旋轉中的 E-PG 相位有不同時間關係，支持角度更新的迴路模型。

**本批怎麼對照**　可計算正、反轉動及共同暗窗的連續轉角。歷史正立／倒立組未同步測量左右橋區訊號，姿態組也非逐隻配對，無法檢驗神經積分機制。

- 原文主要結論無法逐隻判定。本批及歷史姿態試驗都沒有 P-EN / E-PG 神經相位。能估計的是球上左、右轉動。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC6320684/) · [DOI](https://doi.org/10.1038/nature22343)

### 16. Fisher et al.（2019）

**Sensorimotor experience remaps visual input to a heading-direction network**　Nature。Fig. 4–5；單線索／雙線索訓練與探測

**實驗與對照**　在閉迴路用一個或兩個相同地標訓練，並在前後以不同位置閃現的視覺線索探測單細胞接受野。

**原文結果**　比較訓練前後的航向調諧、視覺接受野及 E-PG 群體活動峰。視覺與自身旋轉的關係可重塑地標與指南針相位的對應。

**本批怎麼對照**　歷史雙亮條可用倍角 R₂ 描述軸向定向，需配合條紋軸位置解讀。當前未在同隻上做線索重映射訓練、接受野探測與神經記錄。

- 原文主要結論無法逐隻判定。缺同隻的單／雙線索訓練及前後神經接受野測繪。雙亮條的軸向 R₂ 為行為描述。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC7753972/) · [DOI](https://doi.org/10.1038/s41586-019-1772-4)

### 17. Paulk et al.（2015）

**Closed-Loop Behavioral Control Increases Coherence in the Fly Brain**　Journal of Neuroscience。Fig. 1、5；Table 1、closed loop / replay

**實驗與對照**　先讓步行果蠅閉迴路控制帶頻率標記的視覺物體，再向同隻重播同一段視覺序列，並以多點電極量腦內反應。

**原文結果**　比較相同刺激在主動控制與重播的誘發反應、步行狀態及區域間 LFP coherence。部分訊號強度相似，但主動控制時的腦區間同步性增加。

**本批怎麼對照**　光柵開迴路使用另一種刺激及不同個體，不能充當單條的同刺激 replay。可展示閉迴路方位分布，無法判定主動控制引起的腦區相干性變化。

- 原文主要結論無法逐隻判定。目前單條組沒有同隻、相同影片的開迴路重播及腦區 LFP。0 隻具完整配對。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC6605338/) · [DOI](https://doi.org/10.1523/JNEUROSCI.0691-15.2015)

### 18. Grabowska et al.（2020）

**Oscillations in the central brain of Drosophila are phase locked to attended visual features**　PNAS。Fig. 1；Behavioral fixation、神經頻率標記

**實驗與對照**　在閉迴路呈現相隔 180° 的視覺物體，變更物體特徵，並引入左右 60° 位移。以中央 60° 視野及帶頻率標記的刺激評估偏好和注意。

**原文結果**　較大的吸引性物體與較小的迴避性物體引出不同偏好；用 5.9 與 6.6 Hz 標記可分讀兩物的神經反應。內源振盪與被注意刺激的相位有關，同一任務中的物體選擇提供關鍵對照。

**本批怎麼對照**　我們也能量前方 ±30°，但單一寬度、單一物體的前方停留無法測量兩物競爭、最佳 bar 寬或注意力。10 月雙條姿態試驗也未使用該頻率標記設計。

- 原文主要結論無法逐隻判定。沒有競爭物體、頻率標記與神經相位，單一 bar 寬不足以測試尺寸偏好。前方 ±30° 佔時可在暗條組查閱。

[原文與方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC7703559/) · [DOI](https://doi.org/10.1073/pnas.2010749117)

## Figure 1 英文圖說與裝置註記

Figure 1 | Walking and visual orientation on a spherical treadmill.

a, Assembled holder and section through its ball socket, drawn from the laboratory CAD. The 10-mm scale applies to the assembled view. The CAD specifies a 7-mm ball and a 7.5-mm socket. Acquisition records for the November–December cohort list an 8-mm ball. The diameter actually installed in these recordings remains unresolved. The grayscale image shows a fly on the ball in a separate filming session (1 December, test 00, trial 06, 46.00 s). The arena subtends 270° around the fly. The forward direction is 0°.

b, Unwrapped patterns on the 120-column LED display. Light and dark shading indicate commanded on and off states. Triangles mark the forward azimuth. Each stripe spans 18°. The open-loop grating has a 36° period and drifts in either direction. In closed loop the fly’s turn changes the bar bearing. Fixed bars start at 0°. Random-start dark bars start within ±90° once per trial (example, C04 trial 02). Time blocks are schematic. Each fly received three grating trials or ten single-bar trials.

c, Locomotion in the 20 s of darkness following each fly’s first three trials (21 flies, 63 eligible windows). Each dot is a fly’s median of its window-wise longest walking bouts. The horizontal line indicates the cohort median. Walking required forward speed >0.5 mm/s for ≥0.2 s. Bars count flies producing both a left and a right turn of at least the indicated excursion within the same window. A unidirectional bout required |yaw speed| >20°/s for ≥0.1 s.

d, Open-loop optomotor responses. Left, measured yaw during the five stationary and five moving seconds, signed by the ensuing motion direction. The tinted interval indicates motion. Thin lines represent individual flies, the dark line their equal-weight mean (0.25 s bins). Middle, direction-aligned yaw at six temporal frequencies (6–36°/s divided by the 36° spatial period). Clockwise and counterclockwise responses were averaged within fly. Points and bars are the mean ± SEM across 8 flies. Right, optomotor index (OI) by trial for 7 flies after omitting B07 from this heatmap, computed from direction-aligned yaw displacement divided by accumulated absolute yaw displacement. Colors span the OI observed in this panel (0.194 to 0.830). Blue marks the lower end, red the upper end. Positive OI indicates net following. Loesche & Reiser, Fig. 5 · Seelig et al., Fig. 3.

e, Left, one 60 s light-bar trial per polar point. Angle is the preferred virtual landmark bearing, with 0° directly ahead; radius is R₁ (outer ring, 1). The vector uses tracked frames with forward speed ≥0.5 mm/s. Color identifies the fly. Middle, the first 10 s of each matched 20 s window defined a walking occupancy peak (10° bins). The second 10 s supplied the time-weighted mean cosine of angular error to that peak. Each half needed ≥9 s tracking and ≥1.5 s walking. Only complete ON/OFF pairs contributed to the within-fly mean (30 trials, 5 flies). Right, R₁ for the last 20 s with the light bar and the first 20 s after offset. All-frame pairs required ≥18 s tracking in each window. Walking pairs also required ≥3 s walking in each. Lines connect estimates for the same fly. Open points in the paired plots and polar plot denote a median trial walking fraction below 30%. Green et al., Fig. 1.

f, g, Fixed (f) and random (g) initial dark-bar bearings. Left, first 20 s occupancy per 10° bin of the virtual bar centre. Trials are averaged within fly. Pale curves show flies, teal their mean, shading the frontal ±30° sector, and the dotted line uniform occupancy. Middle or right, full 60 s measured frontal occupancy paired with each fly’s start-preserving block-shuffle expectation (1,000 surrogates). The last plot in g compares absolute starting bearing with time-weighted absolute bearing in the last 20 s. Groschner et al., Fig. 5 · Bahl et al., Fig. 1.

h, October posture pilot with two opposing 27° light bars. Circles indicate upright flies (n = 3) and triangles indicate inverted flies (n = 2). Left, each fly’s median trial walking fraction. Right, axial heading concentration (R₂), calculated for the full tracked epoch and for walking bouts, then averaged across eligible trials per fly. Each line joins measurements from the same fly. For upright fly B4, all 10 trials contributed to the full-epoch estimate and three met the 5 s walking criterion. These animals are separate from the 21 flies in c–g.

裝置版本。左圖依目前的 holder 設計 繪製。中央球窩由上下兩片方板構成。CAD 標示各板厚 5 mm、球 Ø7 mm、球窩 Ø7.5 mm。本批採集紀錄填寫 Ø8 mm。兩項尺寸目前無法核為同一顆實體球。右側影格來自 12/01 的攝影專用場，不另計樣本。

行為讀法。c 的 21 隻中，21 隻曾在同一個暗窗內向兩側各轉至少 10°，19 隻達各 20°。d 依次是刺激起動時程、六種頻率反應與各 trial 的 OI。左、中圖為 8 隻，右側熱圖略去 B07，為 7 隻。e 左圖每點是一次 trial，半徑越大代表該次行走方位越集中，同色為同隻；中圖與右圖的線才是逐隻配對。f、g 的分布先在每隻內平均，避免走得久的果蠅主導曲線。h 使用 10 月獨立的歷史個體。
