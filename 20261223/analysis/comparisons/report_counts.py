"""Derive the table at #repetitions from the same fly IDs and trials used for plotting."""
import re
import numpy as np
from lib import p, cache, out, read, groups, holm, openloop

def upper(d):
    # Exact upper-tail sign flips. Split at the midpoint to handle 36 grating pairs.
    def sums(vec):
        s=np.array([0.])
        for x in vec:
            s=np.r_[s+x,s-x]
        return s
    d=np.asarray(d)
    l,r=map(sums,np.array_split(d,2))
    r.sort()
    return float((len(r)-np.searchsorted(r,d.sum()-l-1e-12*max(1.,abs(d).sum()))).sum()/(len(l)*len(r)))

def measures():
    subs=read(p/'subjects.json')
    if (cache.parent/'new.json').exists():subs.update(read(cache.parent/'new.json'))
    ids=lambda tag:[k for k,r in subs.items() if r['condition']==tag]
    grid=read(cache/'revision20'/'yg_stats.json')['flies']
    pv={}
    for fly in grid:
        pairs=[]
        for block in np.array(fly['segments']).reshape(-1,12,8):
            v=dict(block[:,[2,4]])
            assert len(v)==12
            pairs.extend((v[spd]-v[-spd])/2 for spd in v if spd>0)
        pv[fly['id']]=upper(pairs)
    assert set(pv)==set(ids('grid'))
    # Keep the existing family of individual-fly tests. The split dark-bar rows
    # in the report have their own two-sector correction.
    for k in ids('dark')+ids('random'):
        pv[k]=read(cache/(k+'_two_sectors.json'))['p'][0]
    trials=read(cache/'all_trials.json')
    light={}
    for k in ids('light'):
        vals=sorted(trials[k],key=lambda a:a['trial'])
        d=np.array([a['win_on']['R']-a['win_off']['R'] for a in vals])
        assert len(d)==subs[k]['n_trials'] and np.isfinite(d).all()
        if k in groups['light']:
            with np.load(out/f'light_{k}.npz') as rec:
                np.testing.assert_allclose(d,rec['w'][:,2,0]-rec['w'][:,3,0],atol=1e-7)
        light[k]=d
        pv[k]=upper(d)
    corrected={}
    for typ in ('grid','light'):
        names=groups[typ]
        corrected.update(zip(names,holm([pv[k]for k in names])))
    sweep={}
    for k in ids('sweep'):
        data=read(cache/(k+'_session.json'))['grid']['epochs']
        row=[]
        for j in range(1,subs[k]['n_trials']+1):
            left=[b['fly_deg_s'] for b in data if b['trial']==j and b['grating_deg_s']<0]
            right=[b['fly_deg_s'] for b in data if b['trial']==j and b['grating_deg_s']>0]
            assert len(left)==len(right)==12
            row.append((np.mean(right)-np.mean(left))/2)
        sweep[k]=np.array(row)
    plotted=openloop('sw')
    assert set(plotted['ids'])==set(groups['sweep'])
    np.testing.assert_allclose([sweep[k] for k in plotted['ids']],plotted['h'],atol=1e-6)
    return subs,{'sweep':sweep,'light':light},corrected

def update_counts(s):
    start=s.index('<div id="repetitions" class="qsummary">')
    end=s.index('<div class="assay-tabs"',start)
    block=s[start:end]
    subs,sets,adj=measures()
    rows=re.findall(r'<tr\b[^>]*>.*?</tr>',block,re.S)
    assert len(rows) in (8,10)
    header=('<thead><tr><th>實驗</th><th>果蠅 N<br>納入／錄製</th><th>試次 n<br>納入／錄製</th>'
            '<th>符合方向<br>隻數／納入</th><th>Holm 顯著<br>隻數</th>'
            '<th>符合方向<br>試次／納入</th><th class="qmean">個體差值的平均<br>全體 → 納入或組內平均</th></tr></thead>')
    grid=rows[1]
    if 'data-ntrial' not in grid:
        gridn=sum(subs[k]['n_trials'] for k in groups['grid'])
        grid=grid.replace('</td>',f'</td><td data-ntrial><b>{gridn} / {gridn}</b></td>',1)
    dark=[]
    for row,key in zip(rows[4:],('dark-front','dark-back','random-front','random-back')):
        if 'data-ntrial' not in row:
            n=sum(subs[k]['n_trials'] for k in groups[key])
            row=row.replace('</td>',f'</td><td data-ntrial><b>{n} 次</b></td>',1)
        dark.append(row)
    for key,label,kind in [('black','全暗對照','blank_dark'),('bright','全亮對照','blank_bright')]:
        allids=[k for k,r in subs.items() if r['condition']==kind]
        used=groups[key]
        nn=lambda ids:sum(subs[k]['n_trials']for k in ids)
        dark.append(f'<tr data-cohort="{key}"><th scope="row"><a href="#population-control">{label}</a></th><td><b>{len(used)} / {len(allids)}</b></td><td data-ntrial><b>{nn(used)} / {nn(allids)}</b></td><td colspan="4">無條紋，未指定目標方向</td></tr>')
    newest=max(r['date'] for r in subs.values() if r['condition'] in ('light','sweep'))
    additions=[]
    newrows=[]
    for key,label in [('sweep','開迴路'),('light','閉迴路')]:
        data=sets[key]
        members=groups[key]
        assert len(set(members))==len(members)
        every=np.array([np.mean(d) for d in data.values()])
        kept=np.array([np.mean(data[k]) for k in members])
        trials=np.concatenate([data[k] for k in members])
        total=sum(len(d) for d in data.values())
        passed=sum(adj[k]<.05 and np.mean(data[k])>0 for k in members) if key=='light' else '—'
        unit,prec=('°/s',2) if key=='sweep' else ('R₁',3)
        marked=[k for k in members if subs[k]['date']==newest]
        if marked:additions.append(label+' '+'、'.join(marked)+'（'+str(sum(len(data[k])for k in marked))+' 次）')
        newrows.append(f'<tr data-cohort="{key}"><th scope="row">單亮條 · {label}</th>'
          f'<td><b>{len(members)} / {len(data)}</b></td><td data-ntrial><b>{len(trials)} / {total}</b></td>'
          f'<td>{sum(kept>0)} / {len(members)}</td><td>{passed}</td><td><b>{sum(trials>0)} / {len(trials)}</b></td>'
          f'<td class="qmean">{every.mean():+.{prec}f} → <b>{kept.mean():+.{prec}f}</b> {unit}</td></tr>')
    note=(f'<p><strong>{int(newest[4:6])}/{int(newest[6:])} 新增並納入單亮條分析</strong>　'+'，'.join(additions)+'。</p>')if additions else ''
    excluded='、'.join(k for key,table in sets.items() for k in table if k not in groups[key])
    note='<small>全暗對照 L01 行走中位數 19.38%，保留在逐隻與敏感度分析。</small>'+note
    note+='<small>光柵及閉迴路亮條的逐隻檢定分實驗校正，每組 8 隻。暗條逐隻結果沿用雙目標區分析的校正。</small>'
    note+=('<small>單亮條未納入跨果蠅分析的個體為 '+excluded+'。開迴路看右移與左移的轉速半差，僅作描述。閉迴路看亮條末 20 秒減同次末暗 20 秒的 R₁，採 W 的平滑方位。差值大於零即符合方向。</small>')
    note+='<small>暗條分組列只列組內隻數與試次。固定起始保留 8/9 隻，隨機起始保留 8/8 隻。各組只計該組目標區，pp 為百分點。點組名可看同一條件的左右對照。</small>'
    body=block.split('<thead>')[0]+header+'<tbody>'+grid+''.join(newrows+dark)+'</tbody></table>'+note+'</div>'
    s=s[:start]+body+s[end:]
    return s.replace('早期正倒立比較、OI 與行為圖版（舊版圖號）','早期正倒立比較、OI 與行為圖版（歷史樣本數，最新亮條見 S6、S7）').replace('Supplementary Fig. S5 · 開迴路單亮條｜掃動方向與轉向反應','歷史版 S5 · 開迴路單亮條｜掃動方向與轉向反應')
