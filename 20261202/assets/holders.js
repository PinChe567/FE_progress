'use strict';
(function(){
  const db=FEData["holder-data"];
  const figureData=FEData["figure-data"];
  const read=id=>document.getElementById(id);
  const rateName={walk:'行走速度',turn:'轉向速度',turnAll:'全程轉向速度',speed:'全程平移速度'};
  const condName={all:'全部刺激',bars:'單條合計',bright:'單亮條',dark:'單暗條',grid:'光柵'};
  const holderName={new:'新 holder',old:'舊 holder'};

  const num=(v,d=2)=>Number.isFinite(v)?v.toFixed(d).replace('-','−'):'—';
  const code=t=>t.slice(t.lastIndexOf('_')+1);
  const avg=vs=>vs.reduce((a,b)=>a+b,0)/vs.length;
  const sortedSessions=[...db.sessions].sort((a,b)=>specimenId(a.date,a.sid).localeCompare(specimenId(b.date,b.sid))||a.test.localeCompare(b.test));
  function table(dest,heads,rows){
    const box=read(dest);box.replaceChildren();
    const t=document.createElement('table');t.className='data-table';
    const hr=t.createTHead().insertRow();
    heads.forEach(h=>{const e=document.createElement('th');e.scope='col';e.textContent=h;hr.append(e);});
    const body=t.createTBody();
    rows.forEach(row=>{const r=body.insertRow();row.forEach((v,i)=>{
      const e=document.createElement(i?'td':'th');if(!i)e.scope='row';
      if(v instanceof Node)e.append(v);else e.textContent=v;r.append(e);
    });});
    box.append(t);
  }
  function holder(){
    const cond=read('hold-cond').value,turn=read('turn-denominator').value;
    const sets=[], rows=[],head=['holder 與指標','果蠅數','平均 ± SEM','最快 50% ± SEM','最快 20% ± SEM'];
    for(const [id,m] of [['walk', 'walk'],['turn',turn]]){
      const key=cond+'-'+m,obj=figureData[key]; sets.push(obj.stats);
      const url=obj.path;
      read('figure-'+id).src=url;read('figure-'+id).alt=condName[cond]+'的'+rateName[m]+'個體線與平均 ± SEM';
      const download=read('download-'+id);download.href=url;download.download='holder_'+key+'.svg';
      for(const g of ['new','old']){
        const st=obj.stats[g];const val=st.mean?st.mean.map((x,i)=>num(x,m==='walk'?2:1)+' ± '+num(st.sem?.[i],m==='walk'?2:1)):['—','—','—'];
        rows.push([holderName[g]+' · '+rateName[m],st.n,...val]);
      }
    }
    table('hold-summary',head,rows);
    let note=condName[cond]+'，新 holder '+sets[0].new.n+' 隻、舊 holder '+sets[0].old.n+' 隻。';
    if(cond==='grid'){note='光柵：現行追蹤有新組 '+sets[0].new.n+' 隻。舊組有 22 場早期追蹤，反應相關列於歷史光柵表。';}
    read('holder-size').textContent=note;
    read('turn-caption').textContent=turn==='turn'?'取轉向段內的 |角速度|，單位 °/s。':'取刺激呈現期間全部有效時間的 |角速度|，含停轉，單位 °/s。';
    const pick=f=>{
      if(cond==='all')return f.all;
      if(cond!=='bars')return f.byCond[cond];
      if(f.byCond.bars)return f.byCond.bars;
      if(Object.keys(f.byCond).every(k=>k==='bright'||k==='dark'))return f.all;
      return f.byCond.bright||f.byCond.dark;
    };
    const v=db.flies.filter(f=>pick(f)).sort((a,b)=>a.holder.localeCompare(b.holder)||specimenId(a.date,a.sid).localeCompare(specimenId(b.date,b.sid),undefined,{numeric:true}));
    const walkingByFly=new Map();
    for(const session of db.sessions){
      if(cond!=='all' && session.cond!==cond && !(cond==='bars' && ['bright','dark'].includes(session.cond)))continue;
      const total=walkingByFly.get(session.id) || {seconds:0,trials:0};
      total.seconds+=session.walkS;
      total.trials+=session.n;
      walkingByFly.set(session.id,total);
    }
    const fractions=new Map(FEInference.walkingProportionInputs.filter(row=>row.condition===cond).map(row=>[row.sample,row.mean_walk_pct]));
    const individualRows=v.map(f=>{
      const x=pick(f),duration=walkingByFly.get(f.id);
      return [specimenLabel(f.date,f.sid),holderName[f.holder],...(x.walk||[null,null,null]).map(n=>num(n)),
        ...(x[turn]||[null,null,null]).map(n=>num(n,1)),num(fractions.get(specimenId(f.date,f.sid)),1),num(duration.seconds/duration.trials,2)];
    });
    table('hold-indiv',['樣本編號','holder','走速平均','走速前 50%','走速前 20%','轉速平均','轉速前 50%','轉速前 20%','有效行走比例（%）','有效行走（秒／trial）'],individualRows);
  }
  ['hold-cond','turn-denominator'].forEach(id=>read(id).addEventListener('change',holder));
  const sameSession=(t,s)=>t.id===s.id&&t.test===s.test;
  function inspection(s){
    const metric=read('session-rate').value, rows=db.trials.filter(t=>sameSession(t,s)).sort((a,b)=>a.trial-b.trial);
    read('trial-session').textContent=sessionLabelFor(s)+' · '+(s.description.toLowerCase().includes('film')?'行為攝影':condName[s.cond])+' · test '+code(s.test);
    const bar=FEData['landmark-data'].sessions.find(b=>b.date===s.date && b.test===s.test);
    const byTrial=new Map(bar?.rows.map(r=>[r.trial,r]));
    const header=['trial','有效秒數','行走占比','轉向占比',rateName[metric]+'平均','最快 50%','最快 20%',...(bar?['起始角（°）','航向 R₁','有效行走 R₁','平均有號轉速（°/s）']:[])];
    table('trial-details',header,rows.map(t=>[String(t.trial).padStart(2,'0'),num(t.valid,1),num(100*t.walkS/t.valid,1)+'%',num(100*t.turnS/t.valid,1)+'%',...(t[metric]||[null,null,null]).map(v=>num(v,metric==='turn'?1:2)),...(bar?[num(t.init,1),num(t.R,2),num(byTrial.get(t.trial).full.on.Rwalk),num(t.net/60,1)]:[])]));
    let info='每份光柵 trial 含 24 個移動段。移動方向與果蠅轉速可在光柵散點圖逐段檢視。';
    if(bar){
      const paired=rows.filter(t=>t.paired);
      info=paired.length?'配對時間窗共 '+paired.length+' 個 trial。刺激末 20 秒／暗期首 20 秒的行走時間占比為 '+num(100*avg(paired.map(t=>t.on.walk)),1)+'%／'+num(100*avg(paired.map(t=>t.off.walk)),1)+'%，方向集中度 R₁ 為 '+num(avg(paired.map(t=>t.on.angle)))+'／'+num(avg(paired.map(t=>t.off.angle)))+'。':'沒有同時滿足兩個 20 秒時間窗的 trial。';
      const walking=bar.rows.filter(walkingPair);
      const pairValues=['on','off'].map(stage=>num(avg(walking.map(r=>r.win[stage].Rwalk)))).join('／');
      info+=' 有效行走 R₁ 為 '+pairValues+'（'+walking.length+'/'+rows.length+' 個 trial 符合配對門檻）。整段行走未滿 5 秒時，表中以 — 表示。';
    }
    read('trial-extra').textContent=info;
  }
  function sessionTable(){
    const selectedFly=read('session-fly').value,metric=read('session-rate').value;
    const sessions=sortedSessions.filter(s=>s.holder==='new'&&(selectedFly==='all'||specimenId(s.date,s.sid)===selectedFly));
    const unit=metric.startsWith('turn')?'°/s':'mm/s';
    const records=sessions.map(s=>{
      const b=document.createElement('button');b.type='button';b.className='row-link';
      const description=s.description.toLowerCase();
      const label=description.includes('film')?'行為錄影':description.includes('random jump')?'暗條隨機起始':condName[s.cond];
      b.textContent=sessionLabelFor(s)+' · '+label+' · test '+code(s.test);
      b.addEventListener('click',()=>{inspection(s);read('trial-disclosure').open=true;read('trial-disclosure').scrollIntoView({block:'nearest'});});
      return [b,s.n,num(100*s.walkS/s.valid,1)+'%',num(100*s.turnS/s.valid,1)+'%',...(s[metric]||[null,null,null]).map(v=>num(v,metric.startsWith('turn')?1:2))];
    });
    table('session-rows',['樣本・刺激・test','trial 數','行走占比','轉向占比','平均（'+unit+'）','最快 50%','最快 20%'],records);
    read('trial-disclosure').open=false;
    if(sessions.length)inspection(sessions[0]);
  }
  ['session-fly','session-rate'].forEach(id=>read(id).addEventListener('change',sessionTable));
  holder();sessionTable();
})();
