from calc import *
def read_raw(k):
 items=[]
 for i,file in enumerate(sorted(subject(k).glob('*trial_??.csv'))):
  d=pd.read_csv(file)
  t,st,theta,x,y,dt=d[['time_s','state','z_az_deg','x_mm','y_mm','delta_time_s']].to_numpy(float).T
  gap=np.diff(t,prepend=np.nan);good=(np.isfinite([t,st,theta,x,y,dt,gap]).all(0)&(gap>0)&(gap<=.05)&(dt>0)&(dt<=.05)&(abs(gap-dt)<=.001)&np.r_[False,np.isfinite(theta[:-1])&(st[1:]==st[:-1])])
  turn=np.abs(wrap(np.diff(theta,prepend=np.nan)))
  row=[]
  for num in (1,2):
   ix=np.flatnonzero(good&(st==num));start=t[st==num][0];tt=t[ix]-start;w=np.minimum(dt[ix],tt)
   fw=y[ix]/dt[ix]>.5
   edges=np.r_[0,1+np.flatnonzero((np.diff(ix)!=1)|(fw[1:]!=fw[:-1]))]
   walk=fw&np.repeat(np.add.reduceat(w,edges)>=.2,np.diff(np.r_[edges,len(ix)]))
   speed=np.hypot(x[ix],y[ix])/dt[ix];yaw=turn[ix]/dt[ix]
   pos=circ(-theta[ix])
   row.append((tt,w,walk,speed,yaw,pos,np.rad2deg(np.arctan2(x[ix],y[ix])),y[ix],t[st==2][0]-start))
  items.append(row)
 return items
def moments(raw,ofs,light):
 sums=[];bw=[]
 for j,(on,off)in enumerate(raw):
  edge=min(on[0][-1],off[0][-1]);ph=[];regions=[]
  for num,(t,dt,walk,speed,yaw,pos,step,dy,g)in enumerate((on,off)):
   z=pos*circ(ofs[j])
   def clip(l,h):return np.maximum(0,np.minimum(t,h)-np.maximum(t-dt,l))
   def roll(w):return np.array([w@z,(w*walk)@z,w@(z*z),w.sum(),w@walk,w@speed,w@yaw])
   st=g-20 if not num else 0
   ph.append([roll(dt),roll(clip(st,st+20)),roll(clip(0,edge))]+[roll(dt*((t>=i)&(t<i+10)))for i in range(0,60,10)])
   r=[]
   for box in (z.real>np.cos(np.pi/6),z.real<=np.cos(np.pi*.75)):
    r.append([[dt[m].sum()*100/dt.sum(),dy[m].sum(),np.maximum(dy[m],0).sum(),-np.minimum(dy[m],0).sum()]for m in (box,~box)])
   regions.append(r)
  bw.append(regions);sums.append(ph)
 sums=np.array(sums)
 def reduce(a,match):
  n=a[:,3].real;w=a[:,4].real
  active=(w>0)&(match[:,4].real>0)
  def leng(v,d):
   if not len(d)or not d.sum():return np.nan
   return np.mean(abs(v)/d)if light else abs(v.sum())/d.sum()
  return [leng(a[:,0],n),leng(a[active,1],w[active]),leng(a[:,2],n),100*avg(w/n),avg(a[:,5].real/n),avg(a[:,6].real/n)]
 mt=np.array([[reduce(sums[:,i,j],sums[:,1-i if j==2 else i,j])for j in range(9)]for i in range(2)])
 return mt,np.mean(bw,0)
def calc_one(k):
 import gc
 sessions,speed=pickle.load(open(out/(k+'.pkl'),'rb'))
 blank=k in groups['bright'];light=k in groups['black']+groups['light']+['L01']
 raw=read_raw(k)
 tags=['dark-front','dark-back','random-front','random-back'] if blank else ['excluded' if k=='L01'else next(g for g in groups if k in groups[g])]
 if not light and not blank:sec=read(cache/(k+'_two_sectors.json'))['trials']
 if not light and not blank:bk=np.load(cache/(k+'_scales.npz'))
 for tag in tags:
  back=tag.endswith('back');zone='back' if back else 'front';s0=180 if back else 0;wd=45 if back else 30
  rnd=tag.startswith('random')
  schedules=groups[tag]if (blank and rnd)else [None]
  allsets=[]
  for schedule in schedules:
   ofs=[v['start']for v in read(cache/(schedule+'_two_sectors.json'))['trials']]if schedule else [0]*10
   m,bw=moments(raw,ofs,light)
   if (cache/(k+'_moments.json')).exists():
    for ii,phase in enumerate(['on','off']):
     ref=read(cache/(k+'_moments.json'))[phase]
     for jj,name in enumerate(['full','win','pair']):
      np.testing.assert_allclose(m[ii,jj,:3],ref[name]['y'][:3],atol=1e-6)
   def arr(name):return np.stack([q[name]for q in sessions])
   result=dict(m=m,bw=bw[:,int(back)],speed=speed,ten=np.vstack([m[0,3:9],m[1,3:5]]))
   for field in ('w','all','prof','sc'):result[field]=arr(field)
   result['sc'][:,:,:,[1,3]]=wrap(result['sc'][:,:,:,[1,3]]+np.array(ofs)[:,None,None,None]-s0)
   vec=arr('vectors')*circ(np.array(ofs)[:,None]-s0)
   mats=[];rr=[]
   for sl in [slice(0,46),slice(40,46),slice(46,52)]:
    z=vec[:,sl];z=z[np.isfinite(z)]
    mats.append(np.histogram2d(z.real,z.imag,bins=[np.linspace(-1,1,22)]*2)[0]/len(z))
    rr.append(np.mean(abs(z)))
   result['unit']=np.array(mats);result['r15']=rr
   if light:
    result['cv']=arr('cv')
    for j in range(4):
     for pre in ['xy','ang','dens','sp']:result[pre+str(j)]=avg(arr(pre+str(j)))
     if j in [0,1]:
      result['peaks'+str(j)]=arr('sc')[:,1-j,0,1]
   else:
    # Reapply a matched start only to control recordings. The recorded stimulus already contains its start.
    theta=wrap(arr('theta')+np.array(ofs)[:,None]-s0)
    result['trace']=avg(circ(theta).reshape(10,60,50),2)
    result['err']=avg(abs(theta).reshape(10,30,100),2)
    if rnd:
     starts=np.array(ofs)if blank else arr('initial')
     perm=wrap(theta[:,None,:]+starts[None,:,None]-starts[:,None,None])
     result['sherr']=avg(avg(abs(perm),1).reshape(10,30,100),2)
    stats=[];hists=[];flags=[]
    for j,(q,shift) in enumerate(zip(sessions,ofs)):
     dt,a,step,sp,turn,ratio,fw,walk,w,r=q['ph'][0]
     mask=abs(wrap(a+shift-s0))<=wd if back else abs(wrap(a+shift))<wd
     occ=100*(dt@mask)/dt.sum()
     if blank:ctrl=q['null'+str(shift)][int(back)]
     else:
      ctrl=sec[j][zone]['null'];assert abs(occ-sec[j][zone]['obs'])<1e-5
     stats.append([occ,ctrl,occ-ctrl,100*(dt*walk)@mask/(dt@walk)])
     hists.append([histogram(wrap(r+shift-s0),w,72),histogram(wrap(q['hz']+shift-s0),np.ones(len(q['hz'])),72)])
     flags.append(histogram(wrap(a+shift-s0),dt,36,True))
    result.update(target=np.array(stats),bf=avg(hists),hd=avg(flags))
    polar=[];h10=[];heat=[];duration=[];velocity=[]
    for num,ph in enumerate(['on','off']):
     Q=np.concatenate([a['ph'][num] for a in sessions],1)
     shift=np.repeat(ofs,[a['ph'][num].shape[1] for a in sessions])
     dt,az,body,spd,yaw,rate,dy,walk,w,r=Q
     # Use the notebook's step-level measures for yaw, speed ratio and body direction.
     if blank:
      aa=np.concatenate([np.array([e[num][1],e[num][6],e[num][3],e[num][4]])for e in raw],1)
      assert len(dt)==len(aa[0]) and np.allclose(dt,aa[0])
      _,body,bs,yaw=aa;rate=np.divide(bs,yaw,out=np.full_like(bs,np.nan),where=yaw>1e-6)
     else:
      b=bk['book_'+ph];assert np.allclose(b[0],dt);body,bs,yaw,rate=b[3:7]
     az=wrap(az+shift-s0);r=wrap(r+shift-s0)
     polar.append(histogram(r,dt,12,True))
     endwt=[]
     for j,q in enumerate(sessions):
      t=raw[j][num][0];st=raw[j][num][-1]-20 if num==0 else 0
      wq=q['ph'][num][0]
      endwt.append(np.maximum(0,np.minimum(t,st+20)-np.maximum(t-wq,st)))
     h10.append([histogram(az,ww,36,True) for ww in (dt,np.concatenate(endwt))])
     mats=[];seconds=[];speeds=[]
     for idx,direction in enumerate([az,body]):
      use=(bs>.5)&np.isfinite(body)if idx else np.ones(len(dt),bool)
      e=np.linspace(-180,180,19)
      t0=np.histogram(direction[use],e,weights=dt[use])[0];seconds.append(t0)
      speeds.append(np.histogram(direction[use],e,weights=(spd*dt)[use])[0]/t0)
      for metric,(y,mx,nx) in enumerate([(spd,45,36),(yaw,420,18),(rate,10,18)]):
       angle=direction if metric==0 or idx else r
       ix=use&np.isfinite(y)
       # Last bin includes the tail. Log axis for speed/turn ratio only.
       ye=np.linspace(0,mx,41)if metric!=2 else np.geomspace(.01,mx+.01,41)-.01
       h=np.histogram2d(np.clip(y[ix],0,mx-1e-9),angle[ix],bins=[ye,np.linspace(-180,180,nx+1)],weights=dt[ix])[0]
       mats.append(100*h/h.sum())
     duration.append(seconds);velocity.append(speeds);heat.append(mats)
    result.update(polar=np.array(polar),h10=np.array(h10),duration=np.array(duration),velocity=np.array(velocity))
    for i in range(6):result['hist'+str(i)]=np.array([hh[i]for hh in heat])
   allsets.append(result)
  totals={key:avg([d[key]for d in allsets]) for key in allsets[0]}
  if len(allsets)>1:
   totals['repTrace']=np.stack([d['trace']for d in allsets])
   totals['repSc']=np.stack([d['sc']for d in allsets])
  np.savez_compressed(out/(tag+'_'+k+'.npz'),**totals)
  print('ready',tag,k,flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 keys=sum([groups[g]for g in ['bright','black','light','dark-front','dark-back','random-front','random-back']],[])
 with ProcessPoolExecutor(4)as pool:list(pool.map(calc_one,sys.argv[1:]or keys))
