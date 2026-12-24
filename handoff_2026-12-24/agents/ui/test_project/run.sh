#!/bin/sh
# Sync the module into the test project, parse-check, run the tests, render screenshots.
# Usage: ./run.sh [shots|test|all]   (default all)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
GODOT=/home/claude/godot/Godot_v4.8-stable_linux.x86_64
cp "$HERE"/../ui_kit.gd "$HERE"/../licence_office_ui.gd "$HERE"/../real_estate_ui.gd "$HERE/ui/"
cd "$HERE"
[ -d .godot ] || timeout 120 nice -n 10 $GODOT --headless --import >/dev/null 2>&1 || true
MODE=${1:-all}
if [ "$MODE" = test ] || [ "$MODE" = all ]; then
  timeout 120 nice -n 10 $GODOT --headless -s res://tests/test_ui.gd 2>&1 | grep -v "^Godot Engine\|^$"
fi
if [ "$MODE" = shots ] || [ "$MODE" = all ]; then
  for c in licence_locked licence_confirm licence_on_duty estate_list estate_confirm estate_owned estate_owned_empty hud_bubble_toast; do
    timeout 90 nice -n 10 xvfb-run -a -s "-screen 0 1280x720x24" $GODOT --rendering-driver vulkan --rendering-method mobile --audio-driver Dummy \
      --resolution 1280x720 -- --case=$c --shot="$HERE/../screenshots/$c.png" 2>&1 | grep "SCRIPT ERROR\|^ERROR" || true
  done
  echo "screenshots in $HERE/../screenshots"
fi
