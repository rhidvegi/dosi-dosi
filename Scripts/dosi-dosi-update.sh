#!/bin/bash
# Runs Update All, then marks the cores and games that arrived with it as new
# (dosi-dosi shows them with a "new" badge).
exec bash "$(dirname -- "$0")/dosi-dosi-tools.sh" update
