"""Measure a sort's right side from the page when its neighbours were never cut (the swash C's top
hook reaches over the next letter, so seg_ocr left that letter out and spacing.py has no pairs).
For each cut of <label> in work/seg_extra followed in the OCR by <next> (default o): the next
letter's ink-left on the page (the ink piece starting right of the sort, at x-height, under its
hook) minus the sort's ink-left, minus <next>'s solved lsb = the sort's r (ink-left to body end).
Prints the median and spread, and the rsb that gives; spacing_overrides.json takes it from there.

Usage: python -I measure_after.py <book> <label> <avg dir with metrics.json> [next=o]
"""
import os, sys, json, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import alto_lines, base_at, ROOT  # noqa: E402


def main():
    bid, label, avg = sys.argv[1:4]; nxt = sys.argv[4] if len(sys.argv) > 4 else "o"
    M = json.load(open(os.path.join(avg, "metrics.json"), encoding="utf-8"))["glyphs"]
    rs = []
    for f in sorted(glob.glob(os.path.join(ROOT, "work", "seg_extra", bid, "n*", "instances.json"))):
        d = json.load(open(f, encoding="utf-8")); E = [e for e in d["instances"] if e["ch"] == label]
        if not E:
            continue
        p = os.path.basename(os.path.dirname(f)); xh = d.get("xheight") or 34.0
        L = alto_lines(os.path.join(ROOT, "work", "kraken", bid, f"{p}_tri1.xml"))
        g = cv2.imread(os.path.join(ROOT, "source", "books", bid, p + ".jpg"), 0)
        otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        n, lab, st, _ = cv2.connectedComponentsWithStats((g < otsu).astype(np.uint8), 8)
        for e in E:
            cs = L[e["line"]]["chars"]
            k = min(range(len(cs)), key=lambda k: abs(cs[k][1] - e["x0"]))
            if k + 1 >= len(cs) or cs[k + 1][0] != nxt:
                continue
            base = base_at(L[e["line"]], e["x1"])
            # the next letter: an ink piece in the x-height band, starting right of the sort's
            # ink-left by at least half its width, not the sort itself
            c = [i for i in range(1, n) if e["x0"] + 0.5 * (e["x1"] - e["x0"]) <= st[i, 0] <= e["x1"] + 10
                 and abs(st[i, 1] + st[i, 3] - base) <= 0.3 * xh and 0.6 * xh <= st[i, 3] <= 1.3 * xh]
            if len(c) == 1:
                rs.append(st[c[0], 0] - e["x0"] - M[nxt]["lsb"])
    rs = np.array(rs)
    inkw = M[label]["inkw"] if label in M else None
    print(f"{label} then {nxt}: {len(rs)} measured; r median {np.median(rs):.1f} px "
          f"(quartiles {np.percentile(rs, 25):.1f}..{np.percentile(rs, 75):.1f})",
          f"-> rsb {np.median(rs) - inkw:.1f} px (ink width {inkw:.1f})" if inkw else "")


if __name__ == "__main__":
    main()
