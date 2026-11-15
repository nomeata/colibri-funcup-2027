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
    description: str

places = [
    Place("schauinsland", "Schauinsland-Gipfel", 47.91133, 7.89900, 200,
          "Der Gipfel mit dem Eugen-Keidel-Turm, etwa 700 m östlich vom Startplatz."),
    Place("kybfelsen", "Kybfelsen", 47.96083, 7.88495, 300,
          "Der Aussichtsfelsen über Günterstal."),
    Place("wonnhalde", "Wonnhalde", 47.97249, 7.84598, 300,
          "Die Wiese an der Wonnhalde, zwischen Günterstal und der Wiehre."),
    Place("rosskopf", "Roßkopf", 48.01020, 7.90254, 900,
          "Der Hausberg mit den Windrädern, nordöstlich von Freiburg."),
    Place("muenster", "Freiburger Münster", 47.99555, 7.85292, 375,
          "Einmal über die Altstadt, das Münster von oben sehen."),
    Place("feldberg", "Feldberg", 47.87370, 8.00410, 500,
          "Der höchste Gipfel des Schwarzwalds."),
    Place("kandel", "Kandel", 48.06255, 8.01132, 500,
          "Der Kandelgipfel bei Waldkirch."),
]

def fingerprint():
    # only what the analysis depends on
    return [(p.id, p.lat, p.lon) for p in places]
