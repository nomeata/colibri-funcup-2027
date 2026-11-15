# Season configuration

import datetime
import os

# The season being scored. Can be overridden to look at past seasons, e.g.
#   FUNCUP_SEASON=2027 ./website.py
SEASON = int(os.environ.get("FUNCUP_SEASON", "2026"))

# The edition shown on the pages (title, logo). Usually the season, but
# while we try out the 2027 rules on the 2026 data, it differs.
EDITION = int(os.environ.get("FUNCUP_EDITION", "2027"))

# How many years (including the current season) count as a pilot's
# “lifetime”.
HISTORY_YEARS = 5
FIRST_YEAR = SEASON - HISTORY_YEARS + 1

SEASON_START = datetime.date(SEASON, 1, 1)
SEASON_END = datetime.date(SEASON, 12, 31)
HISTORY_START = datetime.date(FIRST_YEAR, 1, 1)

# A pilot is a newcomer if more than this share of their flights in the
# history window are from this season.
NEWCOMER_SHARE = 0.6

# Home base, for maps
SCHAUI = (47.90982, 7.88921)
# the official landing field (from the club's map)
SCHAUI_LANDING = (47.93329, 7.86509)
# the official takeoff and landing at the Lindenberg (from the club's map)
LINDENBERG = (47.99858, 8.00690)
LINDENBERG_LANDING = (47.99184, 8.01194)

GITHUB_URL = "https://github.com/nomeata/colibri-funcup-2027"
