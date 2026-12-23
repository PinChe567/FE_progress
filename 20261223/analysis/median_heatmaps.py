"""Compute AF/AG from the 70 original trials. Colour stops are shared within rows."""
import numpy as np
from pathlib import Path

def cuts_for(matrices):
    positive=np.concatenate([z[np.isfinite(z)&(z>0)] for z in matrices])
    stops=np.quantile(positive,[0,.25,.50,.75,1.])
    assert np.all(np.diff(stops)>0)
    return stops

def norm(z,stops):
    # As in BL/BM, white is reserved for zero. Missing data are rendered grey.
    a,b,c,d,e=stops
    k=np.interp(z,stops,[0.,.25,.5,.75,1.])
    if e>4*d:
        mask=z>d
        k[mask]=.75+.25*np.log(z[mask]/d)/np.log(e/d)
    return k

def rebuild_light(out):
    import weekly_inputs  # Register the report's existing trajectory and angle analyzers.
    from quality import traj
    from report_paths import subject
    import light_preference as lp
    from heading_vectors import light
    time=[[] for _ in range(4)]
    speed=[[] for _ in range(4)]
    for k in light:
        files=sorted(subject(k).glob('*_trial_??.csv'))
        assert len(files)==10
        for file in files:
            data=traj.load(file)
            end=float(data.time_s[data.state==2].iloc[0])
            on,off=[traj.state(data,s,False,0.) for s in (1,2)]
            for column,(q,start,duration) in enumerate([(on,end-60,60),(on,end-20,20),(off,end,20),(off,end,20)]):
                t,dt,bar=q['t'],q['dt'],q['bar']
                w=traj.clip_weights(t,dt,start,start+duration)
                if column!=3:
                    peak=lp.peak_bearing(bar,w)
                    if column==1:last_on=peak
                else:peak=last_on
                bins=lp.angle_bin(lp.relative(bar,peak))
                sec=np.full((duration,36),np.nan)
                for j in range(duration):
                    u=traj.clip_weights(t,dt,start+j,start+j+1)
                    if u.sum()>=.9:
                        sec[j]=np.bincount(bins,weights=u,minlength=36)/u.sum()*100
                time[column].append(sec)
                take=w>0
                angles,rate,weight=bins[take],q['speed'][take],w[take]/w.sum()
                ok=np.isfinite(angles+rate+weight)
                z=np.histogram2d(rate[ok],angles[ok],bins=(np.linspace(0,30,31),np.arange(37)),weights=weight[ok])[0]
                speed[column].append(z*100/z.sum())
        print('Light bar',k,flush=True)
    output={}
    for col in range(4):
        x=np.array(time[col]).reshape(len(light),10,-1,36)
        # Average within fly first so that a missing tracking second cannot change the fly weights.
        output['AF'+str(col)]=np.ma.masked_invalid(x).mean(1).mean(0).filled(np.nan).T[::-1]
        output['AG'+str(col)]=np.array(speed[col]).reshape(len(light),10,30,36).mean((0,1))[::-1]
        assert abs(output['AG'+str(col)].sum()-100)<1e-8
        totals=np.nansum(output['AF'+str(col)],axis=0)
        np.testing.assert_allclose(totals[totals>0],100)
    np.savez_compressed(out,**output)

def colours(k):
    palette=np.array([[23,71,131],[82,155,209],[255,243,213],[244,148,73],[165,18,49]],float)
    return np.rint(np.stack([np.interp(k,[0.,.25,.5,.75,1.],p) for p in palette.T],axis=-1)).astype('uint8')

def scaled_image(a,stops):
    rgb=colours(np.nan_to_num(norm(a,stops)))
    rgb[a==0]=255
    rgb[~np.isfinite(a)]=[225,229,230]
    return rgb

def scale_bar(stops,r,u,bottom):
    from peak_panels import txt,ln,box
    out='<g data-colorbar="median" aria-label="每排共用百分比色階，中央為非零格中位數">'
    height=bottom-u
    band=height/101
    for i,c in enumerate(colours(np.linspace(0.,1.,101))):
        out+=box(r+10,bottom-band*(i+1),10,band+.08,'#'+bytes(c).hex())
    for i,v in enumerate(stops):
        y=bottom-i*height/4
        s=f'{v:.3g}' if v>=.01 else f'{v:.2g}'
        if i==2:
            out+=ln(r+7,y,r+22,y,'#263e39',1.15)
        out+=txt(r+24,y+3.7,s,10.8 if i==2 else 10.4,anchor='start',bold=750 if i==2 else 500,extra=f'data-quantile="{i/4}" data-value="{v:.14g}"')
    return out+'</g>'

def scale_note(unit):
    return unit+' · 跨圖共用色階，粗體中線為非零中位數'

def light_rows(page,cache_file):
    from peak_panels import heat,cont,metarow
    # Replace AF and AG only. Keep the original paths, curves, notes and event windows.
    # Compensate for the wider legend in the final column so the actual heatmaps remain the same size.
    page=page.replace('1fr 1fr 1fr 1.13355fr','1fr 1fr 1fr 1.185668fr')
    page=page.replace('1fr 1fr 1.105fr}', '1fr 1fr 1.146154fr}')
    a=page.index('id="rv-ad-ah"')
    i=page.rindex('<div class="rv-matrix">',a,page.index('AF　逐秒方位分布',a))
    j=page.index('<p class="rv-note">',i)
    assert j<page.index('</section>',i)
    assert 'AG　方位與行走速率' in page[i:j]
    columns=['ON 全 60 s · ON 全期峰','ON 末 20 s · ON 末段峰','OFF 首 20 s · OFF 峰','OFF 首 20 s · 沿用 ON 末段峰']
    out=''
    with np.load(cache_file) as data:
        for code,title,unit in [('AF','逐秒方位分布','各秒有效時間占比（%）'),('AG','方位與行走速率','各視窗有效時間占比（%）')]:
            is_time=code=='AF'
            mats=[data[code+str(i)] for i in range(4)]
            stops=cuts_for(mats)
            pics=[]
            for col,m in enumerate(mats):
                end=20 if col else 60
                xt=cont(np.linspace(0,end,5)) if is_time else cont([-180,-90,0,90,170],-185,175)
                yt=cont([170,90,0,-90,-180],175,-185) if is_time else cont([30,20,10,0])
                pics.append(heat(m,columns[col],'分析窗起點後時間（s）' if is_time else '相對峰位角度（°）',
                    '相對峰位角度（°）' if is_time else '平移速率（mm/s）',xt,yt,
                    (0.,stops[-1]),(307+57*(col==3),240),mode='pos',cb=col==3,stops=stops))
            out+=metarow(code+'　'+title,pics,scale_note(unit))
    return page[:i]+out+page[j:].replace('無資料處留白或標灰。','AF、AG 每排色條由下往上為非零格的最小值、Q1、中位數、Q3、最大值，橘至紅採對數。白色為零，灰色為無資料。',1)
