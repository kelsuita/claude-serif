#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Final acceptance probe for one built font.

Checks the things the structural checks cannot see: that the glyphs which used
to be pinned to a single outline now really move with `wght`, that vertical
metrics and IVS survived the build, that `locl` covers every regional variant
(or is deliberately absent), and that the width features reach Latin runs.

    python scripts/verify_final.py fonts/full/ClaudeSerif-VF.ttf
"""
import argparse
import sys

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

# Glyphs that were once frozen at one outline by a lost component during the
# master pass: each one must differ between wght 300 and 900.
VARYING = (0x4BD7, 0x7E51, 0x81F5, 0x8E9A)
REGIONAL = {
    "hani/JAN", "hani/KOR", "hani/ZHT", "hani/ZHH",
    "kana/JAN", "kana/KOR", "kana/ZHT", "kana/ZHH",
    "hang/JAN", "hang/KOR", "hang/ZHT", "hang/ZHH",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?",
                    default="fonts/full/ClaudeSerif-VF.ttf")
    args = ap.parse_args()
    path = args.path

    # Eager load: instancer deepcopies the font, and a lazy TTFont mutates its
    # reader's table dict mid-copy ("dictionary changed size during iteration").
    f = TTFont(path)
    cm = f.getBestCmap()
    print("==", path)
    print("glyphs %d  codepoints %d" % (len(f.getGlyphOrder()), len(cm)))
    failures = []

    # 1) the four formerly dead glyphs must vary between 300 and 900
    inst = {}
    for w in (300, 900):
        inst[w] = instantiateVariableFont(f, {"wght": w}, inplace=False)
    for cp in VARYING:
        name = cm.get(cp)
        if name is None:
            print("U+%04X absent  (SKIP)" % cp)
            continue
        coords = {}
        for w in (300, 900):
            g = inst[w]["glyf"][name]
            coords[w] = (len(g.coordinates), tuple(map(tuple, g.coordinates[:8])))
        varies = coords[300] != coords[900]
        print("U+%04X %-8s varies=%s pts %d/%d"
              % (cp, name, varies, coords[300][0], coords[900][0]))
        if not varies:
            failures.append("U+%04X still frozen across wght" % cp)
    for w in (300, 900):
        inst[w].close()

    # 2) vertical metrics
    for cp in (0x4E2D, 0x3001, 0x41):
        if cp not in cm:
            continue
        name = cm[cp]
        v = f["vmtx"].metrics.get(name) if "vmtx" in f else None
        h = f["hmtx"].metrics.get(name)
        print("U+%04X %-8s hmtx=%s vmtx=%s" % (cp, name, h, v))
    for t in ("vhea", "vmtx"):
        if t not in f:
            failures.append("missing %s" % t)
    if "vhea" in f:
        print("vhea ascent/descent", f["vhea"].ascent, f["vhea"].descent)

    # 3) IVS
    subs = [t for t in f["cmap"].tables if t.format == 14] if "cmap" in f else []
    seqs = sum(len([s for s in v if s[1] is not None])
               for t in subs for v in t.uvsDict.values())
    print("cmap14 subtables %d sequences %d" % (len(subs), seqs))
    if not subs:
        failures.append("no cmap format 14 (IVS)")

    # 4) locl: every regional variant, or none at all by design
    g = f["GSUB"].table
    tags = set()
    for sr in g.ScriptList.ScriptRecord:
        for ls in sr.Script.LangSysRecord:
            ft = {g.FeatureList.FeatureRecord[i].FeatureTag
                  for i in getattr(ls.LangSys, "FeatureIndex", [])}
            if "locl" in ft:
                tags.add("%s/%s" % (sr.ScriptTag.strip(),
                                    ls.LangSysTag.strip()))
    print("locl registered:", sorted(tags))
    have_regional = any(t in tags for t in REGIONAL)
    if have_regional:
        missing = REGIONAL - tags
        if missing:
            failures.append("locl missing %s" % sorted(missing))
    else:
        print("   no regional locl: OK for the --no-locl build")

    # 5) width features must be reachable from a plain Latin run
    for r in g.ScriptList.ScriptRecord:
        if r.ScriptTag != "latn":
            continue
        feat = {g.FeatureList.FeatureRecord[i].FeatureTag
                for i in r.Script.DefaultLangSys.FeatureIndex}
        lacking = {"fwid", "hwid", "pwid"} - feat
        if lacking:
            failures.append("latn lacks %s" % sorted(lacking))

    # 6) gvar tuples (sparse CJK should be 2, Latin 13)
    gv = f["gvar"].variations

    def tups(cp):
        n = cm.get(cp)
        return len(gv[n]) if n in gv else 0

    print("gvar tuples: 4E2D=%d 76F4=%d LATIN-A=%d"
          % (tups(0x4E2D), tups(0x76F4), tups(0x41)))
    print("tables:", " ".join(
        "%s=%.1fMB" % (t, f.reader.tables[t].length / 1e6)
        for t in ("glyf", "gvar", "GSUB", "GPOS", "vmtx")
        if t in f.reader.tables))

    for msg in failures:
        print("FAIL", msg)
    print("\nRESULT:", "FAIL" if failures else "PASS")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())