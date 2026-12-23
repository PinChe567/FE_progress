"""Supplementary figures use the same full roster as Fig. 1 and the actual acquisition logs."""
from pathlib import Path
from report_paths import locate
from io import BytesIO
import base64, json, math
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Rectangle, Ellipse, Polygon, FancyArrowPatch, Wedge
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator
from PIL import Image
from weekly_inputs import PRIOR, WORK, CACHE
from timing import get_timing
import plate_holder
from contrasts import bracket

INK='#1c2e2e'
DARK='#2e4745'
TEAL='#126f67'
NAVY='#275b89'
CORAL='#b45229'
GREY='#6c807e'
PALE='#e0ebe7'
LIGHT='#cbd9d6'
GOLD='#d88e31'
W=183
H=242
def rect(x,y,w,h):
    return [x/W,1-(y+h)/H,w/W,h/H]

def newfig(num,name,host=None):
    mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':6.3,'text.color':INK,
        'axes.labelcolor':INK,'axes.edgecolor':INK,'axes.linewidth':.6,'axes.grid':False,
        'xtick.color':INK,'ytick.color':INK,'xtick.major.width':.55,'ytick.major.width':.55,
        'xtick.major.size':2.2,'ytick.major.size':2.2,'xtick.labelsize':6,'ytick.labelsize':6,
        'xtick.major.pad':2,'ytick.major.pad':2,'axes.labelpad':2,'pdf.fonttype':42,
        'svg.fonttype':'none','svg.hashsalt':'20261223-supp'})
    fig=host if host is not None else plt.figure(figsize=(W/25.4,H/25.4),facecolor='white')
    ax=fig.add_axes([0,0,1,1])
    ax.set(xlim=(0,W),ylim=(H,0));ax.set_axis_off()
    label(ax,2,4.1,'Supplementary Fig. S'+str(num) if num else 'Reference measurements',7.5,TEAL,'left',True)
    label(ax,181,4.1,name,7.5,INK,'right',True)
    stroke(ax,2,7.4,181,7.4,LIGHT,.65)
    return fig,ax

def label(a,x,y,t,size=6.3,c=INK,ha='center',bold=False,**kwargs):
    return a.text(x,y,t,fontsize=size,va='center',ha=ha,color=c,fontweight='bold' if bold else 'normal',**kwargs)

def stroke(a,x,y,X,Y,c=INK,lw=.65,dash=False):
    a.plot([x,X],[y,Y],color=c,lw=lw,ls='--' if dash else '-',solid_capstyle='butt')

def arrow(a,x,y,X,Y,c=INK,lw=.7):
    a.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle='-|>',color=c,lw=lw,mutation_scale=6,shrinkA=0,shrinkB=0))

def panel(a,x,y,letter,title):
    label(a,x,y,letter,9.1,INK,'left',True)
    label(a,x+5.3,y+.2,title,6.9,INK,'left',True)

def sample_tag(a,x,y,N=None,n=None,*,text=None):
    if text is None:
        text=f'N={N}, n={n}'
    label(a,x,y+.2,text,5.75,TEAL,'right',True)

def axes(f,x,y,w,h):
    p=f.add_axes(rect(x,y,w,h))
    p.spines[['top','right']].set_visible(False)
    p.set_axisbelow(True)
    p.grid(axis='y',color='#e2e9e6',lw=.42)
    return p

def imageaxis(f,x,y,w,h):
    a=f.add_axes(rect(x,y,w,h));a.set_axis_off()
    return a

def at_height(height,draw,*args):
    global H
    old_height=H
    try:
        H=height
        return draw(*args)
    finally:
        H=old_height

def qc_sets(audit):
    import paper_groups
    g=groups_for(audit)
    return g[:2]+paper_groups.split(g[2]+g[3],True)

def latency_facets(f,a,groups):
    from dark_groups import MEMBERS
    tags=['Light','Fixed · Fixation','Fixed · Anti-fixation','Random · Fixation','Random · Anti-fixation']
    cols=[NAVY,TEAL,CORAL,TEAL,CORAL]
    blocks=[[k for k in ids if k in groups] for pair in MEMBERS.values() for ids in pair.values()]
    blocks.insert(0,sorted(set(groups)-{k for b in blocks for k in b}))
    assert sorted(sum(blocks,[]))==sorted(groups)
    label(a,2,121,'CLOSED LOOP   /   BY GROUP',6.65,TEAL,'left',True)
    label(a,181,121,'Latency after the initial command   ·   one point per trial   ·   horizontal line, median',5.8,GREY,'right')
    ymax=max(r["q"][2] for rows in groups.values() for r in rows)
    for j,(names,title,c) in enumerate(zip(blocks,tags,cols)):
        x=14+j*34
        rows=[r for k in names for r in groups[k]]
        label(a,x+13,126,title,5.75,c,'center',True)
        label(a,x+13,129.3,f'N={len(names)}, n={len(rows)}',5.25,GREY)
        ax=axes(f,x,132,26,20)
        for i,idx in enumerate([0,2]):
            v=np.array([r['q'][idx] for r in rows]);m=np.median(v)
            ax.scatter(i+np.linspace(-.22,.22,len(v)),v,s=4.4,color=c,alpha=.55,lw=0)
            ax.hlines(m,i-.32,i+.32,color=INK,lw=.93)
            ax.text(i,max(v)+.85,f'{m:.2f}',fontsize=5.25,ha='center',va='bottom',color=c)
        ax.set(xlim=(-.47,1.47),ylim=(15,max(39,ymax+5)),yticks=[15,25,35])
        ax.set_xticks([0,1],['Median','P95'],fontsize=5.6)
        ax.tick_params(axis='y',labelsize=5.35)
        if j==0:ax.set_ylabel('Grab to ACK (ms)',fontsize=5.6)

def apparatus(motor,audit):
    f,a=newfig(1,'Locomotor quality and inclusion of recordings')
    panel(a,2,13,'a','Walking during stimulation')
    keys=[r['sample'] for g in qc_sets(audit) for r in g]
    data={r['sample']:r['primary'] for r in motor['flies']}
    qc=audit['qc']
    n_recorded=sum(qc[k]['n'] for k in keys)
    sample_tag(a,79,13,len(keys),n_recorded)
    color=[TEAL if qc[k]['strict'] else GOLD if qc[k]['keep'] else CORAL for k in keys]
    points=np.arange(len(keys))
    for x,c,msg in [(88,TEAL,'Retained'),(116,GOLD,'Review'),(141,CORAL,'Excluded')]:
        disc(a,x,13,.95,c);label(a,x+2.2,13,msg,5.95,INK,'left')
    # Per-fly activity and repeated turning, arranged by assay rather than date.
    ax=axes(f,16,24,157,24)
    ax.axhspan(0,20,color='#faeee9',zorder=-2)
    ax.axhspan(20,30,color='#fcf4e6',zorder=-2)
    ax.axhline(20,color=CORAL,lw=.62,ls='--')
    ax.axhline(30,color=GOLD,lw=.58,ls=':')
    ax.scatter(points,[qc[k]['walk'] for k in keys],s=12,color=color,zorder=3,edgecolors='white',lw=.3)
    ax.set(xlim=(-.5,len(keys)-.5),ylim=(0,100),xticks=[],yticks=[0,20,50,100],ylabel='Walking (%)')
    idx=0
    for g,t in zip(qc_sets(audit),['Grating','Light bar','Fixed · Fix','Fixed · Anti','Rand · Fix','Rand · Anti','QC']):
        cx=16+157*(idx+len(g)/2)/len(keys)
        label(a,cx,18.4,t,5.75,CORAL if 'Anti' in t else TEAL if '· Fix' in t else NAVY,'center',True)
        label(a,cx,21.36,f'N={len(g)}, n={sum(r["n_trials"] for r in g)}' if t!='QC' else g[0]['sample'],5.1,GREY)
        idx+=len(g)
        if idx<len(keys):ax.axvline(idx-.5,color=LIGHT,lw=.7)
    label(a,16,51.5,'Fix = Fixation     Anti = Anti-fixation     QC = fixed start, unclassified',5.4,GREY,'left')
    label(a,173,51.5,'Median per fly    ·    exclude below 20%    ·    review at 20 to <30%',5.7,GREY,'right')
    panel(a,2,57,'b','Net turning after stimulus offset')
    sample_tag(a,82,57,len(keys),sum(qc[k]['good'] for k in keys))
    label(a,178,57,'One point per 20-s dark window    ·    dashed lines at ±1 turn',5.85,GREY,'right')
    p=axes(f,16,62,157,27)
    for i,k in enumerate(keys):
        u=[row['net']/360 for row in audit['details'][k] if row['ok']]
        p.scatter(i+np.linspace(-.25,.25,len(u)),u,s=7.2,color=color[i],alpha=.55,lw=0)
        p.hlines(np.median(u),i-.34,i+.34,lw=.94,color=INK)
    for v in [-1,1]:p.axhline(v,color=GOLD,ls='--',lw=.55)
    for v in np.cumsum([len(g) for g in qc_sets(audit)])[:-1]-.5:p.axvline(v,color=LIGHT,lw=.7)
    p.axhline(0,color=GREY,lw=.68)
    extent=max(abs(v) for v in p.get_ylim())
    p.set(xlim=(-.5,len(keys)-.5),xticks=[],ylim=(-extent,extent),ylabel='Net turns')
    panel(a,2,95,'c','Repeated turning to the same side')
    sample_tag(a,82,95,len(keys),n_recorded)
    label(a,168,95,'Fraction of trials meeting each criterion',5.8,GREY,'right')
    z=np.array([[100*qc[k][field]/qc[k]['n'] for k in keys] for field in ['alert','high','laps']])
    p=heat(f,a,16,100,157-8,15,z,['Bias','Severe','Laps'],keys,'%',fmt='.0f')
    p.set_position(rect(16,100,157,15));cb=f.axes[-1];cb.set_position(rect(175,100,1.6,15))
    cb.axison=True;cb.tick_params(axis='y',labelsize=4.9,pad=.5)
    p.tick_params(axis='x',labelsize=5.2,rotation=60)
    for i in np.cumsum([len(g) for g in qc_sets(audit)])[:-1]-.5:p.axvline(i,color='white',lw=1.2)
    for tick,c in zip(p.get_xticklabels(),color):tick.set_color(c)
    label(a,2,127,'POST-STIMULUS DARKNESS',6.4,TEAL,'left',True)
    label(a,181,127,'First three 20-s windows    ·    one point per fly',5.9,GREY,'right')
    for x,k,title,letter in [(14,'walk_pct','Dark walking time','d'),(73,'walk_speed_mm_s','Forward speed','e'),(133,'turn','Turn balance','f')]:
        panel(a,x-11,133,letter,title)
        used=[d for d in data.values() if k=='turn' or d[k] is not None]
        sample_tag(a,x+40,133,len(used),sum(d['n_speed_trials' if letter=='e' else 'n_trials'] for d in used))
        p=axes(f,x,139,40,25)
        if k=='turn':
            xx,yy=[[data[r][v+'_turn_pct'] for r in keys] for v in ('negative','positive')]
            p.plot([0,50],[0,50],ls='--',c=GREY,lw=.6)
            p.scatter(xx,yy,color=color,s=11,ec='white',lw=.4,zorder=3)
            p.set(xlim=(0,50),ylim=(0,50),xlabel='Negative yaw time (%)',ylabel='Positive yaw (%)')
        else:
            yy=np.array([data[r][k] for r in keys],float); mid=np.nanmedian(yy)
            xx=np.random.default_rng(7).uniform(-.3,.3,len(keys))
            p.scatter(xx,yy,color=color,s=12,ec='white',lw=.4,zorder=2)
            p.hlines(mid,-.41,.41,lw=1.15,color=INK,zorder=3)
            unit='%' if k=='walk_pct' else ' mm/s'
            p.set(xlim=(-.48,.48),ylim=(0,100 if k=='walk_pct' else 21),ylabel='Walking time (%)' if k=='walk_pct' else 'Speed (mm/s)')
            p.set_xticks([0],labels=[f'Median {mid:.2f}{unit}'])
    label(a,60,174,'Horizontal lines, medians    ·    diagonal, equal time in both directions',5.6,GREY)
    return f

def block(a,x,y,w,h,fc='white',ec=LIGHT,lw=.58):
    a.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw))
def disc(a,x,y,r,c,ec='none',lw=.55):
    a.add_patch(Circle((x,y),r,fc=c,ec=ec,lw=lw))

def architecture():
    """Follow one image pair to the display. All intersections are actual signal junctions."""
    import cv2
    from matplotlib.patches import FancyBboxPatch,Arc
    from matplotlib.transforms import Affine2D
    f,a=newfig(2,'From ball motion to visual feedback')
    blue='#215888';rust='#b34922';green='#006b65';gold='#f5bc44'
    lg='#eff6f3';lb='#eef4fa';lr='#fdf3eb'
    def route(*pts,c=INK,lw=1.03,dashed=False):
        for u,v in zip(pts[:-2],pts[1:-1]):stroke(a,*u,*v,c,lw,dashed)
        arrow(a,*pts[-2],*pts[-1],c,lw)
    def box(x,y,w,h,fill='white',c=LIGHT,dash=False):
        a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.12,rounding_size=1.9',fc=fill,ec=c,lw=.72,
                       ls=(0,(3.1,2.2)) if dash else '-',zorder=.3))
    def sub(x,y,k,t,c):
        label(a,x,y,k,10.8,c,'left',True);label(a,x+6,y,t,7.65,INK,'left',True)
    def tag(x,y,t,c):
        box(x-3.8,y-2.3,7.6,4.6,c,c)
        label(a,x,y,t,6,'white','center',True)
    def note(x,y,s,c=GREY,b=False,size=5.9):label(a,x,y,s,size,c,'center',b)
    def frame(im,x,y,w,c,dy=0,lw=.7):
        tr=Affine2D().skew_deg(0,dy).translate(x,y)+a.transData
        a.imshow(im,extent=(0,w,w,0),transform=tr,cmap='gray',vmin=0,vmax=255,aspect='auto',zorder=1.05,interpolation='hanning')
        a.add_patch(Rectangle((0,0),w,w,fc='none',ec=c,lw=lw,transform=tr,zorder=1.1))
    def plot_rois(x,y,w,points):
        for ix,iy in points:
            X=x+(189+ix*70)*w/400;Y=y+(198+iy*70)*w/400
            a.add_patch(Rectangle((X-w*.05,Y-w*.05),w*.1,w*.1,fc='none',ec=gold,lw=.8,zorder=2))
    pts=[(0,0),(-1,0),(1,0),(0,-1),(0,1)]
    path=next((locate('one dimensional experiment/20261201/one_d_test_00')).rglob('*06_cam_ball.avi'))
    v=cv2.VideoCapture(str(path));ims=[]
    for i in range(5):
        ok,im=v.read();assert ok and im.shape[:2]==(400,400)
        ims.append(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))
    v.release()
    sub(3,12,'a','Consecutive frames and optical flow',green)
    label(a,179,12,'Example: N=1, n=1     ·     Camera   →   Python vision server',6.15,green,'right',True)
    tag(8,19,'T1',green);label(a,14,19,'Frame acquired',6.2,INK,'left',True)
    route((35,19),(62,19),c=INK,lw=.76);note(48,16.8,'Time',INK,size=5.35)
    for j in range(4):
        frame(ims[j],5+5*j,24+1.2*j,24,blue if j==3 else '#93a6a6',-6,.94 if j==3 else .45)
    frame(ims[4],37,23,32,green,lw=1.05);plot_rois(37,23,32,pts)
    a.add_patch(Circle((52.12,38.84),11.46,fill=False,ec='#58e3cc',lw=.58,zorder=2))
    stroke(a,57,52.6,62.73,52.6,INK,1.35);note(59.8,50.7,'2 mm',INK,size=4.85)
    note(27,55,'t − 1',blue,True);note(53,58,'t',green,True)
    note(35,62,'400 × 400 px   ·   1 ms   ·   centre (189, 198)',INK)
    # The enlarged image really is the central 120 px of the frame at t.
    a.add_patch(Rectangle((47.32,34.04),9.6,9.6,fc='none',ec='#ffd264',lw=.7,ls='--',zorder=2))
    for y,Y in [(34.04,25.5),(43.64,51.5)]:stroke(a,56.92,y,80,Y,'#ce9133',.65,True)
    box(75,16.7,48,46,lg,green,True)
    note(99,20.5,'Five 120 × 120 px regions',green,True,6.15)
    frame(ims[-1][138:258,129:249],80,25.5,26,green)
    a.add_patch(Rectangle((88.67,34.17),8.66,8.66,fc='none',ec=gold,lw=1,zorder=2))
    for ix,iy in pts:
        x,y=114+4.56*ix,38.5+4.56*iy
        block(a,x-1.99,y-1.99,3.98,3.98,'#f5cc72' if not (ix or iy) else '#d2e6df',green,.6)
    note(99,55.6,'Inner 40 × 40 px mean',INK,True);note(99,59.5,'70 px centre spacing',GREY)
    route((123.8,38.5),(129.4,38.5),c=green)
    note(154,20.6,'CLAHE   →   DIS flow',green,True,6.45)
    for dx,y,c in [(0,26,blue),(3.6,29.5,green)]:
        frame(ims[3 if not dx else 4][138:258,129:249],131+dx,y,16,c,-6)
    route((152,37),(156,37),c=green,lw=.83)
    for ix in range(4):
        for iy in range(4):
            x=159+5.1*ix;y=30+iy*5
            arrow(a,x-1.5,y+.46*ix,x+1.5,y-.46*ix,green,.72)
    note(153.5,51.2,'Two frames per region',INK)
    note(153.5,55.5,'Five mean flow vectors',green,True)
    route((154,58),(154,73.6),c=green,lw=1.32)
    sub(3,69,'b','Translation, yaw and temporal filtering',green)
    box(125,74.6,54,36.5,lg,green,True)
    note(152,78.6,'Subtract centre motion',green,True,6.2)
    for x,rot in [(138,False),(165.4,True)]:
        for ix,iy in pts:
            X=x+6*ix;Y=92+6*iy
            block(a,X-2.6,Y-2.6,5.2,5.2,'white','#9ab9b6',.5)
            u,v=(-iy,ix) if rot else (1,-.45)
            if u or v:arrow(a,X-u*2,Y-v*2,X+u*2,Y+v*2,rust if rot else green,.93)
            else:disc(a,X,Y,.52,GREY)
    note(138,105.6,'Translation',green,True);note(165,105.6,'Rotation',rust,True)
    route((124,92),(117.7,92),c=green)
    note(99,78.4,'Edge differences',INK,True,6.3)
    for i,(name,t) in enumerate([('T − B','horizontal'),('R − L','vertical')]):
        y=85+i*13
        box(101,y-3.3,15,6.6,lr,rust);note(108.5,y,name,rust,True)
        note(108.5,y+5.6,t,INK,size=5.3)
        route((100.5,y),(95,y),(95,91.5),(91.4,91.5),c=rust,lw=.69)
    disc(a,88,91.5,3.3,'white',rust,.8);note(88,91.5,'Σ',rust,True,7.4)
    note(100.2,107.8,'Both pairs must oppose',rust,True,5.6)
    route((83,92),(77,92),c=green)
    note(58.6,78.4,'10-frame mean',INK,True,6.3)
    for i in range(10):
        x=42+i*3.36
        block(a,x,84,3.15,10.5,green if i==9 else '#c5dfd9','white',.35)
    stroke(a,42,96.6,75.4,96.6,green,.75)
    for x in (42,75.4):stroke(a,x,95.3,x,96.6,green,.75)
    tag(46,102.6,'T2',green);label(a,51.8,102.6,'Filtered motion',5.65,INK,'left')
    note(58.8,108,'Δx, Δy → log only',GREY)
    route((41,92),(33.8,92),c=green)
    note(19,78.4,'Heading update',INK,True,6.3)
    disc(a,19,92,9.3,'white',green,.82)
    stroke(a,19,92,19,83.2,GREY,.65,True);arrow(a,19,92,25.5,86,green,1.25)
    a.add_patch(Arc((19,92),10,10,theta1=270,theta2=315,ec=rust,lw=.8))
    note(15.1,95.7,'θ',green,True,7.2)
    note(19,105,'Wrap to 360°',green,True)
    route((19,107),(19,132.4),c=blue,lw=1.25)
    tag(10,115,'T3',blue)
    label(a,27,115,'Yaw  =  −1.25 × arcsin[(T − B + R − L) / (4 × 70 px)]      ·      otherwise zero',6.2,INK,'left',True)
    label(a,27,120,'Scale  8 mm / 286.5 px     ·     suppress linear steps below 0.00015 mm     ·     accumulate yaw to 0.015°',5.75,GREY,'left')
    sub(30,127,'c','Stimulus selection and column comparison',blue)
    label(a,179,127,'Python display client',6.25,blue,'right',True)
    for j in [2,1,0]:
        block(a,5+j*1.6,137-j*1.65,26,15,'white',blue,.68)
    for j,l in enumerate(['Frame ID','State, t','Heading θ']):
        label(a,7,140.3+j*4.3,l,5.55,blue,'left',True)
        stroke(a,21,140.3+j*4.3,28.5,140.3+j*4.3,blue,.65)
    note(18.8,156.2,'Shared state',blue,True)
    tag(39.5,138,'T4',blue)
    route((32,144),(46,144),c=blue);route((39.5,144),(39.5,165),(46,165),c=blue)
    disc(a,39.5,144,.8,blue)
    for i,(name,txt,ink) in enumerate([('Single bar','Start angle − yaw',green),('Grating','Speed × elapsed time',blue)]):
        y=144+21*i
        box(47,y-9.2,65,18.3,lg if i==0 else lb,ink,True)
        label(a,49.5,y-3.1,name,6.2,ink,'left',True)
        label(a,49.5,y+2.8,txt,5.45,INK,'left')
        for j in range(2):
            x=74.3+j*20.5
            block(a,x,y-3.8,14.85,7.6,'#dce9e1',GREY,.4)
            if not i:block(a,x+5.1+j*2.3,y-3.65,1.42,7.3,INK,INK,.3)
            else:
                for col in range(3):block(a,x+.2+4.6*col+j*1.35,y-3.65,2.1,7.3,blue,blue,.32)
        arrow(a,89.8,y,94,y,ink,.85)
        route((112,y),(118.3,y),(118.3,154.5),(122.5,154.5),c=ink,lw=.88)
    note(77,178.2,'160 virtual columns   ·   2.25° per column   ·   120 × 32 active pixels',INK)
    note(18,164,'Closed loop',green,True);note(18,168,'uses heading',green)
    note(18,174,'Open loop',blue,True);note(18,178,'uses time',blue)
    box(123,134,56,42.5,'white',blue,True)
    note(151,137.9,'Dark bar moves by one column',blue,True,5.85)
    for j,y in enumerate([145,154.5,164]):
        label(a,136,y,['Prior','Target','Write'][j],5.45,INK,'right',True)
        for k in range(13):
            changed=k in (2,10)
            shaded=(2<=k<10) if j==0 else (3<=k<11) if j==1 else changed
            block(a,138+k*2.94,y-3,2.94,6,(rust if j==2 else INK) if shaded else '#d9e6e0','white',.32)
    for k in [2,10]:note(139.5+2.94*k,169.8,str(k+16),rust,True)
    note(151,173.7,'No change → no write',GREY,size=5.65)
    route((145.4,176.9),(145.4,190.3),c=rust,lw=1.25)
    label(a,150,183.2,'2 updates',5.75,rust,'left',True)
    sub(3,185,'d','Write changed columns and confirm reception',rust)
    box(102,191,77,26.5,lr,rust,True)
    note(140.5,194.5,'Column 18   ·   off → on',rust,True,6.15)
    x=104
    for w,t,value in [(11,'Board','02'),(9,'Reg.','3'),(11,'Byte 1','255'),(11,'Byte 2','255'),(11,'Byte 3','255'),(11,'Byte 4','255'),(8,'End','LF')]:
        note(x+w/2,199.1,t,INK,size=5.35)
        block(a,x,201.4,w,6.4,rust if x<124 else '#e7ded2' if t!='End' else GREY,'white',.4)
        note(x+w/2,204.6,value,'white' if x<124 or t=='End' else INK,True,6.1)
        x+=w
    note(140.4,211,'15 digits + LF    ·    115,200 baud    ·    64-byte chunks',INK,size=5.65)
    note(140.4,215,'Column 26   ·   on → off   ·   4 zero bytes',rust,size=5.5)
    route((102,204.5),(89,204.5),c=rust);tag(95.3,199.1,'T5',rust)
    block(a,59,195,28.5,18.5,blue,blue)
    block(a,84,197,5.2,5.2,'#bdced1',GREY);block(a,83,208,4.6,4.5,INK,INK)
    for i in range(12):
        for y in [196.45,212.1]:disc(a,61+i*1.75,y,.47,'#e9ce8b')
    block(a,66,200.5,11,7.6,INK,'#bfd0db')
    for i in range(6):
        for y in [199.3,208.1]:stroke(a,67+i*1.8,y,67+i*1.8,y+1.2,'white',.52)
    note(73,192.4,'Arduino',blue,True,6.4)
    route((58.6,204.5),(50,204.5),c=rust)
    note(26.6,192.4,'MAX7219   ·   4 × 8 rows',INK,True,6.2)
    for j in range(4):
        x=5+j*11
        block(a,x,199,10.6,10.6,INK,INK)
        for iy in range(8):
            for ix in range(8):disc(a,x+.92+ix*1.25,199.9+iy*1.25,.41,'#fdcc6c' if ix==2 else '#608581')
    # A second, physical loop is distinct from the controller acknowledgement.
    route((22,210.1),(22,220.6),(17.8,220.6),c=green,lw=.87)
    disc(a,11.4,224.3,4.35,'#e2ede8',green,.72)
    a.add_patch(Ellipse((10.6,218.1),6.1,2.45,angle=7,fc=INK,ec=INK,lw=.4))
    disc(a,14.55,218.15,1.25,INK);disc(a,14.95,217.9,.57,rust)
    a.add_patch(Ellipse((9.61,216.32),7,1.95,angle=19,fc='#cce6e2',ec=green,lw=.5))
    for dx in [-3,0,3]:
        stroke(a,11.5+.24*dx,218.5,11.5+dx,219.3,INK,.55)
        stroke(a,11.5+dx,219.3,11.4+dx,220.18+abs(dx)*.4,INK,.5)
    label(a,27,217.5,'Visual feedback',6.15,green,'left',True)
    label(a,27,221.8,'Fly turns the ball',5.8,green,'left')
    route((6.75,223.4),(1.2,223.4),(1.2,37.5),(4.95,37.5),c=green,lw=.82,dashed=True)
    route((73,214.2),(73,224),(137,224),c=rust,lw=1)
    for x in (82,90):
        disc(a,x,224,2.95,'white',rust,.75);note(x,224,'K',rust,True)
    note(114,221.6,'One reply per column',rust,True,5.65)
    tag(142,224,'T6',rust)
    route((146.5,224),(181.2,224),(181.2,145),(179.4,145),c=blue,lw=.77,dashed=True)
    note(163.2,221.55,'Store confirmed frame',blue,True,5.4)
    label(a,27,226.5,'Missing K → retry full frame',5.4,rust,'left',True)
    stroke(a,3,230,180,230,LIGHT,.75)
    label(a,3,235,'S3   /   T1 → T6',6.35,TEAL,'left',True)
    label(a,29,235,'Match frame IDs. The host measures acknowledgement, excluding exposure and optical onset.',6.05,INK,'left')
    a.set(xlim=(0,W),ylim=(H,0))
    return f

def timing_stats(data):
    groups=data['sessions']
    t=sum(groups.values(),[])
    qs=np.array([r['q'] for r in t])
    return dict(trials=len(t),matched=sum(r['matched'] for r in t),N=sum(r['N'] for r in t),total=sum(r['n'] for r in t),
       first=np.median([r['start'] for r in t]),stages=np.median([r['stages'] for r in t],axis=0),
       med=np.median(qs[:,0]),q95=np.median(qs[:,2]),slow=sum(r['top']>100 for r in t),
       peak=max(r['top'] for r in t),unmodified=sum(r['unchanged'] for r in t))

KINDS=['grid','light','dark','random']
NAMES=['光柵','單亮條','固定起始暗條','隨機起始暗條']
ENG=['Grating','Light','Fixed','Random']
SHADES=[NAVY,'#8a6926',TEAL,'#974b60']
MEASURES=['effect','delta_r','excess','excess']

def groups_for(audit):
    return [sorted([r for r in audit['flies'] if r['condition']==k],key=lambda r:r['sample']) for k in KINDS]

def rep_counts(audit):
    rows=[]
    for name,grp,field in zip(NAMES,groups_for(audit),MEASURES):
        values=[]
        for r in grp:
            v=[t[field] for t in r['trials'] if t[field] is not None]
            assert len(v)==r['n_trials']==r['effective_trials'] and sum(x>0 for x in v)==r['consistent_trials']
            np.testing.assert_allclose(np.mean(v),r['effect'],atol=.0001)
            values+=v
        rows.append((name,len(grp),sum(f['effect']>0 for f in grp),sum(f['supported'] for f in grp),
                     sum(f['n_trials'] for f in grp),len(values),sum(v>0 for v in values)))
    return rows

def timing_by_assay(rows,recent_data):
    out=[]
    for g in rows:
        out.append(np.array([np.median(np.array(recent_data[r['sample']])[:,1:],axis=0) for r in g]))
    return out

def timing_page(data,by,h,stats):
    f,a=newfig(3,'Latency of display commands')
    def header(y,t,note):
        if y>15:stroke(a,2,y-4.3,181,y-4.3,LIGHT,.65)
        label(a,2,y,t,6.65,TEAL,'left',True)
        label(a,181,y,note,5.8,GREY,'right')
    def key(x,y,c,t):
        disc(a,x,y,.7,c);label(a,x+1.7,y,t,5.4,c,'left')
    header(12,'UPDATE LATENCY   /   T1 → T6','First transmission excluded   ·   one point per fly in a–b')
    groups=data['sessions']; trials=sum(groups.values(),[])
    s=timing_stats(data)
    from contrasts import independent,holm
    adj=holm([independent(by[0][:,j],v[:,j]) for j in (0,1) for v in by[1:6]])
    tags=['Grid','Light','DF','DA','RF','RA','QC']
    col=[NAVY,'#8a6926',TEAL,CORAL,TEAL,CORAL,GREY]
    for j,x in enumerate((2,63)):
        panel(a,x,18,'ab'[j],['Median by stimulus','95th percentile'][j])
        sample_tag(a,x+55.4,18,sum(map(len,by)),sum(len(g)*(10 if i else 3) for i,g in enumerate(by)))
        p=axes(f,x+10.8,23,45.5,28)
        p.set(ylim=(13,100),yticks=[15,25,35,45],xlim=(-.55,6.55),ylabel='Grab to ACK (ms)')
        p.set_xticks(range(len(by)),labels=[tag+'\n'+str(len(v)) for tag,v in zip(tags,by)],fontsize=5.1)
        for i,v in enumerate(by):
            y=v[:,j];mid=np.median(y)
            if 0<i<6:bracket(p,0,i,adj[5*j+i-1],.515+.098*(i-1),4.85)
            p.scatter(i+np.linspace(-.25,.25,len(y))*(len(y)>1),y,fc=col[i],ec='white',lw=.25,s=7)
            p.hlines(mid,i-.32,i+.32,color=INK,lw=.84)
            p.text(i,max(y)+1.7,f'{mid:.1f}',ha='center',va='bottom',fontsize=4.85,color=col[i],fontweight='bold')
    label(a,2,60.2,'D = fixed dark bar    R = random start    F = Fixation    A = Anti-fixation    QC = unclassified    Numbers below labels indicate flies.',5.35,GREY,'left')
    panel(a,124,18,'c','Archived bar updates')
    early=h['early']; dates=sorted({r[0] for r in early})
    sample_tag(a,179.5,18,text=f'n={sum(r[-1] is not None for r in early)} trials')
    p=axes(f,135.9,23,43.6,28)
    p.set(ylabel='Grab to bar ACK (ms)',xlim=(-.45,len(dates)-.55),ylim=(16,30),yticks=[16,20,24,28])
    rng=np.random.default_rng(843)
    for j,date in enumerate(dates):
        v=[r[-1] for r in early if r[0]==date and r[-1] is not None]
        p.scatter(j+rng.uniform(-.2,.2,len(v)),v,s=7,color=TEAL,alpha=.66,lw=0)
        p.hlines(np.median(v),j-.31,j+.31,color=INK,lw=1)
    p.set_xticks(range(len(dates)),labels=[str(i+1) for i in range(len(dates))],fontsize=5.5)
    p.set_xlabel('Batch  (43 trial medians)',fontsize=5.7)
    header(66,'CLOSED LOOP','One point per trial   ·   lines or bars show medians')
    for edge in (57.6,118.8,179.5):
        sample_tag(a,edge,72,len(groups),len(trials))
    panel(a,2,72,'d','First vs later updates')
    p=axes(f,15,77,42.6,29)
    p.set_yscale('log')
    p.set(xlim=(-.55,2.55),ylim=(10,11500),ylabel='Grab to ACK (ms)')
    p.set_yticks([10,30,100,300,1000],labels=['10','30','100','300','1,000'])
    p.set_xticks([0,1,2],labels=['First','Later\nmedian','Later\nmax.'],fontsize=5.6)
    for i,v in enumerate([[r['start'] for r in trials],[r['q'][0] for r in trials],[r['top'] for r in trials]]):
        p.scatter(i+rng.uniform(-.23,.23,len(v)),v,c=NAVY if i==0 else TEAL,alpha=.55,lw=0,s=5)
        p.hlines(np.median(v),i-.3,i+.3,color=INK,lw=1.18)
    bracket(p,0,1,stats['latency'][0],.765)
    bracket(p,0,2,stats['latency'][1],.895)
    panel(a,63,72,'e','Latency by recording')
    key(77,76,TEAL,'Median');key(95,76,CORAL,'95th percentile')
    p=axes(f,74.8,79,44,27)
    p.set(xlim=(-.5,len(groups)-.5),ylim=(15,max(36,max(r["q"][2] for r in trials)+1)),ylabel='Grab to ACK (ms)',yticks=[15,20,25,30,35])
    p.set_xticks(np.arange(len(groups)),labels=list(groups),fontsize=4.95,rotation=38)
    for i,(name,rows) in enumerate(groups.items()):
        for j,(c,dx) in enumerate([(TEAL,-.15),(CORAL,.15)]):
            y=np.array([d['q'][2*j] for d in rows])
            p.scatter(i+dx+np.linspace(-.06,.06,10),y,s=4.3,fc=c,edgecolors='none',alpha=.49)
            p.hlines(np.median(y),i+dx-.14,i+dx+.14,color=c,lw=1.15)
    panel(a,124,72,'f','Time per stage')
    b=axes(f,143,79,36.5,27)
    b.grid(False);b.grid(axis='x',color=PALE,lw=.45)
    v=np.array([r['stages'] for r in trials])
    for j,n in enumerate(s['stages']):
        c=TEAL if j!=3 else CORAL
        b.barh(j,n,height=.48,fc=c,alpha=.78,linewidth=0)
        b.scatter(v[:,j],j+np.linspace(-.12,.12,len(v)),s=1.9,c=INK,lw=0,alpha=.24)
        b.text(n+.85,j,f'{n:.2f}',va='center',ha='left',color=INK,fontsize=5.6)
    b.set(ylim=(3.6,-.6),xlim=(0,21),xticks=[0,5,10,15,20],xlabel='Time (ms)')
    b.set_yticks(range(4),labels=['Vision','Logic + IPC','Write','ACK wait'],fontsize=5.45)
    b.tick_params(axis='y',length=0,pad=2.5)
    stroke(a,2,117,181,117,LIGHT)
    latency_facets(f,a,groups)
    header(161,'ARCHIVED MEASUREMENTS','Distinct endpoints and inclusion rules   ·   separate analyses')
    panel(a,2,167,'g','Bench tests')
    panel(a,59,167,'h','All matched frames')
    panel(a,126,167,'i','Positive ACK waits')
    sample_tag(a,54.7,167,text=f'n={len(h["bench"])} per column')
    sample_tag(a,122,167,text=f'{len(h["sessions"])} sessions, {sum(map(len,h["sessions"].values()))} trials')
    sample_tag(a,179.5,167,text='2,431 updates')
    p=axes(f,13.3,174,41.4,26.2)
    p.set(ylim=(0,65),xlim=(-.55,6.55),ylabel='Recorded latency (ms)',yticks=[0,20,40,60])
    for j,series in enumerate(np.array(h['bench']).T):
        color=TEAL if j in (0,5) else NAVY
        p.scatter(j+np.linspace(-.14,.14,3),series,s=7,ec=color,fc='white',lw=.65)
        p.hlines(np.mean(series),j-.27,j+.27,color=color,lw=1.15)
        p.text(j,max(series)+3.2,f'{np.mean(series):.1f}',color=color,fontsize=5.05,ha='center')
    p.set_xticks(range(7),labels=['Pre','B','C','D','E','Post','G'],fontsize=5.3)
    label(a,33,209.4,'3 readings per column   ·   line, mean',5.55,GREY)
    key(72,171,TEAL,'Median');key(91,171,CORAL,'90th percentile')
    z=sorted(h['sessions'].items(),key=lambda r:(r[1][0][0],r[0]))
    p=axes(f,71,174,51,26.2)
    p.set_yscale('log')
    p.set(ylim=(5,215),xlim=(-.5,len(z)-.5),ylabel='Trigger to T6 (ms)')
    p.set_yticks([5,10,20,50,100,200],labels=['5','10','20','50','100','200'])
    p.minorticks_off()
    for i,(name,seg) in enumerate(z):
        for j,c in [(2,TEAL),(3,CORAL)]:
            v=np.array([t[j] for t in seg])
            assert v.max()<215 and v.min()>5
            p.scatter(i+rng.uniform(-.19,.19,len(v)),v,s=3.8,lw=0,color=c,alpha=.46)
            p.hlines(np.median(v),i-.35,i+.35,color=c,lw=.88)
    p.set_xticks(range(len(z)),labels=[k for k,_ in z],rotation=64,fontsize=4.9)
    slow=max((r[-1],i) for i,(_,seg) in enumerate(z) for r in seg)
    p.annotate(f'{slow[0]:.1f}',xy=(slow[1],slow[0]),xytext=(slow[1]-4,83),textcoords='data',ha='center',color=CORAL,fontsize=5.7,arrowprops=dict(arrowstyle='-',lw=.5,color=CORAL))
    label(a,96.5,209.4,'200 files   ·   includes unchanged frames',5.45,GREY)
    p=axes(f,143,174,36.5,26.2)
    rows=h['nov']
    for k,c in enumerate([TEAL,CORAL]):
        z=[rows[k][s] for s in ('t_vision_s','t_ipc_s','t_serial_tx_s','t_arduino_rx_s','delta_cam_to_arduino_done_s')]
        p.barh(np.arange(5)+(k-.5)*.32,z,height=.28,color=c,alpha=.88)
    p.set(xlim=(0,27),ylim=(4.6,-.6),xticks=[0,10,20],xlabel='Time (ms)')
    p.set_yticks(range(5),labels=['Vision','IPC','Write','ACK wait','Grab to T6'],fontsize=5.3)
    p.grid(False);p.grid(axis='x',lw=.4,color=PALE);p.tick_params(axis='y',length=0)
    key(141,171,TEAL,'Median');key(157,171,CORAL,'95th percentile')
    return f

def js(name):
    return json.loads((LIVE/'assets'/name).read_text(encoding='utf-8-sig').split('=',1)[1].strip().rstrip(';'))

def heat(f,a,x,y,w,h,m,rows,cols,units,fmt='.1f',numbers=False,shared=None,show_scale=True):
    z=np.asarray(m,float)
    low,high=shared if shared is not None else (np.nanmin(z),np.nanmax(z))
    cmap=LinearSegmentedColormap.from_list('probability',['#1e4b88','#68a7c0','#fff4da','#de8057','#a32831'])
    cmap.set_bad('#d8dedd')
    mid=0 if low<0<high else float(np.nanmedian(z))
    if not low<mid<high:mid=(low+high)/2
    norm=mpl.colors.TwoSlopeNorm(vcenter=mid,vmin=low,vmax=high) if low<high else mpl.colors.Normalize(low,high)
    p=f.add_axes(rect(x,y,w,h));im=p.imshow(z,cmap=cmap,norm=norm,aspect='auto',interpolation='nearest')
    p.set_xticks(range(len(cols)),labels=cols,fontsize=5.6)
    p.set_yticks(range(len(rows)),labels=rows,fontsize=5.65)
    p.tick_params(length=0,pad=2)
    for s in p.spines.values():s.set_visible(False)
    if numbers:
        for (j,k),v in np.ndenumerate(z):
            c='white' if norm(v)<.2 or norm(v)>.8 else INK
            p.text(k,j,f'{v:{fmt}}',fontsize=6.1,color=c,ha='center',va='center')
    if not show_scale:
        return p
    cb=f.colorbar(im,cax=f.add_axes(rect(x+w+2.6,y,2.3,h)))
    ticks=[low,mid,high]
    cb.set_ticks(ticks,labels=[format(v,fmt) for v in ticks])
    cb.ax.tick_params(labelsize=5.4,pad=1.4,length=1.45)
    label(a,x+w+6,y-3.1,units,5.55,INK)
    return p

def grid_inputs(g):
    records={r['sample']:r for r in js('cohort-grid-data.js')}
    matrix=[];stats=[];turns=[]
    import csv
    for folder in [PRIOR.parent/'20261202',PRIOR]:
        with (folder/'data/grating_epochs.csv').open(encoding='utf-8-sig') as fp:turns.extend(csv.DictReader(fp))
    from dec17 import sessions
    for item in sessions().values():
        if item['fly']['condition']=='grid':turns.extend(item['grid']['epochs'])
    bins=range(-36,37,6);speeds=[v for v in bins if v]
    yaw=[]
    for r in g:
        sample=r['sample'];d=records[sample]
        m=np.array(d['matrix'],float)
        assert m.shape==(3,3) and (m.sum(axis=1)>0).all()
        matrix.append(100*m/m.sum(axis=1,keepdims=True))
        rows=np.array([[float(t['grating_deg_s']),float(t['fly_deg_s'])] for t in turns if t['sample']==sample])
        assert len(rows)==72
        np.testing.assert_allclose(np.corrcoef(rows.T)[0,1],d['raw']['r'],atol=1e-5)
        np.testing.assert_allclose(np.mean(np.sign(rows[:,0])*rows[:,1]),r['effect'],atol=.0001)
        stats.append([d['raw'][k] for k in ['r','rho','r2']])
        yaw.append([np.mean(rows[rows[:,0]==v,1]) for v in speeds])
    return speeds,np.array(yaw),np.array(matrix),np.array(stats)

def light_inputs(g):
    records=js('assay-readouts.js')['flies']
    delta=np.array([[t['delta_r'] for t in r['trials']] for r in g],float)
    hist=[]; drift=[];peak=[]
    for r,row in zip(g,delta):
        z=[t['preference'] for t in records[r['sample']]]
        assert len(z)==len(row)==r['n_trials'] and np.isfinite(row).all()
        keep=z
        assert all(t['transfer'] for t in keep)
        hist.append([np.mean([t[k]['hist'] for t in keep],axis=0) for k in ['on','off']])
        drift.append([t['transfer']['drift'] for t in keep])
        peak.append([t['on']['peak'] for t in keep])
    return delta,np.array(hist),drift,peak

def dark_matrices(sets):
    return [np.array([[t['excess'] for t in r['trials']] for r in g]) for g in sets]

def posture_data():
    import csv
    with (PRIOR/'data/fig1_inverted.csv').open(encoding='utf-8-sig') as fp:
        return [r for r in csv.DictReader(fp) if r['matched_27']=='1']

def outcomes(audit,stats):
    f,a=newfig(4,'Visual responses by stimulus and trial')
    sets=groups_for(audit)
    g=sets[0];speeds,yaw,matrix,association=grid_inputs(g)
    label(a,2,12,'GRATING',6.6,TEAL,'left',True)
    label(a,181,12,'5-s epochs   ·   equal weight per fly',5.8,GREY,'right')
    panel(a,2,18,'a','Yaw by stimulus speed and direction')
    panel(a,103,18,'b','Turn by phase')
    panel(a,146.8,18,'c','Association')
    # Stack the counts under the two narrow titles, clear of the colour scale.
    for edge,y in ((100,18),(123,21.5),(166.8,21.5)):
        sample_tag(a,edge,y,len(g),sum(r['n_trials'] for r in g))
    p=heat(f,a,10,25,41.6,27,yaw,[r['sample'] for r in g],speeds,'°/s',fmt='.0f')
    p.tick_params(axis='x',labelsize=4.6);p.set_xlabel('Grating velocity (°/s)')
    # Each line links the same fly at negative and positive velocities.
    p=axes(f,74,25,25.6,27)
    means=np.stack((yaw[:,:6].mean(1),yaw[:,6:].mean(1)),axis=1)
    p.axhline(0,ls='--',c=GREY,lw=.55)
    for row in means:p.plot([0,1],row,c='#8da8a5',lw=.65,marker='o',ms=2.25)
    p.plot([0,1],means.mean(0),c=TEAL,lw=1.4,marker='o',ms=3)
    p.set(xlim=(-.29,1.29),ylim=(min(-60,means.min()-5),max(84,means.max()+27)),yticks=[-50,0,50],ylabel='Mean yaw (°/s)')
    p.set_xticks([0,1],labels=['Left','Right'])
    bracket(p,0,1,stats['primary']['grid'],.858)
    p=heat(f,a,111,25,21.8,27,matrix.mean(0),['−','Still','+'],['−','Zero','+'],'%',numbers=True)
    p.set_xlabel('Fly turn direction')
    p=axes(f,157,25,21.7,27)
    for r in association:p.plot(range(3),r,c=GREY,lw=.5,alpha=.44,marker='o',ms=2.5)
    for i,v in enumerate(association.T):p.hlines(np.mean(v),i-.23,i+.23,color=TEAL,lw=1.5)
    p.axhline(0,c=GREY,ls='--',lw=.55)
    p.set(xlim=(-.48,2.48),ylim=(min(-.21,association.min()-.05),1),yticks=[-.25,0,.5,1])
    p.set_xticks(range(3),labels=['r','ρ','R²'])
    label(a,167.2,60,'Green, mean',5.6,TEAL)
    stroke(a,2,63,181,63,LIGHT)
    label(a,2,67,'LIGHT BAR',6.6,TEAL,'left',True)
    label(a,181,67,'ON final 20 s and OFF first 20 s',5.8,GREY,'right')
    g=sets[1];names=[r['sample'] for r in g]
    delta,hist,drift,peak=light_inputs(g)
    panel(a,2,73,'d','Full-window R₁  /  ON − OFF')
    panel(a,75,73,'e','Peak alignment')
    panel(a,132,73,'f','Peak displacement')
    for edge in (68,125,180):
        sample_tag(a,edge,73,len(g),sum(r['n_trials'] for r in g))
    p=heat(f,a,12,80,49,25,delta,names,range(1,11),'ΔR₁',fmt='.2f')
    p.set_xlabel('Trial')
    p=axes(f,85,80,39,25)
    for j,(c,name) in enumerate([(TEAL,'ON'),(CORAL,'OFF')]):
        for row in hist[:,j]:p.plot(np.arange(-180,181,10),np.r_[row,row[0]],c=c,lw=.38,alpha=.18)
        v=hist[:,j].mean(0)
        p.plot(np.arange(-180,181,10),np.r_[v,v[0]],c=c,lw=1)
        p.text(.03,.92-.15*j,name,color=c,fontsize=5.2,ha='left',transform=p.transAxes)
    p.set(xlim=(-180,180),ylim=(0,None),xticks=[-180,0,180],xlabel='Relative angle (°)',ylabel='Time / 10° (%)')
    p=axes(f,143,80,35,25)
    for i,v in enumerate(drift):
        p.scatter(i+np.linspace(-.19,.19,len(v)),v,s=7.5,color=NAVY,alpha=.66,lw=0)
        p.hlines(np.median(v),i-.29,i+.29,color=INK,lw=.94)
    p.set(ylim=(-6,186),yticks=[0,60,120,180],ylabel='|Peak shift| (°)')
    p.set_xticks(range(len(names)),labels=names,fontsize=5.4)
    label(a,160,113,'Line, within-fly median',5.5,GREY)
    stroke(a,2,118,181,118,LIGHT)
    import paper_groups,sys
    paper_groups.add_s4(sys.modules[__name__],f,a,LIVE/'data')
    stroke(a,2,203,181,203,LIGHT)
    label(a,2,206,'DUAL LIGHT BARS   /   POSTURE PILOT',6.45,TEAL,'left',True)
    label(a,181,206,'27° bars   ·   separate historical cohort',5.7,GREY,'right')
    panel(a,2,211,'k','Paired walking trials')
    panel(a,73,211,'l','Axis preference')
    panel(a,131,211,'m','Walking R₂')
    rows=posture_data()
    for edge,field in zip((67,126,180),('n_trials','n_walking_R2','n_walking_pairs')):
        values=[int(r[field]) for r in rows]
        sample_tag(a,edge,211,sum(v>0 for v in values),sum(values))
    p=axes(f,12,216,45,18)
    col=[NAVY]*3+[CORAL]*2;names=[r['sample'] for r in rows]
    n=[int(r['n_trials']) for r in rows];v=[int(r['n_walking_pairs']) for r in rows]
    p.barh(range(5),n,fc=PALE,height=.63)
    p.barh(range(5),v,color=col,height=.63)
    p.set_yticks(range(5),labels=names,fontsize=5.0);p.set(ylim=(4.55,-.55),xlim=(0,41),xticks=[0,10,20,30])
    for i,(k,m) in enumerate(zip(v,n)):p.text(m+.7,i,f'{k}/{m}',va='center',fontsize=5.1)
    p=axes(f,84,216,35,18)
    p.axhline(0,color=GREY,lw=.6)
    for j,(posture,tone) in enumerate([('upright',NAVY),('inverted',CORAL)]):
        y=[float(r['axis_excess_walking_pp']) for r in rows if r['posture']==posture]
        p.scatter(j+np.linspace(-.13,.13,len(y)),y,c=tone,s=12,lw=.3,edgecolors='white',zorder=4)
        p.hlines(np.mean(y),j-.23,j+.23,color=INK,lw=.93,zorder=5)
    p.set_xticks([0,1],labels=['Upright','Inverted'],fontsize=5.4)
    p.set(xlim=(-.38,1.38),ylabel='Excess (pp)',ylim=(-20,27),yticks=[-20,0,20])
    bracket(p,0,1,stats['posture'][1],.825)
    p=axes(f,141,216,34,18)
    for i,r in enumerate(rows):
        if r['paired_R2_on_walking']:
            p.plot([0,1],[float(r['paired_R2_'+k+'_walking']) for k in ['on','off']],color=col[i],lw=.8,marker='o' if i<3 else '^',ms=2.6)
    p.set(ylim=(0,1.03),xlim=(-.2,1.2),yticks=[0,.5,1]);p.set_xticks([0,1],labels=['ON','OFF'])
    bracket(p,0,1,stats['posture'][3],.84)
    for j,(t,c) in enumerate([('Upright',NAVY),('Inverted',CORAL)]):
        x=59.2; y=221+j*6
        disc(a,x,y,.9,c);label(a,x+1.8,y,t,5.2,c,'left')
    return f

def supplements(stage,motor,audit,stats):
    global LIVE
    LIVE=stage
    td=get_timing()
    s=timing_stats(td)
    m=motor['summary']['primary']
    pair=m['n_bidirectional_trials']
    groups=td['sessions']
    first_long=sum(r['start']>1000 for rows in groups.values() for r in rows)
    assert s['N']+s['trials']+s['unmodified']==s['matched']
    assert m['n_flies']==len(audit['flies']) and m['n_trials']==3*len(audit['flies'])
    from history_timing import history,recent
    hist=history()
    sets=groups_for(audit)
    recent_times=recent()
    by=timing_by_assay(qc_sets(audit),recent_times)
    med=[float(np.median(t[:,0])) for t in by]
    p95=[float(np.median(t[:,1])) for t in by]
    clean={'flies':[r for r in audit['flies'] if audit['qc'][r['sample']]['keep']]}
    sets=groups_for(clean)
    bright=sum(r['consistent_trials'] for r in sets[1])
    light_n=sum(r['n_trials'] for r in sets[1])
    import paper_groups
    dark=[g['matrix'] for g in paper_groups.summary(stage/'data')]
    step=[v[:,-3:].mean(1)-v[:,:3].mean(1) for v in dark]
    plates=[
      ('行走與轉向｜哪些紀錄可納入？',lambda:at_height(178,apparatus,motor,audit),
       '原四組 33 隻中保留 <strong>31 隻</strong>。全暗時反覆同側繞圈的 G03、H03、H05、J02 列為複查，沒有個體達到持續單側旋轉剔除門檻。',
       'a–c 由上往下對齊同一隻的刺激期行走比例、全暗淨轉圈數與偏側比例。d–f 各取前三個全暗窗，每隻一點。橘色表示保留但需複查。'),
      ('訊號流程｜球面轉動怎麼更新 LED？',architecture,
       '單條依<strong>果蠅轉向</strong>更新，光柵依<strong>排程時間</strong>更新。兩路都只傳送有變化的欄位，逐欄確認回覆。',
       '沿 T1 至 T6 看同一筆更新。左側綠線是果蠅看到刺激後轉球，右側藍線是控制器回覆後的畫面紀錄。a 連續影格取五區光流，b 分離平移與轉向，c 比對新舊圖案，d 送出改變的欄位。範例中暗條右移一欄，點亮第 18 欄、熄滅第 26 欄，收到兩個 K 後才更新記憶中的畫面。影格來自實拍，向量與指令為示意，欄號從 0 起算。'),
      ('系統延遲｜影像取回後多久收到回覆？',lambda:at_height(214,timing_page,td,by,hist,stats),
       f'取像完成到主機收到回覆，光柵中位數 <strong>{med[0]:.2f} ms</strong>，亮條與兩種暗條 {min(med[1:]):.2f}–{max(med[1:]):.2f} ms。此區間不含 LED 實際發光延遲。',
       'a–b 按 S2 的 T1 到 T6 計算原四組 274 個 trial 的後續更新，先取各 trial 的中位數與第 95 百分位，再按果蠅彙整。d–f 拆解 130 個閉迴路單條 trial，d 的檢定先取每隻的中位數。c、g–i 為歷史測試，各自計算。'),
      ('視覺反應｜方向與偏好在不同 trial 間是否一致？',lambda:outcomes(clean,stats),
       f'光柵左右都跟隨的有 <strong>5/8 隻</strong>。亮條有 <strong>{bright}/{light_n} 次</strong>在 ON 時全時段 R₁ 較高。暗條末三次較前三次目標區佔時差增加的個體，按 Fixation、Anti-fixation 排列，固定起始為 {sum(step[0]>0)}/4、{sum(step[1]>0)}/4 隻，隨機起始為 {sum(step[2]>0)}/4、{sum(step[3]>0)}/4 隻。',
       'a 左邊按速度分箱，右邊細線連接同一隻在光柵左、右移動時的平均轉速，粗線為群體平均。b 按靜止及移動方向分列，c 為逐隻相關與 R²。d 逐次計算全時段 R₁ 差值，包含停步。e 將各窗峰位對齊，f 顯示對齊前的峰位差。g–j 各組按各自目標區扣除同起點打亂，粗線為組平均。k–m 為歷史雙亮條，l 的短線為各姿態平均。僅 2 隻正立及 1 隻倒立能配對行走 R₂。')
    ]
    html=[]
    with PdfPages(stage/'supplementary.pdf',metadata={'Title':'Spherical treadmill behavior | Supplementary Figures S1–S4','CreationDate':None,'ModDate':None}) as pdf:
        for i,(title,draw,result,method) in enumerate(plates,1):
            fig=draw()
            image_height=round(254*fig.get_figheight())
            pdf.savefig(fig,dpi=300)
            buf=BytesIO()
            # Preserve lettering across platforms without requiring DejaVu on the reader's computer.
            with mpl.rc_context({'svg.fonttype':'path'}):
                fig.savefig(buf,format='svg',dpi=260,metadata={'Date':None})
            u=base64.b64encode(buf.getvalue()).decode('ascii')
            plt.close(fig)
            name=f'Supplementary Fig. S{i} · {title}'
            html.append(f'<figure class="read-figure paper-whole" id="supp-s{i}"><h5>{name}</h5>'
                        f'<a href="supplementary.pdf#page={i}" title="開啟補充圖 S{i} 的 PDF"><img src="data:image/svg+xml;base64,{u}" width="1830" height="{image_height}" loading="lazy" alt="{name}"></a>'
                        f'<figcaption><p class="read-result"><b>結論</b>{result}</p><p class="read-method"><b>做法</b>{method}</p></figcaption></figure>')
    table=['光柵','亮條','固定 Fixation','固定 Anti-fixation','隨機 Fixation','隨機 Anti-fixation','另列的未分組品質紀錄']
    times='、'.join(f'{k} {v:.2f} / {t:.2f}' for k,v,t in zip(table,med,p95))
    notes=[
         '## [補充圖 S1–S5](supplementary.pdf)','',
         '### [S1 行走與轉向](index.html#supp-s1)','',
         f'完整 {m["n_flies"]} 隻各取前三個 trial 的末段全暗 20 秒，至少追蹤 18 秒。先對每隻平均，不行走的 trial 保留在行走比例中，走速僅含有行走的 trial。群體行走比例中位數 {m["walk_pct"]["median"]:.2f}%，前進速度 {m["walk_speed_mm_s"]["median"]:.2f} mm/s。{m["any_bidirectional_n"]}/{m["n_flies"]} 隻至少一個時段有雙向轉動，{m["all_bidirectional_n"]} 隻三次都有。這些觀察支持能行走與雙向轉動，無法單憑此結果判定與自由行走等效。','',
         '### [S2a–b 球面追蹤](index.html#supp-s2)','',
         'a 取 12/01 test00 trial06 前五幀，放大其中一個 120 × 120 px 計算窗。五個 40 × 40 px 取樣框以球心 (189, 198) 為基準，中心間距 70 px。b 上下與左右各扣除中心平移，兩組都呈反向才計算角度。圖中 T、B 指上、下區水平分量，R、L 指右、左區垂直分量。顯示器共 15 板、120 欄、32 列。12/15 至 12/17 的 README 記錄球徑為 8 mm、影像直徑為 286.5 px。速度沿用原始追蹤資料的尺度。CAD 顯示的 7 mm 球徑仍需比對實物。','',
         '### [S2 控制流程](index.html#supp-s2)','',
         '對照 one-d code final v2 裡的 execution.py、serrver_closed_loop.py 與 client_sti_arduino_wall.py。追蹤端以 10 幀平均取得轉向，顯示端在 COM6 用 115200 baud 傳送變動欄。每欄含板號、暫存器與四組 3 位數十進位資料，最後換行。韌體流程取自 arduino_all_board.ino，未另外讀回板上程式。','',
         f'12/15–18 共 {len(td["sessions"])} 組單條閉迴路實驗的 README 記載相同的擷取版本 SHA-256 `{td["sha"]}`。'
         + (f'本機現有六個 Python 檔的合併 SHA-256 為 `{td["local_sha"]}`，與實驗時不同。控制流程依目前程式供參考，延遲依各次原始時間戳重算。' if td["sha"]!=td["local_sha"] else '本機六個 Python 檔的合併雜湊與實驗紀錄一致。'),'',
         '### [S3 更新延遲](index.html#supp-s3)','',
         f'從 {s["total"]:,} 列時間記錄中對到 {s["matched"]:,} 列同幀資料，排除 {s["unmodified"]:,} 列無回覆計時的記錄。僅保留傳輸和回覆時間為正且 T1 到 T6 順序正確者。每個 trial 首次符合條件的傳輸獨立計算，{first_long}/{s["trials"]} 次超過 1 秒，首次回覆中位數為 {s["first"]:.1f} ms。','',
         f'後續 {s["N"]:,} 次更新的 trial 中位數再取中位數為 {s["med"]:.2f} ms，trial 內第 95 百分位的中位數為 {s["q95"]:.2f} ms。{s["slow"]} 個 trial 曾超過 100 ms，全體最大值為 {s["peak"]:.1f} ms。f 為各階段分別取中位數，不能直接相加。等待回覆包括主機排程與讀取。T1 為取像完成，T6 為主機收到當次暗條指令所需的 K，未涵蓋曝光、運動估計濾波的時間偏移與實際發光。','',
         f'S3a–b 讀取原四組 33 個 test 的 274 組計時紀錄。每個 trial 僅保留已配對、時間順序正確且 TX 與 ACK 皆耗時大於零的更新。略過第一筆後，依序對 trial、test 與組別取中位數。各組的中位數與第 95 百分位數（ms）依序為 {times}。光柵和亮條、四個暗條組的比較各做兩種時間指標，共十項雙尾置換檢定使用 Holm 校正。光柵以排程驅動，這段時間無法代表感覺運動反應時間。','',
        '5 月獨立測試沿用先前已核對的 arena latency 20260524.xlsx 與 arena latency.prism 記錄。歷史延遲數據使用 12/17 版已驗證的 analysis/historical_timing.json。Before 與 After 各 3 筆，平均為 46.68 與 19.85 ms，紀錄未說明量測端點、配對關係與改動項目，未與本期時間戳合併。'
    ]
    notes.extend(['','### [S3c、g–i 歷史延遲](index.html#supp-s3)','',
        '5/24 試算表共七欄，每欄三次，依原順序平均值為 '+ '、'.join(f'{v:.2f}' for v in np.mean(hist['bench'],0))+' ms。只有 A 與 F 對得上 Prism 的 Before 與 After，未將其他欄賦予硬體名稱。5/28–7/08 有 43 個單條計時檔，正傳輸、正回覆的後續更新，各 trial 中位數再取中位數為 19.61 ms。','',
        '9/20–11/03 依 AI Outputs/20261104_verified/tables/latency_files.csv 的 18 場名單先前讀取的 200 個檔，核對每檔影格數、中位數與 P90。739,052 筆同幀紀錄的 T0 觸發至 T6 中位數 7.27 ms，P90 21.35 ms，完成間隔中位數 15.58 ms。D4 的第 4 和 7 次 P90 分別為 153.02、162.27 ms，均保留。','',
        '舊報告 12 場 trial05 的 43,347 筆為上述子集，中位 7.86 ms、P90 21.78 ms。9/21 test01 trial01 觸發至 T6 為 10.09 ms，取像完成至 bar 回覆欄為 7.07 ms，完成間隔 15.56 ms。這兩項舊分析均含無更新影格。','',
        '11/04 test00 依 timing_audit 核對原檔 SHA-256，5–62 秒內 36,432 列同幀資料有 2,431 列回覆等待超過 1 μs。取像完成至 T6 的中位數 19.27 ms、P95 24.75 ms。先前 handoff 記載另以相機實測約 10–30 ms，未找到可逐次核對的原始對應表，未當作分布或誤差棒。','',
        '### S4 各刺激的視覺反應','',
        '- [S4a–c 光柵](index.html#supp-s4) 整合前期與 12/17 光柵資料共 576 個移動段與 cohort-grid-data.js 的逐幀方向矩陣。單隻、各刺激條件各自按列正規化，再跨果蠅等權平均。未扣除靜止基線。','',
        '- [S4d–f 亮條](index.html#supp-s4) 7 隻各 10 次均納入 d–f。d 取 ON 末 20 秒與 OFF 首 20 秒的全時段 R₁ 差，包含停步。峰位取各窗全時段佔時最高的 10° 區間。e 各窗先移峰、個體內平均、再等權平均。f 使用移峰前的最短圓周角差。','',
        '- [S4g–j 暗條](index.html#supp-s4) 固定與隨機起始分別依 Fixation、Anti-fixation 作圖。各組 4 隻，每隻比較末三次與前三次相對於同起始角打亂對照的差值。每期 12 次，粗線為各隻等權平均。','',
        '- [S4k–m 正立與倒立](index.html#supp-s4) 沿用 fig1_inverted.csv 的 27° 雙亮條。B2–B4 正立 30 個 trial，I1–I2 倒立 40 個 trial。每窗追蹤至少 18 秒，行走分析每窗至少行走 3 秒。各有 18、17 個可配對行走 trial。B1 為 18° 未納入，I2 有室燈。兩組未設定每隻成功標準。'])
    return ''.join(html),'\n'.join(notes)


