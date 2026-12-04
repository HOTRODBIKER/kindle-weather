#!/bin/sh
# Kindle 4/5 (D01100) weather display loop.
# Copy to /mnt/us/weather/weather.sh on the Kindle and run it (see README).
#
# EDIT THIS: the address of weather.png published by GitHub Pages.
# Use http:// if the old Kindle cannot negotiate the https connection;
# GitHub Pages redirects http to https, so if that fails see README troubleshooting.
URL="https://YOUR-USERNAME.github.io/kindle-weather/weather.png"

REFRESH=1800            # seconds between updates (30 min)
DIR=/mnt/us/weather
IMG=$DIR/weather.png
TMP=$DIR/weather.new.png

mkdir -p "$DIR"

# Keep the Kindle from showing the screensaver (this also keeps Wi-Fi alive).
# powerd must stay running for this to work, so don't stop it.
lipc-set-prop -- com.lab126.powerd preventScreenSaver 1 2>/dev/null

while true; do
    if wget -q -T 30 -O "$TMP" "$URL" && [ -s "$TMP" ]; then
        mv "$TMP" "$IMG"
        eips -c            # clear the screen to cut ghosting
        eips -g "$IMG"     # draw the PNG
    else
        rm -f "$TMP"
        # Show a small notice on the bottom text row but keep the last image.
        eips 0 38 "Update failed $(date +%H:%M)"
    fi
    sleep "$REFRESH"
done
