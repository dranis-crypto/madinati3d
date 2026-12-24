#!/usr/bin/env python3
"""Build manifest.json for Madinati3D content packs (DRAFT).

usage: make_manifest.py <dist_dir> <release_tag> [--min-app-code 36]
  <dist_dir> holds the exported packs named <name>-<version>.zip (e.g. hospital-3.zip, characters-1.zip).
  Writes <dist_dir>/manifest.json with size + sha256 + GitHub release download URL for each pack.
Pack order (= mount order in the game) and Arabic titles come from PACKS below; patches go last.
"""
import hashlib, json, os, re, sys

REPO = "dranis-crypto/madinati3d-content"
ENGINE = "4.8"
PACKS = [  # name, Arabic title, requires
    ("hospital", "المستشفى", []),
    ("characters", "الشخصيات", []),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    dist, tag = sys.argv[1], sys.argv[2]
    min_app = int(sys.argv[sys.argv.index("--min-app-code") + 1]) if "--min-app-code" in sys.argv else 36
    files = {m.group(1): (int(m.group(2)), f) for f in os.listdir(dist)
             if (m := re.fullmatch(r"([a-z0-9_]+)-(\d+)\.(zip|pck)", f))}
    out = []
    for name, title, req in PACKS:
        if name not in files:
            continue
        ver, fn = files[name]
        p = os.path.join(dist, fn)
        if os.path.getsize(p) >= 2 * 1024 ** 3:
            sys.exit(f"{fn}: GitHub release assets must be under 2 GiB")
        out.append({"name": name, "version": ver, "title_ar": title, "file": fn,
                    "size": os.path.getsize(p), "sha256": sha256(p),
                    "url": f"https://github.com/{REPO}/releases/download/{tag}/{fn}",
                    "requires": req})
    m = {"format": 1, "engine": ENGINE, "min_app_code": min_app, "packs": out}
    with open(os.path.join(dist, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    for e in out:
        print(f"{e['file']:28s} {e['size'] / 2**20:7.1f} MB  {e['sha256'][:16]}")


if __name__ == "__main__":
    main()
