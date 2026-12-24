#!/bin/sh
# Runs the jobs unit tests headless. Keeps every Godot side file inside this folder.
# Exit code 0 = all PASS. Also fails if the engine printed any SCRIPT ERROR / parse error.
HERE="$(cd "$(dirname "$0")" && pwd)"
GODOT="${GODOT:-/home/claude/godot/Godot_v4.8-stable_linux.x86_64}"
export XDG_DATA_HOME="$HERE/.home/data" XDG_CONFIG_HOME="$HERE/.home/config" XDG_CACHE_HOME="$HERE/.home/cache"
mkdir -p "$XDG_DATA_HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
LOG="$HERE/test_output.log"
nice -n 10 "$GODOT" --headless --path "$HERE" --import >/dev/null 2>&1
nice -n 10 "$GODOT" --headless --path "$HERE" -s res://tests/run_tests.gd 2>&1 | tee "$LOG"
CODE=$?
if grep -qE "SCRIPT ERROR|Parse Error|Failed to load script|Compile Error" "$LOG"; then
	echo "RESULT: FAIL (engine reported script errors, see test_output.log)"; exit 1
fi
grep -q "^RESULT: ALL PASS" "$LOG" || exit 1
exit 0
