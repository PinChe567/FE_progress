from lib import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap,Normalize
from matplotlib.ticker import MaxNLocator
from matplotlib.patches import Circle
from matplotlib import font_manager as fm
from PIL import Image
import io
font=fm.FontProperties(fname='C:/Windows/Fonts/msjh.ttc').get_name()
ink='#203635';mute='#536a69';grid='#d9e4e2';blue='#176e9f';green='#007a68';rust='#b95229';gray='#576985';off='#927046'
plt.rcParams.update({'font.family':[font,'DejaVu Sans'],'font.size':11,'axes.titlesize':12,'axes.titleweight':'bold','axes.labelsize':10.8,'xtick.labelsize':10,'ytick.labelsize':10,'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':'#829796','xtick.color':mute,'ytick.color':mute,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'svg.fonttype':'path','pdf.fonttype':42})
cmap=LinearSegmentedColormap.from_list('range',['#184779','#479bd6','#fff2cf','#f19958','#a51438'])
flame=LinearSegmentedColormap.from_list('density',['#090305','#69100c','#da3921','#ffcd42','#fffddd'])
def barlabels(d):return ('全暗'if d['tag']=='light'else '全亮')if d['ctl']else '條紋'
def style(a,x,y,title=''):
 a.set_xlabel(x,labelpad=3);a.set_ylabel(y,labelpad=3)
 if title:a.set_title(title,pad=8)
 a.grid(axis='y',lw=.6,c=grid);a.set_axisbelow(True);a.tick_params(length=2.5)
 a.yaxis.set_major_locator(MaxNLocator(nbins=5))
def xangle(a,back=False):
 a.set_xlim(-180,180);a.set_xticks([-180,-90,0,90,180],['0','90','180','-90','0']if back else ['-180','-90','0','90','180'])
def curve(a,x,y,c,all=True,ls='-',lab=None,err=True):
 x=np.array(x);y=np.array(y)
 if all:
  for row in y:a.plot(x,row,color=c,lw=1,alpha=.27)
 mu=avg(y);a.plot(x,mu,color=c,lw=2,ls=ls,label=lab)
 if err:a.fill_between(x,mu-se(y),mu+se(y),color=c,alpha=.13,lw=0)
def strip(a,y,c,labels,title,unit,ylim=None,xname='實驗階段',connect=True):
 y=np.array(y);xx=np.arange(y.shape[1])
 style(a,xname,unit,title)
 for i,row in enumerate(y):
  xp=xx+(i-(len(y)-1)/2)*.18/max(1,len(y)-1)
  a.plot(xp,row,'o-' if connect else 'o',ms=4.5,lw=.8,alpha=.53,color=c,mec='white',mew=.35)
 a.errorbar(xx,avg(y),se(y),fmt='D-' if connect else 'D',ms=5.6,c=ink,lw=1.65,capsize=3,elinewidth=1.2)
 a.set_xticks(xx,labels);a.set_xlim(-.32,len(xx)-.68)
 if ylim:a.set_ylim(*ylim)
def heat(a,z,cl,title,x,y,lims=None,med=False,cb=True,extent=None,aspect='auto'):
 vals=np.hstack([np.array(g).ravel()for g in cl]);values=z;lbl=''
 if med:
  bins=np.quantile(vals[np.isfinite(vals)&(vals>0)],[0,.25,.5,.75,1])
  values=np.interp(z,bins,[0,.25,.5,.75,1]);values[z==0]=np.nan
  lims=(0,1)
 elif lims is None:lims=(np.nanmin(vals),np.nanmax(vals))
 a.set_title(title,pad=8);a.set_xlabel(x);a.set_ylabel(y)
 a.tick_params(length=2)
 im=a.imshow(values,cmap=cmap,origin='lower',aspect=aspect,vmin=lims[0],vmax=lims[1],extent=extent,interpolation='nearest')
 if cb:
  b=a.figure.colorbar(im,ax=a,pad=.025,fraction=.046,aspect=21)
  b.ax.tick_params(labelsize=8.5,length=1.7)
  if med:b.set_ticks([0,.25,.5,.75,1],labels=[f'{v:.2g}'for v in bins])
def phaseheat(a,ds,i,vals,yname,title,xname,lims=None,extent=None,med=False):
 heat(a,vals[i],vals,title,xname,yname,lims,med,extent=extent)
def save(fig,path):
 buff=io.BytesIO();fig.savefig(buff,format='png',dpi=133,facecolor='white')
 im=Image.open(buff).convert('RGB').quantize(224,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE);im.save(path,optimize=False);plt.close(fig)
def slabs(n,cols=1,h=2.75,pol=False):
 f=plt.figure(figsize=(14.2,n*h));g=f.add_gridspec(n,2,left=.062,right=.971,bottom=.58/(n*h),top=1-.41/(n*h),wspace=.20,hspace=1.05/(h-1.05))
 res=[]
 for i in range(n):
  both=[]
  for j in range(2):
   sub=g[i,j].subgridspec(1,cols,wspace=.48 if cols==2 else .54)
   both.append([f.add_subplot(sub[0,x],projection='polar'if pol else None)for x in range(cols)])
  res.append(both)
 f.add_artist(plt.Line2D([.509,.509],[.03,.97],transform=f.transFigure,lw=.9,color=grid))
 return f,res
def title(ax,t):ax.set_title(t,pad=7)
def synchronize(axes):
 lo=min(a.get_ylim()[0]for a in axes);hi=max(a.get_ylim()[1]for a in axes)
 for a in axes:a.set_ylim(lo,hi)
def draw_unit(a,mat,txt,back):
 g=a.imshow(mat,origin='lower',cmap=flame,vmin=0,vmax=.02,extent=(-1,1,-1,1),interpolation='nearest')
 ring=Circle((0,0),1,fc='none',ec='none');a.add_patch(ring);g.set_clip_path(ring)
 origin=1 if back else -1
 for factor in (-1,1):a.plot([0,factor*.707],[0,origin*.707],ls=(0,(3,3)),lw=.95,color='white')
 a.set_axis_off();a.set_title(txt,fontsize=10.5,pad=4)
 a.text(0,-1.18,'0°'if back else '180°',ha='center',fontsize=9)
def polar(a,arr,c,back,fold,lim):
 ang=(np.arange(13)-6)*np.pi/6+(np.pi if back and not fold else 0)
 a.set_theta_zero_location('N');a.set_theta_direction(-1)
 for ph,color in enumerate([c,off]):
  y=arr[:,ph];y=np.tile(y[:,:6]+y[:,6:],(1,2))if fold else y
  a.plot(ang,np.r_[avg(y),avg(y)[0]],c=color,lw=2,ls='--' if ph else '-',marker='.',ms=6)
 a.set_xticks([0,np.pi/2,np.pi,1.5*np.pi],['0°','90°','180°','-90°'])
 a.set_ylim(0,lim);a.set_yticks([lim/2,lim],[str(lim/2)+'%',str(lim)+'%'],fontsize=8);a.grid(color=grid)
def draw(tag,k,ds):
 back=tag.endswith('back');light=tag=='light'
 wd=45 if back else 30
 def dims(n,cols=1,h=2.75,pol=False):return slabs(n,cols,h,pol)
 if k in ('y','w','win'):
  from paired import yplot,winplot
  return (yplot if k=='y'else winplot)(tag,ds)
 if k=='unit':
  f,ax=dims(1,3,2.9)
  for i,d in enumerate(ds):
   for j,a in enumerate(ax[0][i]):draw_unit(a,avg(d['unit']) [j],['實驗 60 s','末段 20 s','末暗 20 s'][j],back)
 elif k=='trace':
  f,ax=dims(1,h=4.0)
  for i,d in enumerate(ds):
   a=ax[0][i][0];c=d['color'];z=d['trace'];time=np.arange(60)+.5
   if 'repTrace'in d:rows=d['repTrace'].reshape(-1,60)
   else:rows=z.reshape(-1,60)
   for zz in rows:
    val=np.angle(zz,deg=True);val[1:][abs(np.diff(val))>180]=np.nan
    a.plot(val,time,color=c,alpha=.13 if len(rows)<50 else .08,lw=.85)
   animal=avg(z,1);mu=avg(animal);m=np.angle(mu,deg=True)
   err=se(np.angle(animal*np.conj(mu),deg=True))
   a.errorbar(m,time,xerr=err,fmt='o',ms=2.6,c=c,elinewidth=1,capsize=1)
   a.axvspan(-wd,wd,fc=c,alpha=.06);a.axvline(0,c=ink,lw=1,ls='--')
   style(a,'條紋方位（°）' if not i else '虛擬方位（°）','實驗開始後時間（s）','逐次軌跡與每秒圓形平均');xangle(a,back);a.set_ylim(60,0)
 elif k=='df':
  f,ax=dims(1,h=3.05)
  for i,d in enumerate(ds):
   a=ax[0][i][0];style(a,'實驗開始後時間（s）','距目標的最短角距（°）',f'10–60 s 平均改善 {avg(df(d)):+.1f}°')
   for key,c,ls,name in [('err',d['color'],'-','原順序'),('sherr',off,'--','打亂起始角')]:curve(a,np.arange(1,60,2),avg(d[key],1),c,False,ls,name)
   a.axvline(10,ls=':',c=ink);a.set_xlim(0,60);a.set_ylim(0,180);a.legend(frameon=False,ncol=2,loc='upper right',fontsize=9)
 elif k in ('v','bc'):
  f,ax=dims(3 if k=='v'else 1,h=2.55 if k=='v'else 2.35)
  for j,line in enumerate(ax):
   vals=[d['target'][:,:,2] if k=='bc'else (d['all'][:,:,0,0] if j==0 else d['w'][:,:,j+1,0])for d in ds]
   for i,d in enumerate(ds):
    a=line[i][0];v0=vals[i]
    t=(['全期 60 s','末段 20 s','末暗 20 s'][j]+' · R₁') if k=='v' else f'高於打亂 {np.sum(v0>0)}/{v0.size} 次 · 差值（百分點）'
    heat(a,v0[::-1],vals,t,'試次編號','果蠅編號',(-100,100)if k=='bc'else(0,1))
    a.set_yticks(range(len(d['ids'])),d['ids'][::-1]);a.set_xticks(range(10),range(1,11))
    for row,y in enumerate(v0[::-1]):
     for col,val in enumerate(y):a.text(col,row,f'{val:.2f}'if k=='v'else f'{val:+.1f}',ha='center',va='center',fontsize=8.4,c='white'if (abs(val)>.56*100 if k=='bc'else val<.18 or val>.78)else ink)
 elif k in ['x','be','bb','bd','bh','ac','bi','bu','speed','bw','ab']:
  series=[]
  for i,d in enumerate(ds):
   c=d['color'];t=d.get('target');m=d['m'];w=d['w'];x0=[barlabels(d),'末暗']
   if k in ['x','be']:
    val=avg(w[:,:,2,0]-w[:,:,3,0],1)if k=='x'else avg(t[:,:,2],1)
    s=[(val,None,'末段 − 末暗'if k=='x'else '原順序 − 打亂','集中度差 ΔR₁' if k=='x'else '佔時差（百分點）',None,'果蠅編號')]
   if k=='bb':s=[(avg(t[:,:,:2],1),[barlabels(d),'打亂'],f'平均差 {np.mean(t[:,:,2]):+.2f} 個百分點','目標區佔時（%）',(0,80),'轉向順序')]
   if k=='bd':s=[(avg(t[:,:,:2],1).T,d['ids'],'每隻的實測與打亂','目標區佔時（%）',(0,75),'果蠅編號'),(d['hd'],None,'方位分布','佔時（%／10°）',None,'方位（°）')]
   if k=='bh':s=[(t[:,:,j],range(1,11),t0,unit,lim,'試次編號')for j,t0,unit,lim in [(2,'相對打亂的增量','佔時差（百分點）',(-100,100)),(0,'全部時間','目標區佔時（%）',(0,100)),(3,'行走期間','目標區佔時（%）',(0,100))]]
   if k in ['ac','bi']:
    s=[]
    for j,win in enumerate(['全期 60 s','末段 20 s']):
     for ix,name in enumerate(['全時','行走']):
      y=m[:,:,j,ix];s.append((y,x0,name+' · '+win+f'　比值 {avg(y[:,0])/avg(y[:,1]):.2f}','方向集中度 R₁',(0,1.07),'實驗階段'))
   if k=='ab':
    y=avg(d['cv'],1)
    s=[(y[:,[j,2],q],x0,t0,'峰位差（°）'if q else '後半方向維持分數',(0,180)if q else (-1,1),'實驗階段')for j,q,t0 in [(0,0,'前 30 s 預測後 30 s'),(1,0,'前 10 s 預測後 10 s'),(1,1,'兩半峰位差 · 各 10 s')]]
   if k=='bu':s=[(m[:,:,2,j],x0,t0,unit,lim,'實驗階段')for j,(t0,unit,lim)in enumerate([('全時方向','方向集中度 R₁',(0,1.04)),('行走方向','方向集中度 R₁',(0,1.04)),('軸向偏好','軸向集中度 R₂',(0,1.04)),('有效行走','行走比例（%）',(0,104)),('平移速率','平移速率（mm/s）',None)])]
   if k=='bw':
    s=[]
    for j,(t0,unit) in enumerate([('停留比例','佔時（%）'),('淨前進','位移（mm）'),('前進距離','距離（mm）'),('後退距離','距離（mm）')]):
     for h in range(2):s.append((d['bw'][:,:,h,j],x0,('區外'if h else '區內')+' · '+t0,unit,None,'實驗階段'))
   if k=='speed':
    s=[]
    for j,(t0,unit) in enumerate([('行走時前進','速率（mm/s）'),('轉向時旋轉','角速率（°/s）'),('全時平移','速率（mm/s）'),('全時旋轉','角速率（°/s）')]):
     for h in range(2):s.append((d['speed'][:,h,j],['全部','快 50%','快 20%'],(x0[h])+' · '+t0,unit,None,'取樣速率範圍'))
   series.append(s)
  cols=2 if len(s)>1 else 1;f,ax=dims(math.ceil(len(s)/cols),cols,h=3.1 if k in ('ac','ab','bi','bu','bb','bw') else 2.75)
  for j in range(len(ax)*cols):
   axes=[ax[j//cols][i][j%cols]for i in range(2)]
   if j>=len(s):
    for i,a in enumerate(axes):
     a.axis('off');a.text(.08,.5,'每條細線代表一隻果蠅\n深色菱形為平均 ± SEM'if k!='bh'else '細線為各隻果蠅\n粗線與色帶為平均 ± SEM',va='center',transform=a.transAxes,color=mute)
    continue
   for i,(a,d)in enumerate(zip(axes,ds)):
    y,labs,t0,unit,lim,xx=series[i][j];c=d['color']
    if k in ['x','be']:
     style(a,xx,unit,t0);a.bar(d['ids'],y,color=c,width=.52);a.axhline(0,color=ink,lw=.8)
    elif k=='bd':
     style(a,xx,unit,t0)
     if not j:
      ix=np.arange(len(labs));a.bar(ix-.15,y[0],.3,color=c);a.bar(ix+.15,y[1],.3,color=off);a.set_xticks(ix,labs)
     else:
      a.axvspan(-wd,wd,fc=c,alpha=.1);curve(a,np.arange(-180,180,10),y,c);xangle(a,back);a.set_ylim(bottom=0)
    elif k=='bh':
     style(a,xx,unit,t0);curve(a,labs,y,c);a.set_xticks(list(labs));a.set_ylim(*lim)
    else:strip(a,y,c,labs,t0,unit,lim,xx)
   synchronize(axes)
   if k in ('ac','ab','bi','bu','bb','bw'):
    from paired import within
    for i,a in enumerate(axes):
     raw=np.array([exact(rec[0][:,0]-rec[0][:,1])for rec in series[i]])
     pv=raw.copy() if len(raw)==1 else holm(raw)
     if k=='ab':pv=np.r_[holm(raw[:2]),raw[2]]
     if k in ('ac','bi'):pv[0:2]=holm([exact(rec[0][:,0]-rec[0][:,1])for rec in series[i][:2]]);pv[2:4]=holm([exact(rec[0][:,0]-rec[0][:,1])for rec in series[i][2:]])
     within(a,None,pv[j])

 elif k in ['ak','bl','hist0','hist1','hist2']:
  if k=='ak':n=3;cols=1
  elif k=='bl':n=2;cols=1
  else:n=2;cols=2
  f,ax=dims(n,cols,2.7)
  for j,line in enumerate(ax):
   for l in range(cols):
    hists=k.startswith('hist')
    metric=int(k[-1])if hists else None
    vals=[d['ten'][:,:,[0,1,3][j]][::-1]if k=='ak'else avg(d['h10'][:,j])if k=='bl'else avg(d['hist'+str(metric+j*3)][:,l])for d in ds]
    for i,d in enumerate(ds):
     a=line[i][l]
     if k=='ak':
      heat(a,vals[i],vals,['全時 R₁','行走 R₁','行走比例（%）'][j],'距末暗期起點（s）','果蠅編號',(0,100 if j==2 else 1),extent=(-60,20,0,len(d['ids'])))
      a.set_yticks(np.arange(len(d['ids']))+.5,d['ids'][::-1]);a.axvline(0,c=ink,lw=1.5)
     elif k=='bl':
      heat(a,vals[i],vals,('末暗'if j else barlabels(d))+' · 佔時（%／10°）','方位（°）','統計時窗',med=True,extent=(-180,180,0,2))
      a.set_yticks([.5,1.5],['全期','末 20 s' if not j else '首 20 s']);xangle(a,back)
     else:
      t0=('末暗'if l else barlabels(d))+' · 佔時（%）'
      ylab=['平移速率（mm/s）','角速率（°/s）','速率比（mm/°）'][metric]
      xlab='身體平移方向（°）' if j else ('虛擬方位（°）'if i else '暗條方位（°）')
      hi=[45,420,40][metric]
      heat(a,vals[i],vals,t0,xlab,ylab,med=True,extent=(-180,180,0,hi))
      if metric==2:a.set_yticks([0,10,20,30,40],['0','0.046','0.31','1.77','10'])
      xangle(a,back and not j)
 elif k=='z':
  f,ax=dims(2 if k=='y'else 3,2,h=2.88)
  for i,d in enumerate(ds):
   sc=d['sc'];c=d['color'];x0=[barlabels(d),'末暗']
   for h in (0,1):
     w=sc[:,:,h].reshape(-1,2,5);yes=int((w[:,0,0]>w[:,1,0]).sum())
     a=ax[0][i][h];style(a,'末暗 R₁','實驗 R₁',('全期'if h else '末段')+f' · 比值 > 1　{yes}/{len(w)}')
     a.plot([0,1],[0,1],color=mute,ls='--',lw=1);a.scatter(w[:,1,0],w[:,0,0],s=16,c=c,alpha=.64);a.set_xlim(0,1);a.set_ylim(0,1.02)
     for ph in (0,1):
      a=ax[ph+1][i][h];style(a,'行走比例（%）','方向集中度 R₁',x0[ph]+(' · 全期'if h else ' · 等長窗'))
      a.scatter(w[:,ph,4]*100,w[:,ph,0],s=16,c=c,alpha=.64);a.set_xlim(0,100);a.set_ylim(0,1.02)
 elif k=='bf':
  f,ax=dims(2,2,h=3.23);bp=[[],[]]
  for i,d in enumerate(ds):
   x=np.arange(-177.5,180,5)
   for j in range(2):
    width=10 if j else wd;t0='20 Hz · ±10°' if j else f'時間加權 · ±{wd}°'
    y=d['bf'][:,j];a,b=ax[j][i];style(a,'目標方位（°）','佔時（%／5°）',t0)
    a.axvspan(-width,width,color=d['color'],alpha=.10);curve(a,x,y,d['color']);xangle(a,back);a.set_ylim(bottom=0)
    ins=y[:,abs(x)<width].sum(1);data=np.c_[ins/(2*width),(100-ins)/(360-2*width)]
    bp[i].append(exact(data[:,0]-data[:,1]))
    strip(b,data,d['color'],['區內','區外'],f'{avg(data)[0]:.3f} ／ {avg(data)[1]:.3f}','平均佔時（%／°）',xname='相對於目標區')
    b.set_ylim(bottom=0)
  for line in ax:
   for j in [0,1]:synchronize([line[0][j],line[1][j]])
  from paired import within
  for j,line in enumerate(ax):
   for i in range(2):within(line[i][1],None,holm(bp[i])[j])
 elif k in ['bv','fold']:
  f,ax=dims(1,1,h=3.5,pol=True)
  for i,d in enumerate(ds):polar(ax[0][i][0],d['polar'],d['color'],back,k=='fold',50 if k=='fold'else 35)
 elif k=='bx':
  f,ax=dims(2,2,h=2.85)
  for j in range(2):
   for l,key in enumerate(['velocity','duration']):
    for i,d in enumerate(ds):
     a=ax[j][i][l];style(a,'身體平移方向（°）'if j else '方位（°）','平移速率（mm/s）'if not l else '每隻觀察時間（s）',['平均速率','觀察時間'][l])
     for num in [0,1]:curve(a,np.arange(-170,180,20),d[key][:,num,j],off if num else d['color'],False,'--' if num else '-')
     xangle(a,back and not j);a.set_ylim(bottom=0)
    synchronize([line[l]for line in ax[j]])
 elif k=='ap':
  f,ax=dims(2,2,h=2.8)
  for j in range(2):
   for l in range(2):
    for i,d in enumerate(ds):
     a=ax[j][i][l];style(a,'實驗開始後時間（s）',['平移速率（mm/s）','角速率（°/s）'][l],['原始','平滑後'][j]+['平移','轉向'][l])
     curve(a,np.arange(80)+.5,avg(d['prof'][:,:,:,2*j+l],1),d['color']);a.axvspan(60,80,color=off,alpha=.1);a.set_xlim(0,80);a.set_ylim(bottom=0)
    synchronize([line[l]for line in ax[j]])
 elif k in ['xy','ang','dens','sp']:
  f,ax=dims(2,2,h=3.7 if k=='xy'else 2.85)
  vals=[[avg(d[k+str(col)])for col in range(4)]for d in ds]
  for j in range(4):
   t0=['全期 60 s','末段 20 s','末暗 · 自身峰','末暗 · 沿用末段峰'][j]
   for i,d in enumerate(ds):
    a=ax[j//2][i][j%2];z=d[k+str(j)];x0=20 if j else 60
    if k=='xy':
     style(a,'橫向位移（mm）','縱向位移（mm）',t0)
     for line in z:a.plot(line.real,line.imag,color=d['color'],lw=1.2,alpha=.45)
     mu=avg(z);a.plot(mu.real,mu.imag,color=ink,lw=2);a.set_xlim(-50,50);a.set_ylim(-50,150);a.set_aspect('equal',adjustable='box');a.scatter(0,0,c=rust,s=14,zorder=5)
    elif k=='ang':
     style(a,'時窗起點後時間（s）','相對峰位（°）',t0)
     for l,line in enumerate([*z,avg(z)]):
      y=np.angle(line,deg=True);y[1:][abs(np.diff(y))>180]=np.nan
      a.plot(np.arange(x0)+.5,y,c=ink if l==len(z)else d['color'],lw=2 if l==len(z)else 1,alpha=1 if l==len(z)else .42)
     a.set_ylim(-180,180);a.set_yticks([-180,-90,0,90,180]);a.set_xlim(0,x0)
    elif k=='dens':
     heat(a,vals[i][j],sum(vals,[]),t0+'（%）','時窗起點後時間（s）','相對峰位（°）',med=True,extent=(0,x0,-185,175))
    else:
     heat(a,vals[i][j],sum(vals,[]),t0+'（%）','相對峰位（°）','平移速率（mm/s）',med=True,extent=(-185,175,0,30))
 else:raise ValueError(k)
 save(f,pics/(tag+'_'+k+'.png'))
def job(tag):
 ds=pair(tag)
 codes=['unit','v','w','x','y','z','ab','ac','xy','ang','dens','sp','ak','ap','speed']if tag=='light'else ['unit','win','trace','bb','bc','bd','be','bf','bh','bi','ak','bl','hist0','hist1','hist2','y','bu','bw','bv','bx','speed']+(['df']if tag.startswith('random')else [])
 for k in codes:
  draw(tag,k,ds);print(tag,k,flush=True)
 if tag.endswith('front'):
  combos=[]
  for i,b in enumerate(pair(tag.replace('front','back'))):
   a=ds[i];polar0=np.roll(b['polar'],6,-1)
   combo=dict(a)
   combo['polar']=np.vstack([a['polar'],polar0])if i==0 else (a['polar']+polar0)/2
   combos.append(combo)
  draw(tag,'fold',combos)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(4)as pool:list(pool.map(job,tags))
