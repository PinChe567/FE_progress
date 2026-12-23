"""Paired dark-bar plots. Body translation angle is the original atan2(dx,dy)."""
from peak_panels import *
from copy import deepcopy
from scale_inputs import axis as metric_axis
from rear_axes import move_x, line as shift_path

def build_direction_data():
 # One grid per metric shared by both groups and phases of the same experiment.
 data={}
 for exp,group in MEMBERS.items():
  rows={}
  for ids in group.values():
   for k in ids:
    with np.load(cache/(k+'_scales.npz')) as q:
     for state in ('on','off'):
      b=q['book_'+state];raw=q['raw_'+state]
      np.testing.assert_allclose(b[0],raw[0],atol=1e-8)
      assert b.shape[1]==raw.shape[1] and b.shape[0]==7 and raw.shape[0]==5
      # Stationary translation is excluded from the body-angle row only.
      assert np.all(np.isfinite(b[3,b[4]>.5]))
      assert np.allclose(b[6,b[5]>1e-6],b[4,b[5]>1e-6]/b[5,b[5]>1e-6])
      assert np.all(~np.isfinite(b[6,b[5]<=1e-6]))
      assert np.max(np.abs((b[1]+b[2]+180)%360-180))<.001
      rows[k,state]=(raw,b)
  for metric,j in [('translation',0),('turn',1),('ratio',2)]:
   n=36 if j==0 else 18
   ye,axis=metric_axis([r[4] if j==0 else b[4+j] for r,b in rows.values()],40)
   lim=np.linspace(-180,180,n+1);mats={}
   for groupname,ids in group.items():
    out=[]
    for kind in ('bar','body'):
     for state in ('on','off'):
      flies=[]
      for k in ids:
       r,b=rows[k,state]
       x=b[3] if kind=='body' else (r[2] if j==0 else b[2])
       y=r[4] if j==0 else b[4+j]
       w=r[0] if j==0 else b[0]
       valid=np.isfinite(x)&np.isfinite(y)&(w>0)
       if kind=='body':valid&=b[4]>.5
       z=np.histogram2d(y[valid],x[valid],bins=(ye,lim),weights=w[valid])[0]
       assert np.isclose(z.sum(),w[valid].sum()) and z.sum()>0
       flies.append(z*100/z.sum())
      vals=np.mean(flies,axis=0)[::-1].copy()
      assert abs(vals.sum()-100)<1e-8
      if groupname=='back' and kind=='bar':vals=np.roll(vals,n//2,axis=1)
      out.append(vals)
    mats[groupname]=np.array(out)
   allv=np.concatenate([z.ravel()for z in mats.values()])
   cuts=np.quantile(allv[allv>0],[0,.25,.5,.75,1])
   assert (np.diff(cuts)>0).all()
   data[exp+'-'+metric]=dict(axis=axis,cuts=cuts.tolist(),front=mats['front'].tolist(),back=mats['back'].tolist())
   print(exp,metric,np.round(cuts,6),axis['upper'],flush=True)
 (stage/'direction_bins.json').write_text(json.dumps(data,allow_nan=False,default=float),'utf8')

def serial(node):
 v=html.tostring(node,encoding='unicode',method='html')
 for key in ('viewBox','clipPath','clipPathUnits','linearGradient','radialGradient','gradientUnits','gradientTransform','preserveAspectRatio','textLength','lengthAdjust','patternUnits'):
  v=re.sub(r'(?<=[< /])'+key.lower()+r'(?=[ >=])',key,v)
 return v

def heatpng(matrix,cuts):
 # Use the same five colour stops, logarithmic top tail and blank zeros as the other heatmaps.
 palette=np.array([[23,71,131],[82,155,209],[255,243,213],[244,148,73],[165,18,49]],float)
 cuts=np.asarray(cuts)
 ar=np.clip(matrix,cuts[0],cuts[-1])
 idx=np.searchsorted(cuts[1:4],ar)
 pos=(ar-cuts[idx])/(cuts[idx+1]-cuts[idx])
 if cuts[4]>4*cuts[3]:
  m=idx==3;pos[m]=np.log(ar[m]/cuts[3])/np.log(cuts[4]/cuts[3])
 rgb=np.rint(palette[idx]*(1-pos[...,None])+palette[idx+1]*pos[...,None]).astype('uint8')
 rgb[matrix==0]=255
 buf=io.BytesIO();Image.fromarray(rgb).save(buf,format='PNG')
 return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()

def draw_set(box,record,side,code):
 cuts=record['cuts'];axis=record['axis']
 logtail=cuts[4]>4*cuts[3]
 n=4
 box.set('data-panels','4');box.set('style','--nc:2;--nr:2;--total:4')
 base=box[0]
 for child in list(box)[:-2]:box.remove(child)
 key=box.xpath('.//div[@class="heat-key"]')[0];keyid=key.get('id')
 for att,val in {'min':cuts[0],'max':cuts[-1],'median':cuts[2],'mid':cuts[2],'stops':','.join(map(str,cuts)),'upper':axis['upper'],'transform':'log1p'if axis['scale']else 'linear','transition':axis['scale'],'upper-color':'log' if logtail else 'linear'}.items():key.set('data-'+att,str(val))
 tickel=key.xpath('.//div[contains(@class,"heat-ticks")]')[0]
 assert len(tickel)==5
 for t,k in zip(tickel,cuts):t.text=f'{k:.3g}'
 key.xpath('.//div[@class="heat-ramp"]')[0].set('title','色階刻度　'+' / '.join(f'{c:.4g}' for c in cuts))
 notes=box.xpath('.//div[@class="heat-key-notes"]/span[1]')[0]
 notes.text='藍＝低　紅＝高　米白＝非零中位數'+('　橘至紅採對數' if logtail else '')
 for i,M in enumerate(record[side]):
  body=i>=2;rear=side=='back'and not body
  title=('② 身體平移方向' if body else '① 暗條相對方位')+' · '+('OFF 全暗' if i%2 else 'ON 顯示條紋')
  xlabel='身體平移方向（°）' if body else '暗條相對方位（°）'
  mat=np.array(M)
  panel=deepcopy(base)
  panel.set('data-observed-min',str(mat.min()));panel.set('data-observed-max',str(mat.max()))
  panel.set('data-coordinate','translation'if body else 'bar')
  panel.set('data-phase','off' if i%2 else 'on')
  panel.xpath('.//h6/span')[0].text=title
  svg=panel.xpath('./svg')[0];yl=svg.get('data-ylabel')
  alt=title+'。X 軸為'+xlabel+'，Y 軸為'+yl+'。顏色表示各隻有效時間佔比的平均（%）。'
  svg.set('aria-label',alt);svg.set('data-xlabel',xlabel);svg.set('aria-describedby',keyid)
  svg.set('data-bearing-center','180' if rear else '0');svg.set('data-xy',code)
  svg.xpath('./title')[0].text=alt
  svg.xpath('.//text[@data-axis="x"]')[0].text=xlabel
  # The heat data have already been rotated, so remove any older visual translations.
  img=deepcopy(svg.xpath('.//image')[0]);img.set('href',heatpng(mat,cuts))
  for elem in list(svg):
   if elem.tag in ('defs','image') or elem.get('clip-path'):svg.remove(elem)
  svg.insert(1,img)
  xs=svg.xpath('./text[@text-anchor="middle"]')
  ys=svg.xpath('./text[@text-anchor="end"]')
  assert len(xs)==5 and len(ys)==5,(len(xs),len(ys))
  for el,x in zip(xs,['0','90','180','−90','0'] if rear else ['−180','−90','0','90','180']):el.text=x
  for el,(_,y) in zip(ys,axis['ticks']):el.text=y
  box.insert(i,panel)

def align_body(svg):
 if svg.get('data-bearing-center')!='180':return
 ticks=[t for t in svg.xpath('./text[@text-anchor="middle"]') if t.text in ['0','90','180','−90']]
 assert [z.text for z in ticks]==['0','90','180','−90','0'],[z.text for z in ticks]
 for el,val in zip(ticks,['−180','−90','0','90','180']):el.text=val
 if svg.get('class')=='matrix-plot':
  img=deepcopy(svg.xpath('.//image')[0])
  for elem in list(svg):
   if elem.tag in ('defs','image') or elem.get('clip-path'):svg.remove(elem)
  svg.insert(1,img)
 else:
  # Half-turn display translation is its own inverse for bins centred at 10,30,... .
  for el in svg.xpath('.//g[@class="read-series"]//path'):
   val=el.get('d')
   if val:
    d=re.sub(r'<path d="([^"]+)"',shift_path,'<path d="'+val+'"')
    el.set('d',d[9:-1])
  for el in svg.xpath('.//g[@class="read-series"]//circle[@cx]'):
   el.set('cx',move_x(el.get('cx')))
 svg.set('data-bearing-center','0')

def shrink_directions(m):
 chunk=m[0]
 if '虛擬航向 · ' not in chunk or '身體移動方向 · ' not in chunk:return chunk
 fig=html.fromstring(chunk)
 for h in list(fig.xpath('.//h6/span[1]')):
  title=h.text or ''
  if not any(title.startswith(l)for l in ('虛擬航向 · ','條的方位 · ','身體移動方向 · ')):continue
  panel=h.getparent().getparent();container=panel.getparent()
  if title.startswith('虛擬航向 · '):
   container.remove(panel)
   if 'heat-set' in container.get('class',''):
    container.set('data-panels','4');container.set('style','--nc:2;--nr:2;--total:4')
   continue
  if title.startswith('身體移動方向 · '):
   align_body(panel.xpath('./svg')[0])
   h.text=title.replace('身體移動方向','② 身體平移方向')
  else:h.text=title.replace('條的方位','① 暗條相對方位')
 return serial(fig).replace('身體座標下的移動方向（°）','身體平移方向（°）')

def change_directions(s):
 data=json.loads((stage/'direction_bins.json').read_text('utf8'))
 start=s.index('<section id="population"')
 tail=s.index('<section id="paper-figure1"')
 main=s[start:tail]
 for experiment,marker,keys in [('dark','BL＋BM＋BQ＋BR',['BM','BQ','BR']),('random','CM＋CN＋CR＋CS',['CN','CR','CS'])]:
  i=main.rindex('<section ',0,main.index('data-fig="'+marker+'"'))
  j=main.index('</section>',i)+len('</section>')
  part=main[i:j]
  bl=part[:part.index('</h4>')+5]
  guide='<div class="dir-guide"><div><b>① 暗條相對方位</b>以果蠅正前方為 0°。條紋進入後方時為 ±180°。OFF 沿用虛擬條紋座標。前方組以 0° 置中，後方組以 180° 置中。</div><div><b>② 身體平移方向</b>只由左右、前後位移計算。0° 向前，±90° 側移，180° 後退。兩組都以向前為中心，僅納入平移速率 &gt; 0.5 mm/s 的時點。</div></div>'
  guide+=note(f'{keys[0]} 沿用平滑後的暗條方位及平移速率，每格 10°。{keys[1]}、{keys[2]} 每格 20°，用逐幀角速率與平移／轉向比。三圖的身體平移方向均由當幀位移計算。各列分別換算為有效時間百分比，再逐隻等權平均。')
  guide+=note('角速率取旋轉快慢的絕對值，沒有區分左右轉。平移／轉向比是每轉 1° 移動幾 mm，角速率 ≤ 0.000001°/s 時不計。每項指標跨兩組、兩階段及兩列共用刻度。')
  part=bl+guide+part[part.index('<div class="duo-columns">'):]
  node=html.fromstring(part)
  figs=node.xpath('./div[@class="duo-columns"]/div/figure')
  assert len(figs)==2
  for fig,side in zip(figs,['front','back']):
   sets=fig.xpath('.//div[@data-panels]')
   labels=fig.xpath('./div[@class="rv-sub"]')
   assert len(sets)==len(labels)==4
   for pos,(code,metric,ylabel) in enumerate(zip(keys,['translation','turn','ratio'],['平移速率（mm/s）','角速率（°/s）','每度轉向的移動距離（mm/°）']),1):
    labels[pos].text=code+'　兩種方向 × '+ylabel
    draw_set(sets[pos],data[experiment+'-'+metric],side,code)
  main=main[:i]+serial(node)+main[j:]
 # Apply the same selection to the individual charts and BX/CY. Leave unrelated analyses intact.
 main=re.sub(r'<figure\b[^>]*>.*?</figure>',shrink_directions,main,flags=re.S)
 pre=re.sub(r'<figure\b[^>]*>.*?</figure>',shrink_directions,s[:start],flags=re.S)
 pre=pre.replace('.dir-guide{display:grid;grid-template-columns:repeat(3,','.dir-guide{display:grid;grid-template-columns:repeat(2,')
 assert '虛擬航向 · ' not in main and '③ 步行方向' not in main
 return pre+main+s[tail:]
