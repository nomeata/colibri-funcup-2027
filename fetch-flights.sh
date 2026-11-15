#!/usr/bin/env bash

set -e

# The API returns at most 500 flights per request
limit=500
# the whole history window, up to the end of the season (or today)
from=$(python3 -c 'import config; print(config.HISTORY_START.strftime("%-d.%-m.%Y"))')
to=$(python3 -c 'import config, datetime; print(min(config.SEASON_END, datetime.date.today()).strftime("%-d.%-m.%Y"))')
# seconds to wait between requests
throttle=${THROTTLE:-0.5}

rm -f _tmp/flights-*.json.tmp

echo "flights.json: fetching flights from $from to $to"
s=0
while true
do
wget \
    --no-verbose \
	--load-cookies _tmp/cookies.txt \
	--save-cookies _tmp/cookies.txt \
        --keep-session-cookies \
    "https://de.dhv-xc.de/api/fli/flights?d0=$from&d1=$to&fkto%5B%5D=9306&fkto%5B%5D=11362&clubde%5B%5D=130&navpars=%7B%22start%22%3A$s%2C%22limit%22%3A$limit%7D" \
	-O _tmp/flights-$s.json.tmp
total=$(jq '.meta.totalCount' < _tmp/flights-$s.json.tmp)
s=$((s + limit))
if [ "$s" -ge "$total" ]; then break; fi
sleep "$throttle"
done

jq -s 'map (.data) | flatten | unique_by(.IDFlight)' _tmp/flights-*.json.tmp > _tmp/flights.json.tmp

echo -n "Flights before opt-out: "
jq 'length' < _tmp/flights.json.tmp
if [ "$(jq 'length' < _tmp/flights.json.tmp)" -ne "$total" ]; then
  echo "Warning: expected $total flights"
fi
# pilot opt-out
# jq 'map(select(.FKPilot != "1284" or (.IDFlight|tonumber) <= 1908028))' < _tmp/flights.json.tmp > _tmp/flights.json
# jq 'map(select(.FKPilot != 1284))' < _tmp/flights.json.tmp > _tmp/flights.json
cat < _tmp/flights.json.tmp > _tmp/flights.json
echo -n "Flights after opt-out: "
jq 'length' < _tmp/flights.json
