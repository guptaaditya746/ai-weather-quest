"""Download daily ERA5 fields on the 1.5 degree grid from the public WeatherBench 2 store.

Reads raw zarr chunks over anonymous HTTPS (no Google login, no gcsfs) and keeps only
what the AI Weather Quest task needs:

  tas  : daily mean 2 m temperature (K), mean of 00/06/12/18 UTC
  mslp : daily mean sea-level pressure (Pa), mean of 00/06/12/18 UTC
  pr   : daily total precipitation (mm), the 24 h accumulation valid at 00 UTC of the next day

Output (one folder, outside the repo): <var>.npy with shape (days, 121, 240), latitude from
+90 to -90 and longitude 0 to 358.5 (the official submission grid), plus land_sea_mask.npy,
days.txt and manifest.json (store path, byte counts, sha256 of every output file).

Usage: python scripts/grid_fetch.py --out DIR --start 1986-11-01 --end 2022-02-20
"""
import argparse
import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numcodecs
import numpy as np

STORE = ("https://storage.googleapis.com/weatherbench2/datasets/era5/"
         "1959-2023_01_10-6h-240x121_equiangular_with_poles_conservative.zarr")
EPOCH = date(1959, 1, 1)   # time axis is "hours since 1959-01-01", every 6 h, 8 steps per chunk
SOURCE = {"tas": "2m_temperature", "mslp": "mean_sea_level_pressure", "pr": "total_precipitation_24hr"}
numcodecs.blosc.set_nthreads(1)
CODEC = numcodecs.Blosc()


def get(url, tries=6):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception:  # network hiccup: back off and retry
            if attempt == tries - 1:
                raise
            time.sleep(2 ** attempt)


def chunk(var, index):
    raw = get(f"{STORE}/{var}/{index}.0.0")
    return len(raw), np.frombuffer(CODEC.decode(raw), "<f4").reshape(8, 240, 121)


def to_grid(field):
    """(lon, lat ascending) -> (lat descending, lon), the official layout."""
    return field.T[::-1]


def fetch(name, days, out, workers):
    var = SOURCE[name]
    steps = {d: (d - EPOCH).days * 4 for d in days}          # 6-hourly index of 00 UTC
    if name == "pr":
        steps = {d: s + 4 for d, s in steps.items()}          # 24 h sum valid at next 00 UTC
        needed = {d: [steps[d]] for d in days}
    else:
        needed = {d: [steps[d] + k for k in range(4)] for d in days}
    chunks = sorted({s // 8 for v in needed.values() for s in v})
    arr = np.lib.format.open_memmap(out / f"{name}.npy", "w+", np.float32, (len(days), 121, 240))
    pos = {d: i for i, d in enumerate(days)}
    by_chunk = {}
    for d, ss in needed.items():
        for s in ss:
            by_chunk.setdefault(s // 8, []).append((d, s))
    nbytes = 0
    with ThreadPoolExecutor(workers) as pool:
        for n, (c, (size, block)) in enumerate(zip(chunks, pool.map(lambda c: chunk(var, c), chunks))):
            nbytes += size
            per_day = {}
            for d, s in by_chunk[c]:
                per_day.setdefault(d, []).append(block[s - 8 * c])
            for d, fields in per_day.items():
                # a day never spans two chunks (chunks are 2 whole days starting at 00 UTC)
                assert len(fields) == len(needed[d]), "day split across chunks"
                value = np.mean(fields, axis=0) if name != "pr" else fields[0] * 1000.0
                arr[pos[d]] = to_grid(value)
            if n % 500 == 0:
                print(name, n, len(chunks), flush=True)
    arr.flush()
    return dict(source=var, chunks=len(chunks), bytes_downloaded=nbytes)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--start", default="1986-11-01")
    p.add_argument("--end", default="2022-02-20")
    p.add_argument("--vars", default="tas,mslp,pr")
    p.add_argument("--workers", type=int, default=12)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    start, end = date.fromisoformat(a.start), date.fromisoformat(a.end)
    days = [start + timedelta(n) for n in range((end - start).days + 1)]
    t0 = time.time()
    lsm = np.frombuffer(CODEC.decode(get(f"{STORE}/land_sea_mask/0.0")), "<f4").reshape(240, 121)
    np.save(a.out / "land_sea_mask.npy", to_grid(lsm).astype(np.float32))
    (a.out / "days.txt").write_text("\n".join(d.isoformat() for d in days) + "\n")
    manifest = dict(store=STORE, start=a.start, end=a.end, n_days=len(days), vars={})
    for name in a.vars.split(","):
        manifest["vars"][name] = fetch(name, days, a.out, a.workers)
    manifest["seconds"] = round(time.time() - t0, 1)
    manifest["sha256"] = {f.name: sha256(f) for f in sorted(a.out.glob("*.npy"))}
    (a.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))
