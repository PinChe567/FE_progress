from peak_panels import *
from median_heatmaps import rebuild_light,light_rows
def bar_histograms():
 from quality import traj
 from report_paths import subject
 results={}
 for pair in MEMBERS.values():
  for keys in pair.values():
   for k in keys:
    lines=[]
    for file in sorted(subject(k).glob('*_trial_??.csv')):
     d=traj.load(file);q=traj.state(d,1,False,0.)
     t,ang=q['t'],q['bar_raw'];a=d.time_s[d.state==1].iloc[0]
     w=traj.clip_weights(t,q['dt'],a,a+20)
     clock=a+(np.arange(400)+.5)/20
     right=np.searchsorted(t,clock).clip(1,len(t)-1);left=right-1
     use=(t[left]<=clock)&(clock<=t[right])&(q['seg'][left]==q['seg'][right])
     l,r=left[use],right[use]
     sub=traj.wrap(ang[l]+(clock[use]-t[l])/(t[r]-t[l])*traj.wrap(ang[r]-ang[l]))
     def hist(v,weights=None):
      counts=np.histogram(v,bins=np.arange(-180,181,5),weights=weights)[0]
      return 100*counts/counts.sum()
     lines.append([hist(ang,w),hist(sub)])
    assert len(lines)==10
    results[k]=np.mean(lines,axis=0).tolist()
    print(k,'processed',flush=True)
 (stage/'angles.json').write_text(json.dumps(results),'utf8')

def sector_panel(name,frag,measure):
 code='BF' if name=='dark' else 'CF'
 result=[];to_plot=[];allvals=[]
 for side,ids in MEMBERS[name].items():
  back=side=='back';hh=np.array([measure[k]for k in ids])
  np.testing.assert_allclose(hh.sum(2),100)
  a=np.arange(-177.5,180,5);rel=180-abs(a)if back else abs(a)
  widths=[45 if back else 30,10];arr=[]
  for i,wd in enumerate(widths):
   inside=hh[:,i][:,rel<wd].sum(1);outside=hh[:,i][:,rel>=wd].sum(1)
   v=np.c_[inside/(2*wd),outside/(360-2*wd)]
   np.testing.assert_allclose(v@np.array([2*wd,360-2*wd]),100,rtol=1e-10)
   arr.append(v);allvals.extend(v.flatten())
  ps=holm([pv(u[:,0]-u[:,1]) for u in arr])
  to_plot.append((side,ids,widths,arr,ps))
  print(code,side,'per degree',np.round(np.mean(arr,axis=1),4),ps)
 lim=np.ceil(11*max(allvals))/10
 for side,ids,widths,arr,ps in to_plot:
  base='後方' if side=='back' else '前方';pics=[]
  for j,(A,wd,p0) in enumerate(zip(arr,widths,ps)):
   method=['時間加權','20 Hz'][j]
   v=Plot((-.43,1.43),(0,lim),'相對目標區的位置與角寬','每度停留時間比例（%/°）',list(enumerate([f'區內（{2*wd}°）',f'區外（{360-2*wd}°）'])),W=319,H=274,top=39,left=59,bt=54,right=13)
   xx=np.array([0,1]);mu=avg(A);err=se(A)
   for i,m in enumerate(mu):
    v.g+=box(v.X(i)-30,v.Y(m),60,v.Y(0)-v.Y(m),[sea,rust][i],f'{m:.4f}%/°',.25)
   v.bg+=ln(v.l,v.Y(100/360),v.r,v.Y(100/360),ink,1,'4 3',.85)
   for i,vals in enumerate(A):
    v.line(xx,vals,'#66827b',1.1,.55,ids[i]);v.dots(xx,vals,'#58787c',3,ids[i],.83)
   v.dots(xx,mu,sea,4,'平均');v.err(xx,mu,err);v.bracket(0,1,p0)
   pics.append(v.draw(f'{method} · {base} ±{wd}°',f'區內 {mu[0]:.3f}　區外 {mu[1]:.3f} %/°<br>Holm p = {p0:.4f}'))
  result.append(row(pics))
 prefix=frag[:frag.index('<div class="duo-columns">')]
 cols=frag.split('<div class="duo-columns">')[1].split('</figure>')
 assert len(cols)==3
 rebuilt=prefix.replace('與區內外佔時','與每度佔時比例')+'<div class="duo-columns">'
 for i in range(2):
  rebuilt+=cols[i].split('<div class="rv-row ')[0]+result[i]+'</figure>'
 return rebuilt+'</div></div>'+note('ON 首 20 秒，沿用上圖底色範圍。區內、區外各自的總佔時百分比除以各區角寬。若均勻分布，兩區皆為 100% ÷ 360° ≈ 0.278%/°（虛線）。每條細線一隻，長條為平均 ± SEM，每組兩種取樣法做 Holm 校正。')+'</section>'
from bar_directions import change_directions,build_direction_data

def update_heatmaps(s):
 old={'pos':['#f8faf9','#d1e9e4','#70b9b2','#267f82','#194e67'],'div':['#21579a','#78b1d7','#f8f8f4','#e79158','#a33924']}
 tables={k:(LinearSegmentedColormap.from_list(k,x)(np.linspace(0,1,256))[:,:3]*255).astype('uint8') for k,x in old.items()}
 for tag,mode in [('V','pos'),('AD–AH','pos'),('BC','div'),('CC','div')]:
  if tag=='AD–AH':i=s.index('id="rv-ad-ah"')
  else:i=s.index('data-fig="'+tag+'"',s.index('<section id="rv-yg-A"'))
  j=s.index('</section>',i); part=s[i:j]
  if 'data-heat-palette="blue-red"' in part:continue
  lut=tables[mode];target=luts[mode]
  # Keep missing-value swatches, text and boundaries distinct.
  mapping={'#'+bytes(src).hex():'#'+bytes(dst).hex()for src,dst in zip(lut,target)}
  def patchrect(m):
   rect,txt=m[1],m[2]or ''
   fill=re.search(r'fill="(#[a-f0-9]{6})"',rect)
   if not fill or fill[1] not in mapping:return m[0]
   key=mapping[fill[1]];rect=rect.replace(fill[1],key)
   if txt and '<title>' in rect:
    rgb=np.array(list(bytes.fromhex(key[1:])))
    txt=re.sub('fill="[^"]+"','fill="'+contrast(rgb)+'"',txt)
   return rect+txt
  def patchimage(m):
   img=Image.open(io.BytesIO(base64.b64decode(m[1])))
   ar=np.array(img)
   assert ar.shape[-1]==3
   out=ar.copy()
   for col in np.unique(ar.reshape(-1,3),axis=0):
    if (col==[225,229,230]).all():continue
    ix=np.flatnonzero((lut==col).all(axis=1))
    assert len(ix)>0,(col,tag)
    out[(ar==col).all(axis=-1)]=target[ix[0]]
   buf=io.BytesIO();Image.fromarray(out).save(buf,format='PNG')
   return 'href="data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()+'"'
  def patchsvg(m):
   frag=m[0]
   if ('data:image/png;' not in frag and frag.count('<rect ')<35):return frag
   frag=re.sub(r'(<rect [^>]*>(?:<title>[^<]*</title>)?</rect>)(<text [^>]*>[^<]*</text>)?',patchrect,frag)
   frag=re.sub(r'href="data:image/png;base64,([^"]+)"',patchimage,frag)
   return frag.replace('<svg ','<svg data-heat-palette="blue-red" ',1)
  part=re.sub('<svg class="rv-svg".*?</svg>',patchsvg,part,flags=re.S)
  print(tag,'colour',part.count('data-heat-palette'),part.count('data:image/png'))
  assert part.count('data-heat-palette')>0
  part=part.replace('顏色越深代表方向越集中','藍色代表集中度低，紅色代表集中度高')
  s=s[:i]+part+s[j:]
 return s

def adjust_daily(s):
 from sweep_report import heading_for_test,curve
 full={k0['id']:k0 for n in ('yg','sw')for k0 in json.loads((stage/(n+'_stats.json')).read_text('utf8'))['flies']}
 # The per-test tab also includes I01. Its data do not enter the cohort.
 a='I01'
 blocks=[dict(np.load(cache/f'{a}-{j}.npz')) for j in [1,2,3]]
 seg=np.vstack([gr.epochs(z,i)for i,z in enumerate(blocks,1)])
 trial=[]
 for j,z in enumerate(blocks,1):
  d=seg[seg[:,0]==j]
  trial.append(dict(epoch=gr.coefficients(d[:,2],d[:,4]),r2=gr.fit(*z['frame'][:2])['r2']))
 full['I01']=dict(segments=seg,base=json.loads((stage/'walking.json').read_text())['I01']['walking'],pair=[dict(trials=trial)])
 for k in ['I04','I01']+ids0['sw']:
  ly=(k=='I04');a=s.index('id="daily-'+('grid' if ly else 'sweep')+'-'+k+'"')
  start=s.index('<figure',a);end=s.index('</figure>',start)+9
  fl=full[k]
  panel=heading_for_test(fl,'光柵' if ly else '亮條').replace('共用基線','刺激靜止時的前進主峰').replace('靜止 °/s','靜止均值 °/s')
  if not ly:
   end=s.index('</figure>',end)+9
   panel+=curve(fl)
  s=s[:start]+panel+s[end:]
 s=s.replace('>每段 5 秒<','>逐段平均（5 秒一點）<').replace('>全部移動幀<','>逐幀取樣<').replace('>高速轉向幀<','>高速轉向前 5%<')
 s=s.replace('藍＝低　米白＝中位數　紅＝高。OI 大於零表示順向。','藍＝低　米白＝中位數　紅＝高。此圖每次 trial 合併全部 24 段的原始轉角。H 圖則只用 ±36°/s，扣除靜止主峰後分早晚計算。')
 return s

def redraw_s5():
 import pymupdf
 from supplementary import mpl,plt
 import importlib.util
 spec=importlib.util.spec_from_file_location('s5_mode',here/'sweep_supplement.py')
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);draw=module.draw
 flies=json.loads((stage/'sw_stats.json').read_text('utf8'))['flies']
 fig=draw(flies,use_peak=True)
 with mpl.rc_context({'svg.fonttype':'path','svg.hashsalt':'mode20'}):
  fig.savefig(stage/'supp5.svg',format='svg',metadata={'Date':None})
 pdf=io.BytesIO()
 fig.savefig(pdf,format='pdf',metadata={'CreationDate':None,'ModDate':None})
 plt.close(fig)
 base=p.parent/'supplementary.pdf'
 with pymupdf.open(base)as doc, pymupdf.open(stream=pdf.getvalue(),filetype='pdf')as add:
  assert len(doc)==5 and len(add)==1
  toc=doc.get_toc()
  doc.delete_page(4);doc.insert_pdf(add)
  doc.set_toc(toc)
  (stage/'supplementary.pdf').write_bytes(doc.tobytes(garbage=3,deflate=True))
 with pymupdf.open(stage/'supplementary.pdf')as doc:
  assert len(doc)==5
  print(doc[4].get_text()[-530:])
  doc[4].get_pixmap(matrix=pymupdf.Matrix(1.55,1.55)).save(str(stage/'supp5.png'))

def apply_changes(s):
 Plot.number=0
 import importlib.util
 spec=importlib.util.spec_from_file_location('heading_new',here/'heading_vectors.py')
 hdmod=importlib.util.module_from_spec(spec);spec.loader.exec_module(hdmod)
 data=json.loads((cache/'heading23'/'data.json').read_text('utf8'))
 s=hdmod.embed(s,data)
 assert 'data-fig="DE"' not in s
 for name in ('yg','sw'):
  i=s.index('<section id="rv-'+name+'-A"')
  j=s.index('<details id="rv-'+name+'-S"',i)
  s=s[:i]+motion(name).replace('<p hidden></p>','')+s[j:]
 print('updated motion sections',flush=True)
 s=adjust_daily(s)
 s=light_rows(s,stage/'light_heatmaps.npz')
 s=update_heatmaps(s)
 results=json.loads((stage/'angles.json').read_text('utf8'))
 for name,tag in [('dark','BF'),('random','CF')]:
  i=s.rindex('<section ',0,s.index('data-fig="'+tag+'"'));j=s.index('</section>',i)+10
  s=s[:i]+sector_panel(name,s[i:j],results)+s[j:]
 s=change_directions(s)
 s=s.replace('扣除靜止主峰後分早晚計算','扣除刺激靜止、果蠅前進時的主峰後分早晚計算')
 if 'id="direction-legend-css"' not in s:
  s=s.replace('</head>','''<style id="direction-legend-css">
  .dir-guide{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;margin:.8rem auto 1rem;font-size:.9rem;line-height:1.65;text-align:left;color:#3c5553}
  .dir-guide div{padding:.65rem 1rem;border-left:3px solid #80b6ac;background:#f1f7f5}
  .dir-guide b{display:block;color:#155e58;font-size:.95rem;margin-bottom:.2rem}
  #population [id$="-J"] .rv-table,#population [id$="-J"] .rv-raw{margin:.7rem auto}
  #population [id$="-H"] .rv-raw,#population [id$="-J"] .rv-raw{font-size:.89rem;color:#2b5750;line-height:1.7}
  #population [id$="-H"] .rv-raw summary,#population [id$="-J"] .rv-raw summary{cursor:pointer;text-align:center}
  @media(max-width:780px){.dir-guide{grid-template-columns:1fr;gap:.35rem}}
  </style></head>''')
 i=s.index('id="supp-s5"')
 i=s.index('src="data:image/svg+xml;base64,',i)+len('src="data:image/svg+xml;base64,')
 j=s.index('"',i)
 s=s[:i]+base64.b64encode((stage/'supp5.svg').read_bytes()).decode()+s[j:]
 a=list(re.finditer('href="data:application/pdf;base64,',s))
 assert len(a)==2
 i=a[1].end();j=s.index('"',i)
 s=s[:i]+base64.b64encode((stage/'supplementary.pdf').read_bytes()).decode()+s[j:]
 for word in ['移動幀','5 s 等權','初始暗條角度能否預測轉向','靜止期平均轉速校正','三種方向 ×','只檢驗各占一半']:
  assert word not in s,word
 return s
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description='Redraw the 12/23 report from the trial data and the existing curated report.')
 parser.add_argument('--render-only',action='store_true')
 parser.add_argument('--input',type=Path,default=p.parent/'index.html')
 parser.add_argument('--output',type=Path,default=stage/'index.html')
 args=parser.parse_args()
 if not args.render_only:
  walking_check()
  for name in ids0:peak_data(name)
  rebuild_light(stage/'light_heatmaps.npz')
  build_direction_data()
  bar_histograms()
  redraw_s5()
 page=apply_changes(args.input.read_text('utf8'))
 args.output.write_text(page,'utf8',newline='\n')
 print('rendered',args.output,len(page))
