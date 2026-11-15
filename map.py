#!/usr/bin/env python3

# Writes the maps:
#   _out/map.html        the sectors reached this season, and the places
#   _out/orte.html       only the places
#   _out/map_all.html    all tracks of the season
#   _out/map<pid>.html   the tracks and sectors of one pilot in this season,
#                        with a halo around those the pilot was the first in
#
# Pass pilot ids (or "map", "orte", "all") as arguments to write only these.

import gzip
import json
import math
import os
import sys

import folium

import config
import igc
import sektoren
import website
from places import places

SECTORS = sektoren.geojson()

def base_map():
    m = folium.Map(location=config.SCHAUI, zoom_start=11, max_zoom=19, tiles=None, zoom_snap=0.25)
    folium.TileLayer(
        tiles='https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
        attr='Map data: &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, <a href="http://viewfinderpanoramas.org">SRTM</a> | Map style: &copy; <a href="https://opentopomap.org">OpenTopoMap</a> (<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC-BY-SA</a>)',
        max_native_zoom=17,
        name='OpenTopoMap',
        control=False,
    ).add_to(m)
    return m

def add_places(m, labels=False):
    layer = folium.FeatureGroup(name="Orte").add_to(m)
    for p in places:
        folium.Circle(
            location=(p.lat, p.lon), radius=p.radius,
            color="#1435b8", weight=3, fill=True, fill_opacity=0.3,
            tooltip=f"{p.name} ({p.radius} m)",
        ).add_to(layer)
        if labels:
            folium.Marker(
                location=(p.lat, p.lon),
                icon=folium.DivIcon(
                    html=f'<div style="font: bold 12px sans-serif; color: #0d2470; white-space: nowrap; '
                         f'text-shadow: 0 0 3px #fff, 0 0 3px #fff; transform: translate(-50%, -150%)">{p.name}</div>',
                    icon_size=(0, 0)),
            ).add_to(layer)

def sectors_of(flights):
    seen = set()
    for f in flights:
        try:
            with open(f"_stats/{f['IDFlight']}.json") as fh:
                a = json.load(fh)['analysis']
        except FileNotFoundError:
            continue
        if a:
            seen.update(a['sektoren'])
    return seen

def add_own_sectors(m, seen, pioneered=()):
    layer = folium.FeatureGroup(name="Sektoren").add_to(m)
    if pioneered:
        # a yellow glow below the sector outline
        folium.GeoJson(
            data={**SECTORS, "features": [f for f in SECTORS["features"] if f["id"] in pioneered]},
            style_function=lambda feature: {'weight': 10, 'color': '#ffd600', 'opacity': 0.7,
                                            'fillColor': '#ffd600', 'fillOpacity': 0.35},
            interactive=False,
        ).add_to(layer)
    features = [{**f, "properties": {"name": f["id"] + (": als Erste(r) des Jahres" if f["id"] in pioneered else "")}}
                for f in SECTORS["features"] if f["id"] in seen]
    folium.GeoJson(
        data={**SECTORS, "features": features},
        style_function=lambda feature: {'weight': 2, 'color': '#3388ff', 'fillOpacity': 0.15},
        tooltip=folium.GeoJsonTooltip(fields=["name"], labels=False),
    ).add_to(layer)

def blues(x):
    # from light to dark blue, for x in [0,1]
    light, dark = (222, 235, 247), (8, 69, 148)
    return '#%02x%02x%02x' % tuple(round(l + (d - l) * x) for l, d in zip(light, dark))

def add_sector_heatmap(m, flights):
    pilots = {}
    for f in flights:
        for s in sectors_of([f]):
            pilots.setdefault(s, set()).add(f['FKPilot'])
    most = max((len(p) for p in pilots.values()), default=1)
    layer = folium.FeatureGroup(name="Sektoren").add_to(m)
    features = []
    for f in SECTORS["features"]:
        n = len(pilots.get(f["id"], ()))
        features.append({**f, "properties": {"name": f"{f['id']}: {n} Pilot{'en' if n != 1 else ''}", "n": n}})
    folium.GeoJson(
        data={**SECTORS, "features": features},
        style_function=lambda feature: (
            {'weight': 1, 'color': '#08519c', 'fillColor': blues(math.sqrt(feature['properties']['n'] / most)),
             'fillOpacity': 0.6}
            if feature['properties']['n'] else
            {'weight': 0.5, 'color': '#888', 'fill': False}),
        tooltip=folium.GeoJsonTooltip(fields=["name"], labels=False),
    ).add_to(layer)

def read_track(id, step=1):
    with gzip.open(f'_flights/{id}.igc.gz') as f:
        track = igc.parse(f)
    return [(round(p['lat'], 5), round(p['lon'], 5)) for p in track[::step]]

def write_map(outfile, flights, step=1, labels=False, sectors=None, fit_places=False, pioneered=()):
    print(f"Writing {outfile}")
    m = base_map()
    if fit_places:
        m.fit_bounds([(p.lat, p.lon) for p in places], padding=(20, 20))
    if sectors == "own":
        add_own_sectors(m, sectors_of(flights), pioneered)
    elif sectors == "heatmap":
        add_sector_heatmap(m, flights)
        flights = []
    add_places(m, labels=labels)
    if flights:
        layer = folium.FeatureGroup(name="Tracks").add_to(m)
        for flight in flights:
            if not os.path.exists(f"_flights/{flight['IDFlight']}.igc.gz"):
                continue
            folium.PolyLine(read_track(flight['IDFlight'], step), color="crimson", weight=2,
                            opacity=0.7).add_to(layer)
    folium.LayerControl(collapsed=False).add_to(m)
    m.save(outfile)

def main():
    season_flights = [f for f in json.load(open('_tmp/flights.json'))
                      if f['FlightDate'] >= config.SEASON_START.isoformat()
                      and f['FlightDate'] <= config.SEASON_END.isoformat()]

    by_pilot = {}
    for f in season_flights:
        by_pilot.setdefault(str(f['FKPilot']), []).append(f)

    # sectors each pilot was the first in this year
    pioneered = {}
    for f in website.load_flights():
        if website.in_season(f):
            pioneered.setdefault(f.pid, set()).update(f.pioneer_sectors)

    only = sys.argv[1:]
    for pid, flights in by_pilot.items():
        if not only or pid in only:
            write_map(f"_out/map{pid}.html", flights, sectors="own", pioneered=pioneered.get(pid, set()))
    if not only or "map" in only:
        write_map("_out/map.html", season_flights, labels=True, sectors="heatmap")
    if not only or "orte" in only:
        write_map("_out/orte.html", [], labels=True, fit_places=True)
    if not only or "all" in only:
        # reduce track complexity when showing all flights
        write_map("_out/map_all.html", season_flights, step=5)

if __name__ == "__main__":
    main()
