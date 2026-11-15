#!/usr/bin/env bash

set -e

mkdir -p _out
./fetch-dem.sh
./login.sh
