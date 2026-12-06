# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 szabiz - see the LICENSE file.
"""
DupPickTool sebességmérő. Csak olvas, semmit nem módosít és nem töröl.
Használat (a kep_osszehasonlito.py mellől):   python meres.py "C:\\Kepek" [mintaszám]
"""
import multiprocessing
import os
import random
import sys
import threading
import time

import kep_osszehasonlito as k


def duration(seconds):
    if seconds < 90:
        return f"{seconds:.1f} mp"
    if seconds < 5400:
        return f"{seconds / 60:.1f} perc"
    return f"{seconds / 3600:.1f} óra"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    folder, sample_size = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 300
    never = threading.Event()

    t = time.perf_counter()
    files = k.collect([folder], True, never)
    images = [(p, s) for p, s in files if os.path.splitext(p)[1].lower() in k.IMAGE_EXT]
    listing = time.perf_counter() - t
    total = sum(s for _, s in images)
    print(f"Képek: {len(images)} db, {k.human(total)}   (fájllista: {duration(listing)})")
    if not images:
        return

    sample = random.Random(1).sample(images, min(sample_size, len(images)))
    paths = [p for p, _ in sample]
    k.gdi()
    for path in paths:                       # bemelegítés: mindkét mérés a memóriából olvasson
        try:
            with open(path, "rb") as f:
                f.read()
        except OSError:
            pass

    def run(fast, cores):
        t = time.perf_counter()
        results = list(k.analyse_many(paths, False, fast, cores, never))
        return (time.perf_counter() - t) / len(paths), {p: d for p, d, _ in results if d}

    normal, a = run(False, False)
    print(f"Elemzés, 1 mag:        {normal * 1000:6.0f} ms / kép  (minta: {len(paths)} kép)")
    best = normal
    if len(paths) >= 40 and k.worker_count() > 1:
        many, _ = run(False, True)
        print(f"Elemzés, {k.worker_count()} mag:        {many * 1000:6.0f} ms / kép")
        best = min(best, many)
    if k.WINDOWS:
        fast, b = run(True, False)
        print(f"Elemzés, Gyors JPG:    {fast * 1000:6.0f} ms / kép  (1 mag)")
        scores = [k.image_similarity(k.Signature.unpack(*a[p], False), k.Signature.unpack(*b[p], False))
                  for p in a if p in b and os.path.splitext(p)[1].lower() in k.JPEG_EXT]
        if scores:
            print(f"Gyors JPG és szokásos egyezése: átlag {sum(scores) / len(scores):.2f}%, legkisebb {min(scores):.2f}%")

    print("\nBecslés az első keresésre, 85%-os küszöbnél (a leggyorsabb mért elemzéssel):")
    for n in sorted({len(images), 10000, 30000, 100000}):
        analyse, match = n * best, k.match_seconds(n, 85, False)
        print(f"  {n:>7} kép:  elemzés {duration(analyse):>10}   párosítás kb. {duration(match):>10}")
    print("\nBekapcsolt Gyorsítótárral a második keresésnél a változatlan képek elemzése elmarad."
          "\nA becslés a bájtra azonos fájlok keresését nem tartalmazza.")

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
