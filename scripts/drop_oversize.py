"""Move cuts that cannot be a letter on their own line out of a book's instances.json, so that
average.py's shared canvas (sized to the largest cut of the whole book) stays letter-sized.

  ARRIGHI_SEG=seg_1526 python -I -X utf8 drop_oversize.py <book> [--above=3 --below=2 --wide=4]

A cut is dropped when its ink reaches more than `above` x-heights above its baseline, more than
`below` below it, or is more than `wide` x-heights wide (x-height = the page's "xheight").
Such cuts sit on the wrong line's baseline, or are not a letter at all: Nov 19, Apologi n0058/0275
("ſi", 4489 x 6352 px, nearly the whole page) made the canvas 6444 x 6831 px and average.py ran out
of memory. Nothing is deleted: dropped records go to instances_dropped_oversize.json beside each
instances.json (rerun-safe; put them back by merging that list into "instances").
Writes work/<SEG>/<book>/drop_oversize.txt (counts per label).
"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import ROOT, SEG  # noqa: E402


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    ka, kb, kw = (float(opts.get(k, v)) for k, v in (("above", 3), ("below", 2), ("wide", 4)))
    bid = args[0]
    total = dropped = 0
    per = {}
    for js in sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json"))):
        d = json.load(open(js, encoding="utf-8"))
        x = float(d.get("xheight") or 0)
        if x <= 0:
            continue
        keep, out = [], []
        for r in d["instances"]:
            a = r["baseline"] - r["y0"]; b = r["y1"] - r["baseline"]; w = r["x1"] - r["x0"]
            (out if (a > ka * x or b > kb * x or w > kw * x) else keep).append(r)
        total += len(d["instances"])
        if not out:
            continue
        side = os.path.join(os.path.dirname(js), "instances_dropped_oversize.json")
        prev = json.load(open(side, encoding="utf-8")) if os.path.exists(side) else []
        json.dump(prev + out, open(side, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        d["instances"] = keep
        json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        dropped += len(out)
        for r in out:
            per[r["ch"]] = per.get(r["ch"], 0) + 1
    line = f"{bid}: dropped {dropped} of {total} cuts (above>{ka}x below>{kb}x wide>{kw}x)"
    print(line)
    with open(os.path.join(ROOT, "work", SEG, bid, "drop_oversize.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n" + " ".join(f"{k}:{v}" for k, v in sorted(per.items(), key=lambda t: -t[1])) + "\n")


if __name__ == "__main__":
    main()
