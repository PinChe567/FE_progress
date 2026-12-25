"""Compact results for 23 Dec. Apply to the assembled report, retaining raw inputs and downloads."""
from pathlib import Path
import re,json,base64,struct
from lib import np,avg,se,read,cache,here,groups,tags,openloop,pair,perm,star,df
import contrast
from streamline import span,replace,take
from html import escape,unescape
from functools import lru_cache
def get(s,mark):
    a,b=span(s,mark);return s[a:b]
def sub(s,mark,value):
    a,b=span(s,mark)
    return s[:a]+value+s[b:]
def many(s,mark):
    start=0
    while mark in s[start:]:
        a,b=span(s,mark,start)
        yield s[a:b]
        start=b
def drop(s,*marks):
    for mark in marks:
        while mark in s:s=sub(s,mark,'')
    return s
def cap(note,kind='finding'):
    return f'<p class="{kind}">{note}</p>'
def method(note):return f'<p class="brief-method">{note}</p>'
def tidy(s):return re.sub(r'\s+',' ',unescape(re.sub('<[^>]+>','',s))).strip()
def fold(title,text):return f'<details class="minor"><summary>{title}</summary>{text}</details>'
def img(name,title):
    png=(folder/(name+'.png')).read_bytes()
    w,h=struct.unpack('>II',png[16:24])
    return '<img class="pa-img" src="data:image/png;base64,'+base64.b64encode(png).decode()+f'" alt="{escape(title)}" width="{w}" height="{h}" loading="lazy" decoding="async" role="button" tabindex="0" title="點圖放大">'
def rawtest(name,n):return tests[name]['holm'][n]
def annotate(key,desc):
    return '<div class="subresult"><b>'+key+'</b>'+desc+'</div>'
def ins(a,i,x):return a[:i]+x+a[i:]
def note_box(label,txt):
    return f'<details class="review-legend"><summary>{label}</summary>{txt}</details>'
@lru_cache(None)
def dat(tg):return pair(tg)
def allstats():
    return note_box('圖例、樣本數與檢定方法','<p>N 為果蠅數，n 為試次數。各隻等權，誤差棒為 ± SEM。雙尾檢定以果蠅為單位，同隻比較用精確符號翻轉，獨立組用精確置換。同一問題的多項比較採 Holm 校正，DH 的探索性比較標示原始 p 值。</p><p>* p &lt; 0.05　** p &lt; 0.01　*** p &lt; 0.001　ns 未達顯著。pp 為百分點。R₁ 是平均方向向量長度，範圍為 0 至 1，越高越集中。</p>')
def protocol(s,k):
    keys={'grid':['grid'],'sweep':['sweep'],'light':['light','black'],'dark':['dark','bright'],'random':['random','bright'],'control':['black','bright']}[k]
    title=get(s,'<header>')
    lead={'grid':'開迴路 · 每隻 3 次','sweep':'開迴路 · 每隻 3 次','light':'亮條與全暗對照 · 每隻 10 次','dark':'固定起始暗條與全亮對照 · 每隻 10 次','random':'隨機起始暗條與全亮對照 · 每隻 10 次','control':'無條紋對照 · 每隻 10 次'}[k]
    info='左右各 6 種速率（6、12、18、24、30、36 °/s），每種各兩段。' if k in ('grid','sweep')else '實驗前全暗 3 s，實驗 60 s，末暗 20 s。'
    rows=[]
    for key in keys:
        r=get(s,'data-protocol="'+key+'"')
        if key=='bright':
            r=re.sub('<small>兩種暗條共用。.*?</small>','<small>'+{'dark':'虛擬暗條從正前方開始，依實測轉向更新。','random':'重播各組的隨機起始角，依全亮組實測轉向更新。','control':'實驗期 270° 全亮，末暗期關燈。'}[k]+'</small>',r)
        if k=='control' and key=='black':r=r.replace('虛擬方位從 0° 起算，以果蠅的轉向更新。','兩個階段均無條紋。')
        rows.append(r)
    header=f'<div class="pr-group"><h4>{lead}</h4><span>{info}</span></div>'
    return f'<section id="protocols-{k}" class="protocols" aria-label="刺激時序總覽">'+title+header+''.join(rows)+'</section>'
def topedit(s):
    gallery=get(s,'<section id="protocols"')
    s=s.replace(gallery,'',1)
    a,b=span(s,'id="repetitions"')
    s=replace(s,[(a,b,fold('各實驗的樣本數與品質篩選',s[a:b]))])
    tabs=get(s,'<div class="assay-tabs" role="tablist"')
    s=s.replace(tabs,'<div id="protocols">'+tabs+'</div>',1)
    s=s.replace('#protocols ','.protocols ').replace('#protocols{','.protocols{')
    s=s.replace('倒立 M06 見逐 test 分析','倒立 M06')
    s=re.sub(r'正立 · 錄製 61 隻、484 次，納入 56 隻、448 次。.*?</p>','正立錄製 61 隻、484 次，納入 56 隻、448 次。'+allstats()+'</p>',s,count=1,flags=re.S).replace('納入 56 隻、448 次。<details','納入 56 隻、448 次。</p><details').replace('</details></p></header>','</details></header>')
    updates=[]
    for k in ('grid','sweep','light','dark','random','control'):
        a,b=span(s,'id="population-'+k+'"')
        g=s[a:b];header=get(g,'<header class="assay-head">')
        g=g.replace(header,protocol(gallery,k),1)
        g=drop(g,'<p class="rv-quick">','<p class="exnote">')
        if k!='control':
            ov=get(g,'<div class="pa-overview">')
            fresh=''
            if k not in ['grid','sweep']:
                lead={'light':'R₁ 用原始方位逐次計算，旋轉座標不影響數值。AD、AF、AG、AH 以每次停留最久的 10° 區間為 0°，AB 則只用前 10 秒的峰位預測後 10 秒。','dark':'前方組目標為 0° ±30°，後方組為 180° ±45°。兩組依本批行為分組，結果供探索。','random':'前方組目標為 0° ±30°，後方組為 180° ±45°。每隻全亮對照分別重播各組四套起始角，取平均後才做組間比較。分組結果供探索。'}[k]
                fresh=method(lead)+get(ov,'<nav class="pa-nav">')+fold('各組數值與樣本數',get(ov,'<div class="extable">'))
            g=g.replace(ov,fresh,1)
        if '<aside class="dark-lit"' in g:
            lit=get(g,'<aside class="dark-lit"')
            g=g.replace(lit,fold('暗條定位的文獻與角度定義',lit))
        updates.append((a,b,g))
    return replace(s,updates)
def openfigs(s,mode):
    items={}
    ds=read(cache/'revision20'/(mode+'_stats.json'))
    sw=mode=='sw'
    q=ds['equal']['pair'][1];members=ds['flies']
    from peak_panels import pv as peak_p,holm as peak_holm
    with np.load(cache/'revision20'/(mode+'_calc.npz')) as pc:
        oi=pc['oi']
    speed_change=[d['pair'][1]['late']-d['pair'][1]['early']for d in members]
    oi_p=peak_holm([peak_p(np.array(speed_change)),peak_p(oi[:,1]-oi[:,0])])[1]
    o=openloop(mode)
    base=[d['base']for d in members]
    tit='亮條' if sw else '光柵'
    stim=np.array(q['givenStim'])
    assert np.allclose(stim.sum(axis=1),100)
    wave=np.array(ds['equal']['wave'])
    sign=np.sign(ds['speeds'])
    tm=np.array(ds['times'])
    w=avg(wave[:,0,:]*sign[:,None])
    r=np.corrcoef(wave[:,0,:]);above=np.triu(np.ones_like(r,bool),k=1)
    same=(sign[:,None]==sign[None,:])
    for k in 'ABFGHIJKOQS':
        a,b=span(s,'id="rv-'+mode+'-'+k+'"');g=s[a:b]
        h=get(g,'<div class="rv-main">')
        txt=''
        notes={
            'A':f'校正後，{tit}左移與右移時的平均轉速分別為 {q["L"]:+.1f} 與 {q["R"]:+.1f} °/s，{(o["h"]>0).sum()}/24 次的右移轉速高於左移。',
            'B':f'刺激由 6 增至 36 °/s 時，平均轉速半差從 {avg((o["y"][:,6]-o["y"][:,5])/2):.1f} 增至 {avg((o["y"][:,-1]-o["y"][:,0])/2):.1f} °/s。',
            'F':f'以 5 秒為一段，逐隻平均 Pearson r＝{avg(o["r"]):.3f}、Spearman ρ＝{q["epoch"][1]:.3f}、R²＝{avg(o["r"]**2):.3f}。',
            'G':f'各速度等權後，起動後首 0.5 秒的順向轉速平均為 {avg(w[tm<.5]):.1f} °/s，1–5 秒為 {avg(w[tm>=1]):.1f} °/s。',
            'H':f'起動後 0–0.5 秒與 1–5 秒的順向轉速為 {q["early"]:.1f}、{q["late"]:.1f} °/s，OI 為 {np.mean(oi[:,0]):.3f}、{np.mean(oi[:,1]):.3f}（Holm p = {oi_p:.4f}）。',
            'I':f'校正後，左移時左轉佔 {stim[0,0]:.1f}%，右移時右轉佔 {stim[2,2]:.1f}%。',
            'J':f'每隻的擬合峰位介於 {min(base):+.1f} 和 {max(base):+.1f} °/s，扣除後，擬合頂點對齊 0 °/s。',
            'K':'',
            'O':f'同方向不同速度的轉速波形平均相關為 {avg(r[above&same]):.2f}，反向刺激為 {avg(r[above&~same]):.2f}。',
            'Q':f'刺激由 6 增至 36 °/s，平均追隨增益由 {q["gain"][0]:.2f} 降至 {q["gain"][-1]:.2f}。',
            'S':''
        }
        h=re.sub(r'<p class="rv-note">.*?</p>','',h,flags=re.S)
        if k=='F':
            g=g.replace('校正前後的相關性與決定係數','刺激速度與轉速的相關性')
            h='<div class="rv-main">'+img(mode+'_F',tit+'速度與轉速的逐隻相關係數及 R²')+'</div>'
        if k=='K':
            rs=re.findall(r'<h6>[^<]*?R² = ([\d.]+)</h6>',h)
            assert len(rs)==3,rs
            notes[k]=f'逐隻迴歸的轉速平均 R² 在校正前後均為 {rs[1]}，角加速度為 {rs[2]}。' if rs[0]==rs[1] else f'逐隻迴歸的平均 R² 為校正前 {rs[0]}、校正後 {rs[1]}、角加速度 {rs[2]}。'
        if k=='S':
            if sw:nums=[8.898,47.77]
            else:nums=[float(val)for val in re.findall(r'<title>平均 · 0.00 · ([\d.]+)',h)][-2:]
            notes[k]=f'包含停步時，平均平移速率為 {nums[0]:.2f} mm/s，平均絕對轉向速率為 {nums[1]:.2f} °/s。'
        txt={'A':'藍圓為左移，橘方為右移。雙向試次指兩個方向的平均轉速都與刺激同向。','B':'淡線為逐次反應，綠線為逐隻平均 ± SEM，橘虛線擬合六個速度均值。',
        'F':'只取移動期，每點一隻，菱形為平均 ± SEM。每隻扣除固定值不改變相關與 R²，故只畫一次。','G':'藍色左移、橘色右移，深色代表較快。黑虛線為起動。'+('灰點線為亮條通過正前方。' if sw else ''),
        'H':'僅取 ±36 °/s，比較起動後 0–0.5 s 與 1–5 s，OI 越高表示順向轉動比例越高。','I':'每欄加總 100%，絕對轉速 ≤3 °/s 視為停轉。','J':'取 72 段刺激靜止時的前進樣本（≥0.5 mm/s），三次試驗的平滑密度等權平均。從主峰往兩側取峰高 ≥80% 的連續區間擬合二次曲線，三次共用頂點轉速。粗線為擬合區段，圓點為頂點。','K':'上排用移動段均值逐隻擬合，下排為移動幀的逐隻平均分布。色階中央為非零格中位數，白色為零。','O':'色階為起動後 5 秒的 Pearson r（−1 至 1）。','Q':'增益為平均絕對轉速除以刺激速率，正時差代表反應較晚。','S':'細線為個體，粗線為平均。最快 50% 與 20% 按有效時間計算。'}[k]
        h=ins(h,h.index('>')+1,cap(notes[k])+method(txt))
        items[k]=(a,b,sub(g,'<div class="rv-main">',h))
    edits=[]
    for k,(a,b,g)in items.items():
        other={'K':'I','I':'K'}.get(k,k)
        edits.append((a,b,items[other][-1]))
    return replace(s,edits)
def single(name,ab,pv,labels):
    return '<div class="ct one-metric"><div class="ct-set" style="--ct:1">'+contrast.small(name,*ab,pv,labels)+'</div></div>'
def band(g):
    return get(g,'<div class="pa-band')
def matched(k,g):
    rows=list(many(g,'<div class="pa-row">'))
    light=k in ('DB','V','W','Y','AB','AD–AH','AP','AQ')
    random=k in ('DD','DF','CA','CB','CC','CF','CM＋CN＋CR＋CS','CO','CV＋CX','CW','DA')
    base='random' if random else 'dark'
    vals=dat('light')
    title=g[:g.index('</h4>')+5] if '</h4>'in g else g[:g.index('</summary>')+10]
    tail=g[g.rindex('</'):]
    extra=get(g,'<details class="pa-raw">') if '<details class="pa-raw">' in g else get(g,'<details class="gh-info"') if k=='DF' else ''
    out=[];notes='';head=''
    if k in ('DC','DD'):
        extra=drop(extra,'<div class="gh-compare"','<details class="gh-info"')
        extra=re.sub('<p class="gh-note">.*?</p>','',extra,flags=re.S)
    if k=='AB':extra=''
    if k in ('BC','CC'):
        title=title.replace('逐次目標佔時與前後半重現性','每 20 秒的目標佔時與方向集中度')
        rows=rows[3:]
    if k in ('BU＋BW','CV＋CX'):
        title=title.replace('目標區內外的停留與位移','目標區內外的前進與後退距離')
    if k in ('BB','CB'):
        title=title.replace('目標區佔時與打亂對照','目標佔時比打亂多多少？')
    if k=='AD–AH':
        notes='每次以停留最久的 10° 區間為 0°。末暗同時顯示自身峰及沿用末段峰，後者才保留跨期偏移。'
        out.append(rows[0])
        out.append(drop(rows[1],'<div class="ct"','<div class="ct-in"'))
        a,b=vals
        out.append(cap('峰位對齊後，亮條組 60 秒平均路徑的終點離起點約 97 mm，全暗組約 23 mm。'))
        out.append('<h5 class="afag-head">AF 與 AG　逐秒方位及行走速率</h5>'+method('同一時窗左看方位、右看速率。各指標共用色階，中央為非零格中位數，白色為零或缺值。'))
        for j,title0 in enumerate(('實驗全期 60 s','實驗末段 20 s','末暗 20 s · 自身峰','末暗 20 s · 沿用實驗末段峰')):
            def metrics(z):
                m=avg(z['dens'+str(j)])
                occ=np.nanmean(m[16:21].sum(0))
                y=avg(z['sp'+str(j)])[:,16:21]
                slow=100*y[:5].sum()/y.sum()
                return occ,slow
            (oa,sa),(ob,sb)=map(metrics,vals)
            out.append('<div class="pa-row"><h5>'+title0+'</h5>'+band(rows[3])+img('AFAG'+str(j),title0+' · 每秒方位佔時與方位對平移速率')+cap(f'峰位 ±25° 內的逐秒平均佔時，亮條 {oa:.0f}%、全暗 {ob:.0f}%，其中速率低於 5 mm/s 的比例分別為 {sa:.0f}%、{sb:.0f}%。')+'</div>')
        return title+method(notes)+''.join(out)+tail
    ri=0
    for row in rows:
        if '<img 'not in row:out.append(row);continue
        i=ri if light else ri%2
        tg='light' if light else base+('-back' if i else '-front')
        if not light and ri==2 and k in ('BV','CW'):tg=base+'-front'
        ds=dat(tg);a,b=ds
        idx=tags.index(tg)-1
        tone='亮條' if light else ('後方組' if i else '前方組')
        ct='全暗' if light else '全亮'
        old=drop(row,'<p class="pa-find">')
        new=drop(old,'<div class="ct"','<div class="ct-in"')
        def plot(content):return '<div class="pa-row">'+band(row)+content+'</div>'
        def app(c):return new[:-6]+c+'</div>'
        msg=''
        if k in ('DB','DC','DD'):
            notes='每秒移動一個 15 秒窗，只取前進 ≥0.5 mm/s 的樣本。顏色越亮代表越常出現，越靠外圈代表方向越穩。'
            msg=f'{tone}在實驗期的平均向量長度為 {avg(a["r15"])[0]:.2f}，{ct}為 {avg(b["r15"])[0]:.2f}，{tone}短時間內的朝向較集中。'
        elif k=='W':
            notes='上圖比較同一隻各時窗與末暗，三項配對檢定用 Holm 校正。下圖比較同一時窗的兩組，四項獨立置換檢定用 Holm 校正。'
            new=ins(new,new.index('<details'),cap('亮條三個時窗的 R₁ 均高於同次末暗（皆 p = 0.0234），全暗組均未達顯著。')+'<h5>同期組間比較</h5><div class="w-overlay">'+img('W','各時窗的亮條與全暗方向集中度比較')+'</div>')
            msg='亮條與全暗只有在 40–60 秒的組間差異達顯著（R₁ 0.794 對 0.560，p = 0.0267）。'
        elif k=='V':
            notes='橫軸為試次，縱軸為個體。R₁ 越接近 1，該次朝向越集中。'
            new=old
            ns=[(d['w'][:,:,2,0]>d['w'][:,:,3,0]).sum()for d in ds]
            msg=f'末段比末暗更集中的試次，亮條有 {ns[0]}/80 次，全暗有 {ns[1]}/80 次。'
        elif k in ('Y','BN','CO'):
            notes='每點為一次試驗，顏色代表 test，圓點大小代表行走時間比例。角度為該次的平均方位。'
            new=old
            y,z=[avg(d['sc'][:,:,1,:,0],(0,1))for d in ds]
            msg=f'{tone}全期的逐次平均 R₁ 為 {y[0]:.2f}，{ct}為 {z[0]:.2f}，到末暗時分別為 {y[1]:.2f} 和 {z[1]:.2f}。'
        elif k=='AB':
            title=title.replace('前半段能否預測後半段？','前 10 秒的方向能否維持到後 10 秒？')
            notes='實驗末段及末暗各取 20 秒，以前 10 秒峰位為基準。後 10 秒平均餘弦越高、兩半峰位差越小，方向越穩。'
            labs=['末段維持分數','末暗維持分數','末段峰位差（°）','末暗峰位差（°）']
            m=[avg(h['cv'],1) for h in ds]
            lines=[(name,m[0][:,1+j%2,j//2],m[1][:,1+j%2,j//2])for j,name in enumerate(labs)]
            new=plot(img('AB','各 20 秒內前後半的方向維持與峰位偏移')+contrast.grid('同期組間比較',lines,ds))
            msg='亮條末段比末暗更能維持方向，平均餘弦為 0.564 對 0.309，峰位差為 41° 對 67°（兩項 p = 0.0156）。'
        elif k=='AP':
            notes='細線為各隻，粗線為平均。每秒彙整平滑速率，陰影為末暗。'
            msg='亮條組在末暗的轉向速率高於實驗末段，全暗組的前後變化較小。'
        elif k in ('AQ','BZ','DA'):
            notes='各列依序為行走時前進、轉向時旋轉、全時平移與全時旋轉。最快 50% 及 20% 按有效時間計算。'
            new=old
            y=avg(a['speed'])[:,:,0]
            msg=f'{tone}實驗期與末暗的平均平移速率分別為 {y[0,2]:.1f} 和 {y[1,2]:.1f} mm/s，絕對轉向速率為 {y[0,3]:.1f} 和 {y[1,3]:.1f} °/s。'
        elif k in ('BA','CA'):
            notes='淺線為逐次軌跡，點為逐秒圓形平均，橫線為 SEM。比較 60 秒平均絕對角距，固定與隨機各兩組共四項做 Holm 校正。'
            yy=[avg(h['err'],(1,2))for h in ds]
            new=app(single('距目標角距（°）',yy,rawtest('BA',idx),ds))
            msg=f'{tone}與目標相距 {avg(yy[0]):.1f}°，比全亮重播的 {avg(yy[1]):.1f}° 更近。'
        elif k in ('BB','CB'):
            notes='取每隻 60 秒目標佔時減同起點打亂均值（1,000 次）。正值代表高於打亂，四組差值各對全亮做 Holm 校正。'
            yy=[avg(h['target'][:,:,2],1)for h in ds]
            new=plot(single('實測 − 打亂（pp）',yy,rawtest('BB',idx),ds))
            msg=f'{tone}較打亂高 {avg(yy[0]):.1f} 個百分點，全亮為 {avg(yy[1]):+.1f} 個百分點，兩組差異達顯著。'
        elif k in ('BC','CC'):
            notes='上排為目標區佔時，下排為 R₁。每個時窗都和同隻的末暗 20 秒配對，各指標的三次比較做 Holm 校正。'
            y=avg(a['windows'],(0,1));r=avg(a['w'][:,:,:,0],(0,1))
            msg=f'{tone}的目標佔時從首段 {y[0]:.1f}% 到末段 {y[2]:.1f}%（末暗 {y[3]:.1f}%），末段 R₁ 為 {r[2]:.2f}，末暗為 {r[3]:.2f}。'
        elif k in ('BF','CF'):
            notes='取前 20 秒。每度佔時＝區內或區外佔時百分比 ÷ 對應角寬。上排按時間加權，下排以 20 Hz 取樣。圖上括號比較同組區內外，兩個角寬做 Holm 校正。'
            width=45 if i else 30
            xx=np.arange(-177.5,180,5)
            def delta(d,j,w):
                y=d['bf'][:,j,abs(xx)<w].sum(1)
                return y/(2*w)-(100-y)/(360-2*w)
            q=tests['BF-'+tg]['holm']
            yy=[[delta(d,j,w)for d in ds]for j,w in enumerate([width,10])]
            msg=f'±{width}° 時，{tone}的區內減區外為 {avg(yy[0][0]):+.3f} %/°，全亮為 {avg(yy[0][1]):+.3f} %/°，兩組差值比較 {star(q[0])}（p = {q[0]:.4f}）。'
            new=app('<div class="ct"><div class="ct-head">區內減區外 · 兩組直接比較<span>兩個角寬做 Holm 校正</span></div><div class="ct-set" style="--ct:2">'+''.join(contrast.small(f'±{w}° 差值（%/°）',*yy[j],q[j],ds) for j,w in enumerate([width,10]))+'</div></div>')
            if not i:
                new=app(method('前方組只有 4 隻，即使全部同向，雙尾符號翻轉檢定最低 p 仍為 0.125。全亮有 8 隻，且虛擬方位'+('依各次隨機起點重播。'if random else '從 0° 開始，早期可聚在正前方。')))
        elif k in ('BL＋BM＋BQ＋BR','CM＋CN＋CR＋CS'):
            notes='上排為條紋或虛擬方位，下排為身體平移方向（速率 >0.5 mm/s）。速率比為平移除以絕對角速率。白色為零或缺值，色階中央為非零格中位數。'
            j=ri//2
            h=avg(a['hist'+str(j)]) # phase, speed bin, direction
            n=h.shape[-1];wid=30 if not i else 45
            mask=abs(np.linspace(-180,180,n,endpoint=False)+180/n)<wid
            # Avoid interpolating sector edges: report peak angular bin center.
            peak=(np.argmax(h[0].sum(0))+.5)*360/n-180+(180 if i else 0)
            deg=(peak+180)%360-180
            metric=['平移速率','角速率','速率比'][j]
            val=[1.125,10.5,0][j]
            cdf=h[0].sum(1).cumsum();idx0=np.searchsorted(cdf,cdf[-1]*.5)
            edge=(idx0+1)*val if j!=2 else np.geomspace(.01,10.01,41)[idx0+1]-.01
            msg=f'{tone}的{metric}圖中，實驗期佔時最多的條紋方位格中心為 {deg:+.0f}°，約一半時間的{metric}低於 {edge:.2f} '+['mm/s','°/s','mm/°'][j]+'。'
        elif k in ('BU＋BW','CV＋CX'):
            notes='分別累計區內外的前進和後退距離。實驗期 60 秒、末暗 20 秒，距離同時受停留時間和速率影響。'
            new=plot(img(tg+'_dist',tone+'區內外前進和後退距離')+contrast.grid('實驗期組間比較',[(lab,x,y)for (lab,x),(_,y)in zip(*[contrast.matrix(h,'bw')[4:]for h in ds])],ds))
            msg=f'在目標區內，{tone}實驗期平均前進 {avg(a["bw"][:,0,0,2]):.1f} mm，全亮為 {avg(b["bw"][:,0,0,2]):.1f} mm。'
        elif k in ('BV','CW'):
            notes='正上方為 0°，正下方為 180°，每格 30°。實線為實驗期，棕色虛線為末暗。對折圖合併相反方向以顯示共同軸線。'
            if ri==2:
                new=plot(img(tg+'_axial','180° 軸向對折'))
                msg='合併兩組後，實驗期佔時最多的是前後軸，對折後無法區分朝前或朝後。'
            else:
                z=avg(a['polar']) [0];deg=(np.argmax(z)*30+(180 if i else 0))%360-180
                new=plot(img(tg+'_polar',tone+'實際方位的 360° 分布'))
                msg=f'{tone}的實驗期最高峰在 {int(deg)}° 的分箱（佔 {max(z):.1f}%），落在'+('正後方 ±45°' if i else '正前方 ±30°')+'範圍內。'
        elif k=='DF':
            notes='同隻的十個起始角逐一重配到各次轉向軌跡，以 10–60 秒的「重配角距 − 原序角距」衡量是否更靠近目標。'
            new=old
            msg=f'{tone}沿原始起點行走時，比同隻重配起點平均更接近目標 {avg(df(a)):.1f}°，全亮重播的改善量為 {avg(df(b)):+.1f}°。'
        else:raise KeyError(k)
        assert msg
        out.append(app(cap(msg)));ri+=1
    return title+method(notes)+''.join(out)+extra+tail

def controls(k,g):
    g=drop(g,'<div class="ct"','<p class="exresult">')
    msg={'DH':'','DG':'無條紋時，全亮組平均平移速率為 5.47 mm/s，全暗組為 4.52 mm/s，行走比例分別為 58% 和 55%。',
    'DI':'兩種暗條的後方組共 8 隻，進入末暗後每一隻都走得更快、轉得更多。'}[k]
    if k=='DH':
        charts=re.findall('<svg .*?</svg>',g,flags=re.S)
        assert len(charts)==2
        raw=tests['DH']['raw']
        assert len(raw)==20
        groups0=['閉迴路亮條','固定起始前方組','固定起始後方組','隨機起始前方組','隨機起始後方組']
        # Each control has a separate stack. Draw the longest brackets at the top.
        for z,before in enumerate(charts):
            xs=[float(x) for x in re.findall('<text x="([\\d.]+)" y="16.00"[^>]*>',before)]
            assert len(xs)==7,xs
            g0=before.replace('viewBox="0 0 580 296"','viewBox="0 -230 580 526"')
            annotation='<g class="dh-tests" text-anchor="middle" font-size="11.6" font-family="Arial, Microsoft JhengHei, sans-serif">'
            counts=[]
            for j,(control,c)in enumerate([('全亮','#886411'),('全暗','#354f70')]):
                top=-96-112*j
                annotation+=f'<g fill="{c}"><text x="49" y="{top+43}" font-size="12.6" font-weight="700">對{control}</text><path d="M81 {top-6}v91" stroke="{c}" stroke-width="1.6" opacity=".55"/></g>'
                counts.append(0)
                for idx in range(5):
                    pv=raw[z*10+j*5+idx]
                    counts[-1]+=int(pv<.05)
                    x1,x2=xs[idx],xs[5+j]
                    y=top+21*idx
                    sig=star(pv)
                    title=f'{groups0[idx]}與{control}，雙尾精確置換，未校正 p = {pv:.6f}'
                    annotation+=(
                        f'<g class="dh-p" data-raw="{pv:.12g}" data-reference="{control}" data-condition="{groups0[idx]}" role="group" aria-label="{title}">'
                        f'<title>{title}</title><path d="M{x1} {y+5}V{y}H{x2}v5" fill="none" stroke="{c}" stroke-width="1.12" stroke-linejoin="miter"/>'
                        f'<text x="{(x1+x2)/2:.2f}" y="{y-4}" fill="{c}" font-weight="500"><tspan font-weight="700">{sig}</tspan>  p = {pv:.4f}</text></g>')
            annotation+='</g>'
            g0=g0.replace('</svg>',annotation+'</svg>')
            result=['亮條、固定後方組和隨機前方組的 R₁₅ 均高於兩個對照，隨機後方組僅高於全亮。','五組的 R₆₀ 均高於全亮，其中四組也高於全暗，只有固定前方組對全暗未達顯著。'][z]
            if [v<.05 for v in raw[10*z:10*z+10]]!=[[1,0,1,1,1,1,0,1,1,0],[1,1,1,1,1,1,0,1,1,1]][z]:
                result=f'與全亮比較有 {counts[0]}/5 組、與全暗比較有 {counts[1]}/5 組的原始 p 值低於 0.05。'
            g=g.replace(before,g0+cap(result),1)
        g=g.replace('兩圖只取前進速度 ≥ 0.5 mm/s 的時間。每 15 秒窗至少前進 3 秒，窗距 1 秒。先平均同一次試驗的窗，再平均同隻試次。兩圖使用相同試次。','<strong>探索性比較，星號依未校正的 p 值標示。</strong>每組分別與全亮、全暗做雙尾精確置換檢定，共 20 項。F 為 fixation，A 為 anti-fixation。')
        extra='兩圖採相同試次，只計前進速度 ≥ 0.5 mm/s 的時間。15 秒窗每秒移動一次，窗內至少前進 3 秒。先取試次平均，再按隻等權。圖中顯示平均值 ± SEM。'
        g=g.replace('<div class="exgrid">',fold('取樣與統計單位',method(extra))+'<div class="exgrid">',1)
        return g

    if k=='DG':
        table=get(g,'<div class="extable">')
        g=g.replace(table,fold('逐隻數值',table))
    return g[:-10]+cap(msg)+'</section>'
def paper(s):
    notes=['光柵和開迴路單亮條都引出同向轉動，閉迴路亮條在末 20 秒的方向比全暗更集中。','15 塊 LED 板覆蓋前方 270°，後方 90° 沒有實體顯示。','主機依球面位移更新條紋方位，再由 Arduino 逐欄寫入 LED 並回覆。','光柵、開迴路亮條與閉迴路的延遲中位數分別約 36.8、21.2 和 19.3–19.4 ms，未含曝光及發光延遲。','61 隻正立果蠅中，56 隻通過行走與轉向品質篩選，共 448 次試驗。','光柵的 24 次試驗都呈正向轉速半差，逐隻平均 Pearson r 為 0.54。','單亮條的 24 次試驗有 23 次呈正向轉速半差，逐隻平均 Pearson r 為 0.68。','亮條末段的平均 R₁ 為 0.794，高於同期全暗的 0.560。','固定暗條的前、後方組全期目標佔時分別為 35.7% 和 45.6%，均高於各自全亮重播。','隨機起始下，前、後方組沿用原始起點時比重配起點平均接近目標 11.6° 和 9.5°。']
    changes=[]
    for idx,m in enumerate(re.finditer('<div class="pa-cap">',s)):
        a,b=span(s,m[0],m.start())
        if idx>=len(notes):break
        changes.append((a,b,cap(notes[idx])+fold('圖說與方法',s[a:b])))
    assert len(changes)==10
    return replace(s,changes)
CSS="""<style id="review23">
#protocols,.protocols{scroll-margin-top:16px}
#population .protocols{margin:1rem 0 1.25rem}
#population .protocols header{margin-bottom:.45rem}
#population .protocols h3{font-size:1.08rem}
#population .protocols .pr-row{padding:.58rem .72rem}
#population .protocols .pr-group{padding:.4rem .72rem}
#population .protocols .pr-group span{font-size:.82rem}
#population .assay-tabs{margin:.85rem 0}
body .minor,body .review-legend{font-size:.9rem;color:#49615b;margin:.65rem 0 1rem}
body .minor>summary,body .review-legend>summary{font-size:.89rem;font-weight:600;color:#325c55;cursor:pointer}
body .minor[open]>summary{margin-bottom:.7rem}
body .minor table{font-size:.92rem}
body .chapter .finding{margin:.56rem 0 .65rem;line-height:1.62;font-size:1rem;font-weight:550;border-left:3px solid #328779;padding:.26rem 0 .26rem .8rem;color:#134f44;background:none}
body .chapter .brief-method{font-size:.9rem;color:#52635f;line-height:1.6;margin:.35rem 0 .8rem}
#population .pa-row{margin-top:.9rem}
#population .pa-row h5{font-weight:650}
#population .pa-box .pa-row .finding{font-size:.95rem}
#population .one-metric .ct-set{max-width:325px;margin:.25rem auto;display:grid;grid-template-columns:1fr}
#population .one-metric .ct-single{width:100%;max-width:none}
#population .w-overlay{width:min(100%,850px);margin:.3rem auto}
#population #compare-BB .pa-row,#population #compare-CB .pa-row{width:48%;vertical-align:top;display:inline-block;margin-right:1%}
#population .pa-box .pa-row>.pa-band{margin-bottom:.35rem}
#population #compare-BB .pa-band span,#population #compare-CB .pa-band span{font-size:.94rem}
#population #compare-BB .pa-band small,#population #compare-CB .pa-band small{display:block;margin:0}
#population .pa-box .pa-row .ct .ct-head{font-size:.88rem}
#population .pa-box .pa-row .ct .ct-head span{font-size:.8rem}
#population .afag-head{margin:1.2rem 0 .4rem}
#population #chart-DH .exgrid>div{min-width:0}
#population #chart-DH svg{max-height:none;overflow:visible}
#population #chart-DH .dh-p{cursor:help}
#population .pa-box .pa-title{font-size:1.12rem}
#population .pa-box .pa-row>h5{padding:.3rem 0}
#daily .test .finding{font-size:.93rem;margin-top:.4rem}
#daily .test .read-figure {margin-bottom:1.25rem}
@media(max-width:850px){#population #compare-BB .pa-row,#population #compare-CB .pa-row{width:100%;display:block;margin-right:0}#population #chart-DH .exgrid{grid-template-columns:1fr}}
</style>"""
def refine(s,assets=None,with_daily=True):
    global tests,folder
    folder=assets or here/'pics'/'summary'
    if not (folder/'tests.json').exists():
        from review_plots import chartset
        chartset(folder)
    tests=read(folder/'tests.json')
    # Only the population section is rewritten; leave inline SVG and embedded files verbatim elsewhere.
    i=s.index('<section id="population"');j=s.index('<section id="paper-figure1"')
    top,mid,bottom=s[:i],s[i:j],s[j:]
    top=top.replace('</head>',CSS+'</head>')
    top=re.sub(r'<p class="fe-count">12/22 新增正立對照.*?</p>','',top,1,flags=re.S)
    mid=topedit(mid)
    for q in ('yg','sw'):mid=openfigs(mid,q)
    changes=[]
    for m in re.finditer(r'<(?:article|details) class="pa-box" id="compare-([^"]+)"[^>]*>',mid):
        a,b=span(mid,m[0],m.start());changes.append((a,b,matched(m[1],mid[a:b])))
    assert len(changes)==29
    for k in ('DG','DH','DI'):
        a,b=span(mid,'id="chart-'+k+'"');changes.append((a,b,controls(k,mid[a:b])))
    mid=replace(mid,changes)
    for old,new in [('逐次目標佔時與前後半重現性','每 20 秒的目標佔時與方向集中度'),('目標區內外的停留與位移','目標區內外的前進與後退距離'),('目標區佔時與打亂對照','目標佔時比打亂多多少？'),('前半段能否預測後半段？','前 10 秒的方向能否維持到後 10 秒？')]:mid=mid.replace(old,new)
    bottom=paper(bottom)
    if with_daily:
        from trial_results import per_test
        top=per_test(top,folder)
    return top+mid+bottom
