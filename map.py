#!/usr/bin/env python3

# Writes the maps:
#   _out/map.html        the places of the place achievements
#   _out/map_all.html    all tracks of the season
#   _out/map<pid>.html   the tracks of one pilot in this season
#
# Pass pilot ids (or "map", "all") as arguments to write only these.

import gzip
import json
import os
import sys

import folium

import config
import igc
from places import places

def base_map():
    m = folium.Map(location=config.SCHAUI, zoom_start=11, max_zoom=19, tiles=None)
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
            color="#6d4c41", weight=2, fill=True, fill_opacity=0.25,
            tooltip=f"{p.name} ({p.radius} m)",
        ).add_to(layer)
        if labels:
            folium.Marker(
                location=(p.lat, p.lon),
                icon=folium.DivIcon(
                    html=f'<div style="font: bold 12px sans-serif; color: #4e342e; white-space: nowrap; '
                         f'text-shadow: 0 0 3px #fff, 0 0 3px #fff; transform: translate(-50%, -150%)">{p.name}</div>',
                    icon_size=(0, 0)),
            ).add_to(layer)

def read_track(id, step=1):
    with gzip.open(f'_flights/{id}.igc.gz') as f:
        track = igc.parse(f)
    return [(round(p['lat'], 5), round(p['lon'], 5)) for p in track[::step]]

def write_map(outfile, flights, step=1, labels=False):
    print(f"Writing {outfile}")
    m = base_map()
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

    only = sys.argv[1:]
    for pid, flights in by_pilot.items():
        if not only or pid in only:
            write_map(f"_out/map{pid}.html", flights)
    if not only or "map" in only:
        write_map("_out/map.html", [], labels=True)
    if not only or "all" in only:
        # reduce track complexity when showing all flights
        write_map("_out/map_all.html", season_flights, step=5)

if __name__ == "__main__":
    main()
