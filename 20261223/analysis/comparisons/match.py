from lib import *
import pickle
work=Path(sys.argv[1]) if len(sys.argv)>1 else out
trdir=Path(sys.argv[2]) if len(sys.argv)>2 else here/'outputs'
def match(tag):
 for d in [dict(ids=groups[tag],ctl=False),dict(ids=groups['bright'],ctl=True)]:
  for k in d['ids']:
   file=out/(('black' if d['ctl'] and tag=='light'else tag)+'_'+k+'.npz')
   rec=dict(np.load(file))
   if tag=='light':continue
   if 'windows' in rec:continue
   ph=pickle.load(open(work/(k+'.pkl'),'rb'))[0]
   schedules=groups[tag]if tag.startswith('random') and d['ctl']else [None]
   vals=[]
   for order in schedules:
    offsets=[q['start']for q in read(cache/(order+'_two_sectors.json'))['trials']]if order else [0]*10
    vv=[]
    for j,q in enumerate(ph):
     take=[]
     for index,period in [(0,'all'),(0,'last'),(1,'post'),(0,'first'),(0,'mid')]:
      dt,a=q['ph'][index][:2]
      if period=='all':w=dt
      else:
       # Use the actual position of the 60 s switch, including excluded frames.
       from report_paths import subject
       import pandas as pd
       if 'clock' not in q and (trdir/(k+'.pkl')).exists():
        if 'stored' not in locals() or stored!=k:
         traces=pickle.load(open(trdir/(k+'.pkl'),'rb'));stored=k
         meta=read(trdir/(k+'.json'))
        q['clock']=[meta[j]['t0'],meta[j]['t1']]
        q['times']=[traces[j][i]['t']+q['clock'][i] for i in range(2)]
       if 'clock' not in q:
        tab=pd.read_csv(sorted(subject(k).glob('*trial_??.csv'))[j])
        q['clock']=[tab.time_s[tab.state==st].iloc[0]for st in (1,2)]
        import quality
        q['times']=[quality.traj.state(tab,st,False,0.)['t']for st in (1,2)]
       start=q['clock'][1]-{'last':20,'first':60,'mid':40,'post':0}[period];t=q['times'][index]
       w=np.clip(np.minimum(t,start+20)-np.maximum(t-dt,start),0,None)
      angle=wrap(a+offsets[j])
      mask=abs(angle)>=135 if tag.endswith('back')else abs(angle)<30
      take.append(w@mask*100/w.sum())
     vv.append(take)
    vals.append(vv)
   np.testing.assert_allclose(avg(vals)[:,:3],rec.get('sectors',avg(vals)[:,:3]),atol=1e-5)
   rec['sectors']=avg(vals)[:,:3]
   rec['windows']=avg(vals)[:,[3,4,1,2]]
   np.testing.assert_allclose(rec['sectors'][:,0],rec['target'][:,0],atol=1e-6)
   if not d['ctl']:np.testing.assert_allclose(rec['sectors'][:,1],[q['back'if tag.endswith('back')else 'front']['tail']for q in read(cache/(k+'_two_sectors.json'))['trials']],atol=1e-5)
   np.savez_compressed(file,**rec)
   print(k,tag,avg(rec['sectors']),flush=True)
if __name__=='__main__':
 sys.path.insert(0,str(p))
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(4)as pool:list(pool.map(match,tags[1:]))
