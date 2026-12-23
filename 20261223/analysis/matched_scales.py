"""Adapt only staged JS generators. Matrix pixels, tick labels and keys share the exact same scales."""
from scale_inputs import prepare,generate
from weekly_inputs import pack

def replace(s,old,new):
    if old not in s:raise ValueError(old)
    return s.replace(old,new)
def section(s,start,end,new):
    i=s.index(start)
    return s[:i]+new+s[s.index(end,i):]

def oi_scale(rows):
    import numpy as np
    from matplotlib.colors import Normalize,TwoSlopeNorm
    vals=[t['oi'] for row in rows for t in row['trials'] if t['oi'] is not None and np.isfinite(t['oi'])]
    if not vals:return Normalize(),[]
    low,high=min(vals),max(vals)
    if low==high:return Normalize(low,high),[low]
    mid=0 if low<0<high else float(np.median(vals))
    if not low<mid<high:mid=(low+high)/2
    return TwoSlopeNorm(vcenter=mid,vmin=low,vmax=high),[low,mid,high]

def reading_style(s):
    # Resolve colours once per plot family and per unit; r and rho are both correlations.
    s=replace(s,'const scale=localScale(o);','const scale=o.sharedScale||localScale(o);')
    s=replace(s,'const yBounds=new Map();',r"""
    const families=new Map();
    for(const {heat:o} of rows)if(o){
      const key=['r','ρ'].includes(o.unit)?'correlation':o.unit;
      if(!families.has(key))families.set(key,[]);
      families.get(key).push(o);
    }
    for(const [key,items] of families){
      const shared=localScale({...items[0],values:items.flatMap(o=>Array.from(o.values))});
      for(const o of items){
        const {observedMin,observedMax}=localScale(o);
        o.sharedScale={...shared,observedMin,observedMax};
      }
    }
    const yBounds=new Map();""")
    s=replace(s,"const coefficient=", """if(o.axis){
      el.dataset.upper=o.axis.upper;
      el.dataset.transform=o.axis.scale?'log1p':'linear';
      el.dataset.transition=o.axis.scale;
    }
    const coefficient=""")
    s=s.replace('藍＝本圖較低　紅＝本圖較高','藍＝低　紅＝高').replace("if(zeroBlank)chip", """if(o.axis?.scale)html(notes,'span','縱軸用 log(1 + 速率值 / '+scaleLabel(o.axis.scale)+') 等距分箱，刻度為原值');
    if(zeroBlank)chip""")
    s=replace(s,'note(fig,result,method);',"""const hasHeat=rows.some(r=>r.heat);
    const logY=rows.some(r=>r.heat?.axis?.scale);
    note(fig,result,method+(logY?' 極端值拉長尾端，縱軸採對數分箱並保留最大值。':''));""")
    # One transfer function for all cells in a comparison. Keep reserved blank zeros white.
    s=section(s,"    const mode=lo===hi?", "  function shade",r"""
    const sorted=Array.from(values).filter(v=>finite(v)&&(!zeroBlank||v!==0)).sort((a,b)=>a-b);
    const quantile=q=>{
      const t=q*(sorted.length-1),i=Math.floor(t);
      return sorted[i]+(sorted[Math.ceil(t)]-sorted[i])*(t-i);
    };
    const median=sorted.length?quantile(.5):lo;
    const mode=lo===hi?'constant':lo<0&&hi>0?'signed':lo<median&&median<hi?'median':'linear';
    const mid=mode==='signed'?0:mode==='median'?median:lo+(hi-lo)/2;
    // The knots at 25% and 75% keep the dense tail visible without clipping the maximum.
    const knot=(a,b,q)=>mode==='median'&&a<q&&q<b?q:(a+b)/2;
    const stops=[lo,knot(lo,mid,sorted.length?quantile(.25):lo),mid,knot(mid,hi,sorted.length?quantile(.75):hi),hi];
    const logTail=mode==='median'&&stops[3]>0&&hi>4*stops[3];
    return {lo,hi,mid,stops,median,logTail,observedMin,observedMax,mode,zeroBlank};
  }
""")
    s=section(s,"    let f=mode==='signed'?", "    return colors[i].map",r"""
    const a=scale.stops,i=value<=a[1]?0:value<=a[2]?1:value<=a[3]?2:3;
    const fraction=i===3&&scale.logTail?Math.log(value/a[3])/Math.log(a[4]/a[3]):(value-a[i])/(a[i+1]-a[i]);
    const x=Math.max(0,Math.min(1,fraction));
""")
    s=replace(s,"el.dataset.min=lo;","el.dataset.upperColor=scale.logTail?'log':'linear';el.dataset.mid=scale.mid;el.dataset.median=scale.median;el.dataset.stops=scale.stops.join(',');el.dataset.min=lo;")
    s=replace(s,"const mid=mode==='signed'?0:lo+(hi-lo)*(mode==='sqrt'?.25:.5);","""const mid=scale.mid;
      bar.title='色階刻度  ·  '+scale.stops.map(v=>scaleLabel(v,4)).join('  /  ');""")
    s=replace(s,"const ticks=[lo,mid,hi];","""const ticks=mode==='median'?scale.stops:[lo,mid,hi];
      if(ticks.length===5)labels.classList.add('five-ticks');""")
    s=replace(s,'v,digits))).size<3','v,digits))).size<ticks.length')
    s=replace(s,"(mode==='sqrt'?'（平方根映色）':'')","(mode==='median'?'　米白＝中位數'+(scale.logTail?'　橘至紅採對數':''):mode==='linear'?'　米白＝範圍中點':'')")
    s=replace(s,"'#234b89','#6cadd5','#f7f3df','#eea368','#ab2841'","'#174783','#529bd1','#fff3d5','#f49449','#a51231'")
    return s

def setup(stage,jobs,audit):
    from quality import directional_rows
    assets=stage/'assets'
    def get(name):return (assets/(name+'.js')).read_text('utf8')
    def put(name,text):(assets/(name+'.js')).write_text(text,encoding='utf8')
    lists=[names for kind,names,_ in jobs.values() if kind!='grid']
    prepare(set(sum(lists,[])))
    fields={};distributions={}
    for names in lists:
        data,d=generate(names)
        fields[','.join(names)]=data
        distributions[tuple(names)]=d
    put('reading-figures',reading_style(get('reading-figures')))
    put('reading-time',get('reading-time').replace('本圖較','較'))
    s=get('reading-assays')
    s=replace(s,'const host=document.createElement(\'div\'),flies=',"""window.AL=window.FEAligned[samples.join(',')];
    const host=document.createElement('div'),flies=""")
    grid_pairs={r['name']:[r['L'],r['R']] for r in directional_rows(audit)}
    s=replace(s,"result,[[daily?'逐 trial':'入選果蠅',opt,series]]);", """result,
      kind==='grid'&&!daily?[pairedYaw(flies),['每隻的轉速半差',opt,series]]:[[daily?'逐 trial':'入選果蠅',opt,series]]);
    function pairedYaw(flies){
      const pairs="""+pack(grid_pairs)+""",yy=flies.map(f=>pairs[f.sample]);
      const opt={x:[0,1],xRange:[-.3,1.3],ticks:[[0,'光柵左移'],[1,'光柵右移']],xLabel:'光柵方向',yLabel:'平均轉速 (°/s)',ref:0,
        key:[{label:'同一隻',color:'#9cbab1'},{label:'平均',color:teal,width:2.5,marker:'circle'}]};
      return ['左移與右移的配對轉速',opt,[...flies.map((f,i)=>({y:yy[i],name:f.sample,color:'#9cbab1',width:1,dots:true})),
        {y:meanCurve(yy,2),name:'平均',color:teal,width:2.5,dots:true}]];
    }""")
    s=section(s,'    if(daily){\n      const prob=BarAngleData','  function pooledWindows',r"""
    const D=window.AL;
    function make(name,vals,nx,ny,axis,yl,unit){
        const o=spec(name,vals,nx,ny,axis.upper,yl,unit);
        return {...o,axis,yt:axis.ticks};
    }
    if(daily){
      const variants=[];
      for(const [i,txt] of labels.entries())for(const [j,ph] of phase.entries()){
        variants.push([txt+' · '+phaseName[j],make(txt,D['bin'+i][j],72,50,D['bin'+i+'Axis'],txt+' ('+units[i]+')','該階段時間 (%)')]);
      }
      plotFamily(host,'原版 Bin10 航向熱圖','每 10 幀合併，0.5 秒 LOWESS。每種速率的 ON、OFF 共用 50 個箱，涵蓋實測最大值。','平移、轉向及兩者比值的上限分別為 '+[0,1,2].map(i=>Number(D['bin'+i+'Axis'].upper.toPrecision(4))+' '+units[i]).join('、')+'。',variants);
    }
    const rows=phase.map((ph,j)=>{
       const g=make(phaseName[j],D.bearing[j],36,40,D.speed2Axis,'平移速率 (mm/s)','該階段有效時間 (%)');
       g.xl='條紋方位 (°)';return [phaseName[j],g];
    });
    plotFamily(host,'條紋方位與平移速率的明暗比較','每 10° 一欄，速率按兩期共同最大值分 40 箱。各隻先換算成時間百分比，再等權平均。','佔時最多的一格在 ON、OFF 分別占 '+fmt(rows[0][1].hi,1)+'%、'+fmt(rows[1][1].hi,1)+'%。',rows);
  }
  function legacyWindows(host,fly){
    const data=BarAngleData[fly.sample].seconds,rows=[],axis=window.AL.speed2Axis;
    for(const [i,scope] of ['完整階段','熄燈前後 20 秒'].entries()){
      for(const [c,name] of ['條方位','虛擬航向'].entries()){
        for(const [j,ph] of phase.entries()){
          const values=window.AL['raw'+i+(c+2)][j];
          rows.push([scope+' · '+name+' · '+ph.toUpperCase(),{title:name+'與平移速率',values,nx:36,ny:40,
             sqrt:true,zeroBlank:true,xl:name+' (°)',yl:'平移速率 (mm/s)',xt:angleTicks,yt:axis.ticks,axis,unit:'有效觀察時間 (s)'}]);
        }
      }
    }
    plotFamily(host,'不同方位與速率一共觀察了幾秒？','統一使用 10° 方位箱及 40 個速率箱。完整期為 ON 60 秒、OFF 20 秒。等長窗取 ON 末 20 秒與 OFF 首 20 秒。',
      '等長窗分別有 '+fmt(data['win-bearing-on'].seconds,1)+' 與 '+fmt(data['win-bearing-off'].seconds,1)+' 秒有效追蹤。',rows);
  }
""")
    s=replace(s,'ON 與 OFF 各自定色，跨期比較請讀各自的數值刻度。','每個指標的 ON、OFF 共用色階。')
    put('reading-assays','window.FEAligned='+pack(fields)+';\n'+s)
    s=get('reading-light')
    s=section(s,'  function speedMap','  function drawTracks',r"""
  function speedMap(sets,k){
    const axis=window.AL.lightAxis;
    return {title:titles[k],nx:36,ny:40,values:window.AL.light[phases.indexOf(k)],zeroBlank:true,
      xl:'相對方位 (°)',yl:'平移速率 (mm/s)',xt:angleTicks(),yt:axis.ticks,axis,unit:'該窗有效追蹤時間 (%)'};
  }
""")
    s=section(s,'    const slow=k=>','    plotFamily(host,\'峰值附近','    const slow=k=>window.AL.slow[phases.indexOf(k)];\n')
    s=replace(s,'每格 1 mm/s，末格含所有 ≥15 mm/s','共同最大值分 40 箱').replace('各圖有自己的色階。','三圖共用色階。')
    put('reading-light',s)
    s=get('notebook-one-plots')
    s=section(s,"      const h=flies.map(f=>f.states[v.state].heat","    slot('bar-angles'",r"""
      const D=window.AL,pct=v.scale==='percent',axis=D[v.speed+'Axis'],j=+(v.state==='off');
      const values=D[pct?attr:'seconds'][j],peak=Math.max(...values),p=values.indexOf(peak);
      const a=Math.floor(p/40),b=p%40,s=axis.scale;
      const bound=i=>Number((s?s*Math.expm1(Math.log1p(axis.upper/s)*i/40):axis.upper*i/40).toPrecision(3));
      const angle=coords.find(c=>c[0]===v.coord)[1],metric=rates[k][1];
      matrix(node,{title:'角度與'+metric+'的熱圖',nx:18,ny:40,values,sqrt:true,zeroBlank:true,axis,
        xl:angle+' (°)',yl:metric+' ('+unit[k]+')',xt:[[0,'−180'],[.25,'−90'],[.5,'0'],[.75,'90'],[1,'180']],
        yt:axis.ticks,unit:pct?'各隻有效時間 (%)':daily?'有效秒數 (s)':'平均有效秒數／隻 (s)',
        result:'最多時間落在 '+(a*20-180)+'° 至 '+(a*20-160)+'°、'+bound(b)+'–'+bound(b+1)+' '+unit[k]+'（'+fmt(peak,2)+(pct?'%':' s')+'）。',
        note:'同一速率的所有分圖共用 40 個分箱。'});
    });
""")
    s=replace(s,'const top=Math.max(uniform,...rows.flat())',"""const top=Math.max(uniform,...flies.flatMap(f=>phases.flatMap(key=>{
      const d=f.states[key].directed;return ax?ids(6).map(i=>d[i]+d[i+6]):d;
    })))""")
    s=replace(s,"xLabel:'配對時間窗',yLabel:label[k],","xLabel:'配對時間窗',yLabel:label[k],yRange:k<=2?rAxis:k===3?pct:undefined,")
    put('notebook-one-plots',s)
    s=get('reading-comparisons').replace('色階依各圖資料決定','色階及速率上限取同組資料範圍').replace('各子圖以自身的反應範圍定色','轉速與角加速度單位不同，分別標示色階')
    put('reading-comparisons',s)
    return distributions
