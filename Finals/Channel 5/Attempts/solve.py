#!/usr/bin/env python3
"""Challenge 03 solver. Works on both CSV styles (averaged or raw samples).
Usage: python3 solve.py ../dist/timing_capture.csv"""
import csv, sys, statistics as st
from collections import defaultdict
rows = [(g, float(t)) for g, t in list(csv.reader(open(sys.argv[1])))[1:]]
rows = [r for r in rows if len(r[0]) == 10]          # other lengths exit early -> not informative
charset = {g[0] for g, _ in rows}                     # characters that can start a guess = the password alphabet
pw = ""
for p in range(10):
    groups = defaultdict(list)
    for g, t in rows:
        if g.startswith(pw) and g[p] in charset:     # rows consistent with what we know; ignore padding symbols
            groups[g[p]].append(t)
    means = {c: st.mean(v) for c, v in groups.items()}
    ranked = sorted(means, key=means.get, reverse=True)
    pw += ranked[0]
    print(f"pos {p+1}: {ranked[0]!r}  {means[ranked[0]]:.0f}us vs next {means[ranked[1]]:.0f}us")
print("PASSWORD:", pw)
