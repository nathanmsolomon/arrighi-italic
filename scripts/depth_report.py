"""How far each letter's average reaches below the baseline (Rome scan px), dir by dir.

Usage: python -I depth_report.py <out.txt> <chars comma list> <avg dir>...   (dirs on one canvas)
Depth = lowest row with density > 0.5 (build.py's usual threshold) and > 0.3, minus base_row,
over up. The averager's old clip (0.36 x pitch) is ~37.1 Rome px in all three books.
"""
import os, sys, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outline_trial import gid  # noqa: E402

out, chars, dirs = sys.argv[1], sys.argv[2].split(","), sys.argv[3:]
lines = ["letter  " + "  ".join(f"{os.path.basename(os.path.normpath(d))[:28]:>28}" for d in dirs),
         "        (each: depth at 0.5 / at 0.3, n)"]
for ch in chars:
    row = []
    for d in dirs:
        g = json.load(open(os.path.join(d, "glyphs.json"), encoding="utf-8"))
        v = g["glyphs"].get(gid(ch)); f = os.path.join(d, f"avg_{gid(ch)}.png")
        if not v or not os.path.exists(f):
            row.append(f"{'-':>28}"); continue
        a = cv2.imread(f, -1).astype(np.float32) / 65535
        dep = []
        for t in (0.5, 0.3):
            r = np.where((a > t).any(1))[0]
            dep.append((r[-1] - g["base_row"]) / g["up"] if len(r) else float("nan"))
        row.append(f"{dep[0]:8.1f} /{dep[1]:6.1f}  n={v.get('n', '?'):>4}".rjust(28))
    lines.append(f"{ch:6}  " + "  ".join(row))
open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("wrote", out)
