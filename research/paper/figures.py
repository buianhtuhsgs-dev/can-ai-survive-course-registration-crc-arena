"""Rebuild all three vector figures with matplotlib 3.10.8. Run from anywhere."""
from pathlib import Path
import json, csv
from collections import defaultdict,Counter
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
def read(p): return json.loads((BASE/p).read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'pdf.fonttype':42,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.labelcolor':'#193644','text.color':'#193644',
                     'xtick.color':'#193644','ytick.color':'#193644','axes.edgecolor':'#61747b',
                     'lines.linewidth':1.7})
teal='#006961'
red='#a54326'
gray='#566975'
navy='#162d41'
def save(fig,name):
    fig.savefig(HERE/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None,'Title':name})
    plt.close(fig)
def trial():
    a=read('crc-pilot/trial/scores.json')['entrants']
    b=read('crc-review-extra/support_summary.json')['entrants']
    fig,(left,right)=plt.subplots(1,2,figsize=(6.45,2.66))
    fig.subplots_adjust(bottom=.26,left=.095,right=.97,top=.84,wspace=.37)
    for ix,(ax,data,title) in enumerate([(left,a,'A    Two conditional comparisons'),(right,b,'B    Changing the population mix')]):
        ax.yaxis.grid(True,c='#dce4e7',lw=.65)
        ax.set_axisbelow(True)
        ax.set_title(title,loc='left',weight='bold',fontsize=9.1,pad=10)
        ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    left.set_ylabel('All nine courses held')
    for k,col,mark in [('early',teal,'o'),('late',red,'s')]:
        v=[a[k]['by_population'][t]['complete'] for t in ['L','E']]
        left.plot([0,1],v,c=col,marker=mark,ms=6)
        for x,y in enumerate(v):
            left.text(x,y+(.032 if y>.52 else -.046),str(round(y*192))+'/192',ha='center',fontsize=8)
    left.set_ylim(.255,.737)
    left.set_xlim(-.22,1.22)
    left.set_xticks([0,1],['L crowd','E crowd'])
    left.set_yticks([.3,.4,.5,.6,.7])
    left.legend(['Early','Late'],loc='lower center',bbox_to_anchor=(.5,-.45),frameon=False,ncol=2,handlelength=1.6)
    for data,col,sty,d in [(a,navy,'-',.053),(b,red,'--',-.066)]:
        v=[data['early']['by_population'][t]['complete']-data['late']['by_population'][t]['complete'] for t in ['L','E']]
        right.plot([0,1],v,c=col,ls=sty)
        h=-v[0]/(v[1]-v[0])
        right.scatter([h],[0],color=col,zorder=3,s=14)
        x=.25 if data==a else .76
        right.annotate(f'{100*h:.2f}%',xy=(h,0),xytext=(x,d),ha='center',fontsize=8,color=col,arrowprops=dict(arrowstyle='-',color=col,lw=.7))
    right.set_xlim(0,1)
    right.set_ylim(-.27,.27)
    right.set_yticks([-.2,-.1,0,.1,.2])
    right.axhline(0,color=gray,lw=.7,zorder=1)
    right.set_xticks([0,.25,.5,.75,1])
    right.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    right.set_ylabel('Early minus Late')
    right.set_xlabel('Weight on E crowd',labelpad=2)
    right.legend(handles=[Line2D([0],[0],color=navy,label='Planner'),Line2D([0],[0],color=red,ls='--',label='Support')],loc='lower center',bbox_to_anchor=(.5,-.45),frameon=False,ncol=2,handlelength=1.6)
    save(fig,'crowds')
def profiles():
    rows=list(csv.DictReader((BASE/'crc-review-extra/profiles.csv').open()))
    fig,(ax,bx)=plt.subplots(1,2,figsize=(6.43,2.92),gridspec_kw={'width_ratios':[1.1,1]})
    fig.subplots_adjust(bottom=.24,left=.114,right=.967,top=.83,wspace=.37)
    a=[r for r in rows if r['direct_rival']=='planner' and r['profile']!='pooled']
    ax.set_title('A    Six server profiles',loc='left',fontsize=9.2,weight='bold',pad=12)
    ax.axvline(0,color=navy,lw=.9)
    for j,r in enumerate(a):
        pts=[100*int(r[x+'_gap'])/32 for x in 'LE']
        ax.plot(pts,[j,j],color='#9eaaae',lw=1.2)
        for x,y,m,c in [(pts[0],j+.055,'s',red),(pts[1],j-.055,'o',teal)]:
            ax.plot(x,y,marker=m,markersize=5,color=c,markeredgecolor='white',mew=.45)
    ax.set_yticks(range(len(a)),[r['profile'].capitalize() for r in a])
    ax.set_xlim(-55,72)
    ax.set_xticks([-50,-25,0,25,50])
    ax.set_ylim(5.5,-.6)
    ax.set_xlabel('Early minus Late (percentage points)')
    ax.xaxis.grid(True,color='#d6dfe1',ls=':',lw=.55)
    ax.legend(handles=[Line2D([0],[0],ls='',marker='s',ms=5,color=red,label='L crowd'),Line2D([0],[0],ls='',marker='o',ms=5,color=teal,label='E crowd')],frameon=False,ncol=2,loc='lower center',bbox_to_anchor=(.42,-.42),handlelength=.7)
    rows=read('crc-transfer/partitions.json')['difference_counts_by_block_out_of_12']
    hist=Counter((i[0],i[1]) for i in rows.values())
    bx.set_title('B    All 56 three-course blocks',loc='left',fontsize=9.2,weight='bold',pad=12)
    bx.axhline(0,c=gray,lw=.7)
    bx.axvline(0,c=gray,lw=.7)
    bx.set_xlabel('Gap in E (count per 12)')
    bx.set_ylabel('Gap in L (count per 12)')
    bx.set_xlim(min(x[0] for x in hist)-1,max(x[0] for x in hist)+1)
    bx.set_ylim(min(x[1] for x in hist)-1,max(x[1] for x in hist)+1)
    for (x,y),n in hist.items():
        bx.scatter(x,y,s=25*n,c=teal if x>0 and y<0 else gray,alpha=.9,edgecolor='none')
    bx.text(.5,-.35,'Point area counts coincident blocks',fontsize=7.6,transform=bx.transAxes,ha='center',color=gray)
    save(fig,'profiles')
def check():
    d=read('crc-pilot/witness.json')
    fig,ax=plt.subplots(figsize=(6.4,2.51))
    fig.subplots_adjust(top=.99,bottom=.01,left=.01,right=.99)
    ax.set_xlim(0,100)
    ax.set_ylim(0,100)
    ax.axis('off')
    for x,heading in [(1,'Crowd'),(14,'Policy'),(28,'First five successful writes'),(65,'Write 6'),(86,'Final')]:
        ax.text(x,92,heading,weight='bold',fontsize=8.3)
    for j,r in enumerate(d['runs']):
        y=78-18*j
        ax.text(4,y,r['crowd'][0].upper(),va='center')
        ax.text(14,y,r['policy'].capitalize(),va='center')
        for i,c in enumerate(r['first_six']):
            x=28+i*7.25 if i<5 else 64.8
            w=6.75 if i<5 else 17.5
            failed=c['outcome']=='full'
            txt=c['course'] if i<5 else c['course']+('  full' if failed else '  held')
            ax.add_patch(FancyBboxPatch((x,y-5.3),w,10.6,boxstyle='round,pad=0.04,rounding_size=.9',facecolor=('#f6e6dc' if failed else ('#d8eee8' if i==5 else '#e9eff0')),edgecolor='none'))
            ax.text(x+w/2,y,txt,va='center',ha='center',fontsize=7.3,color=(red if failed else (teal if i==5 else navy)),weight='bold' if i==5 else 'normal')
        ax.text(86,y,str(9-len(r['missing']))+' of 9',color=teal if r['complete'] else red,va='center',weight='bold')
    ax.text(1,9,'Time (ms)',fontsize=8.2,color=gray)
    for j,c in enumerate(d['runs'][0]['first_six']):
        x=28+j*7.25+3.375 if j<5 else 73.55
        ax.text(x,9,str(c['ms']),ha='center',color=gray,fontsize=7.4)
    for y in (88,51,15):ax.plot([0,98],[y,y],color='#bccbcd',lw=.8)
    save(fig,'witness')
if __name__=='__main__':trial();profiles();check()
