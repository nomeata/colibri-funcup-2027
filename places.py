# Places that can be reached for an achievement.
#
# The analysis records, for every flight, the closest approach to each place
# (horizontal distance in meters). Whether that counts is decided by the radius
# here, which is only used when evaluating achievements, so the radius can be
# changed without re-analysing all flights. Adding a place or moving it
# triggers a re-analysis.

from dataclasses import dataclass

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
    Place("kandel", "Kandel", 48.06255, 8.01132, 500),
]

def fingerprint():
    # only what the analysis depends on
    return [(p.id, p.lat, p.lon) for p in places]
