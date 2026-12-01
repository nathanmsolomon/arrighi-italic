"""Seeds for a ligature sort (tt, gg): consecutive cuts of the pair letters on one line whose
ink is ONE connected piece on the page (a joined sort), on a few pages only.
Usage: python -I lig_seeds.py <book> <a> <b> [npages=20] [first=20]
Prints page:x:y points on the joined piece (for find_sort.py), with piece size."""
import os, sys, json, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import ROOT  # noqa: E402

bid, a, b = sys.argv[1:4]
npg = int(sys.argv[4]) if len(sys.argv) > 4 else 20
first = int(sys.argv[5]) if len(sys.argv) > 5 else 20
seg = os.path.join(ROOT, "work", os.environ.get("ARRIGHI_SEG", "seg_tri1"), bid)
pages = sorted(os.listdir(seg))[first:first + npg]
hits = []
for p in pages:
    f = os.path.join(seg, p, "instances.json")
    if not os.path.exists(f):
        continue
    d = json.load(open(f, encoding="utf8"))
    inst = d["instances"] if "instances" in d else next(v for v in d.values() if isinstance(v, list))
    inst = sorted(inst, key=lambda r: (r["line"], r["x0"]))
    pairs = [(r, s) for r, s in zip(inst, inst[1:]) if r["line"] == s["line"] and r["ch"] == a and s["ch"] == b
             and s["x0"] - r["x1"] < 15]
    if not pairs:
        continue
    g = cv2.imread(os.path.join(ROOT, "source", "books", bid, p + ".jpg"), 0)
    otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    for r, s in pairs:
        X0, X1 = min(r["x0"], s["x0"]), max(r["x1"], s["x1"]); Y0, Y1 = min(r["y0"], s["y0"]), max(r["y1"], s["y1"])
        sub = (g[Y0:Y1, X0:X1] < otsu).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(sub, 8)
        if n < 2:
            continue
        k = 1 + int(np.argmax(st[1:, 4])); w = st[k, 2]
        span = (X1 - X0)
        joined = w >= 0.8 * span
        ys, xs = np.nonzero(lab == k); j = len(xs) // 2
        hits.append((joined, p, X0 + xs[j], Y0 + ys[j], w, span))
        print(("JOINED" if joined else "apart "), f"{p}:{X0 + xs[j]}:{Y0 + ys[j]}", f"piece w {w} of {span}")
print(f"{sum(h[0] for h in hits)} joined of {len(hits)} pairs")
