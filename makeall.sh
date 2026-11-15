#!/usr/bin/env bash

set -e

./prepare.sh
./fetch-flights.sh
./fetch-igc.sh
./analyze.py

./map.py
./website.py
./check-links.py
