"""Rebuild the compact paired AP plot using the original 0.5 s smoothing and fly-level weights."""
from pathlib import Path
from plots2 import np,slabs,style,curve,avg,pair,synchronize,save,off
def draw_ap(file):
    ds=pair('light')
    fig,ax=slabs(1,2,2.92)
    for l,label in enumerate(['平移','轉向']):
        for i,d in enumerate(ds):
            a=ax[0][i][l]
            style(a,'實驗開始後時間（s）',['平移速率（mm/s）','角速率（°/s）'][l],label)
            curve(a,np.arange(80)+.5,avg(d['prof'][:,:,:,2+l],1),d['color'])
            a.axvspan(60,80,color=off,alpha=.1)
            a.set_xlim(0,80)
            a.set_ylim(bottom=0)
        synchronize([line[l]for line in ax[0]])
    save(fig,file)
if __name__=='__main__':
    draw_ap(Path(__file__).parent/'pics'/'light_ap_smooth.png')
