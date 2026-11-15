#!/usr/bin/env python3

# Writes gipfel.json, the summits for the summit landing achievement:
# named peaks from OpenStreetMap (natural=peak) in the region, at least
# MIN_HEIGHT high (according to the terrain model, as the landings), and not
# part of the Schauinsland, where landing does not count. Only main summits,
# not side summits: there is no higher one within DOMINANCE meters.
#
# Run by hand when needed, the result is committed. Needs the terrain data
# (fetch-dem.sh).

import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request

import terrain

MIN_HEIGHT = 1000
SCHAUINSLAND_SUMMIT = (47.91188, 7.89866)
SCHAUINSLAND_RADIUS = 3500  # meters
DOMINANCE = 1500  # meters
BBOX = (47.6, 7.5, 48.3, 8.4)  # south, west, north, east

SERVERS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]

def overpass(query):
    # the servers are often busy
    for attempt in range(3):
        for server in SERVERS:
            req = urllib.request.Request(server, data=urllib.parse.urlencode({"data": query}).encode(),
                                         headers={"User-Agent": "colibri-funcup"})
            try:
                return json.load(urllib.request.urlopen(req, timeout=90))
            except (urllib.error.URLError, TimeoutError) as e:
                print(f"{server}: {e}")
        time.sleep(10)
    raise SystemExit("No Overpass server answered")

def distance(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 111195,
                      (a["lon"] - b["lon"]) * 111195 * math.cos(math.radians(a["lat"])))

def main_summits(peaks):
    return [p for p in peaks
            if not any(q["height"] > p["height"] and distance(p, q) < DOMINANCE for q in peaks)]

def main():
    query = f"[out:json][timeout:60];node[\"natural\"=\"peak\"][\"name\"]({','.join(map(str, BBOX))});out;"
    nodes = overpass(query)["elements"]
    heights = terrain.elevation([n["lat"] for n in nodes], [n["lon"] for n in nodes])
    peaks = []
    for n, h in zip(nodes, heights):
        d = math.hypot((n["lat"] - SCHAUINSLAND_SUMMIT[0]) * 111195,
                       (n["lon"] - SCHAUINSLAND_SUMMIT[1]) * 111195 * math.cos(math.radians(n["lat"])))
        if h >= MIN_HEIGHT and d > SCHAUINSLAND_RADIUS:
            peaks.append({"name": n["tags"]["name"], "lat": round(n["lat"], 5), "lon": round(n["lon"], 5),
                          "height": int(round(h))})
    peaks = main_summits(peaks)
    peaks.sort(key=lambda p: (p["lat"], p["lon"]))
    with open("gipfel.json", "w", encoding="utf-8") as f:
        json.dump(peaks, f, ensure_ascii=False, indent=0)
    print(f"Wrote {len(peaks)} summits to gipfel.json")

if __name__ == "__main__":
    main()
