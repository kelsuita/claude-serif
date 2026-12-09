#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One command: masters -> variable font -> metadata -> OpenType -> checks.

    python -u scripts/build_all.py --charset full

Stages are individually skippable so a failed late stage does not cost the
half-hour varLib.build again.
"""
import argparse
import os
import subprocess
import sys
import time

PRESET = {
    "cjk": {"masters": "build/masters",
            "prefix": "fonts/cjk-only/ClaudeSerifCJK-VF",
            "iprefix": "fonts/cjk-only/ClaudeSerifCJK-Italic-VF",
            "family": "Claude Serif CJK",
            "psfamily": "ClaudeSerifCJK"},
    "full": {"masters": "build/masters-full",
             "prefix": "fonts/full/ClaudeSerif-VF",
             "family": "Claude Serif",
             "psfamily": "ClaudeSerif"},
}


def run(step, cmd):
    print("\n=== %s ===\n$ %s" % (step, " ".join(cmd)), flush=True)
    t0 = time.time()
    code = subprocess.call(cmd)
    if code:
        raise SystemExit("step '%s' failed with exit code %d" % (step, code))
    print("--- %s done in %.0fs" % (step, time.time() - t0), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--charset", choices=sorted(PRESET), default="full")
    ap.add_argument("--masters", default=None, help="override master directory")
    ap.add_argument("--prefix", default=None, help="override output path prefix")
    ap.add_argument("--skip-masters", action="store_true")
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--skip-checks", action="store_true")
    ap.add_argument("--web", action="store_true",
                    help="also cut and check the unicode-range web shards "
                         "(full charset only)")
    ap.add_argument("--italic", action="store_true",
                    help="build the italic sibling font instead of the roman one")
    ap.add_argument("--iup-tolerance", type=float, default=2.0,
                    help="gvar IUP delta tolerance (0.5 = varLib default, "
                         "2.0 = ~25%% smaller gvar, worst deviation 0.2%% em)")
    args = ap.parse_args()

    conf = PRESET[args.charset]
    masters = args.masters or conf["masters"]
    prefix = args.prefix or (conf["prefix"] + "-Italic" if args.italic
                             else conf["prefix"])
    fam = conf["family"]
    psfam = conf["psfamily"]
    tag = args.charset + ("-italic" if args.italic else "")
    extra = ["--italic"] if args.italic else []
    ttf, woff2 = prefix + ".ttf", prefix + ".woff2"
    # varLib output and the metadata pass both land in build/: add_open_type
    # appends lookups and merges features, so it must never run twice on the
    # same file (two palt copies narrow the punctuation twice).
    base = "build/vf-%s-base.ttf" % tag
    meta = "build/vf-%s-meta.ttf" % tag
    py = sys.executable
    os.makedirs(os.path.dirname(os.path.abspath(ttf)), exist_ok=True)

    if not args.skip_masters:
        # roman only unless --italic is asked for: the italic masters are
        # useless without the matching varLib pass and double the master time
        mflags = [] if args.italic else ["--no-italic"]
        run("masters", [py, "-u", "scripts/build_masters.py",
                        "--charset", args.charset, "--outdir", masters] + mflags)
    if not args.skip_build:
        run("varLib", [py, "-u", "scripts/build_vf.py",
                       "--masters", masters, "--out", base,
                       "--family", fam,
                       "--iup-tolerance", "%.2f" % args.iup_tolerance,
                       "--designspace", "build/%s.designspace" % tag,
                       "--no-woff2", "--verbose"] + extra)
    # Metadata stays an intermediate, because add_open_type must be the last
    # writer: it appends lookups and merges features into the table.
    run("metadata", [py, "-u", "scripts/add_meta.py",
                     "--ttf", base, "--out", meta, "--no-woff2",
                     "--family", fam, "--psfamily", psfam] + extra)
    run("opentype", [py, "-u", "scripts/add_open_type.py",
                     "--font", meta, "--out", ttf, "--woff2", woff2]
                    + ([] if args.charset == "full" else ["--no-locl"]))
    if not args.skip_checks:
        run("check_vf", [py, "-u", "scripts/check_vf.py", ttf])
        run("check_shaping", [py, "-u", "scripts/check_shaping.py", ttf])
        run("verify_final", [py, "-u", "scripts/verify_final.py", ttf])
    if args.web:
        if args.charset != "full":
            raise SystemExit("--web only makes sense for the full charset: the "
                             "shards are cut from the full font")
        run("web", [py, "-u", "scripts/build_web_subsets.py",
                    "--font", ttf, "--outdir", "fonts/web"])
        run("check_web", [py, "-u", "scripts/check_web.py", "--font", ttf])


if __name__ == "__main__":
    main()