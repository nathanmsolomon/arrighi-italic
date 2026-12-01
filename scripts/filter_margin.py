"""Keep a book's letters from its text size only: relabel letters on lines set in another size
(the Collenuccio Apologi's marginal notes are a smaller size of the same italic) as "<ch>~".

  ARRIGHI_SEG=seg_1526 python -I -X utf8 filter_margin.py <book> [--lo=0.85 --hi=1.18]

Line size = median ink height of its x-height letters (seg_ocr.XH); the book's text size = the
median over lines with 5+ such letters. A line outside lo..hi x that, or with fewer than 3 x-height
letters (too few to judge), is relabelled. Rerun-safe (original label kept in "ch_orig").
Writes work/<SEG>/<book>/margin_filter.txt (counts and the size histogram).
"""
import os, sys, json, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import XH, ROOT, SEG  # noqa: E402


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    lo, hi = float(opts.get("lo", 0.85)), float(opts.get("hi", 1.18))
    bid = args[0]
    pages = {}
    for js in sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json"))):
        d = json.load(open(js, encoding="utf-8"))
        for r in d["instances"]:
            if "ch_orig" in r:          # rerun: judge by the original label
                r["ch"] = r.pop("ch_orig")
        pages[js] = d
    sizes = {}
    for js, d in pages.items():
        per = {}
        for r in d["instances"]:
            if r["ch"] in XH:
                per.setdefault(r["line"], []).append(r["y1"] - r["y0"])
        for li, hs in per.items():
            sizes[(js, li)] = (float(np.median(hs)), len(hs))
    M = float(np.median([s for s, n in sizes.values() if n >= 5]))
    kept = moved = 0
    for js, d in pages.items():
        for r in d["instances"]:
            s, n = sizes.get((js, r["line"]), (0.0, 0))
            if n < 3 or not (lo * M <= s <= hi * M):
                r["ch_orig"] = r["ch"]; r["ch"] = r["ch"] + "~"; moved += 1
            else:
                kept += 1
        json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    h, e = np.histogram([s / M for s, n in sizes.values() if n >= 3], bins=np.arange(0.4, 1.61, 0.05))
    rep = [f"{bid}: text x-height {M:.1f} px; kept {kept}, relabelled '~' {moved} (lines outside {lo}..{hi} or < 3 x-height letters)",
           "line size / text size histogram:"] + [f"  {a:.2f} {'#' * int(c)}" for a, c in zip(e, h)]
    open(os.path.join(ROOT, "work", SEG, bid, "margin_filter.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print(rep[0])


if __name__ == "__main__":
    main()
