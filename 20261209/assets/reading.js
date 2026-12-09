(() => {
  'use strict';
  const main=document.querySelector('main');
  const paper=document.getElementById('paper-figure1-fold');
  const toggle=document.querySelector('.fold-paper');
  function setPaper(open){
    paper.hidden=!open;toggle.setAttribute('aria-expanded',String(open));
    toggle.textContent=open?'收起本節':'展開本節';
  }
  toggle.addEventListener('click',()=>setPaper(paper.hidden));
  const list=document.getElementById('paper-literature');
  const chooser=list.querySelector('select');
  const articles=[...list.querySelectorAll('.paper-reference-entry')];
  function study(id) {
    if(!articles.some(a=>a.id===id))return;
    chooser.value=id;
    for(const entry of articles)entry.hidden=entry.id!==id;
  }
  chooser?.addEventListener('change',()=>study(chooser.value));
  if(chooser)study(chooser.value);
  function anchor(hash){
    const id=hash.slice(1),el=document.getElementById(id);
    if(!el||!(paper.contains(el)||id==='paper-figure1'))return;
    setPaper(true);
    if(/^paper-ref-\d+$/.test(id)){list.open=true;study(id);}
    requestAnimationFrame(()=>el.scrollIntoView({block:'start'}));
  }
  document.addEventListener('click',e=>{
    const a=e.target.closest('a[href^="#"]');if(a&&!e.ctrlKey&&!e.metaKey)anchor(a.hash);
  });
  window.addEventListener('hashchange',()=>anchor(location.hash));anchor(location.hash);

  const modal=document.createElement('dialog');modal.className='figure-dialog';modal.setAttribute('aria-label','放大圖表');
  const close=document.createElement('button');close.type='button';close.className='zoom-close';close.textContent='關閉放大圖';
  const stage=document.createElement('div');
  modal.append(close,stage);document.body.append(modal);
  let figure,origin,trigger;
  close.addEventListener('click',()=>modal.close());
  modal.addEventListener('click',e=>{if(e.target===modal)modal.close();});
  modal.addEventListener('close',()=>{
    if(origin?.isConnected)origin.replaceWith(figure);
    stage.replaceChildren();trigger?.focus({preventScroll:true});
    figure=origin=trigger=null;
  });
  document.addEventListener('click',e=>{
    const button=e.target.closest('.figure-zoom');
    if(!button||modal.open)return;
    figure=button.closest('figure');trigger=button;
    origin=document.createComment('expanded figure');figure.replaceWith(origin);stage.append(figure);
    modal.showModal();close.focus({preventScroll:true});
  });
  function enhance(el){
    if(el.matches('figure')&&!el.matches('.paper-sheet,.fe-heat-key')&&
       !el.closest('details,dialog')&&!el.querySelector(':scope > .figure-zoom')&&el.querySelector('svg')){
      const button=document.createElement('button');
      button.type='button';button.className='figure-zoom';button.textContent='放大';
      button.setAttribute('aria-label','放大'+(el.querySelector('h4,h5')?.textContent||el.getAttribute('aria-label')||'圖表'));el.append(button);
    }
    if(el.matches('table')&&!el.closest('details')&&el.closest('#daily-workbench,.legacy-mount,.paper-section')){
      const wrap=document.createElement('details');wrap.className='numeric-table';
      const title=document.createElement('summary');title.textContent=el.caption?.textContent||el.getAttribute('aria-label')||
        ((el.closest('section')?.querySelector('h3,h4')?.textContent||'分析')+'數值表');
      el.replaceWith(wrap);wrap.append(title,el);
    }
  }
  function refresh(root){
    if(root.nodeType!==1)return;
    if(root.matches('figure,table'))enhance(root);
    for(const el of root.querySelectorAll('figure,table'))enhance(el);
  }
  refresh(main);
  const observer=new MutationObserver(records=>{
    for(const record of records)for(const target of record.addedNodes)refresh(target);
  });
  observer.observe(main,{subtree:true,childList:true});
})();