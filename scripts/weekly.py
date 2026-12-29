"""One-station hindcast of mean weekly daily highs with an annual block bootstrap."""
import argparse
import calendar
import hashlib
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_weather_quest.baseline import ranked_score


def read_station(path, station='USW00094728'):
    daily = {}
    for line in path.read_text().splitlines():
        if line[17:21] != "TMAX":
            continue
        if line[:11] != station:
            raise ValueError("unexpected station")
        year, month = int(line[11:15]), int(line[15:17])
        for day in range(calendar.monthrange(year, month)[1]):
            offset = 21 + 8 * day
            value = int(line[offset:offset+5])
            if value == -9999 or line[offset+6] != " ":
                continue
            stamp = date(year, month, day+1)
            if stamp in daily:
                raise ValueError("duplicate observation")
            daily[stamp] = value / 10
    return daily


def weekly(data, start):
    values = [data.get(start + timedelta(days=i)) for i in range(7)]
    if None in values:
        return None
    return np.mean(values)


def examples(data, year, lead):
    start = date(year, 1, 1)
    for offset in range(0, 357, 7):
        target = start + timedelta(days=offset)
        issue = target - timedelta(days=lead)
        pool = []
        for prior in range(year-30, year):
            when = date(prior, 1, 1) + timedelta(days=offset)
            assert when + timedelta(days=6) < issue
            obs = weekly(data, when)
            lag = weekly(data, when-timedelta(days=lead+7))
            if obs is not None and lag is not None:
                pool.append((lag,obs))
        current = weekly(data, issue-timedelta(days=7))
        truth = weekly(data, target)
        if current is None or truth is None or len(pool)<24:
            continue
        lag, obs = np.array(pool).T
        edges = np.quantile(obs, [.2,.4,.6,.8])
        order = np.argsort(abs(lag-current), kind="stable")
        yield np.searchsorted(edges, truth), np.searchsorted(edges, obs[order])


def scores(rows, k, mix):
    out = []
    for truth, nearby in rows:
        prob = np.bincount(nearby[:k], minlength=5) / k
        out.append(ranked_score((1-mix)*.2 + mix*prob, truth))
    return np.array(out)


def evaluate(data, lead):
    dev = [r for year in range(1991,2006) for r in examples(data, year, lead)]
    candidates = [(scores(dev,k,a).mean(), k, a) for k in (3,6,12,24) for a in (0,.25,.5,.75,1)]
    value, k, a = min(candidates)
    test = [list(examples(data,year,lead)) for year in range(2006,2026)]
    if not dev or any(not group for group in test):
        raise ValueError("missing evaluation year")
    losses = np.array([[scores(group,k,mix).mean() for mix in (0,1,a)] for group in test])
    draws = np.random.default_rng(42).integers(0,len(test),(5000,len(test)))
    diff = losses[:,2]-losses[:,0]
    return dict(dev_n=len(dev), test_n=sum(map(len,test)), k=k, mix=a, dev_rps=value,
                climatology=losses[:,0].mean(), raw=losses[:,1].mean(), calibrated=losses[:,2].mean(),
                paired95=np.quantile(diff[draws].mean(1),[.025,.975]).tolist(), years_better=int(sum(diff<0)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("station", type=Path)
    p = parser.parse_args().station
    data = read_station(p)
    out = {str(lead):evaluate(data,lead) for lead in [22,29]}
    out["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    Path("results/weekly.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
