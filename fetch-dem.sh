#!/usr/bin/env bash

# Ground elevation (SRTM, 1 arc-second) for the region we fly in, used to
# compute heights above ground. Tiles are 1°×1°; flights outside of them
# simply get no height above ground.

set -e

mkdir -p _dem

for tile in N47E007 N47E008 N47E009 N47E010 N48E007 N48E008 N48E009 N48E010; do
  if [ ! -e "_dem/$tile.hgt" ]; then
    echo "$tile: fetching"
    wget --no-verbose \
      "https://s3.amazonaws.com/elevation-tiles-prod/skadi/${tile:0:3}/$tile.hgt.gz" \
      -O "_dem/$tile.hgt.gz"
    gunzip -f "_dem/$tile.hgt.gz"
    sleep 1
  fi
done
