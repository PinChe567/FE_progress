from plots2 import *
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator
from matplotlib.colors import to_rgb
import re
COLORS=['#275BAF','#CB5518','#007E70','#8147AC','#449c1c','#BC2C58','#907000','#138694']
def testcolor(d,i):
 return (['#526390','#b95c8a','#bc7100','#168268','#5d378b','#196486','#934319','#3a734b'] if d['ctl']else COLORS)[i]
def dotarea(t):return 10+90*np.asarray(t)
def yplot(tag,ds):
 back=tag.endswith('back')
 f=plt.figure(figsize=(14.2,6.8))
 for i,d in enumerate(ds):
  sc=d['sc'];data=d.get('repSc',sc[:,None]);x0=[barlabels(d),'末暗 20 s']
  base=.066+i*.511
  for j in range(2):
   for ph in range(2):
    a=f.add_axes([base+ph*.228,.585-.394*j,.185,.30])
    style(a,'偏好角（°）'if j else '','方向集中度 R₁'if not ph else '',x0[ph]+(' 60 s'if not ph else '')+(' · 行走'if j else ' · 全時'))
    w=data[:,:,:,1,ph,:].reshape(-1,5)
    ix=np.broadcast_to(np.arange(len(data))[:,None,None],data.shape[:3]).ravel()
    for l in np.argsort(-w[:,4]):
     t=w[l];c=testcolor(d,ix[l])
     if np.isfinite(t[1+j*2]+t[j*2]+t[4]):a.scatter(t[1+j*2],t[j*2],s=dotarea(t[4]),color=c,edgecolor='white',lw=.5,alpha=.78,clip_on=False)
    xangle(a,back);a.set_ylim(0,1.04);a.set_yticks(np.arange(5)/4)
  xx=.25+i*.508
  marks=[Line2D([],[],marker='o',markersize=7,markeredgecolor='white',linestyle='',color=testcolor(d,q),label=k) for q,k in enumerate(d['ids'])]
  f.legend(handles=marks,loc='center',bbox_to_anchor=(xx,.11),frameon=False,ncol=len(marks),fontsize=10,handlelength=.85,handletextpad=.28,columnspacing=.78)
  marks=[Line2D([],[],marker='o',markersize=np.sqrt(dotarea(r/100)),markeredgecolor='none',linestyle='',color='#647775',label=f'{r}%') for r in (0,25,50,75,100)]
  f.legend(handles=marks,loc='center',bbox_to_anchor=(xx+.035,.045),frameon=False,ncol=5,fontsize=9.3,handlelength=1.1,handletextpad=.25,columnspacing=.783)
  f.text(xx-.148,.045,'行走比例',fontsize=9.7,ha='center',va='center')
 f.add_artist(Line2D([.509,.509],[.045,.98],transform=f.transFigure,c=grid,lw=.9))
 save(f,pics/(tag+'_y.png'))
def wp(y):return holm([exact(col-y[:,-1])for col in y.T[:-1]])
def win(d,area=False):return avg(d['windows'] if area else d['w'][:,:,:,0],1)
def winplot(tag,ds):
 light=tag=='light';n=1 if light else 2
 f,ax=slabs(n,h=4.3)
 for j in range(n):
  area=not light and not j
  scale=100 if area else 1
  for i,d in enumerate(ds):
   y=win(d,area);a=ax[j][i][0];c=d['color']
   strip(a,y,c,['0–20','20–40','40–60','末暗 20 s'],'目標區佔時' if area else '方向集中度','目標區佔時（%）' if area else '方向集中度 R₁',(0,scale*1.53),'實驗時窗（s）')
   a.set_yticks(np.arange(5)*scale/4)
   a.spines['left'].set_bounds(0,scale);a.grid(False)
   for tick in [.25,.5,.75,1]:a.axhline(scale*tick,c=grid,lw=.48,zorder=-1)
   for idx,pv in enumerate(wp(y)):
    t=scale*(1.08+.165*(2-idx))
    a.plot([idx,idx,3,3],[t-.036*scale,t,t,t-.036*scale],color=ink,lw=.95,clip_on=False)
    a.text((idx+3)/2,t+.004*scale,f'{star(pv)}  p = {pv:.4f}',fontsize=9.4,color=ink,ha='center',va='bottom')
 save(f,pics/(tag+('_w'if light else '_win')+'.png'))
def within(a,b,pv):
 lo,hi=a.get_ylim();r=hi-lo
 y=hi+.025*r
 a.plot([0,0,1,1],[hi-.02*r,y,y,hi-.02*r],c=ink,lw=.9)
 a.text(.5,y+.008*r,f'{star(pv)}  p = {pv:.4f}',va='bottom',ha='center',fontsize=8.8)
 a.set_ylim(lo,hi+.26*r);a.spines['left'].set_bounds(lo,hi)
 a.set_yticks([val for val in a.get_yticks() if lo-1e-7<=val<=hi+1e-7]);a.set_ylim(lo,hi+.26*r)
def update(tag):
 ds=pair(tag)
 winplot(tag,ds)
 yplot(tag,ds)
 for k in (['ac','ab'] if tag=='light'else ['bi','bu','bb','bf','bw']):draw(tag,k,ds)
 print(tag,flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as pool:list(pool.map(update,tags))
