#!/usr/bin/env python3

# Internal statistics to calibrate the achievements; not part of the website.
#
# For each tier: the share of flights that reach at least that tier (so
# including flights that earn a higher one), the ratio to the previous
# tier, and the share of pilots that reached it at least once. Ideally,
# the ratios are similar across tiers and groups. As only some flights are
# cross-country flights, the first tier of a group can be rare, and the
# ratios between tiers are the more telling number.
#
# Uses all flights in the history window.

import achievements
from achievements import TieredGroup, SimpleGroup
import website

flights = website.load_flights()
pilots = {}
for f in flights:
    pilots.setdefault(f.pid, []).append(f)
print(f"{len(flights)} flights, {len(pilots)} pilots\n")

def pct(n, d):
    return f"{100 * n / d:5.1f}%" if d else "    -"

for g in achievements.groups:
    print(f"{g.name}")
    if isinstance(g, TieredGroup):
        values = {f.id: g.value(f) for f in flights}
        prev = None
        print(f"  {'':22s} {'Schwelle':>9s} {'Flüge':>7s} {'/vorige':>7s} {'Piloten':>7s}")
        for a, t in zip(g.achievements, g.thresholds):
            n = sum(1 for f in flights if values[f.id] is not None and values[f.id] >= t)
            np = sum(1 for fs in pilots.values()
                     if any(values[f.id] is not None and values[f.id] >= t for f in fs))
            ratio = pct(n, prev) if prev is not None else ""
            print(f"  {a.title:22s} {t:>9} {pct(n, len(flights))} {ratio:>7s} {pct(np, len(pilots))}")
            prev = n
    else:
        for a in g.achievements:
            pred = g.predicates[a.id]
            hits = {f.id for f in flights if pred(f)}
            np = sum(1 for fs in pilots.values() if any(f.id in hits for f in fs))
            print(f"  {a.title:22s} {pct(len(hits), len(flights))} der Flüge, {pct(np, len(pilots))} der Piloten")
    print()
