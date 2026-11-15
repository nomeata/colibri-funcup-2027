#!/usr/bin/env python3

# Writes the maps:
#   _out/map.html        the sectors reached this season, and the places
#   _out/orte.html       only the places
#   _out/map_all.html    all tracks of the season
#   _out/map<pid>.html   the tracks and sectors of one pilot in this season,
#                        with the achievements of the season as pins
#
# Pass pilot ids (or "map", "orte", "all") as arguments to write only these.

import gzip
import json
import math
import os
import sys

import folium
from branca.element import MacroElement
from folium.plugins import MarkerCluster
from jinja2 import Template
from markupsafe import escape

import achievements
import config
import icons
import igc
import sektoren
import website
from places import places

SECTORS = sektoren.geojson()

def base_map():
    # canvas is much faster than SVG with many tracks
    m = folium.Map(location=config.SCHAUI, zoom_start=11, max_zoom=19, tiles=None, zoom_snap=0.25,
                   prefer_canvas=True)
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
    features = [{**f, "properties": {"pioneer": f["id"] in pioneered}}
                for f in SECTORS["features"] if f["id"] in seen]
    # pioneered sectors last, so that their border is on top
    features.sort(key=lambda f: f["properties"]["pioneer"])
    folium.GeoJson(
        data={**SECTORS, "features": features},
        style_function=lambda feature: (
            {'weight': 3, 'color': '#f9a825', 'fillColor': '#ffd600', 'fillOpacity': 0.3}
            if feature['properties']['pioneer'] else
            {'weight': 2, 'color': '#3388ff', 'fillOpacity': 0.15}),
        # no tooltip, and do not catch the mouse, which is for the tracks
        interactive=False,
    ).add_to(layer)

def sector_centers():
    return {name: (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps))
            for name, ps in sektoren.polygons()}

# Clusters show the number of achievements, not of pins
CLUSTER_ICON = """
function(cluster) {
    var n = 0;
    cluster.getAllChildMarkers().forEach(function(m) { n += m.options.badges || 1; });
    var size = n < 10 ? 'small' : n < 30 ? 'medium' : 'large';
    return L.divIcon({html: '<div><span>' + n + '</span></div>',
                      className: 'marker-cluster marker-cluster-' + size, iconSize: new L.Point(40, 40)});
}
"""

class Spiderfy(MacroElement):
    """Clicking a cluster fans out its pins in place, instead of zooming in."""
    _template = Template("""
        {% macro script(this, kwargs) %}
        {{ this._parent.get_name() }}.on('clusterclick', function(e) { e.layer.spiderfy(); });
        {% endmacro %}
    """)

def add_badges(m, pins):
    """Achievement pins on the map: (location, flight, [achievements], pid)"""
    if not pins:
        return
    # the icons refer to the sprite
    m.get_root().html.add_child(folium.Element(str(icons.sprite())))
    cluster = MarkerCluster(name="Abzeichen", icon_create_function=CLUSTER_ICON,
                            options={'maxClusterRadius': 40, 'showCoverageOnHover': False,
                                     'zoomToBoundsOnClick': False}).add_to(m)
    Spiderfy().add_to(cluster)
    size = 22
    for location, f, achs, pid in pins:
        cols = min(len(achs), 4)
        rows = math.ceil(len(achs) / 4)
        w, h = cols * size + 4, rows * size + 4
        html = (f'<div style="display:flex;flex-wrap:wrap;width:{w}px;padding:2px;box-sizing:border-box;'
                f'background:rgba(255,255,255,.85);border-radius:6px;box-shadow:0 0 3px rgba(0,0,0,.5)">'
                + "".join(f'<svg style="width:{size}px;height:{size}px"><use href="#i-{a.id}"/></svg>' for a in achs)
                + '</div>')
        when = f.start.strftime("%d.%m.%Y, %H:%M")
        popup = (f'<a href="https://de.dhv-xc.de/flight/{f.id}" target="_blank">{when}</a><br/>'
                 + "<br/>".join(f'<a href="pilot{pid}.html#a-{a.id}" target="_top">{escape(a.title)}</a>' for a in achs))
        folium.Marker(
            location=location,
            icon=folium.DivIcon(html=html, icon_size=(w, h), icon_anchor=(w // 2, h // 2), class_name="badges"),
            tooltip=folium.Tooltip(f"{when}: " + ", ".join(a.title for a in achs), className="hover-tooltip"),
            popup=folium.Popup(popup, max_width=300),
            badges=len(achs),
        ).add_to(cluster)

def pilot_badges(pilot):
    """
    The achievements the pilot earned this season, as pins on the map: at
    a place that fits the achievement, or else at the point of the flight
    furthest away from the official takeoff and landing. One pin per flight and
    location.
    """
    centers = sector_centers()
    pins = {}  # (flight id, location) -> pin
    tracks = {}

    def track(f):
        if f.id not in tracks:
            tracks[f.id] = None
            if os.path.exists(f"_flights/{f.id}.igc.gz"):
                with gzip.open(f"_flights/{f.id}.igc.gz") as fh:
                    tracks[f.id] = igc.parse(fh)
        return tracks[f.id]

    def furthest(f, t):
        # away from the official takeoff and landing, where most tracks are
        if f.meta['TakeoffWaypointName'] == "Lindenberg":
            a, b = config.LINDENBERG, config.LINDENBERG_LANDING
        else:
            a, b = config.SCHAUI, config.SCHAUI_LANDING
        d = lambda p, q: (p['lat'] - q[0])**2 + ((p['lon'] - q[1]) * 0.67)**2
        return max(t, key=lambda p: min(d(p, a), d(p, b)))

    def location(a, f):
        g = a.group.id
        if g == "orte":
            p = next(p for p in places if f"orte-{p.id}" == a.id)
            return (p.lat, p.lon)
        if a.id == "besonderes-pionier":
            # the outermost pioneered sector, and of these the westernmost
            s = max(f.pioneer_sectors, key=lambda s: (s[0], -centers[s][1]))
            return centers[s]
        t = track(f)
        if not t:
            return None
        if g in ("startplatz", "tageszeit") or a.id in ("besonderes-erster", "besonderes-eigenbroetler", "besonderes-hike"):
            p = t[0]
        elif g == "hoehe":
            p = max(t, key=lambda p: p['alt'])
        elif a.id in ("besonderes-gipfel", "besonderes-holzschlaeger"):
            p = t[-1]
        elif a.id == "besonderes-lowsave":
            h, s = min(f.low_save_points(), key=lambda ht: ht[1])
            p = min(t, key=lambda p: abs(p['time'] - t[0]['time'] - s))
        else:
            p = furthest(f, t)
        return (round(p['lat'], 5), round(p['lon'], 5))

    for a, u in pilot.this_season:
        f = u['flight']
        loc = location(a, f)
        if loc:
            pins.setdefault((f.id, loc), (loc, f, [], pilot.pid))[2].append(a)
    return list(pins.values())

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

def read_track(id, spacing):
    """The track, with points at least spacing meters apart."""
    with gzip.open(f'_flights/{id}.igc.gz') as f:
        track = igc.parse(f)
    points = [(track[0]['lat'], track[0]['lon'])]
    for p in track[1:]:
        dlat = (p['lat'] - points[-1][0]) * 111195
        dlon = (p['lon'] - points[-1][1]) * 111195 * 0.67
        if dlat * dlat + dlon * dlon >= spacing * spacing:
            points.append((p['lat'], p['lon']))
    points.append((track[-1]['lat'], track[-1]['lon']))
    return [(round(lat, 5), round(lon, 5)) for lat, lon in points]

class TrackStyle(MacroElement):
    """On top of the solid tracks, the same tracks again as thin dark
    translucent lines, so that where many tracks are, it gets darker.
    Drawn here from the solid ones, to not have the tracks twice in the
    page. Hovering a track brings it to the front and makes it stand out."""
    _template = Template("""
        {% macro script(this, kwargs) %}
        (function(group) {
            var tracks = [];
            group.eachLayer(function(l) { tracks.push(l); });
            tracks.forEach(function(l) {
                var normal = {weight: l.options.weight, opacity: l.options.opacity};
                l.on('mouseover', function() { l.setStyle({weight: 4, opacity: 1}); l.bringToFront(); });
                l.on('mouseout', function() { l.setStyle(normal); });
            });
            tracks.forEach(function(l) {
                L.polyline(l.getLatLngs(), {color: "#4a0010", weight: 1, opacity: {{ this.opacity }},
                                            interactive: false}).addTo(group);
            });
        })({{ this._parent.get_name() }});
        {% endmacro %}
    """)

    def __init__(self, opacity):
        super().__init__()
        self.opacity = opacity

def write_map(outfile, flights, spacing=25, labels=False, sectors=None, fit_places=False, pioneered=(), badges=()):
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
        # solid, so that single tracks are well visible; the dark lines on
        # top get the more translucent, the more tracks there are
        layer = folium.FeatureGroup(name="Tracks").add_to(m)
        opacity = round(min(0.3, max(0.06, 2 / math.sqrt(len(flights)))), 2)
        for flight in flights:
            id = flight['IDFlight']
            if not os.path.exists(f"_flights/{id}.igc.gz"):
                continue
            when = flight['FlightStartTime'][:16]
            when = f"{when[8:10]}.{when[5:7]}.{when[:4]}, {when[11:16]}"
            folium.PolyLine(read_track(id, spacing), color="crimson", weight=2, opacity=0.7,
                            tooltip=folium.Tooltip(f"{flight['FirstName']} {flight['LastName']}, {when}",
                                                   className="hover-tooltip"),
                            popup=folium.Popup(f'<a href="https://de.dhv-xc.de/flight/{id}" target="_blank">{when} im DHV-XC</a>'),
                            ).add_to(layer)
        TrackStyle(opacity).add_to(layer)
    add_badges(m, badges)
    folium.LayerControl(collapsed=False).add_to(m)
    # embedded in a page, the map is too small for the layer switcher
    m.get_root().header.add_child(folium.Element(
        '<script>if (window.self !== window.top) document.documentElement.classList.add("embedded");</script>'
        '<style>.embedded .leaflet-control-layers { display: none; }</style>'
        # on touch screens, a tap would show both the tooltip and the popup
        '<style>@media (hover: none) { .hover-tooltip { display: none; } }</style>'))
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
                badges = pilot_badges(pilot)
            write_map(f"_out/map{pid}.html", flights, sectors="own", pioneered=pioneered, badges=badges)
    if not only or "map" in only:
        write_map("_out/map.html", season_flights, labels=True, sectors="heatmap")
    if not only or "orte" in only:
        write_map("_out/orte.html", [], labels=True, fit_places=True)
    if not only or "all" in only:
        # reduce track complexity when showing all flights
        write_map("_out/map_all.html", season_flights, spacing=50)

if __name__ == "__main__":
    main()
