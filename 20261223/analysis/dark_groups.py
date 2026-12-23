"""Fixed, mutually exclusive groups for the 12/23 dark bar pages."""
from pathlib import Path
import re,json,tempfile

# Keep the experimenter's labels even if a fly changes direction in T6–10.
MEMBERS={
    'dark':{'front':('B05','G03','H03','I05'), 'back':('C03','D02','G01','J02')},
    'random':{'front':('B01','B04','C04','H05'), 'back':('G02','H01','H02','J04')},
}

def verify(groups):
    for kind,pair in MEMBERS.items():
        front,back=map(set,pair.values())
        assert front.isdisjoint(back) and front | back == set(groups[kind]),kind

def subset_plates(stage,audit,data):
    """Compile secondary movement, angle and concentration figures using only the group members."""
    import weekly_report as w
    import compact_bars
    import plate_data
    plate_data.oi_scale=w.template.oi_scale=w.matched_scales.oi_scale
    jobs={f'{kind}-{zone}':[kind,list(ids),False] for kind,pair in MEMBERS.items() for zone,ids in pair.items()}
    dist=w.matched_scales.setup(stage,jobs,audit)
    tests=w.contrasts.measure(stage,audit,jobs,dist)
    from dark_fixation import summarize
    groups=summarize({k:[i for ids in pair.values() for i in ids] for k,pair in MEMBERS.items()},data)
    for code,g in groups.items():
        tests[code]['primary']=dict(raw=g['p'],p=g['adj'],family='分組目標區對照',total=4)
    raw=w.initial_figures.compile_plates(stage,audit,jobs)
    def asset(key):
        return json.loads((stage/'assets'/(key+'.js')).read_text('utf8').split('=',1)[1].strip().rstrip(';'))['flies']
    books=asset('notebook-one-data')
    posters=asset('bar-poster-data')
    moments=w.bar_aggregation.calculate({i for _,names,_ in jobs.values() for i in names})
    figures=w.bar_aggregation.render(jobs,moments)
    result={}
    for code,(kind,ids,_) in jobs.items():
        key='population-'+kind
        group={**audit,'qc':{i:{**v,'keep':i in ids,'strict':i in ids} for i,v in audit['qc'].items()}}
        src=w.initial_figures.SNAPSHOT.search(raw[code])[3]
        # The paired comparisons and main figure are supplied separately by dark_fixation.
        src=src[src.index('</figure>')+len('</figure>'):]
        stats=groups[code]['rows']
        local=[dict(f,effect=stats[f['sample']]['effect']) if f['sample'] in stats else f for f in group['flies']]
        leave=w.comparison(dict(group,flies=local),kind).replace('前方佔時差','目標區佔時差')
        src=leave+src
        src=src.replace(' aria-label="undefined"','')
        src=re.sub(r'(<p class="read-result"><b>[^<]+</b>)(.*?)(</p>)',r'\1<span>\2</span>\3',src)
        doc=f'<head></head><header><p></p></header><div role="tabpanel" id="{key}">'+src+'</div>'
        doc=w.annotate(doc,group,books,posters)
        doc,_=w.contrasts.annotate(doc,{key:tests[code]})
        chart={key:figures[code]}
        doc=w.bar_aggregation.revise_html(w.vertical_keys(doc),chart)
        doc,_=compact_bars.apply(doc,'',chart,books,group)
        body=doc.split(f'id="{key}">',1)[1].removesuffix('</div>')
        body=re.sub(r'heat-scale-(\d+)',lambda m:'heat-scale-'+code+'-'+m[1],body)
        assert not re.search(r'NaN|undefined',re.sub(r'data:image/[^"]+','',body))
        for i in ids:assert i in body
        print('Group panels',code,len(ids),body.count('<figure '),flush=True)
        result[code]=body
    return result

def build_subsets(data=None):
    import weekly_report as w
    if data is None:
        import sector_stats
        data=sector_stats.load()
    with tempfile.TemporaryDirectory(dir=w.CACHE,prefix='subsets_') as folder:
        stage=Path(folder)
        audit=w.inputs(stage)
        audit['qc'],audit['details']=w.apply_quality(audit)
        selected=[f for f in audit['flies'] if audit['qc'][f['sample']]['keep']]
        audit['main_groups']=w.lit.group_results(selected)
        verify({k:[f['sample'] for f in selected if f['condition']==k] for k in MEMBERS})
        return subset_plates(stage,audit,data)

if __name__=='__main__':
    from weekly_inputs import CACHE
    (CACHE/'dark_group_panels.json').write_text(json.dumps(build_subsets(),ensure_ascii=False),encoding='utf8')
