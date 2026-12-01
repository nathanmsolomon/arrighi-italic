"""Where the cut-alone grave accent sits over its letter on the page, for build.py's mark positioning.

  accent_offsets.py <book> [scale]   -> work/avg/<book>_chars/accent_offsets.json

For each cut labelled U+0300, the letter below it is the cut on the same line whose ink box
spans the accent's centre; dx = accent ink centre - letter ink centre (scan px x scale, i.e.
Rome px). Median per letter (and over all), with counts. Letters' ink is the cut box, so this
is box centre to box centre.
"""
import os, sys, json, glob, collections
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAVE = "̀"


def main():
    book = sys.argv[1]; scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    seg = os.environ.get("ARRIGHI_SEG", "seg_tri1")
    dx = collections.defaultdict(list)
    for f in glob.glob(os.path.join(ROOT, "work", seg, book, "*", "instances.json")):
        I = json.load(open(f, encoding="utf-8"))["instances"]
        for a in I:
            if a["ch"] != GRAVE:
                continue
            cx = (a["x0"] + a["x1"]) / 2
            # the italic lean carries the accent right of its letter's centre, often past the
            # letter's box: take the letter on the line whose box reaches under the accent's box
            # and whose centre is nearest the accent's left edge (below it, not after it)
            under = [i for i in I if i is not a and i["line"] == a["line"] and i["x1"] >= a["x0"] and i["x0"] <= a["x1"]
                     and not i["ch"].startswith(GRAVE) and i["y1"] > a["y1"] and (i["x0"] + i["x1"]) / 2 <= cx + 2]
            if not under:
                continue
            b = min(under, key=lambda i: abs((i["x0"] + i["x1"]) / 2 - a["x0"]))
            dx[b["ch"]].append((cx - (b["x0"] + b["x1"]) / 2) * scale)
    out = {c: dict(n=len(v), dx=round(float(np.median(v)), 2)) for c, v in sorted(dx.items(), key=lambda t: -len(t[1]))}
    allv = [x for v in dx.values() for x in v]
    out["*"] = dict(n=len(allv), dx=round(float(np.median(allv)), 2) if allv else 0.0)
    d = os.path.join(ROOT, "work", "avg", f"{book}_chars"); os.makedirs(d, exist_ok=True)
    json.dump(out, open(os.path.join(d, "accent_offsets.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for c, v in out.items():
        print(c.encode("unicode_escape").decode(), v)


if __name__ == "__main__":
    main()
