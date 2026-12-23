"""Fly-level panels for the revised December 23 report. New files are separate from uncurated source panels."""
from plots2 import np,plt,style,save,slabs,strip,heat,ink,grid,off,avg,se
from lib import read,cache,groups,tags,perm,exact,holm,star,pair,here,openloop,df
from pathlib import Path
import json
def chartset(where):
    where.mkdir(exist_ok=True,parents=True)
    def finish(fig,name):
        save(fig,where/(name+'.png'))
    tests={}
    def report(key,raw):
        ps=holm(raw)
        tests[key]=dict(raw=np.asarray(raw).tolist(),holm=ps.tolist())
        return ps
    for mode in ('yg','sw'):
        j=read(cache/'revision20'/(mode+'_stats.json'))
        fig,axes=plt.subplots(1,3,figsize=(13.8,3.55),sharey=True)
        fig.subplots_adjust(left=.061,right=.988,top=.87,bottom=.22,wspace=.12)
        def vec(r,k):
            x,y=r['epoch'] if k=='epoch' else r['correlations'][k][:2]
            return np.array([x,y,x*x])
        for a,key,lab in zip(axes,('epoch','all','fast'),('移動段均值（每 5 秒一點）','移動期全部有效幀','絕對轉速最快的 5% 幀')):
            yy=np.array([vec(f['pair'][1],key) for f in j['flies']])
            before=np.array([vec(f['pair'][0],key)for f in j['flies']])
            np.testing.assert_allclose(yy,before,atol=1e-7)
            print(mode,key,avg(yy).round(3))
            style(a,'統計指標','係數（無單位）' if key=='epoch'else '',lab)
            xs=np.arange(3)
            c='#087366'
            for i,v in enumerate(yy):a.scatter(xs+np.linspace(-.21,.21,len(yy))[i],v,s=21,c=c,alpha=.50,edgecolor='white',linewidth=.4,zorder=2)
            a.errorbar(xs,avg(yy),se(yy),fmt='D',c=ink,capsize=4,ms=5,lw=1.4,zorder=3)
            for h,r in enumerate(avg(yy)):a.text(h,.96,f'{r:.3f}',color=ink,ha='center',weight='bold',fontsize=10)
            a.set(ylim=(-.15,1.06),xlim=(-.51,2.51));a.set_xticks(xs,['Pearson r','Spearman ρ','R²']);a.set_yticks([0,.25,.5,.75,1])
            a.axhline(0,c='#91a59f',lw=.7)
        finish(fig,mode+'_F')
    db={tg:pair(tg) for tg in tags}
    ds=db['light']
    w=[avg(h['w'][:,:,:,0],1)for h in ds]
    pv=report('W',[perm(a,b) for a,b in zip(*[y.T for y in w])])
    fig,a=plt.subplots(figsize=(9.5,3.6));fig.subplots_adjust(left=.10,right=.98,bottom=.195,top=.86)
    style(a,'實驗時窗（s）','方向集中度 R₁')
    a.axvspan(2.5,3.45,color='#f5f2ee')
    for i,(y,c,lab) in enumerate(zip(w,['#096da9','#bd592a'],['Light bar','All dark'])):
        xs=np.arange(4)+(i-.5)*.17
        for v0 in y:a.plot(xs,v0,c=c,lw=.78,alpha=.21)
        a.errorbar(xs,avg(y),se(y),c=c,fmt='o-' if not i else 's-',lw=2,capsize=4,ms=6,label=lab+'   N = 8',zorder=5)
    a.set_xlim(-.44,3.44);a.set_ylim(0,1.21);a.set_yticks([0,.25,.5,.75,1]);a.spines['left'].set_bounds(0,1)
    a.set_xticks(range(4),['0–20','20–40','40–60','末暗 20 s'])
    for i,q in enumerate(pv):
        a.plot([i-.10,i-.10,i+.10,i+.10],[1.015,1.045,1.045,1.015],lw=1.05,c=ink)
        a.text(i,1.078,f'{star(q)}   p = {q:.4f}',fontsize=9.5,color=ink,ha='center')
    a.legend(ncol=2,frameon=False,loc='lower center',bbox_to_anchor=(.5,1.004))
    finish(fig,'W')
    f,ax=slabs(1,2,h=3.62)
    for qi,h in enumerate(ds):
        y=avg(h['cv'],1)[:,1:3,:]
        for j in range(2):
            a=ax[0][qi][j]
            val=y[:,:,j];p0=exact(val[:,0]-val[:,1])
            tests['AB'+str(qi)+str(j)]=float(p0)
            strip(a,val,h['color'],['末段 20 s','末暗 20 s'],'方向維持' if not j else '峰位偏移','後半平均餘弦' if not j else '兩半峰位差（°）',xname='試驗階段')
            top=180 if j else 1
            ticks=[0,45,90,135,180]if j else [-1,-.5,0,.5,1]
            a.set_yticks(ticks);a.set_ylim(ticks[0],top*(1.29 if j else 1.49))
            a.spines['left'].set_bounds(ticks[0],top)
            yy=top*(1.09 if j else 1.15)
            a.plot([0,0,1,1],[yy-.045*top,yy,yy,yy-.045*top],lw=1,c=ink)
            a.text(.5,yy+.025*top,f'{star(p0)}  p = {p0:.4f}',va='bottom',ha='center',color=ink,fontsize=9)
    finish(f,'AB')
    # Each condition has its own AF/AG pair, with scales shared across all windows per measurement.
    cl={name:[avg(h[name+str(j)])for h in ds for j in range(4)] for name in ('dens','sp')}
    for j,title in enumerate(('全期 60 s','末段 20 s','末暗 20 s · 自身峰','末暗 20 s · 沿用末段峰')):
        f,ax=slabs(1,2,h=3.02)
        for i,h in enumerate(ds):
            a,b=ax[0][i]
            heat(a,avg(h['dens'+str(j)]),cl['dens'],'AF　逐秒佔時（%）','時窗起點後時間（s）','相對峰位（°）',med=True,extent=(0,60 if j==0 else 20,-185,175))
            heat(b,avg(h['sp'+str(j)]),cl['sp'],'AG　方位與速率佔時（%）','相對峰位（°）','平移速率（mm/s）',med=True,extent=(-185,175,0,30))
            a.set_yticks([-180,-90,0,90,175],['−180','−90','0','90','175'])
            b.set_xticks([-180,-90,0,90,175],['−180','−90','0','90','175'])
        finish(f,'AFAG'+str(j))
    # The two antithetical polar headings are in absolute arena coordinates.
    def draw_polar(key,arrs,fold=False):
        f,ax=slabs(1,1,h=3.65,pol=True)
        maxval=max(avg(mat).max() for mat in arrs)
        lim=max(20,5*np.ceil((maxval+1)/5))
        for i,(mat,h) in enumerate(zip(arrs,db[key])):
            a=ax[0][i][0]
            # array[0] = -180 degrees relative to target, not 0. Convert once to absolute.
            absdeg=np.arange(-180,180,30)+(180 if h['back'] and not fold else 0)
            angle=np.deg2rad(np.r_[absdeg,absdeg[0]+360])
            a.set_theta_zero_location('N');a.set_theta_direction(-1)
            a.set_ylim(0,lim)
            a.set_xticks(np.arange(4)*np.pi/2,['0°','90°','180°','−90°'])
            a.set_yticks([lim/2,lim],[f'{lim/2:g}%',f'{lim:g}%'],fontsize=8.5)
            a.set_rlabel_position(62)
            a.tick_params(axis='x',pad=2)
            a.grid(color=grid)
            for ph,c in enumerate((h['color'],off)):
                y=avg(mat[:,ph])
                a.plot(angle,np.r_[y,y[0]],color=c,lw=2,marker='.',ms=6,ls='--'if ph else '-')
            print(key,'fold'if fold else 'full',i,'peak',(absdeg[np.argmax(avg(mat[:,0]))]+180)%360-180,round(avg(mat[:,0]).max(),2))
        finish(f,key+('_axial' if fold else '_polar'))
    for tg in tags[1:]:
        ls=db[tg]
        draw_polar(tg,[h['polar'] for h in ls])
        if tg.endswith('front'):
            combo=[]
            for i,h in enumerate(ls):
                b=db[tg.replace('front','back')][i]['polar']
                a=h['polar']
                z=np.vstack([a,b])if not i else (a+b)/2
                # Opposite-bin sum removes the 180 degree origin shift.
                folded=z[:,:,:6]+z[:,:,6:];np.testing.assert_allclose(folded.sum(-1),100)
                combo.append(np.tile(folded,(1,1,2)))
            draw_polar(tg,combo,True)
        f,ax=slabs(2,2,h=2.68)
        for j in (0,1):
            for i,h in enumerate(ls):
                for side in (0,1):
                    a=ax[j][i][side]
                    z=h['bw'][:,:,side,j+2]
                    strip(a,z,h['color'],['全期 60 s','末暗 20 s'],('區外' if side else '區內')+' · '+('後退' if j else '前進'),'累計距離（mm）',xname='試驗階段')
            lim=max(a.get_ylim()[1]for axes in ax[j] for a in axes)
            for axes in ax[j]:
                for a in axes:a.set_ylim(0,lim)
        finish(f,tg+'_dist')
    # R15 and R60 use exactly the same valid trials. DH displays unadjusted two-sided permutation p values for exploration.
    records=read(cache/'chartdata.json')['records']
    calc={}
    for m in ('R15','R60'):
        calc[m]={q:np.array([avg([t[m]for t in records[k] if t['R15']!=None and t['R60']!=None]) for k in groups[q]]) for q in tags+['bright','black']}
    tests['DH']={'raw':[float(perm(col[k],col[c])) for col in calc.values() for c in ('bright','black') for k in tags]}
    tests['DHmeans']={m:{q:avg(y) for q,y in a.items()} for m,a in calc.items()}
    for k in tags[1:]:
        a,b=db[k]
        widths=(45 if a['back'] else 30,10)
        def gap(h,j,width):
            occ=h['bf'][:,j,abs(np.arange(-177.5,180,5))<width].sum(1)
            return occ/(2*width)-(100-occ)/(360-2*width)
        report('BF-'+k,[perm(gap(a,j,width),gap(b,j,width))for j,width in enumerate(widths)])
        for i,h in enumerate((a,b)):
            report('BF-'+k+'-within'+str(i),[exact(gap(h,j,width))for j,width in enumerate(widths)])
    for name,fun in [('BA',lambda h:avg(h['err'],(1,2))),('BB',lambda h:avg(h['target'][:,:,2],1))]:
        report(name,[perm(fun(a),fun(b))for a,b in [db[tg]for tg in tags[1:]]])
    (where/'tests.json').write_text(json.dumps(tests,allow_nan=False,ensure_ascii=False,indent=1),'utf8')
    for k in ('W','DH','BA','BB','BF-dark-front','AB00','AB01'):print(k,tests[k])
if __name__=='__main__':chartset(here/'pics'/'summary')
