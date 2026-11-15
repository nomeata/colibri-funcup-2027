# The sectors (“Sektoren”) around the Schauinsland, from the 2023 Funcup:
# rings that get wider further out, each divided into segments of roughly
# square shape. The innermost disc is A1, the next ring has B1, B2, …
#
# Computed on a sphere, which is precise enough at this scale, and with
# numpy, so that whole tracks are processed at once.

import math

import numpy as np

import config

R = 6371.0088  # km
CENTER = config.SCHAUI

rings = 15
r0 = 0.5
dr0 = 0.5
drf = 2**(1/4)

radius = [r0 + dr0 * (drf**i - 1)/(drf-1) for i in range(rings)]
segments = [2**(round(math.log(2*math.pi*(radius[i]+radius[i+1])/2 / (radius[i+1]-radius[i]), 2)))
            for i in range(rings-1)]
offset = [0 for i in range(rings-1)]
for i in range(1, rings-1):
    offset[i] = offset[i-1] + 0.5 * 360/segments[i]

def name(ring, segment):
    return chr(ord('A') + ring) + str(segment + 1)

def distance_azimuth(lats, lons):
    """Distance (km) and azimuth (degrees, -180..180) from the center."""
    phi1, lam1 = math.radians(CENTER[0]), math.radians(CENTER[1])
    phi2 = np.radians(lats)
    dlam = np.radians(lons) - lam1
    a = np.sin((phi2 - phi1) / 2)**2 + math.cos(phi1) * np.cos(phi2) * np.sin(dlam / 2)**2
    d = 2 * R * np.arcsin(np.sqrt(a))
    az = np.degrees(np.arctan2(np.sin(dlam) * np.cos(phi2),
                               math.cos(phi1) * np.sin(phi2) - math.sin(phi1) * np.cos(phi2) * np.cos(dlam)))
    return d, az

def sectors_of_track(lats, lons):
    """The names of all sectors the points are in."""
    d, az = distance_azimuth(np.asarray(lats, dtype=float), np.asarray(lons, dtype=float))
    seen = set()
    if np.any(d < r0):
        seen.add(name(0, 0))
    for i in range(1, rings):
        sel = (radius[i-1] <= d) & (d < radius[i])
        if not np.any(sel):
            continue
        s = segments[i-1]
        o = offset[i-1]
        si = (((360 + (az[sel] - o)) // (360 / s)).astype(int)) % s
        for x in np.unique(si):
            seen.add(name(i, int(x)))
    return sorted(seen)

def point(bearing, r):
    """The point at distance r (km) and bearing (degrees) from the center."""
    phi1, lam1 = math.radians(CENTER[0]), math.radians(CENTER[1])
    b = math.radians(bearing)
    delta = r / R
    phi2 = math.asin(math.sin(phi1) * math.cos(delta) + math.cos(phi1) * math.sin(delta) * math.cos(b))
    lam2 = lam1 + math.atan2(math.sin(b) * math.sin(delta) * math.cos(phi1),
                             math.cos(delta) - math.sin(phi1) * math.sin(phi2))
    return (round(math.degrees(phi2), 5), round(math.degrees(lam2), 5))

def polygons():
    """(name, list of (lat, lon)) for each sector, for maps."""
    result = []
    smoothness = 2
    for i in range(rings):
        if i == 0:
            pts = smoothness * segments[0]
            ps = [point(b * 360 / pts, radius[0]) for b in range(pts)]
            result.append((name(0, 0), ps))
        else:
            r = radius[i-1]
            rnext = radius[i]
            segs = segments[i-1]
            o = offset[i-1]
            for si in range(segs):
                bearing = o + si * 360 / segs
                inner = [bearing + db/smoothness * 360/segs for db in range(smoothness+1)]
                outer_smoothness = 2 * smoothness if i < len(segments) and segments[i] > segs else smoothness
                outer = [bearing + db/outer_smoothness * 360/segs for db in range(outer_smoothness+1)]
                outer.reverse()
                ps = [point(b, r) for b in inner] + [point(b, rnext) for b in outer]
                result.append((name(i, si), ps))
    return result

def geojson():
    return {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature",
             "id": n,
             "properties": {"name": n},
             "geometry": {
                 "type": "Polygon",
                 "coordinates": [[(lon, lat) for (lat, lon) in ps + ps[:1]]],
             }}
            for (n, ps) in polygons()
        ]
    }
