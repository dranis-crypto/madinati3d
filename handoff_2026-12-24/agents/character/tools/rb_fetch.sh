#!/bin/bash
# Fetch Microsoft Rocketbox (MIT) files by repo path into DEST, keeping the repo-relative path.
# usage: rb_fetch.sh DEST path1 path2 ...   (paths relative to repo root, e.g. Assets/Animations/...)
DEST=$1; shift
for p in "$@"; do
  out="$DEST/$p"; [ -s "$out" ] && continue
  mkdir -p "$(dirname "$out")"
  url="https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/$(echo "$p" | sed 's/ /%20/g')"
  timeout 300 curl -sfL -o "$out" "$url" || { echo "FAIL $p"; rm -f "$out"; }
done
