"""Build 20261223 in FE data with the published 20261209 renderer and trial analyses.

Run python -B -X utf8 20261223/analysis/weekly_report.py in FE data.
Rebuild 15–18 December from raw CSVs and reuse the published historical inputs.
"""
from weekly_inputs import (REPORT,WORK,PRIOR,CACHE,ISO,load,pack,run,lit,notebook_one,
                           fig1_motor,mean,median)
from pathlib import Path
import hashlib, json, re, shutil, tempfile
from collections import Counter
import numpy as np
import audit_views, initial_figures, build_report as template, fig1_art

from weekly_inputs import TESTS
from report_paths import COHORT, filter_records
from supplementary import supplements,rep_counts
from quality import draw_directions, direction_notes, apply_quality, overview, comparison, light_trial_figure, notes_qc, gstats
from all_trials import update_inputs, light_summary
from sample_sizes import annotate, add_notes, label_main_figure
import matched_scales,contrasts
from heat_layout import vertical_keys
import bar_aggregation

# Adapt the staged, pinned 12/09 renderer only. The source report stays unchanged.
def trial_renderer(script, source):
    if script=='reading-assays':
        source=source.replace('行走 R₁（ON − OFF）','全時段 R₁（ON − OFF）')
        source=source.replace('兩窗各需有效追蹤 ≥18 秒並有效行走 ≥3 秒。','兩窗均包含停步，每隻的全部 trial 等權。')
        source=source.replace('原逐場行走門檻下的三種 R₁','逐次平均與合併軌跡的三種 R₁')
        source=source.replace('完整 ON 的行走版要求每次至少行走 5 秒。','行走版只取行走幀，無行走幀的窗不填零。')
        source=source.replace('早、晚期分別取前、末三次，保留有合格配對的個體。','早、晚期分別取前、末三次。行走版只取行走幀。')
        source=source.replace('依 Haberkern Fig. 3，先篩平移 >2 mm/s 占時 >20% 的 trial，再用','參考 Haberkern Fig. 3，保留全部 trial，以')
        source=source.replace(",['activity','活動不足'],['tracking','追蹤不足']","")
        source=source.replace("const y=17+23*i,each=","const y=17+33*i,each=").replace('在七種方位分類','在五種方位分類')
    elif script=='assay-figures':
        # Remove the extra speed-selected trace from the otherwise all-trial distribution.
        i=source.index('    const fastTrials=')
        j=source.index("    for(const field of ['density','bahl']",i)
        source=source[:i]+source[j:]
        i=source.index("      if(field==='density') {")
        j=source.index('      plot.replaceChildren();',i)
        source=source[:i]+"      if(field==='density') note='所有 trial 都計入。';\n"+source[j:]
        source=re.sub(r" +field==='density'&&fastTrials>0&&[^\n]+\n",'',source)
        assert 'fastTrials' not in source
    elif script=='reading-light':
        source=source.replace('行走版至少 5 秒有效行走。','行走版取每次的有效行走片段。')
        source=source.replace('只取有效行走。前半段','使用含停步的全時段。前半段').replace('每半窗需追蹤 ≥90%、行走 ≥15%。','')
        source=source.replace('完整 ON 可評估 ','完整 ON 共 ').replace(' 個配對。',' 對。')
        source=source.replace('兩窗都需追蹤 ≥18 秒；行走版另需兩窗各行走 ≥3 秒。','全時段含停步，行走版只取走動片段，短片段的 R₁ 容易偏高。')
    elif script=='notebook-one-plots':
        source=source.replace("const labelN='有效 '+eligible+'/'+ntr+' 對，'+(daily?'同一隻果蠅':n+'/'+flies.length+' 隻')+'。';",
                              "const labelN=(eligible===ntr?'全部 '+ntr+' 次':'有 '+eligible+' 次可計算此項')+'。';")
    elif script=='reading-comparisons':
        source=source.replace('明暗等長窗的 R 與活動量','從 ON、OFF 各自的起點算起｜R 與活動量')
        source=source.replace('明暗變化的比值與配對差','從 ON、OFF 各自的起點算起｜比值與配對差')
        source=source.replace('ON 與 OFF 各由階段起點截至共同長度（約 20 秒）。每隻等權，行走 R 僅使用成對有效的 trial。',
                              '原 notebook 從 ON、OFF 各自開頭取等長片段。全時段包含停步。沒有行走幀的窗無法計算行走 R₁，該次仍計入全時段。')
        source=source.replace("o=>o[1].result),","o=>'全時 R₁ '+o[0].result+' 行走 R₁ '+o[1].result),")
    return source

BOOKS=['fits','book','angle','states','audit','motion']
def read(p):
    return p.read_text(encoding='utf-8-sig')
def raw(name):
    return filter_records(json.loads(read(PRIOR/'data'/name)))
def write(p,s):
    p.write_text(s,encoding='utf8')
def sha(s):
    b=s.encode('utf8')
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

def inputs(stage):
    a=stage/'assets'
    d=stage/'data'
    a.mkdir()
    d.mkdir()
    original=raw('combined.json')
    prior=raw('literature_audit.json')
    history={f['sample']:f for f in prior['flies']}
    flies=[{**f,**history[f['sample']]} for f in original['flies']]
    fits=raw('landmark_fits.json')
    names=dict()
    js={}
    inputs={'grid-data','notebook-grid-data','cohort-grid-data','bar-angle-data','bar-poster-data','notebook-one-data','cohort-bar-heat-data',
            'cohort-bars-data','cohort-speed-data','fixation-learning-data','session-speed-data','assay-readouts'}
    for script in initial_figures.SOURCE:
        name=script+'.js'
        src=read(PRIOR/'assets'/name)
        if script in inputs:
            names[script],txt=src.split('=',1)
            js[script]=filter_records(json.loads(txt.strip().rstrip(';')))
        else:
            if script=='reading-assays':
                assert sha(src)=='7a2f92cbd7e041620f4821d765d39e566429b6f9'
                src=src.replace('對 21 隻共同做 Holm 校正',f'對 {len(flies)+len(TESTS)+1} 隻共同做 Holm 校正')
            write(a/name,trial_renderer(script,src))
    assert js['notebook-one-data']['notebook_sha256']==hashlib.sha256(notebook_one.BOOK.read_bytes()).hexdigest()
    motor=raw('fig1_motor.json')
    for test in TESTS:
        x=load(test,'extra')
        f=x['fly']
        sample=f['sample']
        assert sample==test and sample not in history and f['date']>=ISO
        flies.append(f)
        fits[sample]=load(test,'fits')
        motor['flies'].append(load(test,'motion'))
        js['notebook-one-data']['flies'][sample]=load(test,'book')
        js['bar-angle-data'][sample]=load(test,'angle')
        js['bar-poster-data']['flies'][sample]=[item['poster'] for item in load(test,'states')]
        js['cohort-bar-heat-data']['tests'][sample]={k:f[k] for k in ['sample','test','condition','date','operator']}
        js['cohort-bars-data'].append(x['bars'])
        js['session-speed-data'][sample]=x['session']
        js['cohort-speed-data'].append(x['speed'])
        js['assay-readouts']['flies'][sample]=x['points']
        js['assay-readouts']['bahlQuality'][sample]=x['quality']
        if f['condition']=='light':continue
        js['fixation-learning-data']['sessions'].append(x['progress'])
        np.testing.assert_allclose(mean(t['excess'] for t in x['progress']['trials']),f['effect'],atol=.000001)
        assert len(fits[sample])==10 and len(x['points'])==10
    b=raw('fig1_behavior.json')
    import dec17
    for k,item in dec17.sessions().items():
        f=item['fly']
        if f['condition']!='grid':continue
        flies.append(f)
        motor['flies'].append(item['motion'])
        js['grid-data']['sessions'][k]=item['grid']
        js['cohort-grid-data'].append(item['cohort'])
        js['session-speed-data'][k]=item['session']
        js['cohort-speed-data'].append(item['speed'])
        js['assay-readouts']['flies'][k]=item['points']
        b['grating']['flies'].append(item['figure'])
    js['notebook-grid-data']=dec17.notebook()
    for f in flies:
        if f['condition']=='light' and f['date']>=ISO:
            v={k:f[k] for k in ('sample','test','date','operator','activity_pass','condition','n_trials')}
            v.update(full_on_trial_r=f['all_r'],full_on_trial_walk_r=f['walk_r'],full_on_pooled_r=f['pooled_all_r'],
                     full_on_pooled_walk_r=f['pooled_walk_r'],full_on_trial_walk_n=f['n_full_walking_trials'],
                     front10=dec17.fig1_behavior.frontal_windows(f))
            b['light']['flies'].append(v)
    update_inputs(flies,js,fits,b)
    assert len({f['sample'] for f in flies})==len(flies)
    assert {f['sample'] for f in flies}=={k for k,r in COHORT.items() if r['condition']!='sweep'}
    for key,val in js.items():
        write(a/(key+'.js'),names[key]+'='+pack(val)+';\n')
    for f,p in zip(flies,lit.multiple_testing([r['raw_p'] if r['raw_p'] is not None else 1 for r in flies],'holm')):
        f.update(holm_n=len(flies),holm20=p if f['raw_p'] is not None else None,
                 supported=bool(f['effect'] is not None and f['effect']>0 and f['raw_p'] is not None and p<.05))
    audit=dict(flies=flies,groups=lit.group_results(flies),
        references={p['id']:[p['authors']+' ('+str(p['year'])+')',p['url']] for p in audit_views.studies()},
        fitCategories={s:[t['category'] for t in trials] for s,trials in fits.items()})
    motor['summary']={name:fig1_motor.group_summary(motor['flies'],name) for name in ('primary','all_trials','late_half')}
    # Both the audit and the plate now use the same trial set.
    figinputs=dict(grating=b['grating'],light=b['light'],
        flies=[{k:f[k] for k in ('date','test','sample','condition','n_trials')} for f in flies],
        counts={'all':dict(n_flies=len(flies),n_trials=sum(f['n_trials'] for f in flies))})
    for k,v in [('fig1_behavior.json',figinputs),('fig1_motor.json',motor),('literature_audit.json',audit)]:
        write(d/k,pack(v))
    shutil.copyfile(PRIOR/'data/fig1_inverted.csv',d/'fig1_inverted.csv')
    template.DATA=d
    return audit

def plate_keys(s):
    return re.findall(r'<h5\b[^>]*>([^<>]+)</h5>',s)

def render_main(stage,stats):
    """Preserve the published panels and expand limits for the new observations."""
    original=fig1_art.draw_behavior
    def draw_behavior(fig,rect,data_dir):
        original(fig,rect,data_dir)
        for ax in fig.axes:
            for t in list(ax.texts):
                if t.get_text().endswith(" omitted"): t.remove()
        label_main_figure(fig,data_dir)
        convergence=[a for a in fig.axes if a.get_ylabel()=='|Bearing| (°)']
        assert len(convergence)==1
        convergence[0].set(ylim=(0,180),yticks=[0,60,120,180])
        for ax in fig.axes:
            if ax.get_title(loc='left')=='Both turns':
                ax.set_yticks([0,10,20,30])
            if ax.name=='polar' and ax.get_title().startswith('Trial bearings'):
                ax.set_position(rect(8,129,20,20))
                ax.set_title('Trial bearings · 60 s',fontsize=5.9,y=1.18,pad=1.2)
        contrasts.label_main(fig,stats)
    import paper_groups
    old_keys,old_height=fig1_art.plotted_keys,fig1_art.HEIGHT
    def draw_keys(fig):
        old_keys(fig)
        paper_groups.add_main(fig,fig1_art,stage/'data')
    fig1_art.plotted_keys=draw_keys
    fig1_art.HEIGHT=252
    fig1_art.draw_behavior=draw_behavior
    try:
        fig1_art.render(stage,PRIOR/'assets/fig1_camera_46.jpg',stage/'data')
    finally:
        fig1_art.draw_behavior=original
        fig1_art.plotted_keys,fig1_art.HEIGHT=old_keys,old_height

def build(stage):
    prior=read(PRIOR/'index.html')
    assert sha(prior)=='46c4d5d6c7e6f50e3def28b4277a9d58f842d624'
    audit=inputs(stage)
    flies=audit['flies']
    new=[f for f in flies if f['date']>=ISO]
    qc,details=apply_quality(audit)
    audit.update(qc=qc,details=details)
    selected=[f for f in flies if qc[f['sample']]['keep']]
    main_groups=lit.group_results(selected)
    audit['main_groups']=main_groups
    print('Primary cohort',[(k,v['n'],v['positive'],v['mean'],v['holm4']) for k,v in main_groups.items()],flush=True)
    old={k:v for k,_,v in initial_figures.SNAPSHOT.findall(prior)}
    jobs={f"daily-{f['condition']}-{f['sample']}":[f['condition'],[f['sample']],True] for f in new}
    # Compile only changed plates. Preserve all previous panels for unchanged cohorts.
    for kind in template.ASSAYS:
        members=[f['sample'] for f in selected if f['condition']==kind]
        jobs['population-'+kind]=[kind,members,False]
    import plate_data
    plate_data.oi_scale=template.oi_scale=matched_scales.oi_scale
    dist=matched_scales.setup(stage,jobs,audit)
    tests=contrasts.measure(stage,audit,jobs,dist)
    write(stage/'tests.json',pack(tests))
    updated=initial_figures.compile_plates(stage,audit,jobs)
    for k,section in updated.items():
        source=k if k in old else next(name for name in old if name.startswith(k.rsplit('-',1)[0]+'-'))
        previous_titles=plate_keys(old[source])
        renamed={'原逐場行走門檻下的三種 R₁':'逐次平均與合併軌跡的三種 R₁',
                 '明暗等長窗的 R 與活動量':'從 ON、OFF 各自的起點算起｜R 與活動量',
                 '明暗變化的比值與配對差':'從 ON、OFF 各自的起點算起｜比值與配對差'}
        assert plate_keys(section)==[renamed.get(t,t) for t in previous_titles],k
        visible=re.sub(r'data:image/[^"]+| aria-label="undefined"','',section)
        assert not re.search(r'NaN|undefined',visible),(k,re.findall('.{0,30}(?:NaN|undefined).{0,30}',visible)[:2])
        print(k,len(plate_keys(section)),'figures',flush=True)
    plates={**old,**updated}
    for kind in template.ASSAYS:
        pk='population-'+kind
        plates[pk]=(plates[pk].replace('符合預期方向個體的主要反應','通過品質篩選的個體反應')
              .replace('以主要效應大於零選取個體，這組數值描述入選後的反應幅度。','按追蹤、活動及全暗轉向篩選，保留零效應與反向反應。')
              .replace('入選果蠅','保留果蠅').replace('入選 ','保留 '))
        assert '主要效應大於零' not in plates[pk]
    light_trials=light_trial_figure(audit)
    summary=light_summary(audit)
    for f in new:
        kind=f['condition']
        if kind not in ('dark','random'):continue
        key='daily-'+kind+'-'+f['sample']
        previous=[r for r in selected if r['condition']==kind and r['date']<f['date']]
        ref=('先前保留的 '+previous[0]['sample']+' ' if len(previous)==1 else f'先前保留的 {len(previous)} 隻平均')
        compare=f'{ref}為 {mean(r["effect"] for r in previous):+.1f} 個百分點。'
        status='、'.join(qc[f['sample']]['flags'])
        result=(f'前方佔時差 <strong>{f["effect"]:+.1f} 個百分點</strong>，{f["consistent_trials"]}/10 個 trial 高於打亂。'
                f'{compare}').replace('>-','>−')
        if status:result+=f' 全暗期{status}，列為複查。'
        plates[key]=re.sub(r'(<p class="read-result"><b>結論</b>).*?(</p>)',lambda m:m[1]+result+m[2],plates[key],count=1)
    header=prior.split('<section id="daily"')[0].replace('2026.12.09','2026.12.23')
    header=header.replace('<link rel="stylesheet" href="assets/flow.css">','<style>'+read(PRIOR/'assets/flow.css')+'</style>')
    header=header.replace('<script defer src="assets/flow.js"></script>','')
    body=[header]
    for chapter,group,period,title in [('daily',new,'12/15 — 12/18','逐 test 分析'),('population',selected,'11/30 — 12/18','跨果蠅總整理')]:
        daily=chapter=='daily'
        n=sum(f['n_trials'] for f in group)
        intro=(f'{len(group)} 筆紀錄 · {n} 個 trial。點選日期與 test 即可展開該隻結果。' if daily else
            f'共 {len(flies)} 隻、{sum(r["n_trials"] for r in flies)} 個 trial。下表列出全部重複。依行為品質保留 {len(group)} 隻、{n} 個 trial，各實驗分頁均逐隻等權平均。')
        body.append(f'<section id="{chapter}" class="chapter" aria-labelledby="{chapter}-heading"><header class="chapter-head"><p class="period">{period}</p><h2 id="{chapter}-heading">{title}</h2><p>{intro}</p></header>')
        if not daily:body.append(overview(audit))
        kinds=list(template.ASSAYS)
        tabs=template.assay_tabs(chapter)
        links={k:r for r,k in re.findall(r'(<a role="tab"[^>]*data-assay-tab="(\w+)"[^>]*>.*?</a>)',tabs)}
        body.append(tabs.split('<a role="tab"')[0])
        for key in kinds:
            tab=links[key].replace('aria-selected="true" tabindex="0"','aria-selected="false" tabindex="-1"')
            if key=='dark':tab=tab.replace('aria-selected="false" tabindex="-1"','aria-selected="true" tabindex="0"')
            body.append(tab)
        body.append('</nav>')
        for key in kinds:
            rows=[f for f in group if f['condition']==key]
            _,name,question,design=template.ASSAYS[key]
            hidden='' if key=='dark' else ' hidden'
            label=question if daily else f'保留 {len(rows)} 隻 · {sum(f["n_trials"] for f in rows)} 個 trial。'+{
                'grid':'左移與右移各 36 段。分開看轉速有沒有改變，以及果蠅有沒有跟著換方向。',
                'light':'比較 ON 末 20 秒與 OFF 首 20 秒的全時段 R₁，包含停步。正值表示 ON 時朝向更集中，方向可以因 trial 而異。',
                'dark':'固定起點，每次取 60 秒內前方 ±30° 佔時比例，減去同一起點打亂軌跡後的期望。正值表示在前方多停留了幾個百分點。',
                'random':'每次隨機選一個起點。前方 ±30° 的 60 秒佔時比例減去保留該次起點的打亂期望，正值表示比對照更常朝前。'
            }[key]
            body.append(f'<div role="tabpanel" id="{chapter}-{key}" aria-labelledby="tab-{chapter}-{key}" data-assay-pane="{key}"{hidden}><header class="assay-head"><h3>{name}</h3><p>{label}</p></header>')
            if daily:
                panel=prior.split(f'id="daily-{key}" aria-labelledby=',1)[1].split('<details class="test"',1)[0]
                body.append(panel.split('</header>',1)[1])
                for f in rows:
                    id_=f'daily-{key}-{f["sample"]}'
                    day=f['date'][5:].replace('-','/')
                    body.append(f'<details class="test" id="{id_}"><summary class="test-head"><h4><span>{day} · test {f["test"]}</span><span class="test-meta">{f["sample"]} · {f["n_trials"]} 個 trial · 行走比例中位數 {f["median_walking_pct"]:.1f}%</span></h4></summary>{plates[id_]}</details>')
            else:
                primary,rest=plates['population-'+key].split('</figure>',1)
                if key=='grid':body.append(draw_directions(audit))
                metric={'grid':'光柵左右移動時，轉速相差多少？（半差）','light':'亮條出現時，朝向是否更集中？（全時段 R₁，ON − OFF）','dark':'固定起點後，前方佔時比打亂多幾個百分點？','random':'隨機起點後，前方佔時比打亂多幾個百分點？'}[key]
                primary=primary.replace('通過品質篩選的個體反應',metric).replace('保留果蠅','每隻的差值').replace('平均效應為','平均差值為')
                if key=='grid':
                    primary=primary.replace('平均差值為','平均半差為').replace('正值表示順向。','正值表示右移時的平均轉速比左移時更偏右。即使兩邊都往右轉，半差仍可能為正。')
                if key=='light':
                    result=(f'全時段 R₁ 的平均差為 <strong>{main_groups["light"]["mean"]:+.3f}</strong>，'
                            f'{main_groups["light"]["positive"]}/{summary["n"]} 隻在 ON 較高。')
                    primary=re.sub(r'(<p class="read-result"><b>結論</b>).*?(</p>)',lambda m:m[1]+result+m[2],primary,count=1)
                    rest=re.sub(r'\d+ 個有效行走配對[^。]*。', 
                        f'全時段 ON {summary["on"]:.3f}、OFF {summary["off"]:.3f}。行走時 ON {summary["won"]:.3f}、OFF {summary["woff"]:.3f}，{summary["walk_positive"]}/{summary["walk_n"]} 次在 ON 較高。',rest)
                body.extend([primary+'</figure>',light_trials if key=='light' else '',comparison(audit,key),rest])
            body.append('</div>')
        body.append('</section>')
    # Fig. 1c audits all flies. Visual panels use the identical membership as the population plates.
    # The old polar panel reads green_* fields. Supply the corresponding full-time
    # angles and lengths only to its rendering copy, leaving the original values intact.
    paper_rows=[]
    for f in selected:
        if f['condition']=='light':
            assert all(t['bearing_all'] is not None for t in f['trials'])
            f=dict(f,trials=[dict(t,green_angle=t['bearing_all'],green_r=t['full_r']) for t in f['trials']])
        paper_rows.append(f)
    main_audit=dict(flies=paper_rows,groups=main_groups)
    ids={f['sample'] for f in selected}
    b=json.loads(read(stage/'data/fig1_behavior.json'))
    b['flies']=[r for r in b['flies'] if r['sample'] in ids]
    for kind in ('grating','light'):
        b[kind]['flies']=[r for r in b[kind]['flies'] if r['sample'] in ids]
    b['counts']['all']=dict(n_flies=len(selected),n_trials=sum(x['n_trials'] for x in selected))
    write(stage/'data/fig1_behavior.json',pack(b))
    write(stage/'data/literature_audit.json',pack(main_audit))
    file=stage/'assets/cohort-grid-data.js'
    prefix,data=read(file).split('=',1)
    write(file,prefix+'='+pack([r for r in json.loads(data.strip().rstrip(';')) if r['sample'] in ids])+';')
    tests['paper']=contrasts.paper_stats(tests,audit)
    write(stage/'tests.json',pack(tests))
    import sector_stats,paper_groups
    data=sector_stats.load()
    write(stage/'data/target_sectors.json',pack(data))
    render_main(stage,tests['paper'])
    paper=template.paper(main_audit).replace('figures/paper/','').replace('完整亮條組的行走','單亮條全時段').replace('亮條行走 R₁','亮條全時段 R₁').replace(' 個可配對 trial',' 個 trial')
    _,oi_ticks=matched_scales.oi_scale(plate_data.oi_heatmap_flies([r for r in paper_rows if r['condition']=='grid']))
    if len(oi_ticks)==3 and oi_ticks[0]>0:
        low,mid,high=oi_ticks
        paper=paper.replace('data-scale="linear" data-units="OI"',f'data-scale="median" data-units="OI" data-mid="{mid}" data-median="{mid}" data-stops="{low},{(low+mid)/2},{mid},{(mid+high)/2},{high}"')
        paper=paper.replace('藍＝本圖較低 OI　紅＝本圖較高 OI。','藍＝低　米白＝中位數　紅＝高。')
    paper=paper.replace('c–g 使用本批','d–g 使用通過品質篩選的').replace('各刺激分別分析。','c 為原四組全部 33 隻各自前三次的末段全暗窗。e 的 70 次均納入方位、峰位穩定性與全時段 R₁，另列行走 R₁ 供比較。').replace('10 月的正立、倒立紀錄','既有的正立、倒立紀錄')
    paper=paper.replace('光柵移動時，實測平均轉速有 7/8 隻順著光柵方向。','光柵轉速半差有 8/8 隻為正，<strong>5/8 隻在光柵左移、右移時都跟隨方向</strong>。')
    paper=paper.replace('h 使用 既有','h 使用既有')
    paper=re.sub(r'，以果蠅為單位的四項比較校正後 p = [0-9.]+。','。',paper)
    supp,notes=supplements(stage,json.loads(read(stage/'data/fig1_motor.json')),audit,tests['paper'])
    paper=paper.replace('<footer class="report-files">',supp+'<footer class="report-files"><a href="supplementary.pdf">Supplementary Figures PDF</a>')
    body.append('<section id="paper-figure1" class="chapter"><header class="chapter-head"><h2>Paper Figure 1</h2></header>'+paper+'</section></main>')
    script=read(PRIOR/'assets/flow.js')
    script=script.replace("const kinds=['grid','light','dark','random'];",'')
    script=script.replace("show('grid');return;","show('dark');return;")
    script=script.replace('const i=kinds.indexOf(a.dataset.assayTab);',"""const kinds=Array.from(a.closest('.assay-tabs').querySelectorAll('[data-assay-tab]'),t=>t.dataset.assayTab);
      const i=kinds.indexOf(a.dataset.assayTab);""").replace('(i+1)%4','(i+1)%kinds.length').replace('(i+3)%4','(i+kinds.length-1)%kinds.length').replace('Home:0,End:3','Home:0,End:kinds.length-1')
    # A tab that appears only in the cohort should leave the daily selection alone.
    script=script.replace('for(const p of panes)p.hidden=p.dataset.assayPane!==key;', 'for(const p of panes)if(available(p,key))p.hidden=p.dataset.assayPane!==key;')
    script=script.replace('function show(key){',"""const available=(el,key)=>!!el.closest('section').querySelector('[data-assay-tab="'+key+'"]');
  function show(key){""").replace('for(const a of tabs){const active','for(const a of tabs){if(!available(a,key))continue;const active')
    body.append('<script>'+script+'</script></body></html>')
    # The two-column caption grid needs exactly one element per column, including when a value is bold.
    page=''.join(body).replace(' aria-label="undefined"','')
    page=re.sub(r'(<p class="read-result"><b>[^<]+</b>)(.*?)(</p>)',
                lambda m:m[1]+'<span>'+m[2]+'</span>'+m[3],page)
    assert page.count('id="supp-s')==4 and page.count('<details class="test"')==len(new)
    notebook=json.loads(read(stage/'assets/notebook-one-data.js').split('=',1)[1].strip().rstrip(';'))
    books=notebook['flies']
    posters=json.loads(read(stage/'assets/bar-poster-data.js').split('=',1)[1].strip().rstrip(';'))['flies']
    page=annotate(page,audit,books,posters)
    page,details=contrasts.annotate(page,tests)
    notes+='\n\n'+contrasts.methods(tests,details)
    page,notes=bar_aggregation.apply(vertical_keys(page),notes,jobs,books,audit)
    write(stage/'index.html',page)
    handoff(audit,stage,notes)
    import grid_calibration
    grid_calibration.update(stage,jobs['population-grid'][1])
    import sweep_report
    sweep_report.update(stage)
    import light_compare
    write(stage/'HANDOFF.md',read(stage/'HANDOFF.md').rstrip()+'\n'+light_compare.REPORT_NOTES)
    import peak_grid, light_trial_scatter
    page=peak_grid.apply(read(stage/'index.html'),jobs['population-grid'][1])
    page=light_trial_scatter.apply(page,books,jobs['population-light'][1],notebook['metrics'])
    import trial_stability, dark_fixation, sector_stats
    groups={k:jobs['population-'+k][1] for k in trial_stability.BAR_TYPES}
    # Verify the frontal branch against the pre-existing main analysis for every fly.
    for f in flies:
        if f['sample'] not in data:continue
        rec=data[f['sample']]
        front=dark_fixation.analyze(rec,0)
        np.testing.assert_allclose([front['obs'],front['null'],front['p']],
                                   [f['front'],f['shuffle'],f['raw_p']],rtol=0,atol=.00001)
    page=trial_stability.apply(page,groups)
    import dark_groups
    page=dark_fixation.apply(page,groups,data,dark_groups.build_subsets(data))
    import bar_paths, bar_timecourse
    page=bar_timecourse.apply(page,bar_paths.collect())
    write(stage/'HANDOFF.md',dark_fixation.update_handoff(read(stage/'HANDOFF.md').rstrip()+'\n'+trial_stability.METHODS,groups,data))
    import sweep_supplement
    write(stage/'HANDOFF.md',paper_groups.manuscript_notes(read(stage/'HANDOFF.md'),stage/'data',qc))
    page=sweep_supplement.publish(page,stage)
    write(stage/'index.html',page)
    assert all(f['n_trials']==f['effective_trials'] for f in selected)
    assert '符合方向 trial／' in page and '主要指標<br>正向／分析次數' not in page
    for file in ['figure1.pdf','figure1.svg','supplementary.pdf','HANDOFF.md','index.html']:
        (stage/file).replace(REPORT/file)
    print('Ready',len(flies),len(selected),'included',flush=True)

def handoff(audit,stage,notes):
    flies=audit['flies']
    lines=['# 2026/12/23 浮球行為進度報告','',
           '本期共有 40 個正式 test、295 個 trial。開迴路亮條另列描述統計。資料按實驗類型、日期與 test 存於 data/final data。實驗清單.csv 列出 40 個正式 test 和 37 個歷史或補圖用 test 的位置與用途。資料夾內的 trial 數包含未用於該圖的試次。正式分析名單見 analysis/subjects.json。','',
           '[逐 test 分析](index.html#daily)　[跨果蠅總整理](index.html#population)　[Paper Figure 1](index.html#paper-figure1)','',
           '## 12/15 至 12/18 單暗條','',
           '每隻 10 個 trial。前方佔時以暗條在 ±30° 內的有效秒數計算。差值為實測減去保留起始角的 2 秒區塊打亂期望。正值符合預期方向。','',
           '|日期|Test|個體|起始|行走中位數|實測|打亂|差值（百分點）|同向試次|原始 p|Holm p|',
           '|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for f in flies:
        if f['date']<ISO or f['condition'] not in ('dark','random'):continue
        kind='固定' if f['condition']=='dark' else '隨機'
        day=f['date'][5:].replace('-','/')
        lines.append(f'|{day}|{f["test"]}|[{f["sample"]}](index.html#daily-{f["condition"]}-{f["sample"]})|{kind}|{f["median_walking_pct"]:.1f}%|{f["front"]:.2f}%|{f["shuffle"]:.2f}%|{f["effect"]:+.2f}|{f["consistent_trials"]}/10|{f["raw_p"]:.5f}|{f["holm20"]:.5f}|')
    lines.extend(['',f'逐 trial 以 1,000 次打亂估計期望。個體單尾檢定另外用 99,999 次打亂，依前期範例將全部 {len(flies)} 隻一起做 Holm 校正。品質篩選依據為追蹤完整度、活動量與轉向偏側程度。','',
                  '## 11/30 至 12/18','',
                  '|實驗|全體|保留|保留 trial 數|保留名單|',
                  '|---|---:|---:|---:|---|'])
    for k in template.ASSAYS:
        group=[f for f in flies if f['condition']==k]
        ok=[f for f in group if audit['qc'][f['sample']]['keep']]
        lines.append(f'|[{template.ASSAYS[k][1]}](index.html#population-{k})|{len(group)}|{len(ok)}|{sum(f["n_trials"] for f in ok)}|{"、".join(f["sample"] for f in ok)}|')
    lines.extend(['','### 完整資料中的重複次數','',
        '|實驗|正式隻數|方向符合|Holm 顯著|符合方向 trial／總 trial|',
        '|---|---:|---:|---:|---:|'])
    for row in rep_counts(audit):
        assert row[4]==row[5]
        lines.append('|'+'|'.join(map(str,row[:4]))+f'|{row[6]}/{row[4]}|')
    lines.extend(['','本表列出這四組在品質篩選前的正式紀錄。同一隻的 trial 為重複觀察。閉迴路亮條 8 隻共 80 次均以全時段 R₁ 計算。11/30、12/01 的 test00 標明為純攝影，未當作額外的正式視覺實驗。12/01 test00 和 test01 為同一隻。'])
    lines.extend(['',direction_notes(audit),'',notes_qc(audit),'','Figure 1 的 c 取原四組全部 33 隻各自前三個 trial 的末段全暗窗。d–g 依主要品質標準納入通過篩選的個體。d 的 OI 熱圖和光柵分析使用同一批個體。h 沿用 10 月正立與倒立資料。裝置圖的 CAD 球徑為 7 mm，12/15 至 12/18 的追蹤設定是 8 mm。','',notes,'',
        '## 分析來源','',
        '[12/09 週報](https://pinche567.github.io/FE_progress/20261209/) · [前期方法與 18 篇文獻](https://github.com/PinChe567/FE_progress/blob/main/20261209/HANDOFF.md)','',
        '在 FE data 執行 python -B -X utf8 20261223/analysis/weekly_report.py。使用原始 CSV、one_dimension.ipynb、AI Outputs 和本機 FE_progress 的 20261209 分析程式及歷史摘要。瀏覽報告不需 Python。',''])
    write(stage/'HANDOFF.md',add_notes('\n'.join(lines)))

if __name__=='__main__':
    from report_paths import seed_preserved
    seed_preserved(CACHE)
    for keys in (BOOKS,['extra']):
        if any(not (CACHE/(test+'_'+key+'.json')).exists() for test in TESTS for key in keys):
            run(TESTS,keys)
    with tempfile.TemporaryDirectory(dir=CACHE,prefix='render_') as tmp:
        build(Path(tmp))

