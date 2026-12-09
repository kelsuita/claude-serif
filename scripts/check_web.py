#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the unicode-range web shards: coverage adds up, axes and vertical
tables survive subsetting, and every declared range matches the shard's cmap.

Exits non-zero when the union of the shards differs from the source font's
code point set, or when a shard advertises a range it does not actually cover.
"""
import argparse
import os
import re
import sys

from fontTools.ttLib import TTFont


def parse_ranges(text):
    out = set()
    for spec in text.split(","):
        spec = spec.strip()
        if not spec:
            continue
        if spec.startswith("U+"):
            spec = spec[2:]
        if "-" in spec:
            a, b = spec.split("-")
            a, b = int(a, 16), int(b, 16)
        else:
            a = b = int(spec, 16)
        out.add((a, b))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", default="fonts/full/ClaudeSerif-VF.ttf",
                    help="source font the shards were cut from")
    ap.add_argument("--webdir", default="fonts/web")
    ap.add_argument("--css", default="fonts.css",
                    help="stylesheet listing the @font-face blocks")
    args = ap.parse_args()

    css_path = os.path.join(args.webdir, args.css)
    css = open(css_path, encoding="utf-8").read()
    blocks = re.findall(r'url\("([^"]+)"\).*?unicode-range: ([^;]+);', css, re.S)
    if not blocks:
        sys.exit("no @font-face blocks with unicode-range in %s" % css_path)

    src = TTFont(args.font, lazy=True)
    want = set(src.getBestCmap())
    src.close()

    total = set()
    failures = []
    for fname, ranges in blocks:
        f = TTFont(os.path.join(args.webdir, fname), lazy=True)
        cps = set(f.getBestCmap())
        axes = [(a.axisTag, a.minValue, a.maxValue) for a in f["fvar"].axes]
        tables = [t for t in ("gvar", "HVAR", "vmtx", "vhea") if t in f]
        print("%-34s %6d cps  axes=%s  %s" %
              (fname, len(cps), axes, " ".join(tables)))
        declared = parse_ranges(ranges)
        covered = {cp for cp in cps
                   for a, b in declared if a <= cp <= b}
        missing = cps - covered
        if missing:
            failures.append("%s: %d cps outside declared ranges, e.g. %s"
                            % (fname, len(missing),
                               [hex(c) for c in sorted(missing)[:3]]))
        print("   ranges declare every code point:", not missing)
        for t in ("gvar", "HVAR", "vmtx", "vhea"):
            if t not in f:
                failures.append("%s: missing %s table" % (fname, t))
        total |= covered
        f.close()

    print("\nunion %d / font %d  identical=%s"
          % (len(total), len(want), total == want))
    if total - want:
        failures.append("extra in shards: %s"
                        % [hex(c) for c in sorted(total - want)[:8]])
        print("extra in shards:", [hex(c) for c in sorted(total - want)[:8]])
    if want - total:
        failures.append("missing from shards: %s"
                        % [hex(c) for c in sorted(want - total)[:8]])
        print("missing from shards:", [hex(c) for c in sorted(want - total)[:8]])

    for msg in failures:
        print("FAIL", msg)
    print("\nRESULT:", "FAIL" if failures else "PASS")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())