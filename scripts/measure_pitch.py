"""Line pitch and word space of a book from its ALTO (Kraken) files, scan px.

Usage: python -I -X utf8 measure_pitch.py <book> <model suffix, e.g. v6 or tri1> [max pages]
Pitch: per page, text lines sorted by baseline; the gap to the next line in the same column
(x-overlap > 50%) when it is under 1.6x the page's median gap; median over all pages.
Word space: gap between consecutive String boxes on a line; median of gaps between 0.05 and 1.0
of the pitch (drops touching boxes and column jumps).
"""
import sys, glob, os, re
import numpy as np
import xml.etree.ElementTree as ET

def lines_of(f):
    root = ET.parse(f).getroot()
    out = []
    for tl in root.iter():
        if not tl.tag.endswith("TextLine"):
            continue
        bl = tl.get("BASELINE")
        if not bl:
            continue
        pts = [float(v) for v in re.split(r"[ ,]+", bl.strip()) if v]
        xs, ys = pts[0::2], pts[1::2]
        words = [(float(s.get("HPOS")), float(s.get("HPOS")) + float(s.get("WIDTH")))
                 for s in tl.iter() if s.tag.endswith("String") and s.get("HPOS")]
        out.append((float(np.median(ys)), min(xs), max(xs), sorted(words)))
    return out

book, model = sys.argv[1], sys.argv[2]
mx = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6
files = sorted(glob.glob(f"work/kraken/{book}/n*_{model}.xml"))[:mx]
gaps, spaces = [], []
for f in files:
    L = sorted(lines_of(f))
    pg = []
    for i, (y, x0, x1, _) in enumerate(L):
        for (y2, a0, a1, _) in L[i + 1:]:
            ov = min(x1, a1) - max(x0, a0)
            if ov > 0.5 * min(x1 - x0, a1 - a0):
                pg.append(y2 - y); break
    if pg:
        m = np.median(pg); gaps += [g for g in pg if 0.6 * m < g < 1.6 * m]
    for (_, _, _, w) in L:
        spaces += [b[0] - a[1] for a, b in zip(w, w[1:])]
p = float(np.median(gaps))
sp = [s for s in spaces if 0.05 * p < s < 1.0 * p]
print(f"{book} {model}: {len(files)} pages, {len(gaps)} line gaps, pitch median {p:.1f} px "
      f"(IQR {np.percentile(gaps, 25):.1f}-{np.percentile(gaps, 75):.1f}); word space median {np.median(sp):.1f} px "
      f"from {len(sp)} gaps -> {1000 * np.median(sp) / p:.0f} units")
