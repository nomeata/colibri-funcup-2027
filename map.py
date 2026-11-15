#!/usr/bin/env python3

# Writes the maps:
#   _out/map.html        the sectors reached this season, and the places
#   _out/orte.html       only the places
#   _out/map_all.html    all tracks of the season
#   _out/map<pid>.html   the tracks and sectors of one pilot in this season,
#                        with the achievements that have a place on the map
#
# Pass pilot ids (or "map", "orte", "all") as arguments to write only these.

import gzip
import json
import math
import os
import sys

import folium

import achievements
import config
import icons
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
    features = [{**f, "properties": {"name": f["id"] + (": als Erste(r) des Jahres" if f["id"] in pioneered else ""),
                                     "pioneer": f["id"] in pioneered}}
                for f in SECTORS["features"] if f["id"] in seen]
    # pioneered sectors last, so that their border is on top
    features.sort(key=lambda f: f["properties"]["pioneer"])
    folium.GeoJson(
        data={**SECTORS, "features": features},
        style_function=lambda feature: (
            {'weight': 3, 'color': '#f9a825', 'fillColor': '#ffd600', 'fillOpacity': 0.3}
            if feature['properties']['pioneer'] else
            {'weight': 2, 'color': '#3388ff', 'fillOpacity': 0.15}),
        tooltip=folium.GeoJsonTooltip(fields=["name"], labels=False),
    ).add_to(layer)

def sector_centers():
    return {name: (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps))
            for name, ps in sektoren.polygons()}

def add_badges(m, badges):
    """Achievement icons on the map: (achievement, (lat, lon), tooltip)"""
    if not badges:
        return
    # the icons refer to the sprite
    m.get_root().html.add_child(folium.Element(str(icons.sprite())))
    layer = folium.FeatureGroup(name="Abzeichen").add_to(m)
    for a, location, tooltip in badges:
        folium.Marker(
            location=location,
            icon=folium.DivIcon(
                html=f'<svg style="width:26px;height:26px"><use href="#i-{a.id}"/></svg>',
                icon_size=(26, 26), icon_anchor=(13, 11), class_name="badge"),
            tooltip=tooltip,
        ).add_to(layer)

def pilot_badges(pilot, flights):
    """The achievements of the pilot's season flights that can be put on the map."""
    badges = []
    def when(f):
        return f.start.strftime("%d.%m.%Y, %H:%M")

    # one icon for the pioneered sectors (they have a border), in the one
    # furthest out, and of these the westernmost
    pionier = achievements.by_id["besonderes-pionier"]
    centers = sector_centers()
    pioneered = [(s, f) for f in flights for s in f.pioneer_sectors]
    if pioneered:
        s, f = max(pioneered, key=lambda sf: (sf[0][0], -centers[sf[0]][1]))
        badges.append((pionier, centers[s],
                       f"{pionier.title}: als Erste(r) in {len(pioneered)} Sektor{'en' if len(pioneered) > 1 else ''}"))

    # each place once, with the first flight of the season
    for p in places:
        a = achievements.by_id[f"orte-{p.id}"]
        f = next((f for f in flights if f.reached(p)), None)
        if f:
            badges.append((a, (p.lat, p.lon), f"{a.title}: {when(f)}"))

    # the first low save of the season
    lowsave = achievements.by_id["besonderes-lowsave"]
    f = next((f for f in flights if f.low_saves()), None)
    if f and os.path.exists(f"_flights/{f.id}.igc.gz"):
        with gzip.open(f"_flights/{f.id}.igc.gz") as fh:
            track = igc.parse(fh)
        h, t = min(f.low_save_points(), key=lambda ht: ht[1])
        p = min(track, key=lambda p: abs(p['time'] - track[0]['time'] - t))
        badges.append((lowsave, (p['lat'], p['lon']), f"{lowsave.title}: {h} m über Grund, {when(f)}"))
    return badges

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

def write_map(outfile, flights, step=1, labels=False, sectors=None, fit_places=False, pioneered=(), badges=()):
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
    add_badges(m, badges)
    folium.LayerControl(collapsed=False).add_to(m)
    m.save(outfile)

def main():
    season_flights = [f for f in json.load(open('_tmp/flights.json'))
                      if f['FlightDate'] >= config.SEASON_START.isoformat()
                      and f['FlightDate'] <= config.SEASON_END.isoformat()]

    by_pilot = {}
    for f in season_flights:
        by_pilot.setdefault(str(f['FKPilot']), []).append(f)

    # the achievements, as on the website
    analysed = {}
    for f in website.load_flights():
        analysed.setdefault(f.pid, []).append(f)

    only = sys.argv[1:]
    for pid, flights in by_pilot.items():
        if not only or pid in only:
            pioneered, badges = set(), []
            if pid in analysed:
                pilot = website.Pilot(pid, analysed[pid])
                pioneered = {s for f in pilot.season_flights for s in f.pioneer_sectors}
                badges = pilot_badges(pilot, pilot.season_flights)
            write_map(f"_out/map{pid}.html", flights, sectors="own", pioneered=pioneered, badges=badges)
    if not only or "map" in only:
        write_map("_out/map.html", season_flights, labels=True, sectors="heatmap")
    if not only or "orte" in only:
        write_map("_out/orte.html", [], labels=True, fit_places=True)
    if not only or "all" in only:
        # reduce track complexity when showing all flights
        write_map("_out/map_all.html", season_flights, step=5)

if __name__ == "__main__":
    main()
