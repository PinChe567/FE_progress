"""Restore the rig plates from the recorded inputs and original vector drawings."""
from paper import *
import gzip,base64,re,io
from pathlib import Path
import pymupdf as fitz
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib import _path
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Circle
from PIL import Image
CAD=p.parents[1]/'CAD'
TEAL='#11766f';NAVY='#295a84';RUST='#b74718';EDGE='#303d40'
@lru_cache(None)
def assets():
 s=gzip.decompress((here/'report-base.html.gz').read_bytes()).decode('utf-8')
 src=s[s.index('id="paper-figure1"'):];src=src[:src.index('</main>')]
 raw=[base64.b64decode(t).decode('utf8').replace('\r\n','\n')for t in re.findall(r'<img src="data:image/svg\+xml;base64,([^"]+)"',src)]
 assert len(raw)==6
 return raw
def camera():
 data=re.search('<image xlink:href="data:image/png;base64,([^"]+)"',assets()[0])[1]
 return np.asarray(Image.open(io.BytesIO(base64.b64decode(data))).convert('RGB'))
def baseimage(a):
 a.imshow(camera())
 a.annotate('Fly',xy=(253,197),xytext=(22,62),fontsize=6.6,color='white',arrowprops=dict(arrowstyle='-',color='white',lw=.72))
 a.set_axis_off()
def dims(a,xy,end,t,dy=0):
 a.annotate('',end,xy,arrowprops=dict(arrowstyle='<->',color=EDGE,lw=.6,shrinkA=0,shrinkB=0,mutation_scale=5.5))
 a.text((xy[0]+end[0])/2,(xy[1]+end[1])/2+dy,t,ha='center',va='bottom',fontsize=6.7)
def ring(a,x,y,r,k,c,edge=EDGE,z=1):
 a.add_patch(Ellipse((x,y),2*r,2*r*k,fc=c,ec=edge,lw=.48,zorder=z))
def iso(a,exploded=False):
 # Orthogonal projection of the legacy square holder; plates separate only for the exploded view.
 a.set_aspect('equal');a.axis('off');a.set_xlim(-41,41);a.set_ylim((-48,48) if exploded else (-30,30))
 def xy(x,y,h):return (.75*x-.66144*y,.409*x+.464*y+.786*h)
 for side in (-1,1):
  z0=side*(14 if exploded else 2.5)-2.5
  for j in range(2):
   c=[[-24.75,-24.75],[24.75,-24.75],[-24.75,24.75]]
   l,h=c[0],c[j+1]
   a.add_patch(Polygon([xy(*o,z)for o,z in [(l,z0),(h,z0),(h,z0+5),(l,z0+5)]],fc=['#c8d5d8','#a8bdc3'][j],ec=EDGE,lw=.5,zorder=8+side*5))
  h=z0+5
  a.add_patch(Polygon([xy(i,j,h)for i,j in [(-24.75,-24.75),(24.75,-24.75),(24.75,24.75),(-24.75,24.75)]],fc='#e7edef',ec=EDGE,lw=.55,zorder=9+side*5))
  for i in [-20,20]:
   for j in [-20,20]:ring(a,*xy(i,j,h),1.5,.619,'#5c7176',z=10+side*5)
  if side==1:
   ring(a,*xy(0,0,h),10.1,.619,'#c7d2d5',z=16)
   ring(a,*xy(0,0,h-.8),7.7,.619,'#f5f7f7',z=17)
   ring(a,*xy(0,0,h-1.4),3.6,.68,'#ffffff'if exploded else TEAL,z=18)
  else:ring(a,*xy(0,0,h),3.75,.62,'#7d9094',z=5)
 if exploded:
  a.add_patch(Circle((0,0),3.5,fc=TEAL,ec=EDGE,lw=.6,zorder=21))
  for i in [-1,1]:
   for j in [-1,1]:
    a.plot(*zip(xy(20*i,20*j,-11.5),xy(20*i,20*j,16.5)),c='#839396',lw=.52,ls=(0,(3,3)),zorder=20)
  for tx,ty,u,v,t in [(25,39,16,20,'Upper plate'),(31,0,3.6,0,'Ø7 mm'),(-25,-38,-16,-21,'Lower plate')]:
   a.annotate(t,(u,v),(tx,ty),fontsize=6.7,ha='center',va='center',arrowprops=dict(arrowstyle='-',lw=.55,color=EDGE),zorder=23)
 else:
  a.plot([-33,-23],[-22,-22],lw=1.4,color=EDGE,zorder=20)
  a.text(-28,-24,'10 mm',fontsize=6.2,ha='center',va='top')
def pipeline(a):
 a.set_xlim(0,240);a.set_ylim(139,0);a.axis('off')
 def link(x,y,X,Y,c=EDGE):
  a.annotate('',(X,Y),(x,y),arrowprops=dict(arrowstyle='-|>',shrinkA=0,shrinkB=0,lw=.7,color=c,mutation_scale=7))
 def box(x,y,tx,sub,col,bg):
  a.add_patch(FancyBboxPatch((x,y),97,28,boxstyle='round,pad=0,rounding_size=3',facecolor=bg,edgecolor=col,lw=.65))
  a.text(x+48.5,y+10,tx,fontsize=6.65,color=col,ha='center',va='center',weight='bold')
  a.text(x+48.5,y+21,sub,fontsize=6.25,ha='center',va='center')
 box(4,4,'Camera','T1   Frame ready',TEAL,'#eef7f5')
 box(136,4,'Optical flow','T2   Five regions',TEAL,'#eef7f5')
 box(136,55,'Python client','T3–T4   Update bar',NAVY,'#f0f5fa')
 box(4,55,'Arduino','T5   Serial write',RUST,'#fcf2eb')
 box(4,106,'MAX7219','120 × 32 LEDs',RUST,'#fcf2eb')
 box(136,106,'Host','T6   Last K received',NAVY,'#f0f5fa')
 link(101,18,135,18);link(184,32,184,54);link(136,69,102,69);link(52,83,52,105)
 a.plot([89,116,116],[83,94,120],lw=.76,color=RUST);link(116,120,135,120,RUST)
 a.text(121,91,'ACK',ha='left',va='bottom',fontsize=6.3,color=RUST)
 a.text(178,45,'Yaw',fontsize=6.4,ha='right',va='center',color=TEAL)
def timingdata():
 data=read(cache/'timing.json');t=sum(data['sessions'].values(),[])
 assert len(t)==140 and len(data['sessions'])==14
 assert sum(g['N']for g in t)==90272
 return t
def hardware_row(f):
 for t,x in zip('abc',[6,235,484]):mark(f,t,x,13)
 note(f,119,14,'Ball holder and camera view',7.4,ha='center')
 iso(ax(f,9,27,126,101,True));baseimage(ax(f,133,39,90,69,True))
 note(f,70,134,'Assembly CAD',6.65,ha='center')
 note(f,178,134,'Ball texture',6.65,ha='center')
 note(f,362,14,'Visual feedback and acknowledgement',7.35,ha='center')
 pipeline(ax(f,246,24,225,126,True))
 a=ax(f,533,30,173,99)
 t=timingdata();z=np.array([g['cdf']for g in t])
 zmid=np.median(z,axis=0);q=np.percentile(z,[25,75],axis=0)
 pct=np.arange(101);a.fill_betweenx(pct,*q,color=TEAL,alpha=.16,lw=0);a.plot(zmid,pct,c=TEAL,lw=1.3)
 a.set_xlim(0,45);a.set_ylim(0,104);a.set_xticks([0,10,20,30,40]);a.set_yticks([0,25,50,75,100])
 for idx in [50,95]:
  w=zmid[idx];a.plot([0,w,w],[idx,idx,0],lw=.6,ls=(0,(2,2)),color=CTRL)
  a.scatter(w,idx,c=RUST,s=10,zorder=5)
  a.text(w+1.1,idx-4.5,f'{w:.2f} ms',fontsize=6.35,color=RUST,ha='left',va='top')
 lab(a,'Frame to acknowledgement (ms)','Update percentile (%)','Subsequent updates')
def partview(f):
 import trimesh
 file=CAD/'holder'/'Final Holder.stl'
 m=trimesh.load_mesh(file)
 comps=sorted(m.split(only_watertight=False),key=lambda item:item.centroid[0])
 assert len(comps)==2
 for obj in comps:
  np.testing.assert_allclose(obj.extents,[49.5,49.5,2.38],atol=.002)
  obj.apply_translation([-obj.bounds[:,0].mean(),-obj.bounds[:,1].mean(),0])
 a=ax(f,26,53,230,211,True);a.set_aspect('equal')
 a.set_xlim(-33,33);a.set_ylim(-32,29)
 top=comps[0].section(plane_normal=[0,0,1],plane_origin=[0,0,2.379]).discrete
 for j,cont in enumerate(sorted(top,key=lambda z:-np.ptp(z[:,0]))):
  a.add_patch(Polygon(cont[:,:2],ec=EDGE,lw=.67,fc='white'if j else '#e3ebef'))
 a.plot([-28,28],[0,0],ls=(0,(5,2,1,2)),color='#1a526b',lw=.7)
 for xx in [-29.5,29.5]:a.text(xx,0,'A',ha='center',va='center',fontsize=7,weight='bold',color=NAVY)
 for xx in [-24.75,24.75]:a.plot([xx,xx],[-24.75,-31],lw=.48,c=EDGE)
 dims(a,(-24.75,-29),(24.75,-29),'49.5 mm',.4)
 a.annotate('4 × Ø3.2 mm',(20,20),(7,27),ha='center',fontsize=6.6,arrowprops=dict(arrowstyle='-',lw=.6))
 a=ax(f,301,67,382,127,True);a.set_aspect('equal');a.set_xlim(-10.9,10.9);a.set_ylim(-3.45,3.45)
 for j,obj in enumerate(comps):
  for points in obj.section(plane_normal=[0,1,0],plane_origin=[0,0,0]).discrete:
   coords=points[:,[0,2]].copy();coords[:,1]-=2.38*j
   a.add_patch(Polygon(coords,ec=EDGE,fc=('#e2ebef' if not j else '#c0d3da'),lw=.74))
 a.axvline(0,ls=(0,(5,2,1,2)),lw=.56,c=EDGE)
 a.annotate('',(9.5,2.38),(9.5,0),arrowprops=dict(arrowstyle='<->',shrinkA=0,shrinkB=0,lw=.55,mutation_scale=6))
 a.text(9.1,1.15,'2.38 mm',fontsize=6.8,va='center',ha='right')
 a.text(0,0,'Ball seat',fontsize=7.1,color=TEAL,ha='center',va='center',bbox=dict(facecolor='white',pad=.6,edgecolor='none'))
 a.plot([-9.9,-7.9],[-2.93,-2.93],lw=1.5,c=EDGE);a.text(-7.6,-2.93,'2 mm',fontsize=6.6,va='center')
 note(f,490,208,'Central cross-section A–A',7.2,ha='center')
 note(f,490,229,'Two opposing plates   /   4.76 mm total plate thickness',7,ha='center',c=NAVY)
def holderpage():
 f=plate(701)
 for tag,x,y in [('a',7,20),('b',272,20),('c',7,288),('d',254,288),('e',497,288),('f',7,528),('g',362,528)]:mark(f,tag,x,y)
 for x,y,t in [(127,20,'Holder plate, top view'),(486,20,'Mating plates, section view'),(122,288,'Reference assembly'),(360,288,'Reference socket'),(607,288,'Ball camera'),(179,528,'Image acquisition and scaling'),(537,528,'LED arena, unwrapped')]:
  note(f,x,y,t,7.7,ha='center',weight='bold')
 partview(f)
 iso(ax(f,19,304,210,193,True),True)
 a=ax(f,249,316,232,160,True);a.set_aspect('equal');a.set_xlim(-11,11);a.set_ylim(-7.4,7.4)
 for side in [-1,1]:
  for top in [-1,1]:
   t=np.linspace(0,2.6,72)
   xy=np.vstack([np.c_[np.sqrt(3.75**2-t**2),t],[[7.7,2.6],[10.1,5],[11.5,5],[11.5,0]]])
   a.add_patch(Polygon(xy*[side,top],fc='#e6ecef'if top>0 else '#bfd0d8',ec=EDGE,lw=.66))
 a.add_patch(Circle((0,0),3.5,fc=TEAL,ec='#054744',lw=.68))
 a.annotate('Ø7 mm ball',(0,2.8),(-1.2,6.05),ha='center',fontsize=7,arrowprops=dict(arrowstyle='-',lw=.65))
 a.annotate('Ø7.5 mm seat',(3.48,-1.35),(.1,-6.8),ha='center',fontsize=7,arrowprops=dict(arrowstyle='-',lw=.65))
 baseimage(ax(f,510,324,190,142,True))
 note(f,251,501,'Ball_Platform.stl   /   nominal dimensions',6.7,ha='center',c=NAVY)
 note(f,605,485,'Example recording',6.8,ha='center')
 a=ax(f,13,546,330,148,True);a.set_xlim(0,330);a.set_ylim(148,0);a.set_aspect('equal')
 a.add_patch(Rectangle((12,5),126,126,ec=EDGE,fc='#f3f6f7',lw=.55))
 a.add_patch(Circle((75,68),.5*286.5*126/400,fc='#e4f4f0',ec=TEAL,lw=.95))
 for ix,iy in [(0,0),(-1,0),(1,0),(0,-1),(0,1)]:
  a.add_patch(Rectangle((75+ix*22.05-6.3,68+iy*22.05-6.3),12.6,12.6,ec=NAVY,fc='white',lw=.75))
 for y,t in [(18,'PTFE holder'),(38,'400 × 400 px crop'),(58,'286.5 px ball diameter'),(78,'8 mm tracking setting'),(98,'27.9 µm per pixel'),(122,'14 flies, 140 trials')]:
  a.text(149,y,t,fontsize=7.3,color=TEAL if y==18 else BLACK)
 a=ax(f,379,548,326,132,True);a.set_xlim(0,326);a.set_ylim(132,0)
 for i in range(15):
  for j in range(4):
   a.add_patch(Rectangle((9+20.5*i,29+j*18.1),20.5,18.1,ec=EDGE,lw=.4,fc=TEAL if i==7 else '#dae5e8'))
 for x0,t in [(11,'−135°'),(162,'0°'),(306,'+135°')]:a.text(x0,21,t,fontsize=6.75,ha='center')
 a.text(162,118,'15 boards × 4 drivers   /   120 × 32 active pixels',fontsize=7.1,ha='center')
 f.savefig(here/'S1.pdf');f.savefig(here/'S1.png',dpi=280);f.savefig(here/'preview_S1.png',dpi=128);plt.close(f)


def startplate(height,n,title):
 f=plate(height)
 note(f,9,12,'Supplementary Fig. S'+str(n),8,TEAL,'bold')
 note(f,716,12,title,8,BLACK,'bold','right')
 f.add_artist(plt.Line2D([.012,.987],[1-24/f.H]*2,color='#aabeba',transform=f.transFigure,lw=.52))
 return f
def done(f,j):
 f.savefig(here/f'S{j}.pdf');f.savefig(here/f'S{j}.png',dpi=275);f.savefig(here/f'preview_S{j}.png',dpi=130);plt.close(f)
def timingpage():
 f=startplate(794,3,'Timing of visual feedback')
 td=read(cache/'timing.json')['sessions'];assay=read(cache/'assay_timing.json');qc=read(cache/'qc21.json');h=read(p/'historical_timing.json')
 rng=np.random.default_rng(484)
 def points(a,x,vals,cc,width=.19,num=False):
  a.scatter(x+rng.uniform(-width,width,len(vals)),vals,c=cc,s=6.8,ec='white',lw=.21,alpha=.78)
  a.hlines(np.median(vals),x-1.55*width,x+1.55*width,lw=.95,color=BLACK)
  if num:a.text(x,max(vals)+2,f'{np.median(vals):.1f}',ha='center',fontsize=6.35)
 for i,(label,x0) in enumerate(zip(['Median by assay','95th percentile by assay','Archived bar updates'],[6,255,503])):
  mark(f,'abc'[i],x0,44)
  a=ax(f,x0+46,63,188 if i<2 else 155,125)
  if i<2:
   for j,kind in enumerate(['grid','sweep','light','dark','random']):
    vs=[np.median(np.array(b)[:,i+1])for k,b in assay.items()if qc[k]['kind']==kind]
    print(kind,i,len(vs),np.median(vs))
    points(a,j,vs,[G,S,L,F,A][j],num=True)
   a.set_ylim(10,55);a.set_xticks(range(5),['Grid','Sweep','Light','Fixed','Random']);a.set_xlim(-.45,4.56)
   a.set_xlabel('Stimulus   /   N = 44, n = 314')
  else:
   for j,day in enumerate(sorted({r[0]for r in h['early']})):points(a,j,[r[2]for r in h['early']if r[0]==day],TEAL)
   a.set_xticks(range(7),np.arange(1,8));a.set_xlabel('Batch   /   43 trials')
  a.set_ylabel('Grab to ACK (ms)');a.set_title(label)
 note(f,9,238,'Closed loop    /    14 flies, 140 trials    /    T1 to T6',8,TEAL,'bold')
 trials=sum(td.values(),[])
 for k,x0 in zip('def',[6,217,502]):mark(f,k,x0,263)
 a=ax(f,53,279,143,130)
 for j,vs in enumerate([[r['start']for r in trials],[r['q'][0]for r in trials],[r['top']for r in trials]]):
  points(a,j,vs,[G,TEAL,CTRL][j],.22)
 a.set_yscale('log');a.set_ylim(9,3500);a.set_xticks(range(3),['First','Later\nmedian','Later\nmax.']);a.set_yticks([10,30,100,300,1000,3000],['10','30','100','300','1,000','3,000']);a.minorticks_off();lab(a,'','Grab to ACK (ms)','Initial and later updates')
 a=ax(f,264,279,219,130)
 for i,(k,group)in enumerate(td.items()):
  for j,col in [(0,TEAL),(2,RUST)]:
   vals=np.array([r['q'][j]for r in group]);a.scatter(i+rng.uniform(-.2,.2,len(vals)),vals,c=col,lw=0,s=6,alpha=.8,label=('Median'if not j else 'P95')if not i else None)
   a.hlines(np.median(vals),i-.35,i+.35,lw=.65,color=BLACK)
 a.set_xticks(range(len(td)),list(td),rotation=60);a.set_xlim(-.55,len(td)-.45);a.set_ylim(top=max(42,a.get_ylim()[1]+3));lab(a,'Test ID','Grab to ACK (ms)','After initial transmission');leg(a,'upper right',2)
 a=ax(f,571,279,135,130)
 v=np.median([r['stages']for r in trials],0);a.barh(np.arange(4),v,.46,color=[TEAL,TEAL,TEAL,RUST]);a.set_xlim(0,19.8);a.invert_yaxis()
 for j,val in enumerate(v):a.text(val+.4,j,f'{val:.2f}',va='center',fontsize=6.7)
 a.set_yticks(range(4),['Vision','Logic + IPC','Write','ACK wait']);lab(a,'Median time (ms)','','Time per stage')
 for j,(tag,name)in enumerate(zip(tags,['Bright bar','Fixed · fixation','Fixed · anti','Random · fixation','Random · anti'])):
  idx=[k for k in td if k in groups[tag]];cc=[L,F,A,F,A][j]
  a=ax(f,53+j*138,495,102,91)
  for it in [0,2]:
   vs=[r['q'][it]for k in idx for r in td[k]]
   points(a,it,vs,cc,.39)
  a.set_xticks([0,2],['Median','P95']);a.set_xlim(-.84,2.84);a.set_ylim(15,40);a.set_yticks([15,25,35])
  a.set_title(name+'  (N = '+str(len(idx))+')',color=cc,fontsize=6.6)
  if not j:a.set_ylabel('Grab to ACK (ms)')
 note(f,9,621,'Historical series    /    separate timing definitions',8,TEAL,'bold')
 mark(f,'g',6,645);mark(f,'h',427,645)
 a=ax(f,53,656,340,97);zz=sorted(h['sessions'].items(),key=lambda pair:pair[1][0][0])
 for i,(key,rows)in enumerate(zz):
  for j,col in [(2,TEAL),(3,RUST)]:
   vals=[r[j]for r in rows];a.scatter(i+rng.uniform(-.22,.22,len(vals)),vals,s=5,alpha=.56,c=col,lw=0,label=('Median' if j==2 else 'P90')if not i else None)
   a.hlines(np.median(vals),i-.35,i+.35,lw=.81,color=col)
 a.set_yscale('log');a.set_ylim(5,250);a.set_yticks([5,10,20,50,100,200],['5','10','20','50','100','200']);a.minorticks_off();a.set_xlim(-.6,17.6);a.set_xticks(range(len(zz)),[k for k,r in zz]);leg(a,'upper left',2);lab(a,'Session','Trigger to ACK (ms)','All matched frames   /   200 trials')
 a=ax(f,498,656,204,97)
 for j,col in enumerate([TEAL,RUST]):
  a.barh(np.arange(5)+j*.35,[h['nov'][j][m]for m in ('t_vision_s','t_ipc_s','t_serial_tx_s','t_arduino_rx_s','delta_cam_to_arduino_done_s')],height=.32,color=col,label=['Median','P95'][j])
 a.set_yticks(np.arange(5)+.18,['Vision','IPC','Write','ACK wait','Grab to ACK']);a.invert_yaxis();leg(a,'upper right',2);lab(a,'Time (ms)','','Positive ACK waits   /   2,431 updates')
 done(f,3)
def qcpage():
 qc=read(cache/'qc21.json')
 f=startplate(738,4,'Locomotion and inclusion by recording')
 terms=['grid','sweep','light','dark','random','blank_bright','blank_dark'];labels=['Grating','Sweep','Bright bar','Fixed','Random','All bright','All dark']
 ks=sorted(qc,key=lambda k:(terms.index(qc[k]['kind']),k));z=np.arange(len(ks))
 colors=[(TEAL if qc[k]['q']['strict'] else '#d9950b')if qc[k]['q']['keep']else '#be3824' for k in ks]
 note(f,53,43,'61 upright flies, 484 trials     /     56 flies, 448 trials retained',7.3,BLACK)
 for i,(color,txt)in enumerate([(TEAL,'Retained'),('#d9950b','Review'),('#be3824','Excluded')]):note(f,473+i*82,43,'●  '+txt,7,color)
 for letter,top in zip('abc',[78,235,411]):
  mark(f,letter,6,top-4);a=ax(f,53,top,641,105 if letter!='c'else 72)
  a.set_xlim(-.55,len(ks)-.45)
  for i,name in enumerate(terms):
   ix=[ix for ix,k in enumerate(ks)if qc[k]['kind']==name]
   if i:a.axvline(ix[0]-.5,color='#cad2d1'if letter!='c'else 'white',lw=.69)
   a.text(np.mean(ix),1.05,labels[i]+'  ('+str(len(ix))+')',ha='center',va='bottom',transform=a.get_xaxis_transform(),fontsize=6.45)
  a.set_xticks(z,ks,rotation=66,fontsize=6.2)
  for y,c0 in zip(a.get_xticklabels(),colors):y.set_color(c0)
  if letter=='a':
   a.axhspan(0,20,color='#f8e4de');a.axhspan(20,30,color='#fdf5df')
   a.scatter(z,[qc[k]['q']['walk']for k in ks],s=13,color=colors,ec='white',lw=.4)
   a.set_ylim(0,103);a.set_yticks([0,20,30,50,75,100]);a.set_ylabel('Walking time (%)')
  if letter=='b':
   for m in (1,-1):a.axhline(m,color=CTRL,ls='--',lw=.57)
   zero(a)
   for i,k in enumerate(ks):
    vals=[r['net']/360 for r in qc[k]['rows']if r['dark']>=18];a.scatter(i+np.linspace(-.24,.24,len(vals)),vals,c=colors[i],s=6,lw=.16,ec='white')
   a.set_ylabel('Net turns in dark (rev)')
  if letter=='c':
   vals=np.array([[100*qc[k]['q'][i]/qc[k]['q']['n'] for k in ks]for i in ['alert','high','laps']])
   im=a.imshow(vals,cmap=cmap,vmin=0,vmax=100,aspect='auto',interpolation='nearest')
   a.set_yticks([0,1,2],['Bias','Severe','Laps']);a.set_xlabel('Test ID')
   cb=f.colorbar(im,cax=ax(f,699,top,4,72),ticks=[0,50,100]);cb.ax.tick_params(labelsize=5)
 note(f,9,540,'Post-stimulus darkness    /    first three trials per fly',8,TEAL,'bold')
 for j,(x,letter)in enumerate(zip([6,246,486],'def')):
  mark(f,letter,x,559);a=ax(f,x+49,577,167,115)
  if j<2:
   y=np.array([np.mean([r['off'][['walk','speed'][j]] for r in qc[k]['measurements'][:3]])for k in ks])
   a.scatter(np.arange(len(ks)),y,s=11,c=colors,lw=.22,edgecolor='white')
   a.set_title('Median  '+f'{np.median(y):.2f}'+['%',' mm/s'][j]);a.axhline(np.median(y),lw=.8,c=BLACK);a.set_ylim(bottom=0)
   a.set_xticks([0,15,30,45,60],[1,16,31,46,61]);lab(a,'Fly index in a',['Walking time (%)','Translation (mm/s)'][j])
  else:
   y=np.array([[np.mean([100*r[key]/r['dark'] for r in qc[k]['rows'][:3]]) for key in ['neg','pos']] for k in ks])
   m=np.ceil(y.max()/10)*10;a.scatter(*y.T,s=12,c=colors,lw=.28,edgecolor='white');a.plot([0,m],[0,m],lw=.65,c=CTRL);a.set_xlim(0,m);a.set_ylim(0,m);lab(a,'Negative yaw time (%)','Positive yaw time (%)','Turn balance')
 done(f,4)
def restore():
 holderpage()
 with fitz.open(stream=assets()[2].encode('utf8'),filetype='svg')as src:
  with fitz.open(stream=src.convert_to_pdf(),filetype='pdf')as pdf:
   pdf.save(here/'S2.pdf',garbage=4,deflate=True)
   pdf[0].get_pixmap(matrix=fitz.Matrix(4,4)).save(here/'S2.png')
 timingpage();qcpage()
 names=['Holder geometry and calibration','Hardware and firmware','Update latency','Walking and turning quality','Grating','Open-loop bright bar','Closed-loop bright bar','Dark bar, fixed start','Dark bar, random start']
 with fitz.open() as doc:
  for idx in range(1,5):
   with fitz.open(here/f'S{idx}.pdf') as src:doc.insert_pdf(src)
  doc.set_toc([[1,f'S{i+1}   {n}',i+1]for i,n in enumerate(names[:4])]);doc.set_metadata({'title':'Floating-ball system | S1–S4'})
  doc.save(here/'system.pdf',garbage=4,deflate=True)
  with fitz.open(here/'behavior.pdf')as src:doc.insert_pdf(src)
  doc.set_toc([[1,f'S{i+1}   {n}',i+1]for i,n in enumerate(names)]);doc.set_metadata({'title':'Upright fly behavior | S1–S9'})
  doc.save(here/'supplementary.pdf',garbage=4,deflate=True)
if __name__=='__main__':restore()
