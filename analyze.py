#!/usr/bin/env python3

# Per-flight track analysis.
#
# For every flight in _tmp/flights.json this writes _stats/<id>.json with raw
# measurements taken from the IGC file. No achievement thresholds are applied
# here (see achievements.py), so that the rules can be tweaked without
# re-analysing all flights. A result is recomputed only if the analysis code
# (or the list of places) changes, which is tracked by a fingerprint stored in
# the file.

import gzip
import hashlib
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

import igc
import kreise
import places
import sektoren
import terrain

# Hysteresis (meters) of the stored altitude turning points. Coarser
# turning points (thermals, low saves) are derived from these.
ZIGZAG_HYSTERESIS = 20
# Circles below this height above the landing spot after the last climb are
# landing circles. (Not above ground: some flights scratch along the slope.)
LANDING_HEIGHT = 200

ANALYSIS_FILES = ["analyze.py", "igc.py", "kreise.py", "terrain.py", "sektoren.py"]

def fingerprint():
    h = hashlib.sha256()
    for fn in ANALYSIS_FILES:
        h.update(open(fn, "rb").read())
    h.update(json.dumps(places.fingerprint()).encode())
    return h.hexdigest()[:16]

def zigzag(values, h):
    """
    Indices of the alternating local extrema of values, where each swing is
    at least h. Includes the first and last index.
    """
    n = len(values)
    if n == 0:
        return []
    pts = [0]
    hi = lo = 0
    trend = 0
    for i in range(1, n):
        v = values[i]
        if trend == 0:
            if v > values[hi]: hi = i
            if v < values[lo]: lo = i
            if values[hi] - values[lo] >= h:
                if hi > lo:
                    if lo != 0: pts.append(lo)
                    trend = 1
                else:
                    if hi != 0: pts.append(hi)
                    trend = -1
        elif trend == 1:
            if v > values[hi]:
                hi = i
            elif values[hi] - v >= h:
                pts.append(hi)
                lo = i
                trend = -1
        else:
            if v < values[lo]:
                lo = i
            elif v - values[lo] >= h:
                pts.append(lo)
                hi = i
                trend = 1
    pending = hi if trend == 1 else lo if trend == -1 else None
    if pending is not None and pending != pts[-1]:
        pts.append(pending)
    if pts[-1] != n - 1:
        pts.append(n - 1)
    return pts

def distances(lat0, lon0, lats, lons):
    # equirectangular approximation, good enough at our scale
    R = 6371000
    x = np.radians(lons - lon0) * np.cos(np.radians((lats + lat0) / 2))
    y = np.radians(lats - lat0)
    return R * np.sqrt(x * x + y * y)

def analyze(track):
    if len(track) < 2:
        return None
    t = np.array([p['time'] for p in track])
    lat = np.array([p['lat'] for p in track])
    lon = np.array([p['lon'] for p in track])
    alt = np.array([p['alt'] for p in track])

    turns = kreise.turns(track)

    # Height above ground. Most loggers match the terrain model within the
    # noise of the model. Some record barometric altitude without QNH,
    # which shows as a large offset while on the ground, at the start as
    # well as at the landing; only then we correct for it. If start and
    # landing disagree, the track probably starts or ends elsewhere (e.g.
    # in the gondola), and the end closer to the ground is right.
    # (Validated against landings: after this, 85% are within 20m and 98%
    # within 50m of the terrain.)
    ground = terrain.elevation(lat, lon)
    ends = []
    for part in ((alt - ground)[:10], (alt - ground)[-10:]):
        part = part[~np.isnan(part)]
        if len(part):
            ends.append(float(np.median(part)))
    if not ends:
        offset = None
        agl = np.full(alt.shape, np.nan)
    else:
        if len(ends) == 2 and abs(ends[0] - ends[1]) <= 50:
            offset = (ends[0] + ends[1]) / 2
        else:
            offset = min(ends, key=abs)
        if abs(offset) <= 50:
            offset = 0.0
        agl = alt - offset - ground

    # Altitude turning points: time (s since start), altitude, height above ground
    zz = zigzag(alt.tolist(), ZIGZAG_HYSTERESIS)
    extrema = [[int(t[i] - t[0]), int(alt[i]),
                None if np.isnan(agl[i]) else int(round(agl[i]))]
               for i in zz]

    # Circles: time (s since start), direction (+1 left, -1 right), height
    # above ground, and whether it is a landing circle: below
    # LANDING_HEIGHT above the landing spot after the last climb.
    tops = [extrema[i][0] for i in range(1, len(extrema)) if extrema[i][1] > extrema[i-1][1]]
    last_climb = tops[-1] if tops else 0
    index = {int(tt): i for i, tt in enumerate(t)}
    circles = []
    for (tt, d) in turns['events']:
        h = agl[index[tt]]
        h = None if np.isnan(h) else int(round(h))
        landing = bool(alt[index[tt]] - alt[-1] < LANDING_HEIGHT and tt - t[0] >= last_climb)
        circles.append([int(tt - t[0]), d, h, landing])

    return {
        'points': len(track),
        'duration': int(t[-1] - t[0]),
        # without landing circles
        'left_turns': sum(1 for c in circles if c[1] > 0 and not c[3]),
        'right_turns': sum(1 for c in circles if c[1] < 0 and not c[3]),
        'landing_turns': sum(1 for c in circles if c[3]),
        'max_alt': int(alt.max()),
        'min_alt': int(alt.min()),
        'ground_offset': None if offset is None else round(offset),
        'max_dist_takeoff': int(distances(lat[0], lon[0], lat, lon).max()),
        'place_distance': {
            p.id: int(distances(p.lat, p.lon, lat, lon).min())
            for p in places.places
        },
        # when (seconds after takeoff) the flight came closest to each place
        'place_time': {
            p.id: int(t[distances(p.lat, p.lon, lat, lon).argmin()] - t[0])
            for p in places.places
        },
        'circles': circles,
        'sektoren': sektoren.sectors_of_track(lat, lon),
        'extrema': extrema,
        # where the flight ended, and the ground elevation there
        'landing': [round(float(lat[-1]), 5), round(float(lon[-1]), 5),
                    None if np.isnan(ground[-1]) else int(round(ground[-1]))],
    }

def work(job):
    (id, fp) = job
    with gzip.open(f"_flights/{id}.igc.gz") as f:
        track = igc.parse(f)
    result = analyze(track)
    out = {'fingerprint': fp, 'id': id, 'analysis': result}
    tmp = f"_stats/{id}.json.tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, separators=(',', ':'))
    os.replace(tmp, f"_stats/{id}.json")
    return id

def is_current(id, fp):
    fn = f"_stats/{id}.json"
    if not os.path.exists(fn):
        return False
    if os.path.getmtime(fn) < os.path.getmtime(f"_flights/{id}.igc.gz"):
        return False
    try:
        with open(fn) as f:
            return json.load(f).get('fingerprint') == fp
    except ValueError:
        return False

def main():
    os.makedirs("_stats", exist_ok=True)
    fp = fingerprint()
    flights = json.load(open("_tmp/flights.json"))
    ids = [str(f['IDFlight']) for f in flights]
    if len(sys.argv) > 1:
        ids = [id for id in ids if id in sys.argv[1:]]
    missing = [id for id in ids if not os.path.exists(f"_flights/{id}.igc.gz")]
    if missing:
        print(f"Warning: no IGC file for {len(missing)} flights, skipping them")
    todo = [id for id in ids if id not in missing and not is_current(id, fp)]
    print(f"Analysis {fp}: {len(ids)} flights, {len(todo)} to analyse")
    with Pool() as pool:
        for n, id in enumerate(pool.imap_unordered(work, [(id, fp) for id in todo], chunksize=4)):
            if n % 100 == 0:
                print(f"{n}/{len(todo)}", flush=True)
    print("Analysis done")

if __name__ == "__main__":
    main()
