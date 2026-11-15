# Places that can be reached for an achievement.
#
# The analysis records, for every flight, the closest approach to each place
# (horizontal distance in meters). Whether that counts is decided by the radius
# here, which is only used when evaluating achievements, so the radius can be
# changed without re-analysing all flights. Adding a place or moving it
# triggers a re-analysis.

import math
from dataclasses import dataclass

import config

@dataclass(frozen=True)
class Place:
    id: str
    name: str
    lat: float
    lon: float
    radius: int  # meters

places = [
    Place("schauinsland", "Schauinsland-Gipfel", 47.91133, 7.89900, 200),
    Place("kybfelsen", "Kybfelsen", 47.96083, 7.88495, 300),
    Place("wonnhalde", "Wonnhalde", 47.97249, 7.84598, 300),
    Place("rosskopf", "Roßkopf", 48.01020, 7.90254, 900),
    Place("muenster", "Freiburger Münster", 47.99555, 7.85292, 375),
    Place("feldberg", "Feldberg", 47.87370, 8.00410, 500),
    Place("kandel", "Kandel", 48.06255, 8.01132, 800),
    Place("belchen", "Belchen", 47.82249, 7.83300, 500),
    Place("blauen", "Blauen", 47.77733, 7.70124, 500),
    Place("schneeburg", "Schneeburg", 47.96063, 7.79803, 400),
    Place("notschrei", "Notschrei", 47.87626, 7.90965, 400),
    Place("horben", "Horben", 47.93522, 7.85832, 400),
    Place("luisenhoehe", "Luisenhöhe", 47.94649, 7.85561, 250),
    Place("dreisamstadion", "Dreisamstadion", 47.98893, 7.89299, 250),
    Place("stpeter", "St. Peter", 48.01610, 8.03180, 400),
    Place("stmaergen", "St. Märgen", 48.00621, 8.09190, 400),
    Place("staufen", "Staufen", 47.88159, 7.73185, 400),
    Place("ravenna", "Ravennaschlucht", 47.91736, 8.07439, 300),
    Place("sttrudpert", "St. Trudpert", 47.86323, 7.80292, 300),
    Place("hinterwaldkopf", "Hinterwaldkopf", 47.91897, 8.01678, 400),
    Place("baerental", "Bärental", 47.86987, 8.09548, 400),
    Place("titisee", "Titisee", 47.89850, 8.14750, 1000),
    Place("schluchsee", "Schluchsee", 47.83429, 8.12950, 500),
    Place("eduardshoehe", "Eduardshöhe", 47.91129, 7.86158, 250),
    Place("taubenkopf", "Taubenkopf", 47.93423, 7.88982, 300),
    Place("vicky", "Vickys Gaststätte", 47.97915, 7.81872, 150),
]

# listed from near to far, as seen from the takeoff at the Schauinsland
places.sort(key=lambda p: math.hypot(p.lat - config.SCHAUI[0],
                                     (p.lon - config.SCHAUI[1]) * math.cos(math.radians(p.lat))))

def fingerprint():
    # only what the analysis depends on
    return sorted((p.id, p.lat, p.lon) for p in places)
