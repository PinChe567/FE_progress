"""End-to-end group-specific dark-bar panels for Figure 1 and Supplementary S4."""
import json
from pathlib import Path
from functools import lru_cache
import numpy as np
from dark_groups import MEMBERS
from dark_fixation import summarize, TITLE, COL, TINT
from sector_stats import KEYS,holm
from contrasts import bracket,paired

def split(rows, include_other=False):
    by={r['sample']:r for r in rows}
    blocks=[[by[k] for k in ids if k in by] for pair in MEMBERS.values() for ids in pair.values()]
    assert all(len(g)==4 for g in blocks)
    rest=set(by)-{r['sample'] for b in blocks for r in b}
    if include_other and rest:blocks.append([by[k] for k in sorted(rest)])
    return blocks

@lru_cache(maxsize=1)
def summary(folder):
    folder=Path(folder)
    def get(file):return json.loads(file.read_text(encoding='utf8'))
    from quality import CACHE
    source=folder/'target_sectors.json'
    data=get(source) if source.exists() else {k:get(CACHE/(k+'_two_sectors.json')) for k in KEYS}
    for item,adj in zip(data.values(),holm([p for a in data.values() for p in a['p']]).reshape(-1,2)):
        item['adj']=adj.tolist()
    rows=get(folder/'literature_audit.json')['flies']
    d={r['sample']:r for r in rows}
    groups={kind:[r['sample'] for r in rows if r['condition']==kind] for kind in MEMBERS}
    out=list(summarize(groups,data).values())
    for g in out:
        rear=g['zone']=='back'
        fs=[d[k] for k in g['ids']]
        hist=np.array([r['density'] for r in fs],float)
        assert hist.shape==(4,36) and np.allclose(hist.sum(1),100,atol=.01)
        g['bearings']=np.roll(hist,18,axis=1) if rear else hist
        g['obs_pairs']=np.array([[r['null'],r['obs']] for r in g['rows'].values()])
        v=g['matrix']=np.array([r['values'] for r in g['rows'].values()])
        g['periods']=np.c_[v[:,:3].mean(1),v[:,-3:].mean(1)]
        g['change']=np.diff(g['periods'],axis=1).ravel()
        g['p_change']=paired(g['change'])
        if g['kind']=='random':
            dist=np.array([[r['start'],r['late_angle']] for r in fs],float)
            g['err']=180-dist if rear else dist
            g['p_err']=paired(np.diff(g['err'],axis=1).ravel())
    for g,v in zip(out,holm([g['p_change'] for g in out])):g['change_adj']=v
    for g,v in zip(out[2:],holm([g['p_err'] for g in out[2:]])):g['err_adj']=v
    return out

def paired_lines(ax,values,color,labels,limits,ticks,metric,p):
    for row in values:
        ax.plot([0,1],row,lw=.64,c=color,alpha=.53,marker='o',ms=2.45,mew=.23,mec='white')
    ax.plot([0,1],values.mean(0),lw=1.35,color=color,marker='o',ms=3.6,mec='white',mew=.45,zorder=5)
    ax.set(xlim=(-.23,1.23),ylim=limits,yticks=ticks)
    ax.set_ylabel(metric,fontsize=5.65,labelpad=1.6)
    ax.set_xticks([0,1],labels,fontsize=5.45)
    bracket(ax,0,1,p,.865,5.2)

def add_main(fig,art,folder):
    groups=summary(folder)
    # Keep the historical posture axes and key with the light-bar row.
    for ax in list(fig.axes):
        name=ax.get_title(loc='left')
        if name in ('First 20 s','Full 60 s','Convergence','Bearing error') or ax.get_ylabel()=='|Bearing| (°)':ax.remove()
        elif name in ('27° dual bars','Axis strength'):
            x,y,w,h=ax.get_position().bounds
            ax.set_position([x,y+44/art.HEIGHT,w,h])
    assert len(fig.axes)==30,len(fig.axes)
    for t in list(fig.texts):
        name=t.get_text()
        if name.startswith('Dark bar ·') or name in ('f','g'):t.remove()
        elif name=='h' or name.startswith('Posture '):
            x,y=t.get_position();t.set_position((x,y+44/art.HEIGHT))
    key=fig.axes[-1]
    for obj in list(key.texts)+list(key.lines)+list(key.patches):
        if obj in key.texts:x,y=obj.get_position()
        elif obj in key.lines:x,y=obj.get_xdata()[0],obj.get_ydata()[0]
        else:x,y=obj.get_x(),obj.get_y()
        if y>155 or (y>115 and x>110):obj.remove()
    for i,(x,c,m,title) in enumerate([(116,'#222827','o','Upright'),(137,'#b45229','^','Inverted'),(158,'#222827',None,'Same fly')]):
        if m:key.plot([x+1.6],[121],marker=m,color=c,ms=3)
        else:key.plot([x,x+4],[121,121],color=c,lw=.7)
        key.text(x+5,121,title,fontsize=5.15,va='center')
    def txt(x,y,s,sz=6,color='#222827',**kwargs):
        return art.txt(fig,x,y,s,size=sz,color=color,**kwargs)
    def axes(x,y,w,title):
        a=fig.add_axes(art.rect(x,y,w,23.4))
        a.spines[['top','right']].set_visible(False)
        a.tick_params(labelsize=5.35,pad=1.5,length=1.8)
        a.set_title(title,loc='left',fontsize=5.7,pad=2.8)
        return a
    for row,(title,top) in enumerate([('Dark bar · fixed start',161),('Dark bar · random start',206)]):
        art.label(fig,2,top,'fg'[row])
        txt(7,top+1.8,title,6.95,fontweight='bold')
        txt(180,top+1.8,'Thin lines, individual flies     Bold lines, mean     Dotted line, uniform',5.55,'#516862',ha='right')
        for j,base in enumerate([2,93]):
            g=groups[row*2+j];zone=g['zone'];c=COL[zone]
            txt(base+2,top+7,TITLE[zone]+('   /   180° ± 45°' if j else '   /   0° ± 30°'),6.25,c,fontweight='bold')
            txt(base+86,top+7,f"N = {g['n']}, n = {g['matrix'].size}     Δ {g['effect']:+.2f} pp",5.85,c,ha='right',fontweight='bold')
            y=top+13
            a=axes(base+10,y,29 if row else 45,'First 20 s')
            half=45 if j else 30
            a.axvspan(-half,half,color=TINT[zone],lw=0)
            a.axvline(0,c=c,lw=.55,ls='--',alpha=.8)
            x=np.arange(-175,180,10)
            for h in g['bearings']:a.plot(x,h,c=c,lw=.55,alpha=.35)
            a.plot(x,g['bearings'].mean(0),c=c,lw=1.3)
            a.axhline(100/36,c='#566964',lw=.6,ls=':')
            a.set(xlim=(-180,180),ylim=(0,16.5),yticks=[0,5,10,15])
            labels=['0','90','180','−90','0'] if j else ['−180','−90','0','90','180']
            a.set_xticks([-180,-90,0,90,180],labels,fontsize=5.05)
            a.set_ylabel('Time / 10° (%)',fontsize=5.6,labelpad=1.4)
            a.set_xlabel('Bar bearing (°)',fontsize=5.55,labelpad=1.5)
            a=axes(base+(49 if row else 67),y,13 if row else 18,'Full 60 s')
            paired_lines(a,g['obs_pairs'],c,['Null','Obs.'],(0,79),[0,20,40,60],'At target (%)',g['adj'])
            if row:
                a=axes(base+73,y,13.7,'Target error')
                paired_lines(a,g['err'],c,['Start','Late'],(0,180),[0,60,120,180],'Error (°)',g['err_adj'])
    key.plot([91,91],[167,198],color='#d4dedc',lw=.55)
    key.plot([91,91],[212,243],color='#d4dedc',lw=.55)

def add_s4(s,f,a,folder):
    groups=summary(folder)
    s.label(a,2,122,'DARK BAR',6.6,s.TEAL,'left',True)
    s.label(a,181,122,'Observed − shuffled target time (pp)    ·    N = 4, n = 40 per group',5.8,s.GREY,'right')
    vmax=np.ceil(max(abs(g['matrix']).max() for g in groups)/10)*10
    for row,top in enumerate((128,165.2)):
        for j,x in enumerate((2,93)):
            g=groups[2*row+j];c=COL[g['zone']];v=g['matrix']
            s.label(a,x,top,'gh'[row] if not j else '',8.7,s.INK,'left',True)
            s.label(a,x+5,top,('Random' if row else 'Fixed')+'  /  '+TITLE[g['zone']],6.15,c,'left',True)
            s.label(a,x+54,top,'ij'[row] if not j else '',8.7,s.INK,'left',True)
            s.label(a,x+58,top,f"Late − early  {g['change'].mean():+.1f} pp",5.65,c,'left',True)
            y=top+5
            p=s.heat(f,a,x+7,y,43,20.4,v,g['ids'],range(1,11),'pp',fmt='.0f',shared=(-vmax,vmax),show_scale=False)
            p.set_xlabel('Trial',fontsize=5.4,labelpad=1.4)
            p.tick_params(labelsize=5.35)
            p=s.axes(f,x+61,y,19.5,20.4)
            p.tick_params(axis='y',labelsize=5.15,pad=1)
            p.axhline(0,c=s.GREY,ls='--',lw=.5)
            paired_lines(p,g['periods'],c,['1–3','8–10'],(-20,68),[-20,0,20,40,60],'Excess (pp)',g['change_adj'])
            p.set_xlabel(f"Trial   ·   {sum(g['change']>0)}/4 up",fontsize=5.13,labelpad=1.4)
            if row==1 and j==1:im=next(ax.images[0] for ax in reversed(f.axes) if ax.images)
    cb=f.colorbar(im,cax=f.add_axes(s.rect(176,133,1.65,57.6)))
    cb.set_ticks([-vmax,0,vmax],labels=[f'−{vmax:.0f}','0',f'+{vmax:.0f}'])
    cb.ax.tick_params(labelsize=4.9,pad=1.3,length=1.25)
    s.label(a,177,130.3,'pp',5.3,s.INK)

def manuscript_notes(md,folder,qc):
    """Document the same cohort, target, pairing and tests used in the exported figures."""
    import re
    groups=summary(folder)
    def name(g):
        return ('固定起始' if g['kind']=='dark' else '隨機起始')+' · '+TITLE[g['zone']]
    tables=[]
    for i,g in enumerate(groups):
        rows=list(g['rows'].items())
        sig=sum(r['adj']<.05 for k,r in rows)
        m=np.array([r['effect'] for k,r in rows])
        strict=[r['effect'] for k,r in rows if qc[k]['strict']]
        loo=(m.sum()-m)/(len(m)-1)
        tables.append((f"|{name(g)}|{len(rows)}|{g['positive']}|{sig}|{g['hit']}/{g['matrix'].size}|",
                       f"|{name(g)}|—|{len(m)} / {m.mean():+.2f}|{len(strict)} / {np.mean(strict):+.2f}|{loo.min():+.2f} 至 {loo.max():+.2f}|{g['positive']}/{len(m)}|{g['hit']}/{g['matrix'].size}|{g['adj']:.5f}|"))
    lines=md.splitlines()
    out=[]
    for line in lines:
        if line.startswith(('|固定起始暗條|','|隨機起始暗條|')):
            i=0 if line.startswith('|固定') else 2
            j=int(' / ' in line)
            out.extend([tables[i][j],tables[i+1][j]])
        elif line.startswith('本表列出這四組'):
            out.append('光柵和亮條列篩選前的正式紀錄。暗條的目標區檢定限分組後的 16 隻，每隻 10 個 trial。同一隻的各次試驗為重複觀察。閉迴路亮條 8 隻共 80 次均以全時段 R₁ 計算。11/30、12/01 的 test00 標明為純攝影，未當作額外的正式視覺實驗。12/01 test00 和 test01 為同一隻。')
        elif line.startswith('各實驗先算個體內差值'):
            out.append(line.replace('單暗條採前方佔時','單暗條採所屬組的目標區佔時'))
        elif line.startswith('光柵用左右光柵'):
            out.append(line.replace('兩種暗條用前方 ±30° 佔時','兩種暗條各按 Fixation 的前方 ±30° 或 Anti-fixation 的後方 ±45° 佔時'))
        elif line.startswith('以下保留未分組'):
            out.append('暗條分組名單與檢定見文末。主圖及補圖使用同一份分組名單和同一個體的逐次目標區佔時。')
        elif line.startswith('Figure 1d 呈現趨勢'):
            out.append(line.replace('f、g 的密度圖對照 ±30° 均勻佔時','f、g 的虛線表示目標中心，點線表示每 10° 的均勻佔時'))
        elif line.startswith('主要方向假設沿用'):
            out.append(line.replace('四個跨果蠅主效應採精確符號翻轉並作 Holm 校正。單隻暗條主檢定用同起始角時間區塊打亂，與原四組全部 33 隻一起校正。','光柵和亮條沿用原四項主效應的校正。四個暗條組各自作單尾精確符號翻轉，四項以 Holm 校正。17 隻暗條的兩個候選區共 34 項個體檢定以 Holm 校正，圖中只呈現所屬組目標。'))
        else:out.append(line.replace('前文跨實驗彙總及 Paper Figure 1 保留原全體分析，與本節分組結果分開解讀。','Figure 1f–g 與 S4g–j 均使用本節的分組與目標區。').replace('固定起始 25 張，隨機起始 26 張','固定起始 26 張，隨機起始 27 張').replace('全體資料與原始主分析','全體資料與分組分析'))
    md='\n'.join(out)
    # Intermediate frontal-only test tables are not the final dark-bar panels.
    md=re.sub(r'^### (?:daily|population)-(?:dark|random)[^\n]*\n.*?(?=^##+ |\Z)','',md,flags=re.M|re.S)
    table=['### [Figure 1f–g 與 S4g–j](index.html#paper-figure1)','',
        '每種起始條件左側為 Fixation，右側為 Anti-fixation。前 20 秒方位分布以每 10° 一格呈現，Anti-fixation 的 180° 置中，兩端都為 0°。目標區佔時取全程 60 秒。S4 逐次熱圖與首末三次比較均使用實測減同起點打亂，單位為百分點。兩期分別取每隻第 1–3 與第 8–10 次的平均，每期每組 12 次。以個體為單位進行雙尾配對符號翻轉，四組 Holm 校正。','',
        '|起始與組別|個體|前三次|末三次|末減前|增加隻數|雙尾 p|Holm p|','|---|---|---:|---:|---:|---:|---:|---:|']
    for g in groups:
        a,b=g['periods'].mean(0)
        table.append(f"|{name(g)}|{'、'.join(g['ids'])}|{a:+.2f}|{b:+.2f}|{b-a:+.2f}|{sum(g['change']>0)}/4|{g['p_change']:.4f}|{g['change_adj']:.4f}|")
    table+=['','隨機起始的目標角距取最短圓周角距。Fixation 為 |θ|，Anti-fixation 為 180° − |θ|。比較起始與末 20 秒，兩項雙尾配對檢定一起以 Holm 校正。','']
    for g in groups[2:]:
        a,b=g['err'].mean(0)
        table.append(f"- {name(g)}　{a:.2f}° → {b:.2f}°，p = {g['p_err']:.4f}，Holm p = {g['err_adj']:.4f}。")
    return md.replace('## [補充圖 S1–S5]', '\n'.join(table)+'\n\n## [補充圖 S1–S5]',1)+'\n'
