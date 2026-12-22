#!/usr/bin/env python3
"""Rewrite texture .import params in bulk (DRAFT - review, then run on a COPY or a git-tracked tree).

usage: set_import.py <project_dir> [--dry-run]
Rules (first match wins). Godot compress/mode: 0 Lossless, 1 Lossy, 2 VRAM Compressed, 4 Basis Universal.
After running: delete matching .godot/imported/* or run `godot --headless --path <project> --import`.
"""
import fnmatch, os, re, sys

RULES = [
    # pattern,                                   mode, size_limit, mipmaps, normal_map(0 auto,1 on,2 off)
    ("world/tokyo/map.png",                        0,   0,    False, 2),   # 2D minimap: keep exact pixels
    ("world/tokyo/hosp/sign_*.png",                0,   0,    True,  2),   # flat-colour signs: lossless is smaller than ETC2
    ("world/tokyo/hosp/plates*.png",               0,   0,    True,  2),
    ("world/tokyo/hospital_props_*nor*",           2,   512,  True,  1),
    ("world/tokyo/hospital_props_*",               2,   512,  True,  2),   # use 256 for small props (see REPORT)
    ("models/rb_*normal*",                         2,   1024, True,  1),
    ("models/rb_*",                                2,   1024, True,  2),
    ("models/car_logan*",                          2,   1024, True,  0),
    ("tex/plateau/*",                              2,   1024, True,  2),
    ("world/tokyo/hosp/*",                         2,   1024, True,  2),
    ("world/tokyo/hosp/x/*",                       2,   1024, True,  2),
    ("splash.png", None, None, None, None), ("icon.png", None, None, None, None),   # leave untouched
]


def main():
    root = sys.argv[1]; dry = "--dry-run" in sys.argv
    n = 0
    for d, _, fs in os.walk(root):
        if "/.godot" in d or "/build" in d:
            continue
        for f in fs:
            if not f.endswith(".import"):
                continue
            p = os.path.join(d, f); rel = os.path.relpath(p[:-7], root)
            t = open(p, encoding="utf-8").read()
            if 'importer="texture"' not in t:
                continue
            for pat, mode, lim, mips, nm in RULES:
                if fnmatch.fnmatch(rel, pat):
                    if mode is None:
                        break
                    t2 = re.sub(r"(?m)^compress/mode=.*$", f"compress/mode={mode}", t)
                    t2 = re.sub(r"(?m)^process/size_limit=.*$", f"process/size_limit={lim}", t2)
                    t2 = re.sub(r"(?m)^mipmaps/generate=.*$", f"mipmaps/generate={'true' if mips else 'false'}", t2)
                    t2 = re.sub(r"(?m)^compress/normal_map=.*$", f"compress/normal_map={nm}", t2)
                    t2 = re.sub(r"(?m)^detect_3d/compress_to=.*$", "detect_3d/compress_to=0", t2)
                    if t2 != t:
                        n += 1
                        print(("[dry] " if dry else "") + f"{rel}: mode={mode} limit={lim}")
                        if not dry:
                            open(p, "w", encoding="utf-8").write(t2)
                    break
    print(n, "files", "would change" if dry else "changed")


if __name__ == "__main__":
    main()
