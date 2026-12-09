(() => {
  'use strict';
  const tabs=[...document.querySelectorAll('[data-assay-tab]')],panes=[...document.querySelectorAll('[data-assay-pane]')];
  const kinds=['grid','light','dark','random'];
  function show(key){
    for(const p of panes)p.hidden=p.dataset.assayPane!==key;
    for(const a of tabs){const active=a.dataset.assayTab===key;a.setAttribute('aria-selected',active);a.tabIndex=active?0:-1;}
  }
  function linked(){
    const hash=decodeURIComponent(location.hash.slice(1)),url=new URL(location.href);
    if(!hash&&!url.searchParams.has('sample')&&!url.searchParams.has('grid')){show('grid');return;}
    let element=document.getElementById(hash);
    if(!element){
      const code=(hash.match(/^(?:notebook-)?([A-Z]\d+)$/)||[])[1]||url.searchParams.get('sample')||url.searchParams.get('grid');
      if(code)element=document.querySelector('.test[id$="-'+CSS.escape(code)+'"]');
      if(!element&&hash.startsWith('notebook-cohort-'))element=document.getElementById('population-'+hash.slice(16));
    }else if(element.hasAttribute('data-assay-pane')&&element.id.startsWith('daily-')){
      const code=url.searchParams.get('sample')||url.searchParams.get('grid');
      if(code)element=document.getElementById(element.id+'-'+code)||element;
    }
    const panel=element?.closest('[data-assay-pane]');
    if(panel){
      show(panel.dataset.assayPane);
      const record=element.closest('details.test');
      if(record)record.open=true;
      requestAnimationFrame(()=>element.scrollIntoView({block:'start'}));
    }
  }
  for(const a of tabs){
    a.addEventListener('click',e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault();show(a.dataset.assayTab);
      if(location.hash!==a.hash)history.pushState(null,'',a.hash);
      a.focus({preventScroll:true});
      a.closest('.assay-tabs').scrollIntoView({block:'nearest'});
    });
    a.addEventListener('keydown',e=>{
      const i=kinds.indexOf(a.dataset.assayTab);
      const j={ArrowRight:(i+1)%4,ArrowLeft:(i+3)%4,Home:0,End:3}[e.key];if(j===undefined)return;
      e.preventDefault();a.closest('.assay-tabs').querySelector('[data-assay-tab="'+kinds[j]+'"]').click();
    });
  }
  const hover=(dot)=>{
    const figure=dot.closest('figure'),out=figure?.querySelector('.stim-observation');if(!out)return;
    for(const old of figure.querySelectorAll('.hover-stim'))old.classList.remove('hover-stim');
    dot.classList.add('hover-stim');out.querySelector('span').textContent=dot.dataset.stim;
    const bins=dot.dataset.wave.split(',').map(v=>v.trim()===''?null:Number(v));
    const max=Math.max(1,...bins.filter(Number.isFinite).map(Math.abs));
    let path='',start=true;
    bins.forEach((v,i)=>{
      if(!Number.isFinite(v)){start=true;return;}
      path+=(start?'M':'L')+(30+215*(i+.5)/bins.length).toFixed(1)+','+(36-21*v/max).toFixed(1);start=false;
    });
    out.querySelector('[data-wave-line]').setAttribute('d',path);
    out.querySelector('[data-wave-scale]').textContent='有號轉速　±'+Number(max.toPrecision(3))+' °/s';
  };
  document.querySelectorAll('.stim-observation').forEach(out=>hover(out.closest('figure').querySelector('[data-stim]')));
  for(const event of ['pointerover','focusin','click'])document.addEventListener(event,e=>{const dot=e.target.closest?.('[data-stim]');if(dot)hover(dot);});
  document.addEventListener('keydown',e=>{
    const dot=e.target.closest?.('[data-stim]');if(!dot||!['ArrowRight','ArrowLeft'].includes(e.key))return;
    e.preventDefault();const nodes=[...dot.closest('svg').querySelectorAll('[data-stim]')];const next=nodes[(nodes.indexOf(dot)+(e.key==='ArrowRight'?1:-1)+nodes.length)%nodes.length];
    dot.tabIndex=-1;next.tabIndex=0;next.focus();
  });
  window.addEventListener('hashchange',linked);window.addEventListener('popstate',linked);linked();
})();
