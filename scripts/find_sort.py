"""Find a sort tri1 cannot read on the page ink, from one or more seed impressions (find_paren.py
generalised: there the seed was the mirrored ")"). Every ink piece within SIZE of the seeds'
height and width is compared (find_paren.norm/corr) with their mean shape; the template is then
refined from the pieces that pass, twice. Kept pieces are cut as <label> into work/seg_extra.

Usage: python -I find_sort.py <book> <label> <page:x:y> [<page:x:y> ...] [--min=0.8] [--size=0.25] [--aspect=0.12] [--close=0]
  page:x:y = a point on a seed impression's ink (page scan px)
Review: work/seg_extra/<book>/find_<label hex>.png (best first; dark frame = kept).
"""
import os, sys, json, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import alto_lines, base_at, ROOT  # noqa: E402
from find_paren import norm, corr, S  # noqa: E402


CLOSE = 0   # --close=N: join ink pieces across gaps of ~N px (a sort broken at a hairline, tt gg)


def pieces(g, close=None):
    close = CLOSE if close is None else close
    otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    ink = (g < otsu).astype(np.uint8)
    if not close:
        n, lab, st, _ = cv2.connectedComponentsWithStats(ink, 8)
        return otsu, n, lab, st
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * close + 1, 2 * close + 1))
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(ink, cv2.MORPH_CLOSE, k), 8)
    return otsu, n, lab * ink, st   # pieces joined by the closing, but only true ink is labelled


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    bid, label, seeds = args[0], args[1], args[2:]
    global CLOSE
    CLOSE = int(opts.get("close", 0))
    MIN = float(opts.get("min", 0.8)); SIZE = float(opts.get("size", 0.25)); ASPECT = float(opts.get("aspect", 0.12))
    book = lambda p: cv2.imread(os.path.join(ROOT, "source", "books", bid, p + ".jpg"), 0)
    ref, hs, ws = [], [], []
    for s in seeds:
        p, x, y = s.split(":"); g = book(p); _, n, lab, st = pieces(g)
        i = lab[int(y), int(x)]
        if i == 0:
            sys.exit(f"seed {s}: no ink there")
        X, Y, w, h, _ = st[i]
        ref.append(norm((lab[Y:Y + h, X:X + w] == i).astype(np.float32))); hs.append(h); ws.append(w)
        print(f"seed {s}: {w} x {h} px")
    H0, W0, ref = np.median(hs), np.median(ws), np.mean(ref, 0)
    cand = []   # (page, piece index, box, shape)
    pages = {}
    for xml in sorted(glob.glob(os.path.join(ROOT, "work", "kraken", bid, "*_tri1.xml"))):
        stem = os.path.basename(xml)[:-9]; g = book(stem)
        if g is None:
            continue
        otsu, n, lab, st = pieces(g); pages[stem] = (g, lab, otsu)
        for i in range(1, n):
            X, Y, w, h, _ = st[i]
            # norm() scales by height only, so a narrow letter of the same outline (italic l for the
            # swash C) can still correlate: hold the aspect too
            if (1 - SIZE) * H0 <= h <= (1 + SIZE) * H0 and (1 - SIZE) * W0 <= w <= (1 + SIZE) * W0 \
                    and abs(w / h / (W0 / H0) - 1) <= ASPECT:
                cand.append((stem, i, (X, Y, w, h), norm((lab[Y:Y + h, X:X + w] == i).astype(np.float32))))
        pages[stem] = (g, lab, otsu) if any(c[0] == stem for c in cand[-50:]) else None
    for _ in range(3):
        r = np.array([corr(c[3], ref) for c in cand])
        if (r >= MIN).sum() >= 3:
            ref = np.mean([c[3] for c, k in zip(cand, r >= MIN) if k], 0)
    order = np.argsort(-r); keep = [cand[k] for k in order if r[k] >= MIN]
    by_page = {}
    for c in keep:
        by_page.setdefault(c[0], []).append(c)
    tag = "_".join(f"{ord(ch):04X}" for ch in label)
    for jp in glob.glob(os.path.join(ROOT, "work", "seg_extra", bid, "*", "instances.json")):   # drop an earlier run's cuts
        d = json.load(open(jp, encoding="utf-8"))
        if any(it["ch"] == label for it in d["instances"]):
            d["instances"] = [it for it in d["instances"] if it["ch"] != label]
            json.dump(d, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for stem, L in by_page.items():
        g = book(stem); otsu, n, lab, st = pieces(g)
        lines = alto_lines(os.path.join(ROOT, "work", "kraken", bid, f"{stem}_tri1.xml"))
        out = os.path.join(ROOT, "work", "seg_extra", bid, stem); os.makedirs(out, exist_ok=True)
        jp = os.path.join(out, "instances.json")
        d = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else dict(instances=[], otsu=float(otsu), source=stem + ".jpg")
        d["instances"] = [it for it in d["instances"] if it["ch"] != label]
        for _, i, (X, Y, w, h), _s in L:
            li = [k for k, ln in enumerate(lines) if ln["x0"] - 10 <= X + w / 2 <= ln["x1"] + 10 and ln["y0"] - 0.5 * h <= Y + h / 2 <= ln["y1"] + 0.5 * h]
            if not li:
                continue
            li = min(li, key=lambda k: abs((lines[k]["y0"] + lines[k]["y1"]) / 2 - (Y + h / 2)))
            pad = 6; gx0, gy0 = max(0, X - pad), max(0, Y - pad)
            crop = g[gy0:Y + h + pad, gx0:X + w + pad]
            m = cv2.dilate((lab[gy0:Y + h + pad, gx0:X + w + pad] == i).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            # the box is the ink inside the cut mask: with --close a hairline the closing missed
            # (gg's tail loops) is still in the mask, and the averager crops to the box
            iy, ix = np.nonzero(m & (crop < otsu))
            if len(ix):
                X, Y = gx0 + int(ix.min()), gy0 + int(iy.min()); w, h = int(ix.max() - ix.min() + 1), int(iy.max() - iy.min() + 1)
            fn = f"s{tag[:4]}{len(d['instances']):04d}.png"
            cv2.imwrite(os.path.join(out, fn), np.where(m, crop, np.uint8(np.percentile(g, 90))).astype(np.uint8))
            bl = lines[li]["base"]; slope = float((bl[-1, 1] - bl[0, 1]) / max(1.0, bl[-1, 0] - bl[0, 0]))
            d["instances"].append(dict(file=fn, ch=label, line=li, x0=int(X), x1=int(X + w), y0=int(Y), y1=int(Y + h),
                                       crop=[int(gx0), int(gy0)], baseline=base_at(lines[li], X + w / 2), slope=slope,
                                       conf=float(corr(_s, ref)), parts=1))
        json.dump(d, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tiles = []
    for k in order[:100]:
        t = (255 - cand[k][3] * 255).astype(np.uint8)
        tiles.append(np.pad(t, 1, constant_values=0 if r[k] >= MIN else 200))
    while len(tiles) % 20 or not tiles:
        tiles.append(np.full((S + 2, S + 2), 255, np.uint8))
    cv2.imwrite(os.path.join(ROOT, "work", "seg_extra", bid, f"find_{tag}.png"),
                np.vstack([np.hstack(tiles[k:k + 20]) for k in range(0, len(tiles), 20)]))
    print(f"{label}: {len(cand)} pieces of seed size; kept {len(keep)} at corr >= {MIN};",
          "score at ranks 1/10/50/100/200:", [round(float(r[order[k]]), 2) for k in (0, 9, 49, 99, 199) if k < len(order)])


if __name__ == "__main__":
    main()
