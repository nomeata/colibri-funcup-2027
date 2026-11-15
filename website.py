#!/usr/bin/env python3

# Generates the website from the flight list (_tmp/flights.json) and the
# per-flight analysis (_stats/).

import datetime
import json
import math
import os
import shutil

from jinja2 import Environment, FileSystemLoader, select_autoescape

import achievements
import config
import icons
import places
from achievements import Flight

now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")

env = Environment(
    loader=FileSystemLoader("templates"),
    autoescape=select_autoescape(),
    trim_blocks=True,
    lstrip_blocks=True,
)

def pretty_duration(s):
    s = int(s)
    if s < 60:
        return f"{s}s"
    elif s < 60*60:
        return f"{s // 60} min"
    else:
        return f"{s // 3600} h {(s % 3600) // 60:02} min"

def pretty_date(d, with_year=False):
    return d.strftime("%d.%m.%Y" if with_year else "%d.%m.")

env.filters['duration'] = pretty_duration
env.filters['date'] = pretty_date
env.globals['icon'] = icons.icon
env.globals['tooltip'] = icons.tooltip
env.globals['tiers'] = achievements.TIERS
env.globals['config'] = config

def group_url(g):
    return f"abzeichen-{g.id}.html"

def achievement_url(a):
    return f"{group_url(a.group)}#a-{a.id}"

env.globals['group_url'] = group_url
env.globals['achievement_url'] = achievement_url


# Load flights

def load_flights():
    flights = []
    missing = 0
    for meta in json.load(open('_tmp/flights.json')):
        id = meta['IDFlight']
        try:
            with open(f'_stats/{id}.json') as f:
                analysis = json.load(f)['analysis']
        except FileNotFoundError:
            missing += 1
            continue
        comments = []
        if int(meta['CountComments']) > 0 and os.path.exists(f'_flights/{id}.comments.json'):
            comments = json.load(open(f'_flights/{id}.comments.json'))['data']
        flight = Flight(meta, analysis, comments)
        if config.HISTORY_START <= flight.date <= config.SEASON_END:
            flights.append(flight)
    if missing:
        print(f"Warning: no analysis for {missing} flights, ignoring them")
    flights.sort(key=lambda f: f.start)
    achievements.prepare(flights)
    return flights

def in_season(flight):
    return flight.date >= config.SEASON_START

def flight_row(f, n, earned, new, new_sectors):
    """What the flight tables show about a flight."""
    left, right = f.turns
    return {
        'n': n,
        'id': f.id,
        'url': f"https://de.dhv-xc.de/flight/{f.id}",
        'date': f.date,
        'start': f.start.strftime("%H:%M"),
        'takeoff': f.meta['TakeoffWaypointName'],
        'duration': f.duration,
        'max_alt': f.max_alt,
        'gain': f.elevation_gain,
        'thermals': f.thermals(),
        'left_turns': left,
        'right_turns': right,
        'km': round(f.meta['BestTaskDistance'] / 1000, 1),
        'task': f.meta['BestTaskType'],
        'points': round(f.meta['BestTaskPoints']),
        'hike': f.is_hike,
        'photos': f.has_photos,
        'new_sectors': new_sectors,
        'achievements': [(a, a.id in new) for a in earned],
        'new_count': sum(1 for a in earned if a.id in new),
    }


class Pilot:
    def __init__(self, pid, flights):
        self.pid = pid
        self.flights = flights
        self.name = f"{flights[0].meta['FirstName']} {flights[0].meta['LastName']}"
        self.season_flights = [f for f in flights if in_season(f)]
        self.newcomer = len(self.season_flights) > config.NEWCOMER_SHARE * len(flights)
        # within the history window
        self.seasons = len({f.date.year for f in flights})

        # Go through the pilot's flights in order, and note when each
        # achievement was earned first, and with which flights after that.
        self.unlocked = {}  # achievement id -> {'flight', 'detail', 'later': [(flight, detail)]}
        self.rows = []
        self.sektoren = set()  # this season
        for f in flights:
            earned = achievements.evaluate(f)
            new = set()
            for a in earned:
                if a.id in self.unlocked:
                    self.unlocked[a.id]['later'].append((f, a.detail and a.detail(f)))
                else:
                    self.unlocked[a.id] = {'flight': f, 'detail': a.detail and a.detail(f), 'later': []}
                    new.add(a.id)
            if in_season(f):
                new_sectors = set(f.sektoren) - self.sektoren
                self.sektoren |= new_sectors
                self.rows.append(flight_row(f, len(self.rows) + 1, earned, new, len(new_sectors)))

        def unlocked_list(pred):
            return [(a, self.unlocked[a.id]) for a in achievements.all_achievements
                    if a.id in self.unlocked and pred(self.unlocked[a.id]['flight'])]
        self.this_season = unlocked_list(in_season)
        self.earlier = unlocked_list(lambda f: not in_season(f))
        self.open = [a for a in achievements.all_achievements if a.id not in self.unlocked]
        self.score = len(self.this_season)

        self.stats = self.season_stats()

    def season_stats(self):
        fs = self.season_flights
        return {
            'flights': len(fs),
            'schaui': sum(1 for f in fs if f.meta['TakeoffWaypointName'] == "Schauinsland"),
            'linden': sum(1 for f in fs if f.meta['TakeoffWaypointName'] == "Lindenberg"),
            'duration': sum(f.duration for f in fs),
            'gain': sum(f.elevation_gain for f in fs),
            'thermals': sum(f.thermals() for f in fs),
            'left_turns': sum(f.turns[0] for f in fs),
            'right_turns': sum(f.turns[1] for f in fs),
            'low_saves': sum(f.low_saves() for f in fs),
            'hikes': sum(1 for f in fs if f.is_hike),
            'photos': sum(1 for f in fs if f.has_photos),
            'sektoren': len(self.sektoren),
            'max_alt': max((f.max_alt for f in fs), default=0),
            'max_km': max((round(f.meta['BestTaskDistance'] / 1000, 1) for f in fs), default=0),
            'history_flights': len(self.flights),
        }


def rank(pilots):
    """Sort by score, equal scores share a rank."""
    pilots = sorted(pilots, key=lambda p: (-p.score, p.name))
    ranked = []
    for i, p in enumerate(pilots):
        r = ranked[-1][0] if ranked and ranked[-1][1].score == p.score else i + 1
        ranked.append((r, p))
    return ranked

def turn_stats(pilots):
    # Who are the biggest and smallest Drehwürmer this season?
    candidates = [p for p in pilots if p.stats['left_turns'] + p.stats['right_turns'] > 100]
    if not candidates:
        return []
    def rel(p, sign):
        s = p.stats
        return 100 * sign * (s['left_turns'] - s['right_turns']) / (s['left_turns'] + s['right_turns'])
    def absdiff(p, sign):
        return sign * (p.stats['left_turns'] - p.stats['right_turns'])
    rows = [
        ("Ausgeglichenster Dreher (relativ)", min(candidates, key=lambda p: abs(rel(p, 1))), lambda p: f"{abs(rel(p, 1)):.0f}%"),
        ("Größter Linksdreher (relativ)", max(candidates, key=lambda p: rel(p, 1)), lambda p: f"{rel(p, 1):.0f}%"),
        ("Größter Linksdreher (absolut)", max(candidates, key=lambda p: absdiff(p, 1)), lambda p: f"{absdiff(p, 1)}"),
        ("Größter Rechtsdreher (relativ)", max(candidates, key=lambda p: rel(p, -1)), lambda p: f"{rel(p, -1):.0f}%"),
        ("Größter Rechtsdreher (absolut)", max(candidates, key=lambda p: absdiff(p, -1)), lambda p: f"{absdiff(p, -1)}"),
    ]
    # e.g. no one with more left than right turns
    return [(label, p, fmt(p)) for (label, p, fmt) in rows if not fmt(p).startswith("-")]

def catalog(all_pilots):
    """Per achievement: which pilots have it from earlier seasons, and which unlocked it this season
    (in the order they did)."""
    stats = {}
    for a in achievements.all_achievements:
        have = [p for p in all_pilots if a.id in p.unlocked]
        new = sorted((p for p in have if in_season(p.unlocked[a.id]['flight'])),
                     key=lambda p: p.unlocked[a.id]['flight'].start)
        before = sorted((p for p in have if not in_season(p.unlocked[a.id]['flight'])),
                        key=lambda p: p.name)
        stats[a.id] = {'before': len(before), 'new': len(new), 'first': new[0] if new else None,
                       'new_pilots': new, 'before_pilots': before}
    return stats


def main():
    os.makedirs('_out', exist_ok=True)
    shutil.copytree('templates/static', '_out/static', dirs_exist_ok=True)

    flights = load_flights()
    season_flights = [f for f in flights if in_season(f)]

    by_pilot = {}
    for f in flights:
        by_pilot.setdefault(f.pid, []).append(f)
    all_pilots = [Pilot(pid, fs) for pid, fs in by_pilot.items()]
    pilots = [p for p in all_pilots if p.season_flights]

    common = {
        'season': config.SEASON,
        'edition': config.EDITION,
        'now': now,
        'count_flight': len(season_flights),
        'count_history': len(flights) - len(season_flights),
        'latest_flight': pretty_date(max(f.start for f in season_flights), True) if season_flights else None,
        'sprite': icons.sprite(),
        'groups': achievements.groups,
    }

    cat = catalog(all_pilots)

    pilottemplate = env.get_template("pilot.html")
    for p in pilots:
        pilottemplate.stream(common, p=p, catalog=cat).dump(f'_out/pilot{p.pid}.html')

    newcomers = rank([p for p in pilots if p.newcomer])
    others = rank([p for p in pilots if not p.newcomer])
    env.get_template("index.html").stream(
        common,
        newcomers=newcomers,
        others=others,
        pilots=sorted(pilots, key=lambda p: p.name),
        turn_stats=turn_stats(pilots),
        newcomer_percent=round(config.NEWCOMER_SHARE * 100),
        achievement_count=len(achievements.all_achievements),
    ).dump('_out/index.html')

    # The achievements: an overview, and a page per group
    env.get_template("abzeichen.html").stream(common, catalog=cat, current=None).dump('_out/abzeichen.html')
    grouptemplate = env.get_template("gruppe.html")
    for g in achievements.groups:
        grouptemplate.stream(common, catalog=cat, current=g).dump(f'_out/{group_url(g)}')

    # Machine-readable results, e.g. for archiving
    with open('_out/data.json', 'w', encoding='utf-8') as f:
        json.dump({
            'season': config.SEASON,
            'updated': now,
            'rankings': {
                name: [{'rank': r, 'pid': p.pid, 'name': p.name, 'score': p.score,
                        'achievements': [a.id for a, _ in p.this_season]}
                       for r, p in ranking]
                for name, ranking in [('newcomers', newcomers), ('others', others)]
            },
        }, f, ensure_ascii=False, indent=1)

    print(f"Wrote website: {len(pilots)} pilots ({len(newcomers)} newcomers), "
          f"{len(season_flights)} flights this season, {len(flights)} in history")

if __name__ == "__main__":
    main()
