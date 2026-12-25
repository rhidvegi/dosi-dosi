#!/bin/bash
# Back to dosi-dosi after leaving it with the X in the header.
# Run it from the MiSTer Scripts menu: it starts dosi-dosi again and reloads the
# menu core, and dosi-dosi appears in a few seconds.
mkdir -p /media/fat/dosi-dosi
touch /tmp/dosi-dosi-reopen
setsid python3 /media/fat/Scripts/dosi-dosi.py --boot >> /media/fat/dosi-dosi/dosi-dosi.log 2>&1 < /dev/null &
sleep 2
echo "load_core /media/fat/menu.rbf" > /dev/MiSTer_cmd
