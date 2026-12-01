"""Split one label's cuts into its main sort and the rest, by shape: correlation with a template
seeded from the cuts most like their mean (as pick_y.py), refined from the cuts that pass.

Usage: python -I split_sort.py <seg root> <book> <label> [--min=0.7] [--as=<label for the rest>]
         [--template=<label>] [--mirror [--shear=<italic angle>]] [--dry]

--as        relabel cuts below --min to this (original kept in "ocr_ch"); without it, only report
--template  seed from another label's cuts (e.g. "(" from ")" with --mirror) instead of this label
--current   only the cuts labelled <label> now (not those relabelled from it earlier)
--invert    relabel the cuts that PASS as --as and keep the rest (moving misread sorts out: "."
            cuts that are commas, with --template=, --as=,)
Review: <seg root>/<book>/split_<label hex>.png: kept best first, then the rest best first.
"""
import os, sys, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_letters import norm, H, W  # noqa: E402
from compare_letters import shape  # noqa: E402
from trissino_split import corr  # noqa: E402


def cuts(seg, book, label, current=False):
    out = []
    for js in sorted(glob.glob(os.path.join(seg, book, "*", "instances.json"))):
        d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
        if not xh:
            continue
        for it in d["instances"]:
            if it["ch"] != label and (current or it.get("ocr_ch", it["ch"]) != label):
                continue
            img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), cv2.IMREAD_GRAYSCALE)
            if img is not None:
                im = norm(img, it, xh); out.append((js, it, im, shape(im)))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
    seg, book, label = args
    seg = seg if os.path.isabs(seg) else os.path.join(ROOT, seg)
    MIN = float(opts.get("min", 0.7))
    items = cuts(seg, book, label, "current" in opts)
    if "template" in opts:
        t = cuts(seg, book, opts["template"])
        ref = np.mean([s for *_, s in t], 0)
        if "mirror" in opts:
            # mirroring flips an italic lean too: shear it back by twice the italic angle
            # (the window has about the same px per x-height both ways)
            ref = ref[:, ::-1].astype(np.float32)
            t = 2 * np.tan(np.radians(float(opts.get("shear", 0) or 0))); base = 1.6 * H / 2.5
            ref = cv2.warpAffine(ref, np.float32([[1, -t, t * base], [0, 1, 0]]), (W, H))
    else:
        ref = np.mean([s for *_, s in items], 0)
        r = np.array([corr(s, ref) for *_, s in items])
        ref = np.mean([items[k][3] for k in np.argsort(-r)[:15]], 0)
    for _ in range(3):
        r = np.array([corr(s, ref) for *_, s in items])
        ok = r >= MIN
        if ok.sum() >= 3:
            ref = np.mean([items[k][3] for k in np.where(ok)[0]], 0)
    print(f"{label}: {len(items)} cuts; {ok.sum()} at corr >= {MIN}; percentiles",
          np.round(np.percentile(r, [10, 25, 50, 75, 90]), 2))
    rest = opts.get("as")
    if rest and "dry" not in opts:
        docs = {}
        for (js, it, *_), k in zip(items, ok):
            d = docs.setdefault(js, json.load(open(js, encoding="utf-8")))
            for x in d["instances"]:
                if x["file"] == it["file"]:
                    x["ocr_ch"] = it.get("ocr_ch", it["ch"]); x["ch"] = label if k != ("invert" in opts) else rest
        for js, d in docs.items():
            json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"relabelled {int(ok.sum() if 'invert' in opts else (~ok).sum())} as {rest!r}")
    rows = []
    for L in (sorted([(r[k], items[k][2]) for k in np.where(ok)[0]], key=lambda t: -t[0])[:60],
              sorted([(r[k], items[k][2]) for k in np.where(~ok)[0]], key=lambda t: -t[0])[:60]):
        t = [(255 - im * 255).astype(np.uint8) for _, im in L] + [np.full((H, W), 255, np.uint8)] * (60 - len(L))
        rows += [np.hstack([np.pad(x, 1, constant_values=180) for x in t[k:k + 30]]) for k in (0, 30)]
    tag = "_".join(f"{ord(c):04X}" for c in label)
    cv2.imwrite(os.path.join(seg, book, f"split_{tag}.png"), np.vstack(rows))


if __name__ == "__main__":
    main()
