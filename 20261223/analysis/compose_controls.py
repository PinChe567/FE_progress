from pathlib import Path
import json
import explore as e
css="""<style id="fe20-style">
#explore,.excard,.exgrid,.exgrid>*{min-width:0;box-sizing:border-box}
#explore{margin:48px auto 40px;max-width:1320px;scroll-margin-top:3rem}
#explore .chapter-head>p:last-child{font-size:15px;margin:.6rem 0;line-height:1.7}
.exnav,.exlegend,.exhead,.exfeed,.exexport,.exhead>div{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.exnav{margin:1rem 0}.exnav a,.exfeed button,.exexport button{background:#f5f9f8;color:#1c554d;border:1px solid #cedfda;border-radius:7px;text-decoration:none;font:inherit;font-weight:600;padding:.48em .85em;cursor:pointer;line-height:1.5}
.exnav a:hover,.exfeed button:hover,.exexport button:hover{background:#e4f0ed}
.exhead{justify-content:space-between;border-bottom:1px solid #dee7e4;padding-bottom:12px;margin-bottom:10px}
.exhead b{display:inline-flex;background:#135e55;color:white;min-width:40px;align-items:center;justify-content:center;border-radius:6px;font-size:16px;padding:4px 7px}
.exhead h3{font-size:clamp(17px,2vw,21px);line-height:1.5;margin:0;font-weight:650;color:#213937}
.exhead>span,.exnote,#exmsg{font-size:14px;line-height:1.7;color:#536663}.exhead>span{font-variant-numeric:tabular-nums}
.excard{display:block;scroll-margin-top:52px;margin:22px 0;background:white;border:1px solid #d7e3df;padding:clamp(12px,2vw,26px);border-radius:13px;break-inside:avoid}
.excard>p,.exnote{line-height:1.7;margin:.7em 0;font-size:15px}.excard p.exresult{background:#eff6f4;color:#25483f;border-left:3px solid #388979;padding:10px 14px;margin-top:16px}
.exlegend{font-size:14px;justify-content:center;margin:.8em 0 0;gap:18px;font-weight:600}
.exgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:14px auto;align-items:start}
.exgrid svg{width:100%;height:auto;display:block;overflow:visible}.exgrid h6{font-size:15px;margin:0 0 .5em;text-align:center;line-height:1.4}.exgrid .rv-card{min-width:0;margin:0}
.extable{width:100%;overflow-x:auto;margin:8px 0 14px}
.extable table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums;white-space:nowrap}
.extable :is(td,th){padding:8px;text-align:right;border-bottom:1px solid #e3ece8}.extable th{font-weight:600;background:#f1f5f4}.extable :is(td,th):first-child{text-align:left}
.exfeed,.exexport{padding-top:10px;font-size:14px}.exfeed input,#extext{min-width:120px;flex:1;border:1px solid #baccc6;border-radius:6px;font:inherit;padding:.6em .8em;box-sizing:border-box;background:white;color:#263937}
.exfeed button[aria-pressed=true],#excopy{color:white;background:#156357;border-color:#156357}
.exfeed [data-v="不要"][aria-pressed=true]{background:#984823;border-color:#984823}
#extext{flex:1 0 100%;min-height:140px}
.exnote a,.excard a,.fe-count a{color:#076253;text-underline-offset:3px}
@media(max-width:850px){.exgrid{grid-template-columns:1fr}.exfeed input{flex-basis:100%}}
@media print{.exnav,.exfeed,.exexport{display:none}.exgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>"""
feedback=r"""<script id="fe20-feedback">
(()=>{
 const root=document.getElementById('explore'), rows=Array.from(root.querySelectorAll('.exfeed')), id='fe-20261223-explore-v1', msg=root.querySelector('#exmsg'),area=root.querySelector('#extext')
 let memo={}
 try{ memo=JSON.parse(localStorage.getItem(id))||{} }catch(e){}
 for(const row of rows){
   const k=row.dataset.key, input=row.querySelector('input'), state=memo[k]||(memo[k]={pick:'',note:''})
   const paint=()=>row.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.v===state.pick)))
   const save=()=>{area.hidden=true;try{localStorage.setItem(id,JSON.stringify(memo));msg.textContent='意見已存在本機，請複製後貼回對話。'}catch(e){msg.textContent='此瀏覽器無法儲存，離開前請先複製。'}}
   input.value=state.note||'';paint()
   input.addEventListener('input',()=>{state.note=input.value;save()})
   row.querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{state.pick=state.pick===b.dataset.v?'':b.dataset.v;paint();save()}))
 }
 root.querySelector('#excopy').addEventListener('click',async()=>{
   const out=rows.map(row=>{const k=row.dataset.key,s=memo[k];return k+'　'+(s.pick||'未選')+(s.note.trim()?'　'+s.note.trim():'')}).join('\n')
   area.value=out
   try{await navigator.clipboard.writeText(out);area.hidden=true;msg.textContent='已複製，請貼回對話。'}
   catch(e){area.hidden=false;area.focus();area.select();msg.textContent='請按 Ctrl+C 複製，再貼回對話。'}
 })
})()
</script>"""
def assemble(s,folder,meta):
 e.setup(folder,meta)
 assert 'id="fe20-style"' not in s
 for a,b in [('12/15 — 12/18','12/15 — 12/20'),('11/30 — 12/18','11/30 — 12/20'),('12/18 新增 7 隻正立果蠅 · 共 42 次試驗','12/20 新增 5 隻正立果蠅 · 共 43 次試驗　<a href="#population-control">無條紋對照 DG</a>　<a href="#explore">探索圖 DH–DL</a>'),('正立 · 40 隻，295 次試驗。品質篩選後保留 37 隻，272 次試驗。','正立 · 45 隻，338 次試驗。刺激組通過篩選 37 隻，272 次，另有全亮與全暗對照 4 隻，40 次。'),('</head>',css+'</head>'),('</body>',feedback+'</body>')]:
  assert a in s,a
  s=s.replace(a,b,1)
 d='<details class="test" id="daily-sweep-I01">'
 assert d in s
 s=s.replace(d,e.sweep()+d,1)
 i=s.index('<details><summary>品質篩選 · 7 隻保留 6 隻')
 j=s.index('</details>',i)+len('</details>')
 s=s[:i]+e.qc()+s[j:]
 for pre,end,content in [('daily','population',''.join(e.day(k)for k in ['K02','K04','K05','K07'])),('population','paper-figure1',e.controls())]:
  a=s.index('id="tab-'+pre+'-')
  close=s.index('</div>',a)
  button=f'<button type="button" role="tab" id="tab-{pre}-control" aria-controls="{pre}-control" aria-selected="false" tabindex="-1" data-assay-tab="control">無條紋對照</button>'
  s=s[:close]+button+s[close:]
  end0=s.index('<section id="'+end+'"')
  pos=s.rindex('</section>',a,end0)
  pane=f'<div role="tabpanel" id="{pre}-control" aria-labelledby="tab-{pre}-control" data-assay-pane="control" hidden><header class="assay-head"><h3>全亮與全暗無條紋對照</h3><p class="exnote">12/20 · 正立 · 全亮 K04、K07 與全暗 K02、K05，每隻 10 次。兩個條件使用不同個體。</p></header>'+content+'</div>'
  s=s[:pos]+pane+s[pos:]
 return s.replace('</main>',e.extras()+'</main>',1)
