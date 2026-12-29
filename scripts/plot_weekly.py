"""Replot the year-block intervals."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

results=json.loads(Path('results/weekly.json').read_text())
fig, ax=plt.subplots(figsize=(7,3),layout='constrained')
for i,lead in enumerate(['29','22']):
    row=results[lead]
    x=row['calibrated']-row['climatology']
    lo,hi=row['paired95']
    ax.errorbar(x,i,xerr=[[x-lo],[hi-x]],fmt='o',color='#006875',capsize=6,lw=2)
ax.axvline(0,color='#9c3d12',ls='--')
ax.set_yticks([0,1],['29 days','22 days'])
ax.set_ylim(-.5,1.5)
ax.set_xlabel('Blended minus climatology RPS (negative favors the blend)')
ax.set_title('Weekly highs in Central Park, 2006–2025',loc='left',weight='bold')
ax.spines[['right','top','left']].set_visible(False)
fig.text(.1,.01,'')
Path('docs/figures').mkdir(exist_ok=True)
fig.savefig('docs/figures/weekly.png',dpi=200)
