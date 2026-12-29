"""Cross-station check. Reuse complete years as resampling units."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from weekly import examples, read_station, scores

STATIONS = ("USW00094728","USW00023174","USW00024233","USW00094846","USW00012960","USW00012839")


def study(root, lead):
    per_station=[]
    for site in STATIONS:
        data=read_station(root/(site+".dly"),site)
        groups=[list(examples(data,y,lead)) for y in range(2006,2026)]
        if any(len(g)<20 for g in groups):
            raise ValueError(f"{site}: sparse test year")
        losses=np.array([[scores(g,24,w).mean() for w in (0,1,.25)] for g in groups])
        per_station.append(losses)
    panel=np.stack(per_station)
    delta=panel[:,:,2]-panel[:,:,0]
    # Resample years jointly across stations to preserve spatial dependence.
    draws=np.random.default_rng(42).integers(0,20,size=(5000,20))
    annual=delta.mean(0)
    return dict(station_delta=dict(zip(STATIONS,delta.mean(1).tolist())),
                mean=panel.mean((0,1)).tolist(),delta=float(annual.mean()),
                interval=np.quantile(annual[draws].mean(1),[.025,.975]).tolist())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder",type=Path)
    folder=p.parse_args().folder
    result=dict(hashes={s:hashlib.sha256((folder/(s+".dly")).read_bytes()).hexdigest() for s in STATIONS},
                labels=["climatology","analogs","blend"])
    for lead in [19,26]:
        result[str(lead)]=study(folder,lead)
        print(lead,result[str(lead)],flush=True)
    Path("results/panel.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
