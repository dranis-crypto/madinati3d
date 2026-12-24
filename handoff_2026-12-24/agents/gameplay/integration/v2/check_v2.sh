#!/bin/sh
# Compile check of main_patched_v2.gd in a SCRATCH project (never touches /home/claude/godot/game: Godot writes .godot/).
# Copies: game project.godot + scripts/character (CharacterRig, SitPoint, CharacterLook), res://ui, res://jobs, the font.
# Steps: --import (builds the global class cache for the class_name scripts), then --check-only on main.gd,
# then a negative control (a deliberately broken copy must FAIL, proving the check really compiles the file).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
GP="$(cd "$HERE/../.." && pwd)"                       # agents/gameplay
GAME=/home/claude/godot/game
GODOT="${GODOT:-/home/claude/godot/Godot_v4.8-stable_linux.x86_64}"
S="$HERE/scratch_check"
rm -rf "$S"; mkdir -p "$S/scripts" "$S/fonts" "$S/.home"
cp "$GAME/project.godot" "$S/"
cp -r "$GAME/scripts/character" "$S/scripts/"
cp -r "$GP/jobs" "$S/jobs"
cp -r "$GP/test_project/ui" "$S/ui"                   # identical to agents/ui/*.gd (checked by cmp in the report)
cp "$GP/test_project/fonts/IBMPlexSansArabic-Bold.ttf" "$S/fonts/"
cp "$GP/integration/main_patched_v2.gd" "$S/main.gd"
export XDG_DATA_HOME="$S/.home/data" XDG_CONFIG_HOME="$S/.home/config" XDG_CACHE_HOME="$S/.home/cache"
ulimit -v 2500000
nice -n 10 "$GODOT" --headless --path "$S" --import > "$S/import.log" 2>&1
nice -n 10 "$GODOT" --headless --path "$S" --check-only --script res://main.gd > "$S/check.log" 2>&1
CODE=$?
grep -qE "SCRIPT ERROR|Parse Error|Compile Error|Failed to load" "$S/check.log" && CODE=1
echo "check-only main_patched_v2.gd: exit $CODE"; cat "$S/check.log"
# negative control
sed 's/var jobs_bridge: JobsBridge = null/var jobs_bridge: JobsBridgeTypo = null/' "$S/main.gd" > "$S/main_broken.gd"
nice -n 10 "$GODOT" --headless --path "$S" --check-only --script res://main_broken.gd > "$S/check_broken.log" 2>&1
NEG=$?
grep -qE "SCRIPT ERROR|Parse Error|Compile Error" "$S/check_broken.log" && NEG=1
echo "negative control (must be non-zero): exit $NEG"; grep -m2 -E "ERROR|Error" "$S/check_broken.log"
[ "$CODE" -eq 0 ] && [ "$NEG" -ne 0 ]
