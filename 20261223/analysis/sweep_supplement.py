"""S5 is a separate descriptive open-loop result, computed from the exact displayed trials."""
from pathlib import Path
from io import BytesIO
import base64, json, re
import numpy as np

def draw(flies, *, use_peak=False):
    from supplementary import newfig,panel,sample_tag,axes,label,stroke,INK,TEAL,NAVY,GREY,CORAL,LIGHT,at_height
    def layout():
        fig,a=newfig(5,'Open-loop light bar   /   Turning during a 5 s sweep')
        speeds=np.array([-36,-30,-24,-18,-12,-6,6,12,18,24,30,36])
        ids=[f['id'] for f in flies]
        n=len(flies)
        raw=[];halves=[]
        for f in flies:
            tr,_,v,_,y=np.array(f['segments'])[:,:5].T
            assert len(tr)==72 and all(np.sum((tr==j)&(v==s))==2 for j in (1,2,3) for s in speeds)
            raw.append([y[v==s].mean() for s in speeds])
            halves.append([.5*(y[(tr==j)&(v>0)].mean()-y[(tr==j)&(v<0)].mean()) for j in (1,2,3)])
        h=np.array(halves);raw=np.array(raw)
        hz=np.array([f['base'] for f in flies])
        corrected=raw-hz[:,None]
        np.testing.assert_allclose(h.mean(1),[f['pair'][0]['half'] for f in flies],atol=.00001)
        np.testing.assert_allclose(h.mean(1),.5*(corrected[:,6:].mean(1)-corrected[:,:6].mean(1)),atol=.00001)
        lo=20*np.floor(min(raw.min(),corrected.min())/20)
        hi=20*np.ceil(max(raw.max(),corrected.max())/20)
        for k,(x,s,vals) in enumerate(((2,'Raw turning',raw),(94,('Forward-walk mode subtracted' if use_peak else 'Static baseline subtracted'),corrected))):
            panel(a,x,13,'ab'[k],s)
            sample_tag(a,x+84,13,n,n*3)
            ax=axes(fig,x+13,19,70,43)
            ax.axhline(0,color='#739089',lw=.6,ls='--')
            ax.axvline(0,color='#ccd7d4',lw=.5)
            for row in vals:ax.plot(speeds,row,lw=.65,color='#9ebfb8',alpha=.8)
            ax.errorbar(speeds,vals.mean(0),yerr=vals.std(0,ddof=1)/np.sqrt(n),color=TEAL,marker='o',ms=2.5,lw=1.1,elinewidth=.75,capsize=1.6)
            ax.set(ylim=(lo,hi),xlim=(-40,40),xticks=[-36,-24,-12,0,12,24,36],xlabel='Bar velocity (°/s)',ylabel='Fly yaw velocity (°/s)')
        label(a,92,76,'Thin lines, individual flies     •     Dark lines, across-fly mean ± 1 SEM     •     Positive values indicate rightward motion',6.2,GREY)
        stroke(a,2,81,181,81,LIGHT)
        panel(a,2,87,'c','Within-fly turning by direction')
        sample_tag(a,86,87,n,n*3)
        ax=axes(fig,15,93,70,45)
        lr=np.column_stack((corrected[:,:6].mean(1),corrected[:,6:].mean(1)))
        ax.axhline(0,ls='--',lw=.65,color=GREY)
        for row in lr:ax.plot([0,1],row,marker='o',color='#739e99',lw=.8,ms=2.5)
        ax.plot([0,1],lr.mean(0),lw=1.6,color=TEAL,marker='o',ms=4)
        ax.set(xlim=(-.3,1.3),ylim=(-max(50,abs(lr).max()+6),max(50,abs(lr).max()+6)),xticks=[0,1],xticklabels=['Leftward bar','Rightward bar'],ylabel='Adjusted yaw (°/s)')
        panel(a,94,87,'d','Turning half-difference by trial')
        sample_tag(a,180,87,n,n*3)
        ax=axes(fig,106,93,72,45)
        ax.axhline(0,ls='--',lw=.65,color=GREY)
        for j,(col,dx) in enumerate(zip([NAVY,CORAL,'#9474a5'],[-.21,0,.21])):
            ax.scatter(np.arange(n)+dx,h[:,j],s=10,color=col,linewidth=0,zorder=3,label=f'T{j+1}')
        for j,v in enumerate(h.mean(1)):ax.hlines(v,j-.35,j+.35,lw=1.3,color=INK,zorder=4)
        ax.set_xticks(range(n),ids)
        ax.set(ylabel='(Right − Left) / 2  (°/s)',xlim=(-.5,n-.5))
        ax.margins(y=.19)
        ax.legend(loc='upper left',fontsize=5.5,ncol=3,handletextpad=.2,borderpad=.15,frameon=False)
        label(a,50,149,'One line per fly, with the group mean in dark green.',6,GREY)
        label(a,141,149,'Horizontal bars show each fly’s mean across three trials.',6,GREY)
        stroke(a,2,154,181,154,LIGHT)
        label(a,2,160,f'{int((h.mean(1)>0).sum())}/{n} flies and {int((h>0).sum())}/{h.size} trials had a positive half-difference.    Mean across flies   {h.mean():+.2f} °/s.',7,TEAL,'left',True)
        label(a,2,166,('One yaw mode per fly, estimated during forward walking (≥0.5 mm/s) in 72 static segments, was subtracted from all three trials.' if use_peak else 'Each fly completed three trials of 24 sweeps. The baseline is the mean yaw over the 72 preceding static segments for that fly.'),6.1,INK,'left')
        label(a,2,171,'QC excluded I01 (one-sided turning) and K06 (13.0% median walking). J05 was flagged. J07 passed tracking in 2 of 3 trials.',6.1,INK,'left')
        return fig
    return at_height(176,layout)

def publish(page,stage):
    import pymupdf
    from supplementary import mpl,plt
    flies=json.loads(page.split('id="sw-payload">',1)[1].split('</script>',1)[0])['flies']
    n=len(flies)
    assert 'id="supp-s5"' not in page
    fig=draw(flies)
    out=BytesIO()
    with mpl.rc_context({'svg.fonttype':'path'}):fig.savefig(out,format='svg',metadata={'Date':None})
    encoded=base64.b64encode(out.getvalue()).decode('ascii')
    out=BytesIO()
    fig.savefig(out,format='pdf',metadata={'CreationDate':None,'ModDate':None})
    plt.close(fig)
    dest=stage/'supplementary.pdf'
    with pymupdf.open(dest) as pdf,pymupdf.open(stream=out.getvalue(),filetype='pdf') as add:
        assert len(pdf)==4
        pdf.insert_pdf(add)
        pdf.set_metadata(dict(pdf.metadata,title='Spherical treadmill behavior | Supplementary Figures S1–S5'))
        pdf.set_toc([[1,f'S{i}   {t}',i] for i,t in enumerate(['Locomotor quality','Visual feedback','Latency','Closed-loop responses and gratings','Open-loop light bar'],1)])
        b=pdf.tobytes(garbage=3,deflate=True)
    dest.write_bytes(b)
    name='Supplementary Fig. S5 · 開迴路單亮條｜掃動方向與轉向反應'
    h=(f'<figure class="read-figure paper-whole" id="supp-s5"><h5 class="sized"><span>{name}</span>'
       f'<span class="sample-size"><span>N = {n} · n = {3*n}</span></span></h5>'
       f'<img src="data:image/svg+xml;base64,{encoded}" width="1830" height="1760" loading="lazy" alt="{name}"></figure>')
    i=page.index('</figure>',page.index('id="supp-s4"'))+len('</figure>')
    page=page[:i]+h+page[i:]
    links='<div class="fig-files"><a href="figure1.pdf" download="figure1.pdf">Figure 1 · PDF</a><a href="supplementary.pdf" download="supplementary.pdf">S1–S5 · PDF</a></div>'
    page=page.replace('<h2>Paper Figure 1</h2>','<h2>Paper Figure 1</h2>'+links)
    page=page.replace('</head>','<style>.fig-files{display:flex;gap:18px;flex-wrap:wrap;margin:10px 0 16px;font-size:.94rem}.fig-files a{color:#176d61;text-underline-offset:4px}</style></head>',1)
    page=page.replace('<h2 id="population-heading">跨果蠅總整理</h2>', '<h2 id="population-heading">跨果蠅總整理</h2><p class="fe-count">正立 · 40 隻，295 次試驗。品質篩選後保留 37 隻，272 次試驗。</p>')
    page=page.replace('J02 · Anti-fixation · 10 個 trial','J02 · Anti-fixation · 複查 · 10 個 trial')
    page=page.replace('<h2 id="daily-heading">逐 test 分析</h2>', '<h2 id="daily-heading">逐 test 分析</h2><p class="fe-count">12/18 新增 7 隻正立果蠅 · 共 42 次試驗</p>')
    page=page.replace('a–h　N = 31 · n = 254','a–j　N = 31 · n = 254')
    page=page.replace('主分析　N = 31 · n = 254','c　N = 33 · n = 99　｜　d–g　N = 31 · n = 254')
    page=page.replace('<style>.fig-files','<style>.chapter-head .fe-count{display:block;color:#496660;font-size:.94rem;line-height:1.6;margin:.5rem 0}.fig-files')
    md=stage/'HANDOFF.md'
    with md.open('a',encoding='utf8') as file:
        file.write('\n\n## [S5 開迴路亮條](index.html#supp-s5)\n\n')
        file.write(f'納入 {n} 隻、{3*n} 個 trial，共 {72*n} 個移動段。每隻先平均相同速度與方向的六段，再將各隻等權平均。誤差棒為跨個體 SEM。左右轉向半差平均 {np.mean([f["pair"][0]["half"] for f in flies]):+.2f} °/s。I01 因末段全暗反覆偏側排除，J05 標記複查，J07 追蹤合格 2/3。此圖獨立描述開迴路亮條。\n')
    page=page.replace('src="figure1.svg" width="1830" height="2020"', 'src="figure1.svg" width="1830" height="2520"')
    page=page.replace('f–g 暗條，','f–g 固定起始及隨機起始暗條，左為 Fixation、右為 Anti-fixation，')
    page=page.replace('a–j　N = 31 · n = 254','a–j　N = 31 · n = 254　｜　g–j 每組 N = 4 · n = 40')
    page=page.replace('d–g　N = 31 · n = 254','d–g　N = 31 · n = 254　｜　f–g 每組 N = 4 · n = 40')
    page=page.replace('c　N = 33 · n = 99　｜　d–g　N = 31 · n = 254　｜　f–g 每組 N = 4 · n = 40','c　N = 33 · n = 99</span><span>d–g　N = 31 · n = 254</span><span>f–g 每組 N = 4 · n = 40')
    page=page.replace('a–j　N = 31 · n = 254　｜　g–j 每組 N = 4 · n = 40','a–j　N = 31 · n = 254</span><span>g–j 每組 N = 4 · n = 40')
    page=page.replace('.paper-whole img{display:block;width:100%;max-width:875px;', '.paper-whole img{display:block;width:100%;max-width:1120px;')
    # file:// resolves sibling PDF files as separate origins on some browsers.
    # Embed the current publication assets so both local and single-file copies work offline.
    for file,mime,attribute in [('figure1.svg','image/svg+xml','src'),('figure1.pdf','application/pdf','href'),('supplementary.pdf','application/pdf','href')]:
        before=attribute+'="'+file+'"'
        assert page.count(before)==1
        data=base64.b64encode((stage/file).read_bytes()).decode('ascii')
        page=page.replace(before,attribute+'="data:'+mime+';base64,'+data+'"')
    return page

