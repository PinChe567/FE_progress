"""Vector plates for the five upright assays. Axis positions are in hundredths of an inch."""
from paired import *
from contrast import adjust, mult,paired
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Ellipse,Wedge,Rectangle,Polygon,Arc,FancyArrowPatch,PathPatch
from matplotlib.path import Path as MP
import matplotlib as mpl
from functools import lru_cache
import logging
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
BLACK='#131619';CTRL='#73777e';G='#2565ac';S='#ac447b';L='#1786b2';F='#008470';A='#d56a25';OFF='#555962'
mpl.rcParams.update({'font.family':['Arial','DejaVu Sans'],'axes.titlesize':7.6,'axes.labelsize':7.2,'font.size':7.2,'axes.titleweight':'normal','axes.linewidth':.65,'axes.edgecolor':BLACK,'axes.labelcolor':BLACK,'xtick.labelsize':6.55,'ytick.labelsize':6.55,'xtick.color':BLACK,'ytick.color':BLACK,'text.color':BLACK,'axes.unicode_minus':True,'svg.fonttype':'none','pdf.fonttype':42,'xtick.major.pad':2,'ytick.major.pad':2,'xtick.major.size':2.6,'ytick.major.size':2.6,'xtick.major.width':.6,'ytick.major.width':.6,'lines.solid_capstyle':'round','legend.fontsize':6.5,'axes.labelpad':2,'axes.titlepad':4})
def plate(h):
 f=plt.figure(figsize=(7.25,h/100),facecolor='white');f.H=h;return f
def ax(f,x,y,w,h,blank=False):
 y+=getattr(f,"row_pad",0)
 a=f.add_axes([x/725,1-(y+h)/f.H,w/725,h/f.H])
 if blank:a.set_axis_off()
 return a
def note(f,x,y,t,sz=7,c=BLACK,weight='normal',ha='left',r=0):
 y+=getattr(f,"row_pad",0)
 return f.text(x/725,1-y/f.H,t,va='center',ha=ha,fontsize=sz,color=c,weight=weight,rotation=r)
def mark(f,t,x,y):note(f,x,y,chr(ord(t)+3) if getattr(f,'row_pad',0) else t,11.8,weight='bold')
def lab(a,x,y,t=None):
 a.set_xlabel(x);a.set_ylabel(y)
 if t:a.set_title(t)
def zero(a,v=0):a.axhline(v,color='#858589',lw=.58,ls=(0,(2,2)),zorder=-3)
def leg(a,where='best',cols=1,sz=6.25,**kw):
 a.legend(frameon=False,loc=where,ncol=cols,fontsize=sz,columnspacing=.9,borderaxespad=.2,handlelength=1.4,handletextpad=.4,labelspacing=.18,**kw)
def point(a,x,y,c,offset=.14):
 y=np.asarray(y)
 a.scatter(np.linspace(x-offset,x+offset,len(y)),y,c=c,alpha=.72,s=9,edgecolor='white',lw=.32,zorder=3,clip_on=False)
 a.errorbar(x,avg(y),se(y),fmt='_',ms=8,mew=1.25,color=BLACK,lw=.9,elinewidth=.85,capsize=1.8,capthick=.65,zorder=4)
def bracket(a,x1,x2,y,pv,c=BLACK,h=.027):
 r=np.diff(a.get_ylim())[0];z=h*r
 a.plot([x1,x1,x2,x2],[y-z,y,y,y-z],c=c,lw=.63,clip_on=False)
 a.text((x1+x2)/2,y+.001*r,star(pv),ha='center',va='bottom',color=c,fontsize=8 if pv<.05 else 6.25)
def line(a,x,y,c,label=None,ls='-',dots=False,thin=False):
 if thin:
  for row in y:a.plot(x,row,color=c,lw=.5,alpha=.26)
 m=avg(y);e=se(y);a.fill_between(x,m-e,m+e,color=c,alpha=.17,lw=0)
 a.plot(x,m,color=c,lw=1.2,label=label,ls=ls,marker='o'if dots else None,ms=2.5,mew=0)
def save(f,name,pdf=None):
 if pdf is not None:pdf.savefig(f)
 else:
  f.savefig(here/'figure1.pdf',metadata={'Title':'Visual steering and heading control in upright Drosophila'})
  f.savefig(here/'figure1.svg')
 f.savefig(here/(name+'.png'),dpi=310)
 f.savefig(here/('preview_'+name+'.png'),dpi=150)
 plt.close(f)
def fly(a,scale):
 def path(x,y,**kw):a.plot(np.array(x)*scale,np.array(y)*scale,**kw)
 for side in [-1,1]:
  for coords in [[(.12,.24),(.35,.32),(.42,.56),(.32,.76)],[(.12,.12),(.35,.02),(.62,.14),(.75,.25)],[(.10,.04),(.40,-.28),(.46,-.65),(.59,-.86)]]:
   x,y=zip(*coords);path(np.array(x)*side,y,c='#24221c',lw=.69)
  path(np.array([.05,.1,.15])*side,[.54,.64,.69],c=BLACK,lw=.52)
 def oval(x,y,w,h,fc,angle=0,edge='#352e24',lw=.5):
  a.add_patch(Ellipse((x*scale,y*scale),w*scale,h*scale,angle=angle,facecolor=fc,edgecolor=edge,lw=lw))
 oval(0,-.29,.39,.86,'#bb8340')
 for j in range(4):
  a.add_patch(Arc((0,(-.18-.116*j)*scale),(.38-.033*j)*scale,.13*scale,theta1=188,theta2=352,color='#3c3023',lw=1.4))
 oval(0,.40,.42,.32,'#8f6339')
 for side in [-1,1]:oval(.154*side,.445,.158,.241,'#b63324',-side*9)
 oval(0,.11,.404,.51,'#725237')
 for side in [-1,1]:
  oval(.238*side,-.33,.29,.96,'#d5e4e9cd',side*20,'#59656a',.52)
  path(np.array([.12,.26,.42])*side,[.07,-.34,-.72],lw=.42,c='#758087')
  path(np.array([.24,.34,.43])*side,[-.27,-.3,-.52],lw=.35,c='#758087')
def arena(a):
 a.set_aspect('equal');a.set_xlim(-1.48,1.48);a.set_ylim(-1.41,1.45)
 a.add_patch(Wedge((0,0),1.05,-45,225,width=.14,fc='#c8cdd1',ec='#606573',lw=.5))
 a.add_patch(Wedge((0,0),1.05,45,61,width=.14,fc='black',ec='none'))
 for t in [-135,135]:
  q=np.deg2rad(t);a.plot([0,np.sin(q)*1.1],[0,np.cos(q)*1.1],ls=(0,(3,2)),c='#8a8e94',lw=.55)
 a.plot([0,0],[0,.96],ls=(0,(3,2)),color=BLACK,lw=.64)
 a.plot([0,.85*np.sin(np.deg2rad(37))],[0,.85*np.cos(np.deg2rad(37))],color=A,lw=.8)
 a.add_patch(Arc((0,0),1.13,1.13,theta1=53,theta2=90,color=A,lw=.9))
 a.text(.225,.599,'θ',c=A,fontsize=8,style='italic');fly(a,.47)
 for x,y,t in [(0,1.24,'0°'),(0,-1.18,'180°'),(-1.29,0,'−90°'),(1.28,0,'90°')]:a.text(x,y,t,ha='center',va='center',fontsize=6.6)
 a.text(.94,1.07,'Bar',fontsize=6.6);a.plot([.7,.91],[.84,1.12],c=BLACK,lw=.5)
 a.text(0,-.84,'Gap',ha='center',fontsize=6.4,c='#61666c')
def protocol(a):
 a.set_xlim(0,210);a.set_ylim(144,0)
 def stim(x,y,kind):
  a.add_patch(Rectangle((x,y),28,14,facecolor='#191b1e'if kind in (0,1,4)else '#fff',ec=BLACK,lw=.6))
  for pos in ([2,9,16,23]if kind==0 else [12]if kind in (1,2)else []):a.add_patch(Rectangle((x+pos,y),3.4,14,fc='white'if kind!=2 else 'black'))
 a.text(0,9,'Open loop',weight='bold',fontsize=7.4)
 for x,i,t in [(0,0,'Grating'),(99,1,'Bright bar')]:
  stim(x,20,i);a.text(x+34,30,t,fontsize=6.7)
  a.annotate('',xy=(x+27,15),xytext=(x+1,15),arrowprops=dict(arrowstyle='<->',lw=.65,shrinkA=0,shrinkB=0,mutation_scale=6))
 a.text(0,49,'5 s stationary',fontsize=6.5)
 a.text(98,49,'5 s moving',fontsize=6.5);a.annotate('',(94,46),(76,46),arrowprops=dict(arrowstyle='->',lw=.7))
 a.text(0,69,'Closed loop',weight='bold',fontsize=7.4)
 for x,i,t in [(0,1,'Bright bar'),(99,2,'Dark bar')]:
  stim(x,76,i);a.text(x+34,86,t,fontsize=6.7)
 a.text(0,105,'Control',fontsize=6.6);stim(43,95,4);a.text(99,105,'Control',fontsize=6.6);stim(142,95,3)
 for x,w,cc in [(0,7,'#343538'),(7,126,'#e2e5e7'),(133,42,'#343538')]:a.add_patch(Rectangle((x,118),w,8,fc=cc,ec=BLACK,lw=.47))
 for x,t in [(4,'3 s'),(72,'Test 60 s'),(154,'Dark 20 s')]:a.text(x,139,t,ha='center',fontsize=6.6)
@lru_cache(None)
def onset(k):
 tl=np.linspace(-1,5,121);runs=[]
 base=read(cache/'revision20'/'walking.json')[k]['walking']
 for j in (1,2,3):
  with np.load(cache/f'{k}-{j}.npz')as raw:b,t,vel,yaw=[raw[t0]for t0 in ('block','rel','sv','yaw')]
  for idx in range(2,49,2):
   mask=(b==idx)|(b==idx-1);rel=t[mask]-5*(b[mask]==idx-1)
   runs.append(np.sign(vel[b==idx][0])*(np.interp(tl,rel,yaw[mask])-base))
 return avg(runs)
def profile(a,qs):
 a.axvspan(0,5,color='#f1f2f3',zorder=-4);zero(a);a.axvline(0,color=BLACK,ls=':',lw=.6)
 for q,c,n in qs:line(a,np.linspace(-1,5,121),np.array([onset(k)for k in q['ids']]),c,n,thin=len(qs)==1)
 a.set_xlim(-1,5);a.set_xticks([-1,0,1,2,3,4,5]);lab(a,'Time from motion onset (s)','Aligned yaw rate (°/s)')
 a.set_ylim(top=a.get_ylim()[1]*1.34);leg(a,'upper right',2)
def tune(a,qs):
 zero(a);a.axvline(0,color='#90949a',ls=':',lw=.6)
 for q,c,n in qs:line(a,q['x'],q['y'],c,n,dots=True,thin=len(qs)==1)
 a.set_xlim(-38,38);a.set_xticks([-36,-18,0,18,36]);lab(a,'Stimulus velocity (°/s)','Yaw rate (°/s)');leg(a,'upper left')
def trials(a,q,c,t):
 h=q['h'];zero(a)
 for j in h:a.plot([1,2,3],j,'o-',color=c,lw=.6,alpha=.45,ms=2.5,mew=0)
 a.errorbar([1,2,3],avg(h),se(h),color=BLACK,lw=1,fmt='o-',ms=3,capsize=2)
 a.set_xticks([1,2,3]);a.set_xlim(.66,3.34);a.set_ylim(-10,77);lab(a,'Trial','Yaw half-difference (°/s)',t)
def disks(f,x,y,ds,sz=41,space=5):
 for j,d in enumerate(ds):
  for i in range(3):
   a=ax(f,x+i*(sz+space),y+j*(sz+space),sz,sz,True)
   z=a.imshow(avg(d['unit'])[i],origin='lower',cmap=flame,vmin=0,vmax=.02,extent=(-1,1,-1,1),interpolation='nearest')
   rim=Circle((0,0),1,fc='none',ec=BLACK,lw=.48);a.add_patch(rim);z.set_clip_path(rim)
   for u in (-1,1):a.plot([0,.707*u],[0,.707 if d['back']else -.707],ls=(0,(2,2)),color='white',lw=.58)
   if not j:note(f,x+sz/2+i*(sz+space),y-9,['60 s','Last 20 s','Off 20 s'][i],6.35,ha='center')
  note(f,x-9,y+sz/2+j*(sz+space),'Control'if j else 'Bar',6.5,ha='center',r=90)
 w=sz*3+space*2
 cb=f.colorbar(z,cax=ax(f,x+w+.5*space+3,y+3,5,2*sz+space-6),ticks=[0,.01,.02])
 cb.set_ticklabels(['0','.01','≥.02']);cb.ax.tick_params(labelsize=5.9,length=1.5,pad=1.5);cb.outline.set_linewidth(.4)
def ypanel(a,d,ph=0,t=''):
 w=d.get('repSc',d['sc'][:,None])[:,:,:,1,ph,:]
 for i,r in enumerate(w):
  q=r.reshape(-1,5)
  a.scatter(q[:,1],q[:,0],s=dotarea(q[:,4])*.23,c=testcolor(d,i),alpha=.76,edgecolor='white',lw=.26,clip_on=False)
 a.set_ylim(0,1.03);a.set_yticks([0,.5,1]);a.set_xlim(-180,180);a.set_xticks([-180,-90,0,90,180])
 lab(a,'Preferred angle (°)','Heading strength, R₁',t)
def window(a,d,area,c,name):
 y=win(d,area);scale=100 if area else 1
 u=np.arange(4)
 for v0 in y:a.plot(u,v0,color=c,lw=.55,marker='o',ms=2.1,mew=0,alpha=.36)
 a.errorbar(u,avg(y),se(y),fmt='o-',c=c,lw=1.25,ms=3,capsize=2)
 a.set_ylim(0,scale*1.51);a.set_yticks([0,50,100]if area else [0,.5,1]);a.spines['left'].set_bounds(0,scale)
 for j,pv in enumerate(wp(y)):bracket(a,j,3,scale*(1.39-.16*j),pv)
 a.set_xticks(u,['0–20','20–40','40–60','Off']);a.set_xlim(-.32,3.32)
 lab(a,'Time window (s)','Target occupancy (%)'if area else 'Heading strength, R₁',name)
def dist(a,ds):
 back=ds[0]['back'];w=45 if back else 30;col=A if back else F
 a.axvspan(-w,w,fc=col,alpha=.09)
 for i,d in enumerate(ds):
  y=d['hd'];line(a,np.arange(-180,181,10),np.c_[y,y[:,0]],CTRL if i else col,'All bright'if i else 'Dark bar','--'if i else '-')
 a.axvline(0,color=BLACK,ls=':',lw=.62);xangle(a,back);a.set_ylim(0,16);lab(a,'Bar position (°)','Time (% per 10°)','Anti-fixation'if back else 'Fixation')
def resampleplot(a,d):
 c=A if d['back']else F
 for k,co,ls,lab0 in [('err',c,'-','Observed'),('sherr',BLACK,'--','Reassigned')]:line(a,np.arange(1,60,2),avg(d[k],1),co,lab0,ls)
 a.axvline(10,c='#65666a',ls=':',lw=.65);a.set_xlim(0,60);a.set_ylim(0,180);a.set_yticks([0,45,90,135,180]);lab(a,'Time from start (s)','Target error (°)','Anti-fixation'if d['back']else 'Fixation')
def target(a,both,mainps):
 for j,ds in enumerate(both):
  c=[F,A][j];g=j*3.63;data=avg(ds[0]['sectors'],1)
  for idx,v0 in enumerate(data):a.plot(np.array([g,g+1])+np.linspace(-.23,.23,len(data))[idx],v0[[0,2]],c=c,lw=.5,alpha=.4,zorder=-1)
  for l,(vals,co) in enumerate([(data[:,0],c),(data[:,2],OFF),(score(ds[1]),CTRL)]):point(a,g+l,vals,co,.23)
  a.set_ylim(0,100);bracket(a,g,g+1,73,exact(data[:,0]-data[:,2]));bracket(a,g,g+2,88,mainps[j])
  a.text(g+1,-.238,['Fixation','Anti-fixation'][j],ha='center',va='center',transform=a.get_xaxis_transform(),fontsize=6.6)
 a.set_xlim(-.55,6.2);a.set_xticks([0,1,2,3.63,4.63,5.63],['Bar','Off','Ctrl']*2);a.set_ylabel('Target occupancy (%)');a.spines['left'].set_bounds(0,80);a.set_yticks([0,20,40,60,80])

def repetition(q):
 return np.array([[np.corrcoef(x,y)[0,1]for x,y in zip(v.reshape(3,24),u.reshape(3,24))] for v,u in zip(q['vel'],q['yaw'])])
def main(qs,db,prim):
 from rig import hardware_row
 from scipy.stats import spearmanr
 f=plate(1090);hardware_row(f)
 mark(f,'d',6,179);mark(f,'e',172,179);mark(f,'f',372,179)
 arena(ax(f,6,185,164,151,True));protocol(ax(f,189,188,185,137,True))
 for i,(q,c,name)in enumerate(qs):
  k=q['ids'][0];rec=np.load(cache/f'{k}-1.npz')
  b,t,v,yaw=[rec[key]for key in ('block','rel','sv','yaw')]
  base=read(cache/'revision20'/'walking.json')[k]['walking']
  take=(b>=1)&(b<=18);tm=(b[take]-1)*5+t[take];idx=(tm*5).astype(int)
  yy=np.bincount(idx,weights=yaw[take]-base)/np.bincount(idx)
  a=ax(f,425,196+i*64,284,49)
  a.plot(tm,v[take],c=BLACK,lw=.86,zorder=3)
  a.plot(.1+np.arange(len(yy))/5,yy,c=c,lw=.74);zero(a);a.set_xlim(0,90)
  m=max(50,np.ceil(np.nanmax(abs(yy))/50)*50);a.set_ylim(-m,m);a.set_yticks([-m,0,m])
  a.set_ylabel('Rate (°/s)');a.set_xticks(np.arange(0,91,15))
  if not i:a.set_xticks([])
  else:a.set_xlabel('Time from first stationary period (s)')
  a.set_title(name+'   '+k+'  /  trial 1',color=c,loc='left',fontsize=6.7,pad=2)
 note(f,706,181,'Black, stimulus     Colour, fly',6.6,ha='right')
 for t,x in zip('ghi',[6,231,471]):mark(f,t,x,356)
 tune(ax(f,47,378,161,115),qs)
 a=ax(f,270,378,176,115)
 for i,(q,c,n)in enumerate(qs):
  vals=[q['r'],[spearmanr(xx,yy).statistic for xx,yy in zip(q['vel'],q['yaw'])],q['r']**2]
  for j,dat in enumerate(vals):point(a,j*2.7+.87*i,dat,c,.3)
 a.set_xlim(-.6,6.95);a.set_ylim(0,1);a.set_xticks([.435,3.135,5.835],['Pearson r','Spearman ρ','R²']);a.set_ylabel('Per-fly coefficient')
 for i,(q,c,n)in enumerate(qs):
  note(f,300+82*i,362,'●  '+n,7,c)
  a=ax(f,508+i*100,378,73,115);z=repetition(q)
  im=a.imshow(z,aspect='auto',cmap=cmap,vmin=-1,vmax=1,interpolation='none')
  a.set_xticks(range(3),['1','2','3']);a.set_yticks(range(len(z)),q['ids']);a.tick_params(length=0,labelsize=6.2)
  a.set_xlabel('Trial');a.set_title(n,color=c)
  for j,v0 in enumerate(z):
   for l,v1 in enumerate(v0):a.text(l,j,f'{v1:.2f}',ha='center',va='center',fontsize=5.6,color='white'if abs(v1)>.65 else BLACK)
 cb=f.colorbar(im,cax=ax(f,688,378,5,115),ticks=[-1,0,1]);cb.ax.set_title('r',fontsize=6)
 for t,x in zip('jkl',[6,189,432]):mark(f,t,x,539)
 ds=db['light'];a=ax(f,45,567,116,114)
 zero(a)
 groups0=[[avg(d['cv'],1)[:,i,0]for d in ds]for i in range(3)]
 for j,dat in enumerate(groups0[0]):point(a,j,dat,[L,CTRL][j],.22)
 a.set_xticks([0,1],['Bar','All dark']);a.set_ylim(-1,1.25);a.set_xlim(-.6,1.6);a.set_yticks([-1,-.5,0,.5,1]);lab(a,'','Prediction score','First 30 s → last 30 s')
 bracket(a,0,1,1,holm([perm(*v)for v in groups0])[0])
 h=ax(f,230,567,176,114);window(h,ds[0],False,L,'')
 v0=win(ds[1]);h.errorbar(np.arange(4),avg(v0),se(v0),c=CTRL,ls='--',ms=2.7,fmt='s',lw=.97,capsize=1.5)
 note(f,243,547,'●  Bright bar',6.8,L);note(f,332,547,'■  All dark',6.8,CTRL)
 disks(f,462,568,ds,66,7)
 note(f,572,538,'15-s mean heading vectors',7.35,ha='center')
 for r,mode in enumerate(['dark','random']):
  y=737+r*174
  for i,x in enumerate([6,223,440]):mark(f,'mnopqr'[3*r+i],x,y)
  row0=[db[mode+'-'+s]for s in ['front','back']]
  for j,d in enumerate(row0):
   a=ax(f,[49,264][j],y+24,150,107)
   if r:resampleplot(a,d[0])
   else:dist(a,d)
   if not j:leg(a,'upper right'if r else 'upper left',1,6.1)
  a=ax(f,487,y+24,221,107);target(a,row0,prim[1+r*2:3+r*2]);a.set_title('Random start'if r else 'Fixed start')
 save(f,'figure1')

def example(f,x,y,q,c,k):
 id=q['ids'][0];rec=np.load(cache/f'{id}-1.npz')
 b,t,v,yaw=[rec[key]for key in ('block','rel','sv','yaw')]
 base=read(cache/'revision20'/'walking.json')[id]['walking']
 take=(b>=1)&(b<=12);tm=(b[take]-1)*5+t[take];n=(tm*10).astype(int)
 y1=np.bincount(n,weights=yaw[take]-base)/np.bincount(n);tt=np.arange(len(y1))*.1+.05
 a=ax(f,x,y,412,39);a.plot(tm,v[take],color=BLACK,lw=.92);a.set_ylabel('Stimulus\n(°/s)');a.set_ylim(-42,42);a.set_yticks([-36,0,36]);a.set_xticks([]);a.spines['bottom'].set_visible(False)
 z=ax(f,x,y+56,412,84);z.plot(tt,y1,color=c,lw=.77);lab(z,'Time from first stationary period (s)','Yaw rate (°/s)')
 for sub in [a,z]:
  zero(sub);sub.set_xlim(0,60)
  for i in range(5,60,10):sub.axvspan(i,i+5,fc=c,alpha=.07,lw=0)
 note(f,x,y-14,k+'     '+id+'  ·  Trial 1',7.6)
def hmap(f,x,y,w,h,z,r,ids,unit,digits=2):
 a=ax(f,x,y,w,h)
 im=a.imshow(z,aspect='auto',vmin=-r,vmax=r,cmap=cmap,interpolation='nearest')
 for i,row in enumerate(z):
  for j,val in enumerate(row):a.text(j,i,format(val,'.'+str(digits)+'f'),ha='center',va='center',size=6.6,c='white' if abs(val)>.65*r else BLACK)
 a.set_xticks(range(3),['1','2','3']);a.set_yticks(range(len(ids)),ids);a.tick_params(length=0);lab(a,'Trial','Test ID',unit)
 cb=f.colorbar(im,cax=ax(f,x+w+6,y,5,h));cb.ax.tick_params(labelsize=6.1,length=1.7)
def openpage(pdf,no,q,c,name):
 f=plate(590)
 for col,x in zip('ab',[6,482]):mark(f,col,x,13)
 example(f,58,34,q,c,name);profile(ax(f,528,34,181,140),[(q,c,name)])
 for col,x in zip('cde',[6,245,485]):mark(f,col,x,223)
 tune(ax(f,53,241,174,123),[(q,c,name)])
 a=ax(f,297,241,164,123);lst=[]
 for k in range(3):lst.append([np.corrcoef(xx.reshape(3,24)[k],yy.reshape(3,24)[k])[0,1]for xx,yy in zip(q['vel'],q['yaw'])])
 z=np.array(lst).T
 for j in z:a.plot([1,2,3],j,'o-',lw=.64,color=c,alpha=.43,ms=2.4)
 a.errorbar([1,2,3],avg(z),se(z),c=BLACK,fmt='o-',ms=3,capsize=2,lw=1);a.set_xlim(.6,3.4);a.set_ylim(min(-.1,z.min()-.035),1.02);zero(a);a.set_xticks([1,2,3]);lab(a,'Trial','Pearson r')
 trials(ax(f,535,241,174,123),q,c,'')
 mark(f,'f',6,417);mark(f,'g',251,417);mark(f,'h',497,417)
 hmap(f,57,439,145,109,z,1,q['ids'],'Pearson r')
 hmap(f,303,439,145,109,q['h'],70,q['ids'],'Yaw half-difference (°/s)',1)
 a=ax(f,546,439,163,109);y=q['r']
 a.scatter(y,avg(q['h'],1),c=c,s=16,ec='white',lw=.4)
 for i,(u,v)in enumerate(zip(y,avg(q['h'],1))):a.annotate(q['ids'][i],(u,v),xytext=([(4,1),(-8,5),(-23,0),(4,-6),(15,-2),(11,-7),(11,7),(-13,8)][i] if no==1 else [(5,0),(-17,-4),(7,5),(3,-1),(3,4),(3,-7),(-18,-1),(3,3)][i]),textcoords='offset points',fontsize=5.9,arrowprops=(dict(arrowstyle='-',lw=.37,color='#757b80',shrinkB=2.6,shrinkA=1)if no==1 and i>1 else None))
 a.set_ylim(0,66);a.set_xlim(.23,1.05);lab(a,'Pearson r, 72 epochs','Yaw half-difference (°/s)')
 save(f,'S'+str(no+4),pdf)
def pooled(a,vals,names,c,ylabel,lim,pv):
 for i,(v,lab0)in enumerate(zip(vals,names)):
  for j,r in enumerate(v):point(a,3*i+j,r,c if j==0 else CTRL,.19)
 a.set_ylim(*lim);r=lim[1]-lim[0]
 for j,pr in enumerate(pv):bracket(a,3*j,3*j+1,lim[0]+.89*r,pr)
 a.set_xticks(3*np.arange(len(names))+.5,names);a.set_xlim(-.58,len(names)*3-1.42);a.set_ylabel(ylabel)
def symbolkey(f,x,y,ids,cs,dx=39,legend=True):
 for i,(id,c) in enumerate(zip(ids,cs)):
  note(f,x+dx*i,y,'●',6.7,c);note(f,x+dx*i+9,y,id,6.2)
 if not legend:return
 note(f,x,y+15,'Walking time',6.3)
 for i,z in enumerate([0,.5,1]):
  a=ax(f,x+62+50*i,y+8,14,14,True);a.scatter(.5,.5,s=dotarea(z)*.23,c='#55595d',edgecolors='none')
  note(f,x+77+50*i,y+15,str(int(z*100))+'%',6.2)
def lightpage(pdf,ds,prim):
 f=plate(717)
 for t,x in zip('abc',[6,238,474]):mark(f,t,x,13)
 for i,d in enumerate(ds):ypanel(ax(f,51+i*234,38,167,110),d,0,['Bright bar','All dark'][i])
 symbolkey(f,51,193,ds[0]['ids'],[testcolor(ds[0],i)for i in range(len(ds[0]['ids']))],26,False)
 symbolkey(f,286,193,ds[1]['ids'],[testcolor(ds[1],i)for i in range(len(ds[1]['ids']))],25,False)
 note(f,510,193,'Walking',6.15)
 for j,z in enumerate([0,.5,1]):
  a=ax(f,553+j*41,186,12,12,True);a.scatter(.5,.5,s=dotarea(z)*.23,c=CTRL);note(f,566+j*41,193,str(int(z*100))+'%',6.1)
 disks(f,501,34,ds,54,7)
 for t,x in zip('def',[6,238,474]):mark(f,t,x,222)
 for i,d in enumerate(ds):window(ax(f,51+234*i,237,175,121),d,False,[L,CTRL][i],['Bright bar','All dark'][i])
 a=ax(f,518,237,190,121)
 vals=list(zip(*[win(d).T for d in ds]));pooled(a,vals,['0–20','20–40','40–60','Off'],L,'Heading strength, R₁',(0,1.25),holm([perm(*p)for p in vals]));a.set_xlabel('Time window (s)');a.set_yticks([0,.5,1])
 for t,x in zip('ghi',[6,238,474]):mark(f,t,x,408)
 for j,d in enumerate(ds):
  a=ax(f,51+j*235,428,171,107);z=d['m'][:,[0,0,1],[0,1,1],0];c=[L,CTRL][j]
  for v0 in z:a.plot(np.arange(3),v0,'o-',color=c,lw=.6,alpha=.45,ms=2.2)
  a.errorbar(np.arange(3),avg(z),se(z),c=c,fmt='o-',lw=1.25,ms=3,capsize=2)
  a.set_xticks([0,1,2],['60 s','Last 20 s','Off 20 s']);a.set_xlim(-.3,2.3);a.set_ylim(0,1.4);a.set_yticks([0,.5,1]);a.set_ylabel('Heading strength, R₁')
  a.set_title(['Bright bar','All dark'][j])
  for i in (0,1):bracket(a,i,2,1.26-.17*i,holm([exact(d['m'][:,0,i,ix]-d['m'][:,1,i,ix])for ix in (0,1)])[0])
 a=ax(f,518,428,190,107)
 vals=[[d['m'][:,0,j,0]for d in ds]for j in (0,1)]
 ext=[perm(*[d['m'][:,ph,k,i]for d in ds])for k,ph,i in [(0,0,0),(0,0,1),(1,0,1),(1,1,0),(1,1,1)]]
 pooled(a,vals,['60 s','Last 20 s'],L,'Heading strength, R₁',(0,1.28),[holm(ext)[0],prim[0]]);a.set_yticks([0,.5,1])
 for t,x in zip('jkl',[6,238,474]):mark(f,t,x,570)
 for i,d in enumerate(ds):
  a=ax(f,51+i*235,588,171,93);z=avg(d['cv'],1)[:,1:,:];c=[L,CTRL][i]
  for v0 in z:a.plot(np.arange(2),v0[:,0],color=c,marker='o',ms=2.2,lw=.56,alpha=.48)
  a.errorbar(np.arange(2),avg(z[:,:,0]),se(z[:,:,0]),c=c,fmt='o-',ms=3,capsize=2,lw=1.2)
  a.set_xlim(-.3,1.3);a.set_ylim(-1,1.72);a.set_yticks([-1,0,1]);zero(a);a.set_xticks([0,1],['Last 10+10 s','Off 10+10 s']);a.set_ylabel('Prediction score');a.set_title(['Bright bar','All dark'][i])
  bracket(a,0,1,1.24,exact(z[:,0,0]-z[:,1,0]))
 a=ax(f,518,588,190,93);vals=[[avg(d['cv'],1)[:,i,0]for d in ds]for i in (1,2)]
 pooled(a,vals,['Last 10+10 s','Off 10+10 s'],L,'Prediction score',(-1,1.55),holm([perm(*p)for p in vals]));zero(a);a.set_yticks([-1,0,1])
 save(f,'S7',pdf)
def darkpage(pdf,ds0,no):
 f=plate(918)
 for j,ds in enumerate(ds0):
  x=j*359;back=bool(j);c=A if back else F
  for p0,y in enumerate([13,183,367,565]):mark(f,'aceg'[p0] if not j else 'bdfh'[p0],8+x,y)
  note(f,179+x,14,['Fixation','Anti-fixation'][j],8.3,weight='bold',ha='center')
  disks(f,28+x,47,ds,43,5)
  a=ax(f,242+x,46,105,90);dist(a,ds);a.set_title('');leg(a,'upper left',1,5.8)
  for i,d in enumerate(ds):
   a=ax(f,52+x+165*i,203,129,121);angular=d['trace'];tt=np.arange(60)+.5
   for row in d.get('repTrace',angular).reshape(-1,60):
    t=np.angle(row,deg=True);t[1:][np.abs(np.diff(t))>180]=np.nan
    a.plot(t,tt,c=c if not i else CTRL,lw=.38,alpha=.15 if not i else .11)
   an=avg(angular,1);mu=avg(an);err=se(np.angle(an*np.conj(mu),deg=True))
   a.errorbar(np.angle(mu,deg=True),tt,xerr=err,c=BLACK,fmt='.',ms=1.35,lw=.48,elinewidth=.44)
   a.axvline(0,c=BLACK,ls='--',lw=.64);a.axvspan(-45 if j else -30,45 if j else 30,fc=c,alpha=.08)
   xangle(a,back);a.set_ylim(60,0);a.set_yticks([0,20,40,60]);lab(a,'Virtual angle (°)' if i else 'Bar position (°)','Time (s)'if not i else '','All bright'if i else 'Dark bar')
   a=ax(f,52+x+165*i,398,129,116);window(a,d,True,CTRL if i else c,'All bright' if i else 'Dark bar')
   if i:a.set_ylabel('')
  a=ax(f,52+x,590,295,112);vals=list(zip(*[win(d,True).T for d in ds]));pooled(a,vals,['0–20','20–40','40–60','Off'],c,'Target occupancy (%)',(0,123),holm([perm(*v0)for v0 in vals]));a.set_xlabel('Time window (s)');a.set_yticks([0,50,100])
  for i,lab0 in enumerate(['Dark bar','All bright']):note(f,125+x+85*i,575,'●  '+lab0,6.7,[c,CTRL][i])
  if no==4:
   vals=[[avg(d['target'][:,:,i],1)for d in ds]for i in (0,1,2)]
   v=vals[2];pval=holm([perm(*v0)for v0 in vals])[2]
  else:
   v=[df(d)for d in ds];pval=holm([perm(*v0)for v0 in [[avg(d['err'][:,:,5:],(1,2))for d in ds],[avg(d['sherr'][:,:,5:],(1,2))for d in ds],v]])[2]
  mark(f,'ij'[j],8+x,751)
  a=ax(f,52+x,776,142,104)
  if no==5:
   resampleplot(a,ds[1]);a.set_title('All bright');leg(a,'upper right',1,5.4)
  else:
   for i,d in enumerate(ds):
    out0=avg(d['target'][:,:,:2],1)
    for line0 in out0:a.plot([0,1],line0,c=[c,CTRL][i],lw=.65,alpha=.53)
    a.errorbar([0,1],avg(out0),se(out0),c=[c,CTRL][i],fmt='o-',lw=1.1,ms=3,capsize=2)
   a.set_xlim(-.3,1.3);a.set_xticks([0,1],['Observed','Shuffled']);a.set_ylim(0,80);a.set_ylabel('Target occupancy (%)')
  a=ax(f,247+x,776,100,104);zero(a)
  for i,r0 in enumerate(v):point(a,i,r0,[c,CTRL][i])
  a.set_ylim((-15,54) if no==4 else (-12,24));a.set_xticks([0,1],['Bar','Ctrl']);a.set_xlim(-.43,1.43)
  a.set_ylabel('Excess time (pp)'if no==4 else 'Error reduction (°)')
  bracket(a,0,1,46 if no==4 else 19,pval)
 save(f,'S'+str(no+4),pdf)
if __name__=='__main__':
 qs=[(openloop(k),c,n)for k,c,n in [('yg',G,'Grating'),('sw',S,'Bright bar')]]
 db={t:pair(t)for t in tags}
 prim=endpoints([perm(score(a),score(b))for a,b in db.values()])
 main(qs,db,prim)
 print('main',prim,flush=True)
 with PdfPages(here/'behavior.pdf',metadata={'Title':'Upright walking assays | Supplementary Figures 5–9'})as pdf:
  for i,args in enumerate(qs):openpage(pdf,i+1,*args)
  lightpage(pdf,db['light'],prim)
  for no,m in enumerate(['dark','random'],4):darkpage(pdf,[db[m+'-'+z]for z in ('front','back')],no)
 from rig import restore
 restore()
 print('done',flush=True)
