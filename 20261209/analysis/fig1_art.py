"""Render the weekly manuscript Figure 1. All geometry and data are in the two panel modules."""
from pathlib import Path
import argparse
import json
from collections import Counter
import numpy as np
from PIL import Image
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Ellipse, Rectangle
from plate_holder import draw_holder
from plate_data import draw_behavior, INDIVIDUAL, RUST

WIDTH, HEIGHT = 183, 202
INK = '#222827'
TEAL = '#176a66'
GREY = '#606765'
MM = 1 / 25.4
BASE = Path(__file__).resolve().parent

def rect(x,y,w,h):
    """Millimetres from top left to Matplotlib figure coordinates."""
    return x/WIDTH, (HEIGHT-y-h)/HEIGHT, w/WIDTH, h/HEIGHT

def txt(f,x,y,s,size=6,**kwargs):
    return f.text(x/WIDTH,1-y/HEIGHT,s,fontsize=size,ha=kwargs.pop('ha','left'),
                  va=kwargs.pop('va','center'),color=kwargs.pop('color',INK),**kwargs)

def label(f,x,y,letter):
    txt(f,x,y,letter,8.9,va='top',fontweight='bold',color='black')

def local(f,x,y,w,h):
    a=f.add_axes(rect(x,y,w,h))
    a.set(xlim=(0,w),ylim=(h,0))
    a.axis('off')
    return a

def camera_arena(f,photo):
    x,y,w,h=107.0,7.6,31.0,23.25
    ax=f.add_axes(rect(x,y,w,h))
    ax.imshow(np.asarray(Image.open(photo).convert('L')),cmap='gray',vmin=0,vmax=255,interpolation='antialiased')
    ax.set_axis_off()
    # Native frame 640 x 480. Mark the thorax; the full camera frame is retained.
    ax.annotate('Fly',(331,273),(77,87),color='white',fontsize=5.3,
                arrowprops=dict(arrowstyle='-',lw=.55,color='white',shrinkA=1,shrinkB=0))
    txt(f,x+w/2,33.1,'Camera view',5.7,ha='center')
    a=local(f,143,4.8,36.0,29.1)
    cx,cy,r=17.2,14.6,11.6
    for angle in range(-135,135,18):
        t=np.radians(np.linspace(angle+.65,angle+17.35,7))
        xx=np.r_[cx+r*np.sin(t),cx+(r-.85)*np.sin(t[::-1])]
        yy=np.r_[cy-r*np.cos(t),cy-(r-.85)*np.cos(t[::-1])]
        a.fill(xx,yy,color='#657774',linewidth=0)
    a.add_patch(Ellipse((cx,cy+.48),1.23,2.70,facecolor=INK,lw=0))
    a.add_patch(Ellipse((cx,cy-.92),1.35,1.08,facecolor=INK,lw=0))
    for sign in (-1,1):
        for z in (-.51,0,.55):
            a.plot([cx+sign*.43,cx+sign*1.25,cx+sign*1.72],
                   [cy+z,cy+z-.35,cy+z+.12],c=INK,lw=.42)
    a.annotate('',xy=(cx,cy-6.6),xytext=(cx,cy-2.3),arrowprops=dict(arrowstyle='-|>',lw=.64,color=INK,mutation_scale=6))
    a.text(cx,cy-8.0,'0°',ha='center',fontsize=5.4)
    a.text(cx,cy+9.5,'Rear gap',ha='center',fontsize=5.4)
    txt(f,160.3,33.1,'270° LED arena',5.7,ha='center')

def stimuli(f):
    # Commands for the 120 physical columns, shown unwrapped; lit and unlit only.
    cols=np.arange(120)
    # In C04 trial 02 the displayed column index is 94: start = +78.3493 degrees.
    titles=('Moving grating','Light bar','Dark bar','Random-start dark bar')
    masks=(cols%16>=8,(cols>=56)&(cols<64),~((cols>=56)&(cols<64)),~((cols>=90)&(cols<98)))
    key=local(f,65,34.7,75,4)
    for x,color,name in [(0.2,'#d5ece0','LED on'),(17.5,'#23322f','LED off')]:
        key.add_patch(Rectangle((x,1.25),2.8,1.65,fc=color,ec='#60726c',lw=.4))
        key.text(x+3.7,2.1,name,va='center',fontsize=5.4,color=INK)
    key.add_patch(Polygon([(36,1.12),(35.2,2.75),(36.8,2.75)],color=INK,lw=0))
    key.text(38,2.05,'0° front',va='center',fontsize=5.4,color=INK)
    for j,(name,mask) in enumerate(zip(titles,masks)):
        x=10.0+j*43.4
        y,w,h=42.4,35.5,7.4
        txt(f,x+w/2,40.1,name,6.25,ha='center')
        a=local(f,x,y,w,h+7.2)
        a.set_ylim(h+7.2,-1.5)
        # Keep all four 120-column rectangles the same width and height.
        edges=np.r_[0,np.flatnonzero(mask[1:]!=mask[:-1])+1,120]
        for lo,hi in zip(edges[:-1],edges[1:]):
            color='#d5ece0' if mask[lo] else '#23322f'
            a.add_patch(Rectangle((w*lo/120,0),w*(hi-lo)/120,h,ec='none',fc=color))
        a.add_patch(Rectangle((0,0),w,h,fill=False,ec='#4e5654',lw=.54))
        a.add_patch(Polygon([(w/2,h+.25),(w/2-.64,h+1.65),(w/2+.64,h+1.65)],color=INK,lw=0))
        def bracket(first,last,base,tip):
            lo,hi=w*first/120,w*last/120
            a.plot([lo,lo,hi,hi],[tip,base,base,tip],lw=.52,color=INK)
        if j==0:
            bracket(16,32,h+1.6,h+.2)
            a.text(w*24/120,h+4.1,'36°',ha='center',va='center',fontsize=5.35)
            a.annotate('',xy=(w-1,h+2.3),xytext=(w*.51,h+2.3),
                       arrowprops=dict(arrowstyle='<->',color=INK,lw=.55,mutation_scale=5,shrinkA=0,shrinkB=0))
            a.text(w*.74,h+4.9,'6–36°/s',ha='center',va='center',fontsize=5.35)
        elif j<3:
            bracket(56,64,-.8,-.05)
            a.text(w/2,h+4.2,'0° start · 18° wide',ha='center',va='center',fontsize=5.35)
        else:
            bracket(20,100,h+2.2,h+.2)
            a.plot(w*94/120,h+.1,marker='v',ms=2.4,color=RUST,mew=0)
            a.text(w/2,h+4.9,'Range ±90° · start +78.3°',ha='center',va='center',fontsize=5.35)
    # Two narrow schematics; duration is encoded by labels, not the compressed graphic.
    for yy,caption,parts in [(58,'Grating × 3',[(14,'3 s dark',0),(29,'15 s still',1),(69,'(5 s still + 5 s drift) × 24',2),(27,'20 s dark',0)]),
                             (64,'Single bar × 10',[(14,'3 s dark',0),(98,'60 s closed loop',2),(27,'20 s dark',0)])]:
        txt(f,9,yy+1.8,caption,5.7)
        a=local(f,33.0,yy,139,3.8)
        start=0
        for size,name,shade in parts:
            color=('#edf0ee','#fff','#dae7e2')[shade]
            a.add_patch(Rectangle((start,.1),size,3.55,fc=color,ec='#78817e',lw=.38))
            a.text(start+size/2,1.94,name,fontsize=5.1,ha='center',va='center',color=INK)
            start+=size

def plotted_keys(f):
    """Small in-panel keys in millimetres, outside the data and tick labels."""
    a=local(f,0,0,WIDTH,HEIGHT)
    a.patch.set_visible(False)
    def key(x,y,name,shape,color=INK,fill=None,lw=.9):
        lo,hi=x,x+4.0
        mid=(lo+hi)/2
        if shape=='box':
            a.add_patch(Rectangle((lo,y-.72),hi-lo,1.44,fc=fill or color,ec='#899990',lw=.4))
        elif shape=='sem':
            a.plot([mid,mid],[y-1.02,y+1.02],c=color,lw=.7)
            a.hlines([y-1.02,y+1.02],mid-.85,mid+.85,color=color,lw=.6)
            a.plot(mid,y,'o',ms=2.1,c=color)
        elif shape in ('o','^'):
            a.plot(mid,y,marker=shape,mfc=fill or color,mec=color,mew=.65,ms=3.0)
        else:
            a.plot([lo,hi],[y,y],c=color,lw=lw,ls=':' if shape=='dotted' else '-',solid_capstyle='butt')
            if shape=='pair':
                a.plot([lo,hi],[y,y],'o',mfc=fill or color,mec=color,mew=.52,ms=2.4)
        a.text(hi+1.1,y,name,fontsize=5.1,va='center',ha='left',color=INK)

    # c, d. Shading, central tendency and actual direction of the OI scale.
    key(9,76.4,'Fly','o','#126e69','#a1bab0')
    key(25,76.4,'Median','line',lw=1.4)
    key(65,76.4,'Motion','box',fill='#dfebe6')
    key(83,76.4,'Fly','line',INDIVIDUAL,lw=.65)
    key(96,76.4,'Mean','line','#126e69',lw=1.15)
    key(112,76.4,'±1 SEM','sem','#126e69')
    key(135,76.4,'Lower OI','box',fill='#245797')
    key(159,76.4,'Higher OI','box',fill='#ad301e')
    # e. Activity is encoded by fill, including the colour-coded trial vectors.
    key(8,121.0,'Same fly (paired)','pair','#126e69')
    key(44,121.0,'≥30% walking','o','#126e69')
    key(77,121.0,'<30% walking','o','#859590','white')
    # f, g. Directly pair the angular window and probability reference with their symbols.
    for xx,yy in [(118,121.0),(9,165.0)]:
        key(xx,yy,'±30°','box',fill='#d7e9e3')
        key(xx+15,yy,'Uniform','dotted','#859590',lw=.7)
        key(xx+34,yy,'Fly','line',INDIVIDUAL,lw=.68)
        key(xx+47,yy,'Mean','line','#126e69',lw=1.2)
    key(80,165.0,'Same fly','pair','#126e69')
    key(120,165.0,'Upright','o',INK)
    key(141,165.0,'Inverted','^',RUST)
    key(164,165.0,'Same fly','line')

def render(out,photo,data_dir):
    mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':6.1,'text.color':INK,
                         'axes.labelcolor':INK,'axes.edgecolor':INK,'axes.linewidth':.55,
                         'xtick.color':INK,'ytick.color':INK,'xtick.major.width':.55,'ytick.major.width':.55,
                         'xtick.major.size':2.1,'ytick.major.size':2.1,'pdf.fonttype':42,'svg.fonttype':'none',
                         'axes.grid':False,'svg.hashsalt':'FE-manuscript-v1'})
    fig=plt.figure(figsize=(WIDTH*MM,HEIGHT*MM),facecolor='white')
    label(fig,2.3,2.0,'a')
    draw_holder(fig,rect(7.7,2.8,96,32.7))
    camera_arena(fig,photo)
    label(fig,2.3,37.0,'b')
    stimuli(fig)
    flies=json.loads((data_dir/'fig1_behavior.json').read_text('utf8'))['flies']
    motor=json.loads((data_dir/'fig1_motor.json').read_text('utf8'))['summary']['primary']
    count=Counter(f['condition'] for f in flies)
    headings=[('c',f'Locomotion in darkness · n = {motor["n_flies"]}',2,71),
              ('d',f'Grating-evoked turning · traces n = {count["grid"]}',57,71),
              ('e',f'Orientation to a single light bar · n = {count["light"]}',2,116),
              ('f',f'Dark bar · fixed start · n = {count["dark"]}',113,116),
              ('g',f'Dark bar · random initial bearing · n = {count["random"]}',2,160),
              ('h','Posture · 3 upright, 2 inverted',113,160)]
    for letter,title,x,y in headings:
        label(fig,x,y,letter)
        txt(fig,x+4.9,y+1.85,title,size=6.8,fontweight='bold')
    draw_behavior(fig,rect,data_dir)
    plotted_keys(fig)
    out.mkdir(parents=True,exist_ok=True)
    desc='Ball-holder CAD, display stimuli, locomotor and visual responses in Drosophila.'
    fig.savefig(out/'figure1.svg',dpi=400,metadata={'Title':'Locomotion and visual orientation','Description':desc,'Date':None})
    fig.savefig(out/'figure1.pdf',dpi=400,metadata={'Title':'Locomotion and visual orientation','Subject':desc,'CreationDate':None,'ModDate':None})
    plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=BASE.parent/'figures'/'paper')
    p.add_argument('--photo',type=Path,default=BASE.parent/'assets'/'fig1_camera_46.jpg')
    p.add_argument('--data-dir',type=Path,default=BASE.parent/'data')
    opts=p.parse_args()
    render(opts.out,opts.photo,opts.data_dir)
