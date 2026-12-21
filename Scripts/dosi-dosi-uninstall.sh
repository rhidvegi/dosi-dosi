#!/bin/bash
# Removes dosi-dosi and everything it added (start entry, early start, settings,
# logs) and restores what it changed in MiSTer.ini, then restarts with the stock
# menu. The same as Settings > Uninstall in the menu.
python3 /media/fat/Scripts/dosi-dosi.py --uninstall
