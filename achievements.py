# The achievements (“Abzeichen”) and how flights earn them.
#
# Achievements come in groups. In a tiered group (e.g. flight time), a flight
# earns only the highest tier it reaches, so the lower tiers can still be
# earned with other flights. In other groups, a flight can earn any number of
# achievements.
#
# Everything shown to pilots is in German.

import datetime
import json
import math
import re
from dataclasses import dataclass, field

from analyze import zigzag
from places import places

# For the summit landing (see fetch-peaks.py)
with open("gipfel.json", encoding="utf-8") as f:
    SUMMITS = json.load(f)
SUMMIT_DISTANCE = 1000  # meters
SUMMIT_BELOW = 100      # meters

# The emergency landing field below the Schauinsland takeoff
HOLZSCHLAEGERMATTE = (47.91505, 7.87965)
HOLZSCHLAEGERMATTE_RADIUS = 300  # meters

TIERS = ["Holz", "Bronze", "Silber", "Gold", "Platin"]

@dataclass
class Achievement:
    id: str
    group: "Group"
    title: str
    description: str | None  # the rule, unless the title says it all
    glyph: str              # see icons.py
    tier: int | None = None  # index into TIERS, for tiered groups
    label: str | None = None  # short text drawn into the icon
    note: str | None = None   # details beyond the (short) rule in the description
    detail: object = None     # flight -> what is worth showing about the flight that earned it

@dataclass
class Group:
    id: str
    name: str
    description: str
    color: str              # icon color of untiered achievements
    achievements: list = field(default_factory=list)

    def evaluate(self, flight):
        raise NotImplementedError

class TieredGroup(Group):
    def __init__(self, id, name, description, color, glyph, value, thresholds, titles, describe,
                 detail=None):
        super().__init__(id, name, description, color)
        self.value = value
        self.thresholds = thresholds
        assert len(thresholds) == len(TIERS) == len(titles)
        for i, (t, title) in enumerate(zip(thresholds, titles)):
            self.achievements.append(Achievement(
                f"{id}-{i+1}", self, title, describe(t), glyph, tier=i, detail=detail))

    def evaluate(self, flight):
        v = self.value(flight)
        if v is None:
            return []
        reached = [a for a, t in zip(self.achievements, self.thresholds) if v >= t]
        return reached[-1:]

class SimpleGroup(Group):
    def __init__(self, id, name, description, color, items, details={}):
        super().__init__(id, name, description, color)
        self.predicates = {}
        for (aid, title, desc, glyph, label, pred, *note) in items:
            a = Achievement(f"{id}-{aid}", self, title, desc, glyph, label=label,
                            note=note[0] if note else None, detail=details.get(aid))
            self.achievements.append(a)
            self.predicates[a.id] = pred

    def evaluate(self, flight):
        return [a for a in self.achievements if self.predicates[a.id](flight)]


# Derived flight properties

class Flight:
    """A flight as seen by the achievement rules: DHV metadata plus our analysis."""

    def __init__(self, meta, analysis, comments):
        self.meta = meta
        self.a = analysis
        self.comments = comments
        self.id = str(meta['IDFlight'])
        self.pid = str(meta['FKPilot'])
        # DHV reports local time
        self.start = datetime.datetime.fromisoformat(meta['FlightStartTime'])
        self.date = self.start.date()
        # set by prepare()
        self.pioneer_sectors = []
        self.first_of_year = False
        self.alone_that_day = False
        self.streak_start = self.date  # first of the days in a row with flights, up to this one
        self.first_that_day = True  # the pilot's first flight that day

    @property
    def duration(self):
        return int(self.meta['FlightDuration'])

    def task_km(self, kind):
        if self.meta['BestTaskTypeKey'] == kind:
            return self.meta['BestTaskDistance'] / 1000
        return None

    @property
    def max_alt(self):
        return self.meta['MaxAltitude']

    @property
    def turns(self):
        if not self.a: return (0, 0)
        return (self.a['left_turns'], self.a['right_turns'])

    @property
    def _alts(self):
        return [e[1] for e in self.a['extrema']] if self.a else []

    @property
    def elevation_gain(self):
        alts = self._alts
        return sum(max(0, b - a) for a, b in zip(alts, alts[1:]))

    def thermals(self, height=300):
        """Climbs of at least height, separated by sinking at least height."""
        alts = self._alts
        z = zigzag(alts, height)
        return sum(1 for i, j in zip(z, z[1:]) if alts[j] - alts[i] >= height)

    def low_saves(self, **kwargs):
        return len(self.low_save_points(**kwargs))

    def low_save_points(self, agl=100, drop=500, climb=500):
        """
        (height above ground, seconds since start) of the lowest point of
        each time the pilot was below agl
        meters above ground, having lost at least drop meters before, and
        climbed at least climb meters afterwards. Several such moments in
        the same trough (as seen with a hysteresis of climb) count once.
        """
        if not self.a or self.a['ground_offset'] is None:
            return []
        ex = self.a['extrema']
        alts = self._alts
        z = zigzag(alts, climb)
        troughs = {}
        for j, (t, alt, h) in enumerate(ex):
            if h is None or h >= agl:
                continue
            if max(alts[:j+1]) - alt >= drop and max(alts[j:]) - alt >= climb:
                # which trough of the coarse zigzag is this in?
                trough = sum(1 for k in z if k <= j)
                troughs[trough] = min((h, t), troughs.get(trough, (h, t)))
        return list(troughs.values())

    @property
    def circles(self):
        """Number of circles, not counting landing circles (see analyze.py)."""
        return sum(self.turns)

    def landed_near(self, point, radius):
        if not self.a or 'landing' not in self.a:
            return False
        lat, lon, _ = self.a['landing']
        return math.hypot((lat - point[0]) * 111195,
                          (lon - point[1]) * 111195 * math.cos(math.radians(lat))) <= radius

    @property
    def summit(self):
        """The summit the flight landed on, if any (the closest)."""
        if not self.a or 'landing' not in self.a or self.a['landing'][2] is None:
            return None
        lat, lon, ground = self.a['landing']
        k = math.cos(math.radians(lat))
        best = None
        for s in SUMMITS:
            d = math.hypot((s['lat'] - lat) * 111195, (s['lon'] - lon) * 111195 * k)
            if d <= SUMMIT_DISTANCE and ground >= s['height'] - SUMMIT_BELOW and (not best or d < best[0]):
                best = (d, s)
        return best and best[1]['name']

    @property
    def sektoren(self):
        return self.a['sektoren'] if self.a else []

    @property
    def is_hike(self):
        # At the Lindenberg, every flight is a hike
        return self.meta['TakeoffWaypointName'] == "Schauinsland" and any(str(c['FKAuthor']) == self.pid and hike_re.search(c['CommentText'])
                   for c in self.comments)

    @property
    def has_photos(self):
        return int(self.meta['HasPhotos']) > 0

    def reached(self, place):
        return bool(self.a) and self.a['place_distance'].get(place.id, 1e9) <= place.radius

hike_re = re.compile(r'\bhike\b', re.IGNORECASE)


def fmt_duration(s):
    h, m = divmod(s // 60, 60)
    if h == 0: return f"{m} Minuten"
    if m == 0: return "1 Stunde" if h == 1 else f"{h} Stunden"
    return f"{h}:{m:02} Stunden"

def fmt_decimal(x, digits=1):
    return f"{x:.{digits}f}".replace(".", ",")

def fmt_plural(n, one, many):
    return f"{n} {one if n == 1 else many}"

def fmt_list(xs):
    return ", ".join(xs[:-1]) + " und " + xs[-1] if len(xs) > 1 else "".join(xs)

def fmt_km(km):
    return f"{km} km"

# Platin: one more than the longest streak so far (11 days, in 2023)
STREAK_DAYS = [2, 3, 5, 7, 12]

def streak_days(f):
    return (f.date - f.streak_start).days + 1

MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]

def task_group(id, name, kind, color, glyph, thresholds, titles, what):
    # what comes with its article
    return TieredGroup(
        id, name,
        f"Gewertet wird die Strecke im DHV-XC, wenn die beste Wertung des Fluges {what} ist.",
        color, glyph,
        lambda f: f.task_km(kind),
        thresholds, titles,
        lambda t: f"{what[0].upper()}{what[1:]} ab {fmt_km(t)}.",
        lambda f: f"{fmt_decimal(f.task_km(kind))} km",
    )

groups = [
    SimpleGroup(
        "besonderes", "Besonderes",
        "Was sonst noch auffällt.",
        "#37474f",
        [
            ("lowsave", "Low Save",
             "Nach 500 m Höhenverlust unter 100 m über Grund, dann wieder 500 m Steigen.", "lowsave", None,
             lambda f: f.low_saves() > 0),
            ("hoch", "Fahrstuhl hoch", "Mindestens 5 m/s Steigen.", "elevator", None,
             lambda f: (f.meta['MaxClimb'] or 0) >= 5),
            ("runter", "Fahrstuhl runter", "Mindestens 5 m/s Sinken.", "elevator-down", None,
             lambda f: (f.meta['MinClimb'] or 0) <= -5),
            ("spiraler", "Spiraler", "Mindestens 10 m/s Sinken.", "spiral", None,
             lambda f: (f.meta['MinClimb'] or 0) <= -10),
            ("gleiter", "Langer Gleiter",
             "Mindestens 15 Minuten ohne einen Kreis.", "glider", None,
             lambda f: f.duration >= 15*60 and f.a is not None and f.circles == 0,
             "Kreise im Landeanflug (unter 200 m über dem Landeplatz, nach dem letzten Steigen) zählen nicht."),
            ("weitergleiter", "Weiter Gleiter",
             "Mindestens 7 km vom Start weg, ohne einen Kreis.", "glide-far", None,
             lambda f: f.a is not None and f.a['max_dist_takeoff'] >= 7000 and f.circles == 0,
             "Kreise im Landeanflug (unter 200 m über dem Landeplatz, nach dem letzten Steigen) zählen nicht."),
            ("pionier", "Pionier",
             "Als Erster des Jahres in einen Sektor fliegen.", "flag", None,
             lambda f: bool(f.pioneer_sectors)),
            ("erster", "Erster!",
             "Erster Flug des Jahres im Funcup.", "podium", None,
             lambda f: f.first_of_year),
            ("eigenbroetler", "Eigenbrötler",
             "Als Einziger an diesem Tag.", "bread", None,
             lambda f: f.alone_that_day),
            ("gipfel", "Gipfelstürmer",
             "Landung auf einem Gipfel.", "summit", None,
             lambda f: f.summit is not None,
             f"Höchstens {SUMMIT_DISTANCE // 1000} km vom Gipfel und höchstens {SUMMIT_BELOW} m tiefer. "
             "Gipfel sind die mit Namen in OpenStreetMap, ab 1000 m und ohne höheren Gipfel im Umkreis von 1,5 km. Der Schauinsland zählt nicht."),
            ("holzschlaeger", "Holzschlägermatte",
             "Landung auf der Holzschlägermatte.", "axe", None,
             lambda f: f.landed_near(HOLZSCHLAEGERMATTE, HOLZSCHLAEGERMATTE_RADIUS)),
            ("hike", "Hike & Fly",
             "Start am Schauinsland, „hike“ im eigenen Kommentar.", "hike", None,
             lambda f: f.is_hike),
            ("fotos", "Fotograf", "Fotos im DHV-XC.", "camera", None,
             lambda f: f.has_photos),
        ],
        {
            # the terrain model is not precise to a few meters
            "lowsave": lambda f: (lambda h: f"bis auf {h} m über Grund" if h >= 10 else "fast am Boden")(
                min(f.low_save_points())[0]),
            "hoch": lambda f: f"{fmt_decimal(f.meta['MaxClimb'])} m/s",
            "runter": lambda f: f"{fmt_decimal(-f.meta['MinClimb'])} m/s",
            "spiraler": lambda f: f"{fmt_decimal(-f.meta['MinClimb'])} m/s",
            "gleiter": lambda f: fmt_duration(f.duration),
            "weitergleiter": lambda f: f"{fmt_decimal(f.a['max_dist_takeoff'] / 1000)} km vom Start",
            "gipfel": lambda f: f.summit,
            "pionier": lambda f: ("Sektor " if len(f.pioneer_sectors) == 1 else "Sektoren ")
                                 + ", ".join(f.pioneer_sectors),
        },
    ),
    TieredGroup(
        "flugzeit", "Flugzeit",
        "Die Flugzeit laut DHV-XC.",
        "#1565c0",
        "clock",
        lambda f: f.duration,
        [30*60, 60*60, 2*60*60, 4*60*60, 6*60*60],
        ["Halbe Stunde", "Stundenflug", "Ein Film lang", "Eine Oper lang", "Sitzfleisch"],
        lambda t: f"Mindestens {fmt_duration(t)} Flugzeit.",
        lambda f: fmt_duration(f.duration),
    ),
    TieredGroup(
        "hoehe", "Höhe",
        "Die maximale Höhe (über dem Meer) laut DHV-XC.",
        "#00838f",
        "altitude",
        lambda f: f.max_alt,
        [1500, 1900, 2250, 2600, 3000],
        ["Über dem Gipfel", "Höhenluft", "Wolkenkratzer", "Dünne Luft", "FL 99.9"],
        lambda t: f"Mindestens {t} m hoch.",
        lambda f: f"{f.max_alt} m",
    ),
    TieredGroup(
        "hoehenmeter", "Höhenmeter",
        "Die Summe aller Steigphasen eines Fluges (Schwankungen unter 20 m werden ignoriert).",
        "#00606a",
        "gain",
        lambda f: f.elevation_gain if f.a else None,
        [1000, 2000, 4000, 7000, 10000],
        ["Tausender", "Zweitausender", "Höhensammler", "Höhenfresser", "Über den Everest"],
        lambda t: f"Mindestens {t} Höhenmeter.",
        lambda f: f"{f.elevation_gain} Höhenmeter",
    ),
    TieredGroup(
        "thermik", "Thermiken",
        "Eine Thermik ist ein Steigen von mindestens 300 m. Für die nächste muss man erst wieder "
        "300 m absteigen, wer am Stück 600 m steigt, hat also eine Thermik.",
        "#e08600",
        "thermal",
        lambda f: f.thermals(300) if f.a else None,
        [1, 2, 5, 10, 15],
        ["Erster Bart", "Doppelpack", "Thermikjäger", "Bartsammler", "Thermikgott"],
        lambda t: "Mindestens eine Thermik." if t == 1 else f"Mindestens {t} Thermiken.",
        lambda f: fmt_plural(f.thermals(300), "Thermik", "Thermiken"),
    ),
    task_group("strecke", "Freie Strecke", "FREE_FLIGHT", "#c62828", "line",
               [10, 20, 50, 75, 100],
               ["Ausflug", "Streckenflug", "Weit weg", "Langstrecke", "Hunderter"],
               "eine freie Strecke"),
    task_group("flach", "Flaches Dreieck", "FREE_TRIANGLE", "#ad1457", "triangle",
               [10, 20, 50, 75, 100],
               ["Kleines Dreieck", "Dreieck", "Großes Dreieck", "Riesendreieck", "Hundert-Dreieck"],
               "ein flaches Dreieck"),
    task_group("fai", "FAI-Dreieck", "FAI_TRIANGLE", "#7b1fa2", "fai",
               [10, 20, 50, 75, 100],
               ["Kleines FAI", "FAI-Dreieck", "Großes FAI", "Riesen-FAI", "Hundert-FAI"],
               "ein FAI-Dreieck"),

    SimpleGroup(
        "orte", "Orte",
        "Man muss mit dem Track in den Kreis um den Ort auf der Karte fliegen (die Höhe ist egal).",
        "#6d4c41",
        [(p.id, p.name, None, "place-" + p.id, None,
          (lambda p: lambda f: f.reached(p))(p))
         for p in places],
    ),
    TieredGroup(
        "ortstour", "Ortstour",
        "Mehrere der Orte in einem Flug erreichen.",
        "#4e342e",
        "places",
        lambda f: sum(f.reached(p) for p in places) if f.a else None,
        [3, 5, 7, 9, 12],
        ["Dreierlei", "Sightseeing", "Rundreise", "Grand Tour", "Tour de Breisgau"],
        lambda t: f"Mindestens {t} der Orte erreichen.",
        # in the order they were visited
        lambda f: fmt_list([p.name for p in sorted(places, key=lambda p: f.a['place_time'][p.id])
                            if f.reached(p)]),
    ),
    SimpleGroup(
        "kreise", "Kreise",
        "Gezählt werden volle Kreise, ab 30 Kreisen in einem Flug. "
        "Kreise im Landeanflug (unter 200 m über dem Landeplatz, nach dem letzten Steigen) zählen nicht.",
        "#4527a0",
        [
            ("links", "Linksdreher", "Mindestens 30 Kreise, alle nach links.", "turn-left", None,
             lambda f: sum(f.turns) >= 30 and f.turns[1] == 0),
            ("rechts", "Rechtsdreher", "Mindestens 30 Kreise, alle nach rechts.", "turn-right", None,
             lambda f: sum(f.turns) >= 30 and f.turns[0] == 0),
            ("ausgeglichen", "Ausgeglichen",
             "Mindestens 30 Kreise, links und rechts höchstens 10% Unterschied.", "turn-both", None,
             lambda f: sum(f.turns) >= 30 and abs(f.turns[0] - f.turns[1]) <= 0.1 * sum(f.turns)),
        ],
        {aid: lambda f: f"{f.turns[0]} links, {f.turns[1]} rechts"
         for aid in ["links", "rechts", "ausgeglichen"]},
    ),
    SimpleGroup(
        "startplatz", "Startplätze",
        "Der Startplatz laut DHV-XC.",
        "#e65100",
        [
            ("schauinsland", "Schauinsland", None, "gondola", None,
             lambda f: f.meta['TakeoffWaypointName'] == "Schauinsland"),
            ("lindenberg", "Lindenberg", None, "chapel", None,
             lambda f: f.meta['TakeoffWaypointName'] == "Lindenberg"),
        ],
    ),
    SimpleGroup(
        "tageszeit", "Tageszeit",
        "Die Startzeit laut DHV-XC.",
        "#283593",
        [
            ("frueh", "Frühaufsteher", "Start vor 9 Uhr.", "sunrise", None,
             lambda f: f.start.hour < 9),
            ("mittag", "High Noon", "Start zwischen 11:45 und 12:15 Uhr.", "sun", None,
             lambda f: datetime.time(11, 45) <= f.start.time() <= datetime.time(12, 15)),
            ("abend", "Nachteule", "Start ab 18 Uhr.", "moon", None,
             lambda f: f.start.hour >= 18),
        ],
    ),
    TieredGroup(
        "serie", "Flugserie",
        "Mehrere Tage hintereinander fliegen. Es zählen nur die Flüge hier, also vom Schauinsland und vom Lindenberg.",
        "#00897b",
        "streak",
        # only the day a tier is reached, not again on the following days
        lambda f: streak_days(f) if f.first_that_day and streak_days(f) in STREAK_DAYS else None,
        STREAK_DAYS,
        ["Gleich nochmal", "Hattrick", "Flugwoche", "Volle Woche", "Dauerbrenner"],
        lambda t: f"An {t} Tagen hintereinander fliegen.",
        lambda f: f"{f.streak_start:%d.%m.} bis {f.date:%d.%m.}",
    ),
    SimpleGroup(
        "monat", "Monate",
        "Der Monat des Fluges.",
        "#546e7a",
        [(str(i+1), MONTHS[i], None, "calendar", str(i + 1),
          (lambda i: lambda f: f.date.month == i + 1)(i))
         for i in range(12)],
    ),
]

all_achievements = [a for g in groups for a in g.achievements]
by_id = {a.id: a for a in all_achievements}

def prepare(flights):
    """
    Achievements that depend on other flights: who was first in a sector, and
    who flew first at all, per calendar year, who flew alone that day, and the
    pilots' days in a row with flights. Expects the flights sorted by start time.
    """
    first = {}
    for f in flights:
        first.setdefault(f.date.year, f.start)
        f.first_of_year = f.start == first[f.date.year]
    seen = {}
    for f in flights:
        year_seen = seen.setdefault(f.date.year, set())
        f.pioneer_sectors = [s for s in f.sektoren if s not in year_seen]
        year_seen.update(f.sektoren)
    pilots_on = {}
    for f in flights:
        pilots_on.setdefault(f.date, set()).add(f.pid)
    for f in flights:
        f.alone_that_day = len(pilots_on[f.date]) == 1
    last = {}  # pilot -> their previous flight
    for f in flights:
        prev = last.get(f.pid)
        if prev and (f.date - prev.date).days <= 1:
            f.streak_start = prev.streak_start
        f.first_that_day = not (prev and prev.date == f.date)
        last[f.pid] = f

def evaluate(flight):
    """The achievements earned by this flight."""
    return [a for g in groups for a in g.evaluate(flight)]
