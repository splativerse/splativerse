"""Distance comparisons and a map drawn from the saved provider replies."""
import csv
import os
import tempfile
import numpy as np
from scipy.spatial import cKDTree
from measure import HERE, SITES, WIDTH, save


def pairs(xy):
    i,j=cKDTree(xy).query_pairs(32,output_type='ndarray').T
    return np.hypot(*(xy[i]-xy[j]).T),i,j


def report(blocks):
    rows=[]
    view={}
    for name in SITES:
        old,new = [[r for r in blocks if r['site']==name and r['mode']==m]
                   for m in ('original','relief')]
        novel=len({r['id'] for r in new}-{r['id'] for r in old})
        original,relief=[np.array([[r['x'],r['z']] for r in group],float) for group in (old,new)]
        if not 0 < len(new) <= len(old):
            raise ValueError(f'{name} needs a nonempty population no larger than the original for thinning')
        a,i,j=pairs(original)
        b,_,_=pairs(relief)
        rng=np.random.default_rng(145)
        keep=rng.permuted(np.tile(np.arange(len(old))<len(new),(1000,1)),axis=1)
        for radius in [4,8,16,32]:
            near=a<=radius
            trial=(keep[:,i[near]]&keep[:,j[near]]).sum(axis=1)
            if radius==8:
                typical=np.argmin(np.abs(trial-np.median(trial)))
            lo,hi=np.quantile(trial,[.025,.975],method='nearest')
            rows.append(dict(site=name,nominalM=radius,original=len(old),relief=len(new),
                             newIDs=novel,originalPairs=int(near.sum()),reliefPairs=int((b<=radius).sum()),
                             thinnedMean=round(float(trial.mean()),2),p025=int(lo),p975=int(hi)))
        if name=='Sterile':
            view.update(original=original,thinned=original[keep[typical]],relief=relief)
    save(HERE/'pairs.csv',rows)
    return view


def figure(view,table):
    from matplotlib import pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.collections import LineCollection
    ink='#172e38'
    rust='#954327'
    blue='#066b75'
    plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':ink,
                         'xtick.color':ink,'ytick.color':ink,'font.family':'DejaVu Sans'})
    cmap=LinearSegmentedColormap.from_list('relief',['#d2a184','#fcf6ed','#7ac6c1'])
    fig=plt.figure(figsize=(13,7.55),facecolor='white')
    fig.text(.038,.94,'Where do blocks collect?',fontsize=23,weight='bold')
    fig.text(.039,.892,'190 / p12    •    640 × 640 nominal metres    •    Each dot marks a block centre. Orange lines join pairs within 8 m.',fontsize=12)
    sterile=[r for r in table if r['site']=='Sterile']
    grid=np.array([r['offsetM'] for r in sterile],float).reshape(WIDTH,WIDTH)
    for k,(title,xy) in enumerate(zip(['Original placement','Random thinning · median pairs','Placement using relief'],view.values(),strict=True)):
        l=.04+.32*k
        ax=fig.add_axes([l,.302,.283,.484])
        im=ax.imshow(grid,extent=(0,640,640,0),vmin=-.35,vmax=.35,cmap=cmap,interpolation='nearest')
        i,j=cKDTree(xy).query_pairs(8,output_type='ndarray').T
        ax.add_collection(LineCollection(np.stack((xy[i],xy[j]),axis=1),colors='#c44112',lw=1.45,zorder=3))
        ax.scatter(*xy.T,s=2.5,c='#0e202b',edgecolors='none',zorder=4)
        ax.set(xticks=[],yticks=[])
        ax.set_title(title,loc='left',fontsize=13,weight='bold',pad=9)
        fig.text(l,.260,f'{len(xy):,} blocks   /   {len(i):,} close pairs',fontsize=12)
    bar=fig.colorbar(im,cax=fig.add_axes([.04,.154,.285,.024]),orientation='horizontal',ticks=[-.35,0,.35])
    bar.ax.set_xticklabels(['−0.35 m','0','+0.35 m'])
    bar.ax.tick_params(length=0,pad=5)
    fig.text(.04,.199,'Mean edge height minus centre',weight='bold',fontsize=11)
    fig.text(.04,.066,'Crest',color=rust,fontsize=11,weight='bold')
    fig.text(.325,.066,'Hollow',color=blue,fontsize=11,weight='bold',ha='right')
    row=next(r for r in csv.DictReader((HERE/'pairs.csv').open()) if r['site']=='Sterile' and r['nominalM']=='8')
    fig.text(.362,.16,f"{row['reliefPairs']} close pairs at the same block count",fontsize=16,weight='bold')
    fig.text(.362,.107,"Across 1,000 random subsets of the original blocks, the middle 95% had",fontsize=11.5)
    fig.text(.362,.066,f"{row['p025']}–{row['p975']} close pairs. The mean was {float(row['thinnedMean']):.1f}.",fontsize=11.5)
    fig.savefig(HERE/'population.png',dpi=155)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=HERE) as cache:
        os.environ.update(MPLCONFIGDIR=cache,MPLBACKEND='Agg')
        with (HERE/'blocks.csv').open() as stream:
            view=report(list(csv.DictReader(stream)))
        with (HERE/'cells.csv').open() as stream:
            figure(view,list(csv.DictReader(stream)))
