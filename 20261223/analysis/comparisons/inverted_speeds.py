"""Motor speeds of the single inverted test. Time-weighted upper fractions, independent ranks."""
from pathlib import Path
import sys,json,numpy as np
def compute(base):
    sys.path.insert(0,str(base))
    from quality import traj,omega
    data=base.parents[1]/'data'/'final data'
    control=json.loads((base/'_final'/'motion22.json').read_text('utf8'))
    output={}
    for key,folder,length in [('bar','one dimensional experiment/20261222/one_d_test_01',60.),('grid','light grid/20261222/light_grid_optomotor_test_01',255.)]:
        rows=[]
        for k,file in enumerate(sorted((data/folder).glob('*_trial_??.csv'))):
            q=traj.state(traj.load(file),1,False,0.)
            d=traj.clip_weights(q['t']-3.,q['dt'],0,length)
            vals=[]
            for velocity in (q['speed'],np.abs(omega(q))):
                m=(d>0)&np.isfinite(velocity)
                assert np.isclose(d[m].sum(),d.sum())
                order=np.argsort(-velocity[m],kind='stable')
                speed=velocity[m][order]; weight=d[m][order]
                start=np.r_[0.,np.cumsum(weight)[:-1]]
                for frac in (1.,.5,.2):
                    take=np.clip(weight.sum()*frac-start,0.,weight)
                    assert np.isclose(take.sum(),weight.sum()*frac)
                    vals.append(float(np.average(speed,weights=take)))
                assert vals[-1]>=vals[-2]>=vals[-3]
            if key=='bar':
                assert np.allclose([vals[0],vals[3]],control[k]['avg'],atol=.000006)
            print(key,k+1,'coverage',round(d.sum()/length,4),'speed',np.round(vals,3))
            rows.append(dict(trial=k+1,valid=float(d.sum()),values=vals))
        assert len(rows)==(5 if key=='bar' else 3)
        output[key]={'rows':rows,'mean':np.mean([row['values'] for row in rows],0).tolist()}
        print(key,'mean',np.round(output[key]['mean'],4))
    output['video']=max((r for r in output['bar']['rows'] if r['valid']>=.95*60),key=lambda r:r['values'][0])['trial']
    return output
if __name__=='__main__':
    base=Path(__file__).resolve().parents[1]
    (base/'_final'/'inverted_speeds.json').write_text(json.dumps(compute(base),ensure_ascii=False,indent=2,allow_nan=False),'utf8')
