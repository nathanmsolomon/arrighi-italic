"""Sheet of a label's cuts in work/seg_extra/<book>: the lowest-scoring N and a random N.
Usage: python -I sheet_cuts.py <book> <label> <out.png> [N=100]"""
import os, sys, json, glob, random
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import ROOT  # noqa: E402
bid, label, out = sys.argv[1:4]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 100
L = []
for jp in glob.glob(os.path.join(ROOT, "work", "seg_extra", bid, "*", "instances.json")):
    for it in json.load(open(jp, encoding="utf-8"))["instances"]:
        if it["ch"] == label:
            L.append((it["conf"], os.path.join(os.path.dirname(jp), it["file"])))
L.sort(); random.seed(1)
pick = L[:N] + random.sample(L, min(N, len(L)))
T = 64
tiles = []
for c, f in pick:
    a = cv2.imread(f, 0); s = T / max(a.shape); a = cv2.resize(a, (max(1, int(a.shape[1] * s)), max(1, int(a.shape[0] * s))))
    t = np.full((T, T), 255, np.uint8); t[:a.shape[0], :a.shape[1]] = a; tiles.append(np.pad(t, 1, constant_values=150))
while len(tiles) % 20: tiles.append(np.full((T + 2, T + 2), 255, np.uint8))
cv2.imwrite(out, np.vstack([np.hstack(tiles[k:k + 20]) for k in range(0, len(tiles), 20)]))
print(len(L), "cuts; lowest conf", [round(x[0], 3) for x in L[:5]], "first random row starts at tile", N)
