(() => {
  'use strict';
  const {mean}=window.FEPlots;
  const fmt=(v,d=2)=>Number.isFinite(v)?v.toFixed(d).replace('-','−'):'—';
  const both=['on','off'],stage={on:'ON 顯示條紋',off:'OFF 全暗'};
  const metrics=[['0','全時 R₁'],['2','行走 R₁'],['1','軸向 R₂'],['3','行走比例'],['4','平移速率'],['5','角速率']];
  const coords=[['heading','虛擬航向'],['bar','條的方位'],['body_motion_angle','身體移動方向']];
  const pairs=[['光柵速度 × 轉速',{p:'0'}],['光柵速度 × 轉向加速度',{p:'2'}]];
  const compare=(title,rows,method,result,cols=2)=>({title,rows,method,result,cols});
  const phaseRows=(choices,params={})=>choices.flatMap(([id,name])=>both.map(state=>[name+' · '+stage[state],{...params,id,state}]));
  function grating(flies,daily){
    const stat=k=>mean(flies.map(f=>f[k][0][2]));
    const turns=flies.map(f=>f.regress[0]);
    return {
      'grid-heat':[compare('光柵運動與果蠅轉向的條件機率',pairs,
        '每隻在同一光柵分箱內，計算反應落入各轉速箱的百分比。各隻等權。灰欄表示該刺激箱缺少觀察。',
        '光柵速度與轉速的逐幀相關為 '+fmt(stat('pearson'),3)+'；各刺激速度下的轉向分布可與右側的果蠅轉向加速度對讀。')],
      'grid-correlations':[
        compare('Pearson 與 Spearman：全部移動幀和高速轉向幀',[
          ['Pearson r · 全部移動幀',{view:'pearson'}],['Spearman ρ · 全部移動幀',{view:'spearman'}],
          ['Pearson r · 最高 5% 轉速幀',{view:'topPearson'}],['Spearman ρ · 最高 5% 轉速幀',{view:'topSpearman'}]],
          '在每隻內計算，再平均各隻的係數。高速組只取 |轉速| 高於該隻第 95 百分位的幀。',
          '光柵速度對轉速的 r／ρ 為 '+fmt(stat('pearson'),3)+'／'+fmt(stat('spearman'),3)+'；只看高轉速幀則為 '+fmt(stat('topPearson'),3)+'／'+fmt(stat('topSpearman'),3)+'。'),
        compare('已知刺激方向與已知果蠅轉向的兩種讀法',[
          ['給定光柵方向，果蠅往哪轉？',{view:'row'}],['給定果蠅轉向，光柵往哪移？',{view:'col'}]],
          '每個 trial 有 24 組。用同一份五秒靜止與五秒移動的幀數，左圖每一欄合計 100%，右圖每一列合計 100%。果蠅停轉為 |轉速| ≤3°/s；各隻等權。',o=>o[0].result+' '+o[1].result),
        compare('移動時的轉速分布',[['',{view:'kde'}]],'以各 trial 的有號轉速估計密度，虛線標出用於高速幀分析的門檻。')],
      'grid-fit':[compare('光柵速度對轉速與轉向加速度的分箱迴歸',pairs,'每隻用 50 個等寬刺激箱的箱中心與平均反應做線性迴歸。有資料的箱各佔一次。'+(daily?'誤差線為箱內逐幀反應的 SEM。':'每條擬合線代表一隻。'),
        '速度對速度的分箱 R² 平均 '+fmt(mean(turns.map(o=>o.r2)),3)+'，'+turns.filter(o=>o.slope>0).length+'/'+flies.length+' 隻的斜率為正。')],
      'grid-trials':[compare('三次 trial 的速度追隨',[
        ['Pearson r',{stat:'pearson'}],['Spearman ρ',{stat:'spearman'}],['分箱 R²',{stat:'regress'}],['逐幀迴歸斜率',{stat:'slope'}]],
        '各 trial 獨立計算光柵速度對果蠅轉速的關係。R² 取箱均值，斜率使用逐幀資料。')],
      'grid-wave':[
        compare('刺激開始後五秒的轉向時程',[
          ['轉速 · 以光柵速度分組',{y:'0',stim:'speed'}],['角加速度 · 以光柵速度分組',{y:'1',stim:'speed'}]],
          '每個五秒移動段對齊為 100 個時間點。各子圖以自身的反應範圍定色。各列按光柵速度分組。'),
        compare('不同刺激條件的波形有多相似？',[
          ['轉速 · 按刺激速度',{view:'similar',y:'0',stim:'speed'}],['角加速度 · 按刺激速度',{view:'similar',y:'1',stim:'speed'}]],
          '在每隻內將兩種刺激的五秒反應波形求相關。灰格表示缺少可比較的波形。'),
        compare('不同光柵速度下的原始波形',[
          ['有號轉速',{view:'trace',y:'0'}],['有號角加速度',{view:'trace',y:'1'}]],'沿用上方的五秒對齊方式。每條線是一種光柵速度。')],
      'grid-gain':[compare('轉向增益與刺激反應的時間差',[
        ['速度增益',{view:'gain'}],['時間位移相關',{view:'lag'}]],
        '左圖為 |果蠅轉速|／|光柵速度|。右圖在連續靜止與移動段內平移兩條速度訊號，正位移表示果蠅較晚。置中平滑會影響峰位。',o=>o[0].result+' '+o[1].result)]
    };
  }
  function bars(flies,daily){
    const ph=(name,state)=>name+' · '+stage[state],scope=daily?'本隻':'各隻等權';
    const full=ph=>mean(flies.map(f=>mean(f.states[ph].trials.map(t=>t.metrics[0]))));
    const walking=ph=>100*mean(flies.map(f=>mean(f.states[ph].trials.map(t=>t.metrics[3]))));
    const perc=s=>fmt(walking(s),1)+'%';
    const coordinates=(metric,scale)=>coords.flatMap(([coord,name])=>both.map(state=>[ph(name,state),{coord,speed:metric,state,scale,trial:'all',transform:'sqrt'}]));
    const heatMethod='每隻先依實際幀間隔累計有效時間。ON 與 OFF 使用相同的角度與速率分箱，色階依各圖資料決定。熄燈後的條方位沿用虛擬參考；身體移動角只含平移 >0.5 mm/s 的幀。';
    const rates=[['speed','平移速率'],['angular_speed','角速率'],['speed_ratio','平移／轉向比']];
    const paired=ph=>mean(flies.map(f=>mean(f.matched.map(t=>t[ph][2]))));
    const winRows=metrics.map(([k,name])=>[name,{k,win:'ten'}]);
    return {
      'bar-heat':[
        compare('有效觀察時間落在哪些航向與速率？',both.map(state=>[stage[state],{coord:'heading',speed:'speed',state,scale:'seconds',transform:'sqrt',trial:'all'}]),
          heatMethod+' 此圖以秒計，ON 約 60 秒、OFF 約 20 秒。下方時間比例圖消除兩期長度差異。',o=>o[0].result+' '+o[1].result),
        ...rates.map(([id,name])=>compare(name+'與方向的時間分布',coordinates(id,'percent'),heatMethod+' 色階為該階段有效觀察時間所佔百分比。'+(id==='speed_ratio'?'角速率 ≤10⁻⁶ °/s 的幀不參與比值計算。':''),o=>'以虛擬航向來看，ON '+o[0].result+' OFF '+o[1].result))],
      'bar-angles':[compare('不同角度下的行走速度與觀察時長',coords.flatMap(([coord,name])=>[[name+' · 速率',{coord,view:'speed'}],[name+' · 觀察秒數',{coord,view:'time'}]]),
        '各 20° 角度箱每 trial 至少 0.2 秒，且每隻至少三個 trial 達標才估速。右欄呈現各角度的實際取樣時間。')],
      'bar-windows':[
        compare('刺激到熄燈的十秒窗',winRows,'依序計算 ON 的六個十秒窗與 OFF 的兩個十秒窗。有效行走採原始前進速率 >0.5 mm/s、連續 ≥0.2 秒。',
          scope+'的行走時間占比為 ON '+perc('on')+'、OFF '+perc('off')+'。'),
        compare('同一階段的前、後三十秒',metrics.slice(0,2).map(([k,n])=>[n,{k,win:'half'}]),
          '0–30 與 30–60 秒分開估計。OFF 共 20 秒，只提供早窗觀測。兩階段皆未達原 notebook 的 80 秒晚窗。')],
      'bar-sector':[
        compare('條在正前方時的停留與前後位移',phaseRows([['0','停留比例'],['1','淨前進位移'],['2','前進距離'],['3','後退距離']]).map(([l,v])=>[l,{state:v.state,metric:v.id}]),
          '依條方位是否落在 ±30° 內分組。沿身體前後軸累加位移，前、後退另列總量。虛線為均勻角度占比。')],
      'bar-axes':[compare('條的方向與軸向偏好',phaseRows([['0','360° 方向'],['1','180° 軸向對折']]).map(([l,v])=>[l,{state:v.state,view:v.id}]),
        '徑向距離為時間百分比。每隻按有效秒數加權 trial，對折圖將相反方位相加；FS 表示偏向同一軸的程度。',o=>'ON '+o[0].result+' OFF '+o[1].result)],
      'bar-pairs':[
        compare('明暗等長窗的 R 與活動量',metrics.slice(0,5).map(([k,n])=>[n,{k,stat:'pair'}]),
          'ON 與 OFF 各由階段起點截至共同長度（約 20 秒）。每隻等權，行走 R 僅使用成對有效的 trial。',o=>o[1].result),
        compare('明暗變化的比值與配對差',metrics.slice(0,5).flatMap(([k,n])=>[[n+' · OFF/ON',{k,stat:'ratio'}],[n+' · OFF−ON',{k,stat:'delta'}]]),
          '先在每個 trial 求比或差，再在每隻內平均。比值的分母 ≤10⁻⁶ 或缺測時留空。兩種量各有自己的縱軸。',o=>'全時 R₁：'+o[0].result+' 行走 R₁：'+o[2].result)],
      'bar-vectors':[
        compare('把 trial 合在一起，集中度改變多少？',both.map(state=>[stage[state],{view:'compare',state}]),
          '每隻先比較「各 trial 分別算 R₁，再取平均」與「按有效秒數合併方向向量，再取 R₁」。全時與有效行走同圖顯示。',o=>'ON '+o[0].result+' OFF '+o[1].result),
        compare('偏好角、集中度與有效行走比例',phaseRows([['all','全部有效時間'],['walk','有效行走']]).map(([l,v])=>[l,{walk:v.id,state:v.state,view:'bearing'}]),
          '橫軸為圓周平均角，縱軸為 R₁。點的大小反映行走比例。±180° 是同一方位。',scope+'的逐 trial 平均全時 R₁ 為 ON '+fmt(full('on'),3)+'、OFF '+fmt(full('off'),3)+'。')],
      'bar-motion':[compare('平移與轉動的原始、平滑時程',phaseRows([['0','平移速率'],['1','角速率']]).map(([l,v])=>[l,{signal:v.id,state:v.state}]),
        '先按秒平均有效幀，再平均 trial 與果蠅。0.5 秒 LOWESS 各自在連續追蹤段內估計。')],
      'bar-traces':[]
    };
  }
  window.readComparisonPlans=(kind,flies,daily)=>{
    if(kind==='grid')return grating(flies,daily);
    const plan=bars(flies,daily);
    if(kind!=='light')return plan;
    return {'bar-windows':plan['bar-windows'],'bar-vectors':[plan['bar-vectors'][0]],'bar-pairs':plan['bar-pairs'],'bar-motion':plan['bar-motion']};
  };
})();