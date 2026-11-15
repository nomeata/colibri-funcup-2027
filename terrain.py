# Ground elevation from SRTM 1-arcsecond tiles (see fetch-dem.sh)

import os
import numpy as np

DEM_DIR = "_dem"
SIZE = 3601

_tiles = {}

def _tile(lat, lon):
    key = (lat, lon)
    if key not in _tiles:
        name = f"{DEM_DIR}/N{lat:02d}E{lon:03d}.hgt"
        if os.path.exists(name):
            _tiles[key] = np.memmap(name, dtype=">i2", mode="r", shape=(SIZE, SIZE))
        else:
            _tiles[key] = None
    return _tiles[key]

def elevation(lats, lons):
    """Ground elevation in meters for arrays of coordinates, NaN where unknown."""
    lats = np.asarray(lats, dtype=float)
    lons = np.asarray(lons, dtype=float)
    result = np.full(lats.shape, np.nan)
    tlat = np.floor(lats).astype(int)
    tlon = np.floor(lons).astype(int)
    for (la, lo) in set(zip(tlat.tolist(), tlon.tolist())):
        tile = _tile(la, lo)
        if tile is None:
            continue
        sel = (tlat == la) & (tlon == lo)
        # rows run from north to south
        y = (la + 1 - lats[sel]) * (SIZE - 1)
        x = (lons[sel] - lo) * (SIZE - 1)
        y0 = np.clip(np.floor(y).astype(int), 0, SIZE - 2)
        x0 = np.clip(np.floor(x).astype(int), 0, SIZE - 2)
        dy = y - y0
        dx = x - x0
        z00 = tile[y0, x0].astype(float)
        z01 = tile[y0, x0 + 1].astype(float)
        z10 = tile[y0 + 1, x0].astype(float)
        z11 = tile[y0 + 1, x0 + 1].astype(float)
        z = (z00 * (1 - dx) * (1 - dy) + z01 * dx * (1 - dy)
             + z10 * (1 - dx) * dy + z11 * dx * dy)
        # voids in SRTM are -32768
        z[(z00 < -1000) | (z01 < -1000) | (z10 < -1000) | (z11 < -1000)] = np.nan
        result[sel] = z
    return result
