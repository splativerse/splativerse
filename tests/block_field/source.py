"""Compare plan diameters at the same measured banks with and without profiles."""
import csv
import os
import tempfile

import numpy as np
from measure import HERE, SITES, save


def measurements():
    with (HERE/'cells.csv').open() as f:
        banks = {(r['site'], int(r['x']), int(r['z'])):float(r['bankRiseM'])
                 for r in csv.DictReader(f)}
    results = {(site,mode):{} for site in SITES for mode in ['relief','source']}
    with (HERE/'blocks.csv').open() as f:
        for row in csv.DictReader(f):
            group = results.get((row['site'], row['mode']))
            if group is None:
                continue
            bank = banks[row['site'], int(float(row['x'])/16), int(float(row['z'])/16)]
            # The source recipe scales circular-equivalent plan diameter.
            group[row['id']] = (bank, 1.2*float(row['scale']))
    table = []
    for site in SITES:
        prior, current = (results[site,m] for m in ['relief','source'])
        common = prior.keys() & current.keys()
        assert all(current[k][1]<=prior[k][1] for k in common)
        assert all(h>0 for h,d in current.values())
        print(site, 'shared', len(common), 'smaller', sum(current[k][1]<prior[k][1] for k in common))
        for mode, group in [('relief',prior),('source',current)]:
            for low, high in zip([0,.4,.8,1.2],[.4,.8,1.2,np.inf]):
                diameters = [d for h,d in group.values() if low<=h<high]
                median,p95 = np.percentile(diameters,[50,95]) if diameters else (None,None)
                table.append(dict(site=site,mode=mode,minimumRiseM=low,
                                  count=len(diameters),medianM=median,p95M=p95))
    save(HERE/'diameters.csv', table)
    return table


def plot(table):
    from matplotlib import pyplot as plt
    ink = '#172e38'
    fig,ax = plt.subplots(figsize=(9.4,4.8))
    fig.subplots_adjust(left=.09,bottom=.23,top=.74,right=.98)
    fig.text(.04,.89,'Small banks favour smaller blocks',fontsize=20,color=ink,weight='bold')
    fig.text(.04,.808,'190 / p12    •    640 × 640 nominal metres    •    95th percentile of plan diameter',fontsize=12,color=ink)
    for offset,mode,label,color in [(-.17,'relief','Edge heights only','#8f563c'),
                                    (.17,'source','Connected rise','#056771')]:
        rows = [r for r in table if r['site']=='Sterile' and r['mode']==mode]
        bars = ax.bar(np.arange(len(rows))+offset,[r['p95M'] for r in rows],width=.32,label=label,color=color)
        ax.bar_label(bars, fmt='%.2f', padding=4, fontsize=11, color=ink)
    ax.set(xticks=range(4),xticklabels=['Below 0.4 m','0.4 to <0.8 m','0.8 to <1.2 m','1.2 m or more'],
           yticks=[0,.5,1.,1.5],ylim=(0,1.84),ylabel='Diameter (m)')
    ax.spines[['top','right']].set_visible(False)
    fig.legend(loc='lower center',bbox_to_anchor=(.5,.005),ncol=2,frameon=False)
    ax.set_xlabel('Uninterrupted uphill rise from the cell centre',labelpad=9)
    fig.savefig(HERE/'bank-size.png',dpi=145)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=HERE) as cache:
        os.environ.update(MPLCONFIGDIR=cache,MPLBACKEND='Agg')
        plot(measurements())
