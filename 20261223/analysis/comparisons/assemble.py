from lib import *
import contrast
from pathlib import Path
import re,base64,html,sys
from PIL import Image
def datafile(path,mime):
 return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode()
def img(path,alt):
 w,h=Image.open(path).size
 return f'<img class="pa-img" src="{datafile(path,"image/png")}" alt="{html.escape(alt)}" width="{w}" height="{h}" decoding="async" loading="lazy" tabindex="0" role="button" title="點圖放大">'
style="""<style id="matched-controls">
.rig-plate,#rig-nav{scroll-margin-top:16px}.rig-scene{margin-top:1.2rem;border-top:1px solid #cad8d5;padding:1rem 0}.rig-scene h4{font-size:18px}.rig-scene p{margin:.2rem 0 .75rem;font-size:14px;color:#38534c}.rig-scene iframe{display:block;width:100%;height:560px;border:1px solid #dbe3e0;border-radius:6px}#rig-nav{margin:.85rem 0 0}#rig-nav a{font-weight:600}@media print{.rig-scene{display:none}}
.pa-box,.pa-overview,.pa-tale,.pa-paper,.pa-shadow{min-width:0;box-sizing:border-box;scroll-margin-top:26px}
.pa-overview{padding:1.2rem 1.4rem;background:#f4f8f7;border-left:4px solid #177566;margin:1rem 0 1.6rem;line-height:1.7}
.pa-overview h4,.pa-tale h4{color:#143e39;font-size:1.2rem;line-height:1.55;margin:0 0 .3em}
.pa-overview p,.pa-tale p,.pa-box p,.pa-paper p{font-size:14px;color:#435a57;line-height:1.75;margin:.38rem 0 .7rem;max-width:none}
.pa-overview .pa-find,.pa-box .pa-find{font-weight:600;color:#1c4e47}
.pa-nav{display:flex;flex-wrap:wrap;gap:.4rem;margin:.85rem 0 .25rem}
.pa-nav a,.pa-links a{color:#105a52;font-size:14px;text-decoration:none;background:white;border:1px solid #bdcfca;border-radius:6px;padding:.35rem .65rem}
.pa-nav a:hover,.pa-links a:hover{background:#e5f1ed}
#population .pa-box{display:block;max-width:none;margin:1.6rem 0 2.2rem;padding:1.1rem 1.1rem .9rem;border:1px solid #ccdcd7;border-radius:12px;background:white}
.pa-box>.pa-title,.pa-box>summary.pa-title{font-size:clamp(16px,1.5vw,20px);font-weight:700;margin:0 0 10px;display:flex;align-items:center;flex-wrap:wrap;gap:10px;line-height:1.5;color:#183c39}
.pa-title b{display:inline-block;background:#165f55;color:white;padding:.18rem .6rem;border-radius:6px;font-size:16px;letter-spacing:.02em}
details.pa-box>summary.pa-title:after{content:"展開  ＋";font-size:13px;font-weight:500;margin-left:auto;color:#476862}
details.pa-box[open]>summary.pa-title:after{content:"收合  −"}
.pa-row{min-width:0;break-inside:avoid;margin:1rem 0 .5rem}.pa-row+.pa-row{margin-top:1.55rem}
.pa-band{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-content:stretch}
.pa-band span{padding:9px 12px;background:#e8f3ef;color:#0a6555;border-radius:6px;line-height:1.45;font-size:14px;font-weight:700;text-align:center}
.pa-band.back span:first-child{color:#94431e;background:#fcf0e9}
.pa-band.light span:first-child{color:#176697;background:#eaf3f8}
.pa-band span:last-child{background:#eef1f6;color:#495a70}
.pa-band span small{font-size:12px;font-weight:500;margin-left:9px;white-space:nowrap}
.pa-row h5{margin:.6rem 0 .55rem;padding:0 0 .35rem;border-bottom:1px solid #dbe4e1;font-size:16px;color:#34544f}
.pa-img{width:100%;height:auto;display:block;cursor:zoom-in;background:white;margin:0 auto;max-width:100%}
.pa-raw,.pa-note{margin-top:.9rem;border-top:1px solid #dee6e3;padding-top:.72rem}
.pa-raw>summary,.pa-note>summary{font-size:14px;font-weight:600;color:#486764;cursor:pointer}
#population .pa-raw .duo-row{margin:1rem 0}
.pa-tale{margin:1.4rem 0}.pa-links{display:flex;flex-wrap:wrap;gap:.65rem;align-items:center;justify-content:flex-start;margin:1.1rem 0}
.pa-tale th,.pa-tale td{font-variant-numeric:tabular-nums}
.pa-tale .extable table th,.pa-tale .extable table td{font-size:14px;line-height:1.5}
.pa-tale .extable table td:first-child{font-weight:600;color:#155b52}
.pa-paper{border:1px solid #cddcd8;padding:1rem;border-radius:10px;margin:1rem auto 2rem;max-width:1150px}
.pa-paper .pa-cap{padding:.9rem 1rem;background:#f1f6f5;font-size:15px;line-height:1.7;color:#264640;margin:.25rem 0}
.pa-paper h3{font-size:1.13rem;margin:.35rem 0 .5rem}
#pa-view{border:0;padding:0;border-radius:7px;color:#153b35;width:96vw;max-width:96vw;max-height:95vh;background:#fff;overflow:auto}
#pa-view::backdrop{background:rgba(11,30,28,.7)}
#pa-view header{position:sticky;top:0;display:flex;justify-content:space-between;gap:.7rem;padding:9px 16px;align-items:center;background:#f4f8f7;z-index:4;font-size:14px}
#pa-view button{background:#175c54;color:white;border:0;border-radius:5px;padding:6px 12px;cursor:pointer}
#pa-view img{display:block;max-width:none;width:auto;height:auto;margin:auto}
.pa-legend{display:inline-block;width:92px;height:10px;vertical-align:middle;margin:0 .45rem;background:linear-gradient(90deg,#090305,#69100c,#da3921,#ffcd42,#fffddd)}
.pa-tints{display:inline-block;width:92px;height:10px;vertical-align:middle;margin:0 .45rem;background:linear-gradient(90deg,#184779,#479bd6,#fff2cf,#f19958,#a51438)}
@media(max-width:780px){#population .pa-box,.pa-overview,.pa-paper{padding:11px}.pa-band span{font-size:12px;padding:7px 3px}.pa-band span small{display:block;margin:0}.pa-band{gap:5px}.pa-row{overflow-x:auto}.pa-row img,.pa-row .pa-band{min-width:690px}.pa-row img{max-width:none}.pa-paper .pa-cap{font-size:14px}}
#population .duo-top{position:static}
#population .pa-overview .extable,#population .pa-tale .extable,#population .pa-raw{max-width:100%;overflow-x:auto}
@media screen and (max-width:1035px){
 #population .duo{min-width:0;max-width:100%}
 #population .pa-raw .duo-row{min-width:960px}
 #population .pa-overview .extable table,#population .pa-tale .extable table{min-width:620px}
}
@media screen and (max-width:780px){
 #population .duo-top{grid-template-columns:minmax(0,1fr);gap:5px}
 #population .pa-overview:after{display:block;content:"圖表可左右滑動，點圖可放大。";color:#526864;font-size:13px;margin-top:8px}
 #population .pa-row .pa-find{position:sticky;left:0}
}
@media print{.pa-raw,.pa-note,.pa-nav,.pa-links,#pa-view{display:none!important}.pa-paper{break-before:page;border:0;padding:0}.pa-paper .pa-img{max-height:90vh;object-fit:contain}.pa-row{break-inside:avoid}}
.ct,.ct-in,.ct-more{box-sizing:border-box;margin:.68rem 0;max-width:100%;font-variant-numeric:tabular-nums}
.ct{padding:.6rem .4rem .45rem;border-top:1px solid #ccd9d8;border-bottom:1px solid #e1e9e7}
.ct-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.25rem 1rem;margin:0 0 .55rem;color:#193937;font-size:14px;font-weight:700}
.ct-head span,.ct-note,.ct-more summary{font-size:13px;color:#536a6a;font-weight:450}
.ct-set{display:grid;grid-template-columns:repeat(var(--ct),minmax(0,1fr));row-gap:.9rem;justify-content:center;max-width:calc(340px * var(--ct));margin:0 auto}
.ct-single{padding:.3rem .45rem;line-height:1.4;font-size:13.5px;display:flex;align-items:center;flex-direction:column;text-align:center;color:#324944}
.ct-single strong{font-size:14px;font-weight:630}
#population .ct-single svg{display:block;width:100%;max-width:245px;height:auto;margin:.15rem auto 0;overflow:visible;font-family:Arial,'Microsoft JhengHei',sans-serif}
.ct-single circle:hover{opacity:1;stroke:#142c30;stroke-width:1.4px}
.ct-in{font-size:13px;line-height:1.6;color:#334c49}
.ct-in>div{display:flex;align-items:baseline;gap:.24rem 1.2rem;flex-wrap:wrap;margin-top:.25rem}
.ct-in>div span{white-space:nowrap}
.ct-note{line-height:1.6;margin:.45rem auto .05rem;text-align:center}
.ct-more summary{cursor:pointer}
.pa-paper{border:0;border-radius:0;padding:.1rem 0 1.5rem;border-bottom:1px solid #d2dbda}
.pa-paper .pa-cap{background:#fff;margin:.6rem auto;padding:.7rem .4rem;line-height:1.8;font-size:15px;color:#192e2c}
.pa-paper .pa-cap p{font-size:14px;margin:.3rem 0}
.pa-paper .pa-cap b{font-weight:700;color:#162327}
.pa-paper .pa-cap h3{font-size:18px}
@media(max-width:870px){.ct-set{grid-template-columns:repeat(2,minmax(0,1fr))}.ct-single:only-child{grid-column:1/-1}.ct{min-width:580px}.ct-in{min-width:500px}.ct-single strong{font-size:13px}}
@media print{.ct-single,.pa-paper .pa-cap{break-inside:avoid}.ct-set{max-width:100%}}
</style>"""
scripts="""<dialog id="pa-view"><header><span></span><button type="button">關閉 ×</button></header><img alt=""></dialog>
<script>(()=>{const box=document.getElementById('pa-view'),large=box.querySelector('img');
function zoom(a){large.src=a.src;large.alt=a.alt;box.querySelector('span').textContent=a.alt;box.showModal();box.scrollTop=box.scrollLeft=0}
document.querySelectorAll('img.pa-img').forEach(a=>{a.addEventListener('click',()=>zoom(a));a.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();zoom(a)}})})
box.querySelector('button').onclick=()=>box.close();box.onclick=e=>{if(e.target===box)box.close()};box.onclose=()=>large.removeAttribute('src')
const viaAnchor=()=>{const a=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(a&&a.matches('details.pa-box'))a.open=true;if(a&&a.closest('.pa-raw')){a.closest('.pa-raw').open=true;requestAnimationFrame(()=>a.scrollIntoView())}}
window.addEventListener('hashchange',viaAnchor);viaAnchor()
})()</script>"""
spec=[
 ('DB DC DD','15 秒平均方向向量','unit','每 20 ms 取樣，15 秒窗每秒移動一次，保留前進速度 ≥ 0.5 mm/s 的樣本。由圓心到外圈為集中度 0–1。白虛線標出後方缺口。每格視窗比例 0 <i class="pa-legend"></i> ≥ 0.02。'),
 ('V','逐次方向集中度','v','每格為一隻果蠅一次試驗的 R₁。0 表示分散，1 表示集中。全期、末段與末暗三列使用相同色階。'),
 ('W','每 20 秒的方向集中度','w','圖上每條括號連接一個實驗時窗與同隻末暗 20 秒。亮條各段原始 p 均為 0.0078，Holm p 均為 0.0234（*），全暗三段均未達顯著。下方將兩組每一時窗的結果畫在同一座標。'),
 ('X','逐隻比較末段與末暗的集中度','x','每根柱為一隻果蠅的末段 20 秒 R₁ 減去末暗 20 秒 R₁。'),
 ('Y BN CO','偏好角、集中度與有效行走比例','y','每點為一個試次。顏色區分 test，圓點越大代表行走時間比例越高。行走時間不足者不畫行走 R₁。隨機起始全亮圖顯示各套重播位置，重播點並非獨立試次。'),
 ('Z','同一試次的末暗對照','z','上排虛線為兩期 R₁ 相等。標題列出實驗期高於末暗期的試次數。下方依序比較實驗與末暗時，行走量和集中度的關係。'),
 ('AB','前半段能否預測後半段？','ab','取前半峰位，計算後半相對該峰的平均餘弦。分數越高、兩半峰位差越小，方向越穩。末暗均以 10 秒預測後 10 秒。'),
 ('AC＋AL BI CJ','全期及等長窗的方向集中度','ac','全期 60 秒或末段 20 秒均與同次末暗 20 秒比較。標題比值為群體平均實驗 R₁ 除以末暗 R₁。亮條逐次算 R₁ 後平均，暗條先合併同隻軌跡。'),
 ('AD–AH','以每次峰位對齊路徑、方位與速率','xy ang dens sp','左上為完整 60 秒，右上為末段 20 秒。下排是同一段末暗期，分別採自身峰或沿用實驗末段峰。兩組均按各次的峰位對齊，對齊本身就可能產生中央高峰。每秒追蹤未滿 0.9 秒留白。'),
 ('AK BK CL','跨越末暗起點的十秒時程','ak','每格為一隻果蠅在該 10 秒窗內的結果。黑線是末暗開始，右側為最後 20 秒。兩組共用 0–1 或 0–100% 色階。'),
 ('AP','平移與轉向的原始、平滑時程','ap','每秒彙整，陰影區為末暗期。細線為各隻果蠅。原始速率由位移和轉角計算，平滑版使用 0.5 秒的軌跡估計。'),
 ('AQ BZ DA','有效行走與全期速率','speed','由上至下依序為行走時前進、轉向時旋轉、全時平移及全時旋轉。分別顯示全部、最快 50% 和最快 20% 有效時間的平均速率。'),
 ('DF','改變起始角後，真實轉向能否讓條紋更接近目標？','df','實線沿用原順序，虛線為同隻十個起始角逐一配回每條轉向軌跡的平均。先算最短角距，再取 10–60 秒的「重配 − 原順序」。正值代表原順序更接近目標。全亮組以相同規則重播。'),
 ('BA CA','條紋與虛擬方位的時間軌跡','trace','淺線為逐次軌跡，點為每秒圓形平均，橫線為跨隻角度 SEM。虛線為目標中心，底色為目標區。全亮組的虛擬方位由真實轉向推算。'),
 ('BB CB','目標區佔時與打亂對照','bb','保留起始方位，將每兩秒的轉動片段打亂順序並隨機反向，共 1,000 次。縱軸為全 60 秒內目標區的時間比例。打亂用來控制轉向結構，右欄另提供實測全亮對照。'),
 ('BC CC','逐次目標佔時與前後半重現性','bc win','每格為實測減打亂的佔時差（百分點），紅色高於打亂、藍色低於打亂。前後五次以個體為單位比較。'),
 ('BD CD','逐隻目標區佔時與方位分布','bd','每隻兩柱分別為實測與打亂（棕色）。折線為每 10° 的時間比例，底色標出目標區。'),
 ('BE CE','每隻的目標區佔時差','be','每根柱代表同隻十次的平均佔時差。正值表示高於保留起點的打亂對照。'),
 ('BF CF','兩種取樣法的方位分布及每度平均佔時','bf','首 20 秒以時間加權或 20 Hz 取樣。先算區內外總佔時，再各除以角寬。前方為 60°、300°，後方為 90°、270°，窄窗為 20°、340°。'),
 ('BH CI','重複試驗後是否仍偏好目標區？','bh','按試次比較超過打亂的佔時、全時目標佔時及行走時目標佔時。每隻等權，粗線及色帶為平均 ± SEM。'),
 ('BL＋BM＋BQ＋BR CM＋CN＋CR＋CS','方位、行走速度與轉向','bl hist0 hist1 hist2','上排採條紋或虛擬方位，下排採身體平移方向，後者只在平移速率 > 0.5 mm/s 時計入。速率比為平移速率除以絕對角速率，零分母略過。兩側使用相同分箱及色階，每一對以非零格中位數置中。'),
 ('BU＋BW CV＋CX','明暗期起點、目標區內外的停留與位移','bu bw','前五項用兩階段起始等長窗比較。區內外分別統計全期 60 秒與末暗 20 秒，位移會隨時長增加，不能當作速率。'),
 ('BV CW','方向偏好與 180° 軸向對折','bv','實線為實驗 60 秒，棕色虛線為末暗 20 秒，半徑為每 30° 佔時比例。最下方將兩組的相對兩箱加總，對側重複顯示同一軸。'),
 ('BX CY','方位與身體平移方向的速度及觀察時間','bx','實線為實驗 60 秒，棕色虛線為末暗 20 秒。每格 20°。右欄觀察秒數可用來辨別哪些速度估計僅根據少量資料。')]
entries={k:(name,plots.split(),explain)for keys,name,plots,explain in spec for k in keys.split()}
subheads={'win':'每 20 秒的目標佔時與方向集中度 · 各時窗對同次末暗 20 秒','xy':'AD ／ AH　平面路徑','ang':'AE　每秒圓形平均方位','dens':'AF　逐秒方位佔時','sp':'AG　方位與平移速率','bl':'全期及等長窗的方位分布','hist0':'平移速率','hist1':'角速率','hist2':'平移與轉向的速率比','bu':'起始等長窗','bw':'目標區內外的停留與位移','fold':'兩組合併 · 180° 軸向對折'}

allpairs={tag:pair(tag) for tag in tags}
NAMES={'light':'閉迴路亮條','dark-front':'固定起始 · 前方','dark-back':'固定起始 · 後方','random-front':'隨機起始 · 前方','random-back':'隨機起始 · 後方'}
def span(s,mark,offset=0):
 i=s.index(mark,offset);i=s.rfind('<',0,i+1)
 name=re.match('<(section|details|div)\\b',s[i:i+60]).group(1);n=0
 for m in re.finditer(r'</?'+name+r'(?=[\s>])[^>]*>',s[i:]):
  n+=-1 if m[0].startswith('</')else 1
  if not n:return i,i+m.end()
 raise ValueError(mark)
def snippet(s,mark):
 l,r=span(s,mark);return s[l:r]
def table(h,rs):
 return '<div class="extable"><table><thead><tr>'+''.join('<th>'+t+'</th>'for t in h)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(t)+'</td>'for t in row)+'</tr>'for row in rs)+'</tbody></table></div>'
def caption(tag,key):
 x,y=allpairs[tag]
 if key=='bc':
  def count(d):
   a=d['target'][:,:,2];b=avg(a[:,:5],1)>0;c=avg(a[:,5:],1)>0
   return f'{sum(b&c)}/{len(b)} 隻'
  return f'前、後五次均高於打亂的個體，暗條組 {count(x)}，全亮組 {count(y)}。'
 if key=='bb':return f'實測佔時為 {avg(score(x)):.1f}%，全亮虛擬目標為 {avg(score(y)):.1f}%，相差 {avg(score(x))-avg(score(y)):+.1f} 個百分點。'
 if key=='df':return f'原順序的角距改善為 {avg(df(x)):+.1f}°，全亮重播為 {avg(df(y)):+.1f}°。'
 if key=='w':return '亮條末段及末暗平均 R₁ 為 0.794、0.622，全暗對照為 0.560、0.569。此圖採平滑方位，AC、AL 採原始方位。'
 if key=='ab':return f'以前 30 秒預測後 30 秒，平均分數為 {np.mean(x["cv"][:,:,0,0]):.3f}，全暗組為 {np.mean(y["cv"][:,:,0,0]):.3f}。'
 return ''
def block(code,mode,original):
 name,items,note=entries[code];
 if mode!='random':note=note.replace('隨機起始全亮圖顯示各套重播位置，重播點並非獨立試次。','')
 items=['bi'] if code in ['BI','CJ']else items;folded=original.startswith('<details')
 mark='details' if folded else 'article';el='summary'if folded else 'h4'
 body=f'<{mark} class="pa-box" id="compare-{code}" data-pair="{code}"><{el} class="pa-title"><b>{code}</b>{name}</{el}><p>{note}</p>'
 if 'dens'in items or 'bl'in items:body+='<p>白色為零或缺測，米色為非零格中位數。兩側相同分析共用色階。速率圖最上格含超過標示上限的值。</p>'
 use=['light'] if mode=='light'else [mode+'-front',mode+'-back']
 for key in items+(['fold']if code in ['BV','CW']else []):
  if key in subheads:body+='<div class="pa-row"><h5>'+subheads[key]+'</h5></div>'
  for tag in use[:1]if key=='fold'else use:
   left='Light bar'if mode=='light'else '兩組合併'if key=='fold'else 'Anti-fixation · 180° ±45°' if tag.endswith('back')else 'Fixation · 0° ±30°'
   cl='light'if mode=='light'else 'back'if tag.endswith('back')else ''
   right='All dark · 全暗' if mode=='light'else 'All bright · 全亮'+('（匹配起始角）'if mode=='random'else '')
   n=len(groups['light']) if mode=='light'else 8 if key=='fold'else 4
   title0=code+'　'+name+'　'+left+' ／ '+right
   body+=f'<div class="pa-row"><div class="pa-band {cl}"><span>{left}<small>N = {n} · n = {n*10}</small></span><span>{right}<small>N = {len(allpairs[tag][1]["ids"])} · n = {10*len(allpairs[tag][1]["ids"])}</small></span></div>'+img(pics/(tag+'_'+key+'.png'),title0)
   body+=contrast.report(allpairs[tag],key)
   if key in ('w','win'):
    tab=[]
    for d in allpairs[tag]:
     vals=contrast.matrix(d,key)
     for idx in range(0,len(vals),4):
      raw=[exact(a-vals[idx+3][1]) for name0,a in vals[idx:idx+3]]
      for (lbl,a),origpv,fixed in zip(vals[idx:idx+3],raw,holm(raw)):
       tab.append([barlabels(d),lbl,f'{avg(a):.3f}',f'{avg(vals[idx+3][1]):.3f}',f'{origpv:.5f}',f'{fixed:.5f} {star(fixed)}'])
    body+='<details class="pa-note"><summary>各時窗與末暗的原始 p 和 Holm p</summary>'+table(['條件','指標 · 時窗','該窗平均','末暗平均','雙尾 p','Holm p'],tab)+'</details>' 
   cap=caption(tag,key)
   if cap:body+='<p class="pa-find">'+cap+'</p>'
   body+='</div>'
 if code in ['BN','CO']:
  cols=['#275BAF','#CB5518','#007E70','#8147AC']
  for tag in use:
   for ii,subj in enumerate(groups[tag]):
    original=re.sub(r'(<g [^>]*data-fly="'+subj+'">.*?</g>)',lambda m:m[1].replace('#08796f',cols[ii]),original,flags=re.S)
    original=original.replace('font-size="8">'+subj+'</text>',f'font-size="8" fill="{cols[ii]}">'+subj+'</text>')
 if mode=='light':
  metrics=[];d=allpairs['light'][0]
  tab0=contrast.matrix(d,items[0])
  for ii,kk in enumerate(d['ids']):
   metrics.append([kk]+[f'{float(vals[ii]):.3f}'for lab,vals in tab0 if not np.iscomplexobj(vals) and np.asarray(vals).ndim==1])
  keys0=[lab for lab,vals in tab0 if not np.iscomplexobj(vals)and np.asarray(vals).ndim==1]
  attrs=re.search(r'<(?:section|details)\b[^>]*>',original)[0]
  numerical=table(['個體']+keys0,metrics)if keys0 else table(['個體','R₁ 全期','R₁ 末 20 s','R₁ 末暗','行走（%）'],[[kk,*[f'{vv:.3f}'for vv in (d['m'][ii,0,0,0],d['m'][ii,0,1,0],d['m'][ii,1,1,0],d['m'][ii,0,0,3])]]for ii,kk in enumerate(d['ids'])])
  original=attrs+('<summary>'+name+'</summary>' if folded else '<h5>'+name+'</h5>')+numerical+('</details>'if folded else '</section>')
 body+='<details class="pa-raw"><summary>'+('亮條組逐隻數值' if mode=='light' else '展開條紋組原圖、逐隻資料與統計細節')+'</summary>'+original+'</details></'+mark+'>' 
 return body
def barlabels(d):return ('全暗'if d['tag']=='light'else '全亮')if d['ctl']else '條紋'
def summary(mode,codes):
 light=mode=='light';random=mode=='random'
 if light:
  goal='每次偏好的角度可以不同。亮條能否讓果蠅在單次試驗內維持方向？'
  desc='先計算每次的方向集中度 R₁，再平均同隻的 10 次試驗。右欄是全暗的 K02、K05、L04、L07、L09、M01、M03、M04，實驗與末暗兩段都無光。虛擬方位以 0° 為起點，依量到的轉向更新。'
  a,b=allpairs['light']
  res=f'末段全時 R₁ 比同次末暗高 {avg(score(a)-a["m"][:,1,1,0]):.3f}（同時窗全時與行走兩項 Holm p = 0.0156）。與全暗的平均差為 {avg(score(a))-avg(score(b)):+.3f}，雙尾 p = {perm(score(a),score(b)):.4f}。'
  sides=['light']
 else:
  goal='改變起始角後，果蠅是否仍能把條紋帶回目標？' if random else '暗條起始在正前方，果蠅是否偏好把它維持在前方或後方？'
  desc=('把本組四隻的十次起始角，依試次順序分別套到 K04、K07、L02、L05、L08、L10、M02、M05 的全亮轉向軌跡。每隻對照各算四套結果再平均。'if random else 'K04、K07、L02、L05、L08、L10、M02、M05 的全亮軌跡以 0° 為虛擬起點，觀察沒有條紋時，直走能維持多久的前方偏好。')
  desc+='前、後方列使用同一批全亮個體，沒有重新分組。後方為 270° 顯示器外的虛擬方位。'
  res=('10–60 秒原配對比重配平均更靠近目標，前方組改善 11.6°，後方組改善 9.5°。全亮重播分別為 −1.1° 與 −0.2°。'if random else '前方及後方組的 60 秒目標佔時都高於全亮。起點固定在前方，仍需搭配隨機起始結果判讀。')
  sides=[mode+'-front',mode+'-back']
 tb=[]
 for tag in sides:
  x,y=allpairs[tag];lab='方向集中度 R₁'if light else ('後方佔時（%）'if tag.endswith('back')else '前方佔時（%）')
  for d in (x,y):
   vals=avg(d['m'][:,[0,0,1],[0,1,1],0])if light else avg(d['sectors'],(0,1))
   tb.append([lab,barlabels(d),len(d['ids']),10*len(d['ids']),*[f'{i:.3f}'if light else f'{i:.1f}'for i in vals]])
 top=f'<div class="pa-overview"><h4>{goal}</h4><p>{desc}</p>'+table(['指標','條件','N','n','全 60 秒','末 20 秒','同次末暗 20 秒'],tb)+f'<p class="pa-find">{res}</p>'
 if not light:top+='<p>暗條依同批行為分組，結果供探索。目標區佔時使用平滑方位，與逐步位移圖的原始方位估計略有差異。</p>'
 top+='<p>左側為條紋組，右側為獨立對照。兩組各自比較同次末暗期，跨組不配對。每隻等權，細線為個體，誤差棒或色帶為 ± SEM。點圖可放大。</p>'
 top+='<details class="pa-note"><summary>比較圖與 p 值怎麼讀</summary><p>左右兩欄為相同分析，下方各小圖將兩組畫在同一個縱軸。點為個體，黑橫線為平均，誤差棒為 ± SEM，底部數字為平均值。向量或分布只標示比較括號及 p 值。pp 表示百分點。</p><p>同隻各時段與同次末暗期先在個體內彙整，再以雙尾精確符號翻轉檢定。每個指標的三個 20 秒窗各對末暗，與同期四個組間檢定分開做 Holm 校正。其他同組比較以同一圖內相關指標為一組，AC、BI、CJ 的全時與行走指標按時窗校正。組間以果蠅為單位枚舉分組，純量比較絕對平均差，曲線與分布比較共同有效格的平均向量距離。單項檢定報原始 p。亮條的末段全時 R₁ 對全暗為獨立問題，暗條四個組別對全亮的目標佔時共同校正。</p><p>全亮組 8 隻，全暗組 8 隻，組間檢定能力有限。各項使用可計算的個體，無有效行走時略去該試次的行走 R₁。* p &lt; 0.05，** p &lt; 0.01，*** p &lt; 0.001，ns 未達顯著。</p></details>'
 top+='<nav class="pa-nav">'+''.join(f'<a href="#compare-{k}" title="{entries[k][0]}">{k}</a>'for k in codes)+'<a href="#chart-DH">DH 方向穩定度</a><a href="#chart-DI">DI 末暗反應</a></nav></div>'
 return top
def findings():
 raw=[perm(score(a),score(b))for a,b in allpairs.values()]
 pv=endpoints(raw);tb=[]
 for i,(tag,(a,b)) in enumerate(allpairs.items()):
  ma,mb=avg(score(a)),avg(score(b))
  tb.append([NAMES[tag],*([f'{ma:.3f}',f'{mb:.3f}',f'{ma-mb:+.3f}']if not i else [f'{ma:.1f}%',f'{mb:.1f}%',f'{ma-mb:+.1f} pp']),f'{raw[i]:.4f}',f'{pv[i]:.4f}' if i else '—',star(pv[i])])
 a,b=allpairs['light'];extra=np.load(out/'excluded_L01.npz')['m'][0,1,0]
 more=np.r_[score(b),extra]
 return ('<div class="pa-tale" id="direct-controls"><h4>有條紋時，與獨立對照差多少？</h4><p>亮條比較末 20 秒全時 R₁，暗條比較全 60 秒的目標區佔時。pp 為百分點。全暗與全亮各 8 隻、80 次，先平均每隻的試驗，再以果蠅為單位做雙尾精確置換檢定。</p>'
  +table(['條件','條紋','無條紋','差值','原始 p','Holm p','結果'],tb)
  +'<p>亮條對全暗只檢定一項末段 R₁，星號依原始 p。固定與隨機起始暗條各有前、後兩組，這四次目標佔時比較一起做 Holm。組別由同批行為決定，校正無法消除分組偏差，結果供探索。</p>'
  +f'<p>敏感度分析另將 L01（行走中位數 19.38%）納回全暗組。全暗末段 R₁ 為 {avg(more):.3f}，亮條與全暗相差 {avg(score(a))-avg(more):+.3f}，原始 p = {perm(score(a),more):.4f}。</p>'
  +'<details class="pa-note"><summary>哪些比較需要 Holm？</summary><p>同一個問題若能用多項檢定得出顯著結論，將整組 p 值一起校正，控制至少一次誤判的機率。W 的三個時窗各對末暗，原始 p 均為 0.0078，校正後均為 0.0234。分布以整張圖做單一檢定時直接報 p。相關係數、速度描述和倒立個案不做多重校正。</p><p>本版依分析問題重新劃分檢定組別，未事前註冊。單項比較標原始 p，相關時窗、搜尋多隻或多個目標的比較保留 Holm。表中的長橫線表示沒有校正。</p></details></div>')
def link(name,title):
 mime='application/pdf'if name.endswith('pdf')else 'image/svg+xml'
 return f'<a download="{name}" href="{datafile(here/name,mime)}">{title}</a>'
rig_links='<a href="#paper-S1">S1　Holder 設計</a><a href="#paper-S2">S2　硬體與韌體架構</a><a href="#paper-S3">S3　系統延遲</a><a href="#paper-S4">S4　行走品質</a>'
def scene_html():
 scene=(p.parents[1]/'CAD'/'Ball_Platform_Assembly'/'index.html').read_text('utf-8-sig')
 scene=scene.replace('href="Ball_Platform.stl"','href="#"').replace('</head>','<style>header,details,.download{display:none!important}main{padding:0!important;margin:auto!important}.stage{height:clamp(325px,66vh,435px)!important}</style></head>')
 src=base64.b64encode(scene.encode('utf8')).decode()
 return '<div class="rig-scene"><h4>組裝模型　Ø7 mm 參考球</h4><p>拖曳可旋轉模型。上方按鈕依序切換組裝、分解、A–A 剖面與零件排列。</p><iframe title="參考浮球平台互動組裝圖" sandbox="allow-scripts" loading="lazy" src="data:text/html;base64,'+src+'"></iframe></div>'
def engineering():
 notes=[
 ('Holder 設計與影像尺度','<p><b>a、b</b>　依 Final Holder.stl 繪製上視圖與中央剖面。單片邊長 49.5 mm、厚 2.38 mm，四個角孔直徑 3.2 mm，孔心間距 40 mm。兩片相對組裝後總厚 4.76 mm。</p><p><b>c–e</b>　另一份 Ball_Platform.stl 組裝範例採直徑 7 mm 的球與 7.5 mm 的球座，右側為相機取像示例。</p><p><b>f、g</b>　閉迴路延遲分析所用的 14 隻果蠅均記錄為 PTFE holder。追蹤程式用 8 mm 對應 286.5 px，換算為 27.9 µm/px。15 塊 LED 板構成 120 × 32 個可見像素，覆蓋前方 270°。</p>'),
 ('硬體與韌體架構','<p><b>a、b</b>　相機取回球面影像（T1）。Python 在五個 120 × 120 px 區域計算光流，各取中央 40 × 40 px 平均。扣除中心平移後，由成對邊緣的運動差估算轉向，再做 10 幀移動平均（T2）。</p><p><b>c</b>　伺服端寫入共享狀態（T3），顯示程式讀取並更新畫面（T4）。閉迴路用起始方位減去累積轉角，開迴路依時間推進。全周 160 欄，每欄 2.25°。</p><p><b>d</b>　主機以 115,200 baud 傳送有變化的欄位（T5）。Arduino 將每欄的四個資料位元組寫入 MAX7219，逐欄回覆 K。主機收到最後一個 K 時記為 T6。流程依專案原始碼與紀錄整理，未讀回板上韌體。</p>'),
 ('系統延遲與各步驟耗時','<p><b>a、b</b>　刺激組篩選前 44 隻、314 次試驗。每點為一隻果蠅的試驗中位數，黑橫線為組內中位數。光柵、開迴路亮條和三種閉迴路條件的延遲中位數分別約 36.8、21.2 和 19.3–19.4 ms。</p><p><b>d–f</b>　12/15–12/21 閉迴路 14 隻、140 次試驗。首次傳輸中位數 1,174 ms，後續共 90,272 筆有效更新。中位數 <b>19.37 ms</b>，第 95 百分位數 <b>27.64 ms</b>，等待回覆的中位數 15.01 ms。下排依刺激及目標分組。12/21 亮條的擷取程式版本與先前批次不同，沿用相同時間戳定義。</p><p>從取像完成到主機收到回覆（T1–T6），未涵蓋曝光、濾波造成的訊號延遲及 LED 實際發光時間。<b>c、g、h</b> 各自呈現早期更新、觸發至回覆、具有回覆等待時間的分段量測，分開統計。</p>'),
 ('行走比例與轉向品質','<p><b>a–c</b>　61 隻正立果蠅、484 次試驗。依序檢查行走比例中位數、末暗期淨轉圈數與重複同向旋轉的試驗比例。至少 2/3 試驗的刺激期和末暗期都要有 90% 有效追蹤。行走低於 20% 或反覆重度偏側者不納入主分析。橙色為保留並標記複查。通過篩選 56 隻、448 次試驗。</p><p><b>d–f</b>　每隻取前三個末暗時窗，檢查行走比例、平移速率與左右轉向時間平衡。d、e 沿用 a 的個體順序。</p>')]
 out='<div class="pa-tale" id="engineering"><h4>系統設計與驗證</h4><div class="pa-links">'+link('system.pdf','系統圖 PDF · S1–S4')+rig_links+'</div></div>'
 for i,(name,body) in enumerate(notes,1):
  anchor={2:'supp-s2',3:'supp-s3',4:'supp-s1'}.get(i)
  jump=f'<span id="{anchor}"></span>' if anchor else ''
  out+=f'<section id="paper-S{i}" class="pa-paper rig-plate">{jump}<h3>Supplementary Fig. S{i}　{name}</h3>'+img(here/f'S{i}.png',name)+f'<div class="pa-cap">{body}</div>'+(scene_html()if i==1 else '')+'<nav class="pa-links"><a href="#paper-figure1">回主圖</a><a href="#rig-nav">回頁首</a></nav></section>'
 return out

def paper_html(old0):
 intro='<section id="paper-figure1" class="chapter"><header class="chapter-head"><p class="period">正立浮球系統</p><h2>Paper Figure 1</h2></header>'
 nav='<div class="pa-links">'+link('figure1.pdf','主圖 PDF')+link('figure1.svg','主圖 SVG')+link('supplementary.pdf','補充圖 PDF · S1–S9')+rig_links+''.join(f'<a href="#paper-S{i}">S{i}</a>'for i in range(5,10))+'</div>'
 cap="""<div class="pa-cap"><h3>圖 1　浮球系統與視覺引導的轉向及定向行為</h3>
 <p><b>a–c</b>　浮球平台、訊號流程及閉迴路更新延遲。取像完成至主機收齊回覆，14 隻果蠅、140 次試驗。排除首次傳輸後，每次試驗分別計算各百分位數，再取跨試驗中位數與四分位距。中位數 19.37 ms，第 95 百分位數 27.64 ms。長尾見 <a href="#paper-S3">S3</a>。</p>
 <p><b>d、e</b>　270° 環形螢幕與刺激時序。θ 為條紋相對果蠅的方位。亮條配全暗，暗條配全亮。Off 表示同次試驗的末暗 20 秒，Ctrl 表示獨立無條紋對照。</p>
 <p><b>f–i</b>　光柵及開迴路單亮條各 8 隻、24 次。f 依編號各取第一隻的第一次試驗，疊畫前 90 秒的刺激速度（黑）與校正轉速（彩色）。g 為速度反應曲線。h 每隻以 72 段移動刺激各算一次 Pearson r、Spearman ρ 與含截距線性迴歸 R²。光柵平均為 0.54、0.52、0.29，亮條為 0.68、0.67、0.48。i 為逐隻、逐次的 Pearson r，每格 24 段。</p>
 <p><b>j–l</b>　閉迴路亮條 N = 8、n = 80，全暗 N = 8、n = 80。j 僅比較亮條與獨立全暗組的 60 秒實驗期，以前 30 秒的偏好角預測後 30 秒，縱軸為後半相對該角度的平均餘弦，越接近 1 越穩定。三個預測時窗與全暗組比較後，30 → 30 秒的 Holm p = 0.1187。k 的三條括號分別比較亮條各時窗與末暗期，Holm p 均為 0.0234。l 顯示 15 秒平均方向向量，外圈為 R₁ = 1，白虛線標示後方缺口。</p>
 <p><b>m–o</b>　固定起始暗條。前方（±30°）與後方（180° ±45°）各 4 隻、40 次，全亮 8 隻、80 次。後方為顯示範圍外的虛擬角度。o、r 的短括號比較同隻的全期和末暗，長括號比較全期和全亮對照。</p>
 <p><b>p–r</b>　隨機起始暗條，各組 4 隻、40 次。固定轉向軌跡，重新分配同一隻的起始角。原配對在 10–60 秒內平均更靠近目標，前方組差 11.6°，後方組差 9.5°。全亮重播使用相同的起始角，重播次數不增加 N。</p>
 <p>g–r 的誤差棒及曲線陰影表示跨隻平均 ± SEM。組內採雙尾符號翻轉，獨立組採雙尾精確置換。暗條分組與結果來自同批行為，屬探索性分析。o、r 的四個 Ctrl 比較採 Holm，同隻 Off 的單項比較用原始 p。* p &lt; 0.05，ns 未達顯著。</p></div>"""
 start='<div class="pa-paper">'+img(here/'figure1.png','Figure 1 a–r　系統設計、延遲、視覺轉向、方位維持與配對及獨立對照')+cap+'</div>'
 q1='<b>a</b>　依編號取第一隻的第一試次，顯示前 60 秒的刺激速度與轉速，底色為移動期。<b>b、c</b>　對齊起動與刺激方向後的轉速，以及有號刺激速度與轉速的關係。<b>d–g</b>　逐次相關與左右轉速半差。<b>h</b>　每隻一點，橫軸由 72 段計算，縱軸取三次平均。'
 pages=[('光柵引發的轉向反應',q1+' 光柵 N = 8，n = 24。各隻相關均為正，幅度仍有個體差異。'),
 ('開迴路單亮條的轉向反應',q1+' 單亮條 N = 8，n = 24。與 S5 使用不同個體，無法從兩組的平均相關直接推論刺激強弱。'),
 ('亮條定向與全暗對照','<b>a、b</b>　每點為一次試驗，顏色為 test，大小為行走比例。<b>c</b>　15 秒平均方向向量。<b>d–f</b>　用平滑方位計算各 20 秒的 R₁，左右為各組內配對，右端為同期組間比較。<b>g–i</b>　原始方位的全期、末段與末暗比較。末段配對的全時及行走 R₁ 兩項校正後，全時 p = 0.0156。<b>j–l</b>　實驗末段和末暗各取 20 秒，以前 10 秒的峰位計算後 10 秒的平均餘弦。每列右圖藍色為亮條（8 隻），灰色為全暗（8 隻）。'),
 ('固定起始暗條與全亮對照','<b>a、b</b>　15 秒平均方向向量與全期方位分布。<b>c、d</b>　逐次軌跡、逐秒圓形平均與角度 SEM。<b>e、f</b>　每個 20 秒窗各對末暗。<b>g、h</b>　實驗與全亮同時窗比較。<b>i、j</b>　以兩秒為段打亂轉向，原序佔時減去打亂佔時，pp 為百分點。前、後方各 4 隻，共用 8 隻全亮對照。'),
 ('隨機起始暗條與全亮對照','<b>a–h</b>　與 S8 使用相同座標與時間窗。前、後方各 4 隻，共用 8 隻全亮對照。<b>i、j</b>　左側比較全亮重播與重新分配起始角後的目標角距，右側比較兩組 10–60 秒的角距改善量。全亮前、後方分別為 −1.1° 與 −0.2°。')]
 parts='<div class="pa-tale"><h4>行為驗證</h4><p>S5–S9 的樣本、符號與檢定同圖 1。各圖括號標明比較對象。每個條件內三個時窗各對末暗做 Holm 校正，四個同期組間比較另成一組。S7i 的末段全時 R₁ 為單一亮條對照，完整 60 秒與 AC 的其餘次要指標合成五項做 Holm。</p></div>'
 for i,(name,note)in enumerate(pages,5):
  parts+=f'<section id="paper-S{i}" class="pa-paper"><h3>Supplementary Fig. S{i}　{name}</h3>'+img(here/f'S{i}.png',name)+f'<div class="pa-cap"><p>{note}</p></div></section>'
 # Keep the unique historical comparisons and show the engineering plates in full above them.
 archive=re.sub(r'<header class="chapter-head">.*?</header>','',old0,1,flags=re.S)
 archive=archive[archive.index('>')+1:archive.rindex('</section>')]
 archive,count=re.subn(r'<figure class="read-figure paper-whole" id="supp-s[123]">.*?</figure>','',archive,flags=re.S)
 assert count==3
 return intro+nav+start+findings()+engineering()+parts+'<details class="pa-note"><summary>早期正倒立比較、OI 與行為圖版（歷史樣本數，最新亮條見 S6、S7）</summary>'+archive+'</details></section>'


def build(s):
 from report_counts import update_counts
 s=update_counts(s)
 assert 'id="matched-controls"'not in s
 paper=snippet(s,'id="paper-figure1"')
 exploration=snippet(s,'id="explore"')
 dh,di=[re.sub(r'<div class="exfeed".*?</div>','',snippet(s,'id="chart-'+i+'"'),flags=re.S)for i in ['DH','DI']]
 dh=contrast.extra(dh,'DH',allpairs)
 di=contrast.extra(di,'DI',allpairs)
 s=s.replace(exploration,'',1)
 s=re.sub('<script id="fe20-feedback">.*?</script>','',s,flags=re.S)
 s=s.replace(' 與 <a href="#chart-DL">加入 K06 後的比較（DL）</a>','').replace('<a href="#explore">探索圖 DH–DL</a>','<a href="#chart-DH">跨條件分析 DH、DI</a>　<a href="#paper-figure1">Paper Figure 1</a>')
 s=s.replace('</head>',style+'</head>').replace('</body>',scripts+'</body>')
 s=s.replace('新增的配對圖以每隻果蠅為單位，誤差棒為 ±1 SEM。新增比較採雙尾精確符號翻轉檢定','同隻配對以果蠅為單位，誤差棒為 ±1 SEM。組內比較採雙尾精確符號翻轉檢定')
 dg=snippet(s,'id="chart-DG"')
 s=s.replace(dg,dg+'''<div class="pa-tale"><h4>跨條件比較</h4><p>F 為 fixation，A 為 anti-fixation。固定及隨機起始各組 N = 4，閉迴路亮條 N = 8，全暗 N = 8，全亮 N = 8。每點一隻，橫線為平均，誤差棒為 ± SEM。</p>
 <nav class="pa-nav"><a href="#population-light">亮條與全暗</a><a href="#population-dark">固定暗條與全亮</a><a href="#population-random">隨機暗條與全亮</a><a href="#direct-controls">五項組間比較</a></nav></div>'''+dh+di,1)
 # Preserve the original SVGs, data keys and interactions without reserializing the document.
 inserts=[];seen=set()
 for mode,next0 in [('light','sweep'),('dark','random'),('random','control')]:
  pos=s.index('id="population-'+mode+'"');end=s.index('id="population-'+next0+'"',pos)
  codes=re.findall(r'<(?:section|details)\b[^>]*?data-fig="([^"]+)"',s[pos:end]);assert all(k in entries for k in codes),codes
  print(mode,codes)
  cut=s.index('</header>',pos)+len('</header>')
  inserts.append((cut,cut,summary(mode,codes)))
  for k in codes:
   assert k not in seen
   seen.add(k);a,b=span(s,'data-fig="'+k+'"',pos)
   assert pos<a<b<end,(k,pos,a,b,end)
   inserts.append((a,b,block(k,mode,s[a:b])))
 assert seen==set(entries),set(entries)-seen
 for a,b,replacement in sorted(inserts,reverse=True):s=s[:a]+replacement+s[b:]
 for mode,head,note in [('grid','光柵速度是否預測轉向？','每段移動 5 秒，先算同一隻 72 段的有號速度與平均轉速相關。8 隻平均 r = 0.54，24 次試驗的左右半差全為正。反應方向一致，幅度仍有變化。'),('sweep','單一亮條是否也能驅動轉向？','同一方法下，8 隻的平均 r = 0.68，24 次中 23 次轉速半差為正。光柵與開迴路亮條使用不同個體，只能各自評估追隨與重現性。')]:
  i=s.index('</header>',s.index('id="population-'+mode+'"'))+len('</header>')
  s=s[:i]+f'<div class="pa-overview"><h4>{head}</h4><p>{note}</p></div>'+s[i:]
 # Display the two open-loop assays together in both tab bars.
 for tab in ['daily','population']:
  link=lambda key:re.search('<button [^>]*id="tab-'+tab+'-'+key+'"[^>]*>.*?</button>',s).group(0)
  l,w=link('light'),link('sweep')
  if l+w in s:s=s.replace(l+w,w+l,1)
 quick='<nav id="rig-nav" class="pa-links" aria-label="圖版索引"><a href="#paper-figure1">主圖 Figure 1</a>'+rig_links+'<a href="#inverted-M06">倒立 M06 · 影片</a><a href="#population">跨果蠅分析</a></nav>'
 s=s.replace('</h1></header>','</h1></header>'+quick,1)
 s=s.replace(paper,paper_html(paper),1)
 assert 'id="rig-nav"' in s and 'id="population"' in s
 assert all(mark not in s for mark in ('data-fig="DJ"','data-fig="DK"','data-fig="DL"','#chart-DL','id="explore"','id="fe20-feedback"'))
 assert s.count('class="pa-img"')==113
 s=s.replace('class="gh-feature gh-vectors" id="heading-db"','class="gh-feature" id="heading-db"')
 s=s.replace("const fig=document.getElementById('light-trial-comparison');","const fig=document.getElementById('light-trial-comparison');if(!fig)return;")
 from streamline import simplify
 from curate import refine
 return refine(simplify(s,cache))
if __name__=='__main__':
 source=Path(sys.argv[1])if len(sys.argv)>1 else p.parent/'index.html'
 dest=Path(sys.argv[2])if len(sys.argv)>2 else here/'index.html'
 template=here/'report-base.html.gz'
 if len(sys.argv)==1 and template.exists():
  import gzip
  page=build(gzip.decompress(template.read_bytes()).decode('utf8'))
 else:
  page=build(source.read_text('utf8'))
 dest.write_text(page,'utf8',newline='\n')
 print('complete',len(page),page.count('class="pa-box"'))
