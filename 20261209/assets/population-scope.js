(() => {
  'use strict';
  let scope='expected';
  const skipped=new Map();
  const options=[
    ['expected','符合預期方向'],['all_formal','全部正式果蠅'],['activity_pass','行走 ≥30%'],
    ['supported','個體 Holm 顯著'],['bahl','Bahl 活動門檻']
  ];
  function mount(host,{flies,condition,onChange}) {
    if(scope==='bahl'&&!['dark','random'].includes(condition))scope='expected';
    host.replaceChildren();
    const controls=document.createElement('div');controls.className='scope-switch';controls.setAttribute('role','group');controls.setAttribute('aria-label','群體顯示範圍');
    const note=document.createElement('p');note.className='scope-summary';note.setAttribute('aria-live','polite');
    const omit=document.createElement('label');omit.className='pop-omit';omit.append('暫時略過 ');
    const picker=document.createElement('select');omit.append(picker);
    picker.append(new Option('不略過',''),...flies.map(f=>new Option(f.sample+' · test '+f.test,f.sample)));
    picker.value=skipped.get(condition)||'';
    host.append(controls,omit,note);
    picker.addEventListener('change',()=>{if(picker.value)skipped.set(condition,picker.value);else skipped.delete(condition);display();});
    function matches(f,k) {
      if(k==='expected')return Number.isFinite(f.effect)&&f.effect>0;
      if(k==='activity_pass')return f.activity_pass;
      if(k==='supported')return f.supported;
      if(k==='bahl')return window.FEAssayReadouts.bahlQuality[f.sample]?.passed;
      return true;
    }
    function display(){
      for(const button of controls.children)button.setAttribute('aria-pressed',String(button.value===scope));
      const subset=flies.filter(f=>matches(f,scope)&&f.sample!==skipped.get(condition));
      const byOutcome=['expected','supported'].includes(scope);
      const count=subset.length;
      note.textContent='圖中 '+count+'/'+flies.length+' 隻，'+subset.reduce((n,f)=>n+f.n_trials,0)+' 個 trial。'+
        (count===1?'僅一隻可呈現，無法估計跨隻趨勢。':byOutcome?'依結果選入，圖中平均僅描述這個子集。':'每隻等權。');
      onChange({samples:subset.map(f=>f.sample),scope,byOutcome,excluded:skipped.has(condition)?[skipped.get(condition)]:[]});
    }
    for(const [value,name] of options) {
      if(value==='bahl'&&!['dark','random'].includes(condition))continue;
      const b=document.createElement('button');b.type='button';b.value=value;b.textContent=name+' '+flies.filter(f=>matches(f,value)).length;
      b.addEventListener('click',()=>{scope=value;display();});controls.append(b);
    }
    display();
  }
  function fixationGroup(data,condition,metric,samples){
    const key=condition==='random'?'random_start':'fixed';
    const groups=data.groups.filter(g=>g.condition===key&&g.metric===metric&&g.cohort==='recent_60s');
    const set=new Set(samples);
    const eq=arr=>arr.length===set.size&&arr.every(s=>set.has(s));
    for(const g of groups){
      const relevant=data.sessions.filter(s=>s.cohort===g.cohort&&s.condition===key&&(g.scope==='all'||s.activity_pass));
      if(eq(relevant.map(f=>f.sample)))return g;
    }
    const rows=groups.find(g=>g.scope==='all').fly_effects.filter(r=>set.has(r.fly));
    const avg=(key)=>{const v=rows.map(r=>r[key]).filter(Number.isFinite);return v.length?v.reduce((s,t)=>s+t,0)/v.length:null;};
    return {condition:key,metric,fly_effects:rows,n_flies:rows.length,n_mid:rows.filter(r=>Number.isFinite(r.mid)).length,
      n_up:rows.filter(r=>r.delta>0).length,early:avg('early'),mid:avg('mid'),late:avg('late'),mean_delta:avg('delta'),
      mean_slope:avg('slope'),n_step_up:rows.filter(r=>Number.isFinite(r.mid)&&r.early<r.mid&&r.mid<r.late).length};
  }
  window.PopulationScope={mount,fixationGroup,hasExclusions:kind=>skipped.has(kind)};
})();