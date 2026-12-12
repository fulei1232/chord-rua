"""Rebuild the two paper figures from the summary, without a pandas dependency."""
import csv,os
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

mpl.rcParams.update({'font.family':'sans-serif','font.sans-serif':['DejaVu Sans','Liberation Sans'],'font.size':8,'axes.labelsize':8,
    'xtick.labelsize':7.5,'ytick.labelsize':7.5,'legend.fontsize':7.5,
    'axes.linewidth':.6,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none',
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'savefig.dpi':600,'text.color':'#193349','axes.labelcolor':'#193349','axes.edgecolor':'#8495a1',
    'xtick.color':'#465e70','ytick.color':'#193349','axes.unicode_minus':False})
teal='#007b73'; navy='#25466b'; amber='#bb531a'
out=Path('paper/figures');out.mkdir(exist_ok=True)
with open('results/summary.csv') as f:
    metrics={(d['suite'],d['method']):d for d in csv.DictReader(f)}
def finish(fig,name):
    fig.canvas.draw()
    if os.environ.get('AUDIT_DIR'):
        from audit_panel_alignment import require_matplotlib_panel_alignment
        require_matplotlib_panel_alignment(fig,json_out=Path(os.environ['AUDIT_DIR'])/(name+'.alignment.json'))
    fig.savefig(out/f"{name}.pdf",facecolor="white")
    fig.savefig(out/f"{name}.svg",facecolor="white")
    fig.savefig(out/f"{name}.png",dpi=600,facecolor="white")
    plt.close(fig)
def comparison():
    fig,ax=plt.subplots(figsize=(6.4,2.53))
    fig.subplots_adjust(left=.242,bottom=.218,right=.97,top=.84)
    names=['sparse','focus','spreadmap','spread','spreadentropy','astra']
    labels=['Fixed sparse code','Focus','Spread, all pairs','Spread, goal pairs','Spread, entropy','Astra program']
    for i,name in enumerate(names):
        d=metrics['followup',name]
        v,m,lo,hi=[float(d[k])*100 for k in ('success','mapping','lo','hi')]
        ax.plot([m,v],[i,i],color='#c1cdd4',lw=1.6,zorder=1)
        ax.plot(m,i,'s',color=navy,markersize=4.6,label='Full wiring correct' if i==0 else None)
        ax.errorbar(v,i,xerr=[[v-lo],[hi-v]],color=teal,fmt='o',markersize=4.6,
                    elinewidth=1.05,capsize=2,label='Task success (95% CI)' if i==0 else None)
    ax.set(xlim=(50,90),ylim=(-.6,5.6),yticks=range(6),yticklabels=labels,xlabel='Share of trials')
    ax.set_xticks(range(50,91,5))
    ax.xaxis.set_major_formatter(PercentFormatter(100,0))
    ax.tick_params(axis='y',length=0,pad=8)
    ax.grid(axis='x',color='#e4eaed',lw=.6)
    ax.set_axisbelow(True)
    ax.legend(loc='lower left',bbox_to_anchor=(-.02,1.025),ncol=2,frameon=False,handletextpad=.3)
    finish(fig,'wiring')
def mechanical():
    fig,ax=plt.subplots(figsize=(6.4,2.43))
    fig.subplots_adjust(left=.245,bottom=.23,right=.97,top=.845)
    from analyze import wilson
    labs=[]
    for i,(suite,control) in enumerate((s,c) for s in ['severe','shift'] for c in ['-raw','-tuned','']):
        name='active'+control
        d=metrics[suite,name]
        y=i+.5*(i>=3)
        labs.append(('4.0×' if i<3 else '3.5×')+'   '+{'-raw':'Nominal','-tuned':'Retuned','':'Guarded'}[control])
        for k,col,marker,label in [('early',amber,'s','Premature activation'),('success',teal,'o','Task success')]:
            v=100*float(d[k]);n=int(d['n'])
            lo,hi=[x*100 for x in wilson(round(v*n/100),n)]
            ax.errorbar(v,y,xerr=[[v-lo],[hi-v]],fmt=marker,markersize=4.5,elinewidth=1.05,
                        capsize=2,color=col,label=label if i==0 else None)
    ax.axhline(2.75,lw=.7,c='#c1cdd4')
    ax.set(xlim=(-1,101),ylim=(-.6,6.1),yticks=[0,1,2,3.5,4.5,5.5],yticklabels=labs,
           xlabel='Share of trials (95% CI)')
    ax.set_xticks(range(0,101,10))
    ax.xaxis.set_major_formatter(PercentFormatter(100,0))
    ax.tick_params(axis='y',length=0,pad=8)
    ax.grid(axis='x',color='#e4eaed',lw=.6);ax.set_axisbelow(True)
    ax.legend(loc='lower left',bbox_to_anchor=(-.02,1.025),ncol=2,frameon=False,handletextpad=.4)
    finish(fig,'guard')
if __name__=='__main__': comparison();mechanical()
