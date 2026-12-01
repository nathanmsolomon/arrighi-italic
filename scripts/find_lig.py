"""Find a ligature sort (tt, gg) on the page ink by grey-level template matching, for sorts that
find_sort.py cannot take as one ink piece: the tt's crossbar breaks at the Otsu threshold and
the sort touches its neighbours (e, i). The template is the mean of seed boxes, then refined
twice from the hits that pass. A hit is cut through a mask grown from the template's ink, so a
touching neighbour stays out. Cuts go to work/seg_extra/<book> like find_sort.py's.

Usage: python -I find_lig.py <book> <label> <page:x0:y0:x1:y1> [...] [--min=0.75] [--low=0.5] [--pages=a-b]
Review: work/seg_extra/<book>/find_<label hex>.png (ranks 1-60, then the 40 around the cut;
dark frame = kept).
"""
import os, sys, json, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import alto_lines, base_at, ROOT  # noqa: E402

PAD = 4


def ink(g):
    return (255.0 - g.astype(np.float32))


def unit(a):
    a = a - a.mean(); n = np.linalg.norm(a)
    return a / n if n else a


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    bid, label, seeds = args[0], args[1], args[2:]
    MIN = float(opts.get("min", 0.75)); LOW = float(opts.get("low", 0.5))
    book = lambda p: cv2.imread(os.path.join(ROOT, "source", "books", bid, p + ".jpg"), 0)
    boxes = [(s.split(":")[0], *map(int, s.split(":")[1:])) for s in seeds]
    W = int(np.median([b[3] - b[1] for b in boxes])) + 2 * PAD
    H = int(np.median([b[4] - b[2] for b in boxes])) + 2 * PAD
    ref = []
    for p, x0, y0, x1, y1 in boxes:
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        ref.append(unit(ink(book(p)[cy - H // 2:cy - H // 2 + H, cx - W // 2:cx - W // 2 + W])))
    tmpl = np.mean(ref, 0)
    print(f"seeds {len(boxes)}, template {W} x {H} px")
    xmls = sorted(glob.glob(os.path.join(ROOT, "work", "kraken", bid, "*_tri1.xml")))
    if "pages" in opts:
        a, b = opts["pages"].split("-"); xmls = [x for x in xmls if a <= os.path.basename(x)[:5] <= b]
    cand = []   # (page, x, y, line index, crop)
    k = np.ones((H // 2 * 2 + 1, W // 2 * 2 + 1), np.uint8)
    for xml in xmls:
        stem = os.path.basename(xml)[:-9]; g = book(stem)
        if g is None:
            continue
        f = ink(g)
        res = cv2.matchTemplate(f, tmpl.astype(np.float32), cv2.TM_CCOEFF_NORMED)
        lm = (res >= LOW) & (res >= cv2.dilate(res, k))
        lines = alto_lines(xml)
        for y, x in zip(*np.nonzero(lm)):
            cx, cy = x + W / 2, y + H / 2
            li = [j for j, ln in enumerate(lines) if ln["x0"] - 10 <= cx <= ln["x1"] + 10 and ln["y0"] - 0.3 * H <= cy <= ln["y1"] + 0.3 * H]
            if not li:
                continue
            li = min(li, key=lambda j: abs((lines[j]["y0"] + lines[j]["y1"]) / 2 - cy))
            cand.append((stem, int(x), int(y), li, unit(f[y:y + H, x:x + W])))
    if not cand:
        sys.exit("no candidates")
    for _ in range(3):
        r = np.array([float((c[4] * tmpl).sum()) for c in cand])
        if (r >= MIN).sum() >= 3:
            tmpl = unit(np.mean([c[4] for c, kk in zip(cand, r >= MIN) if kk], 0))
    order = np.argsort(-r); keep = [cand[j] for j in order if r[j] >= MIN]
    # cut mask: the template's ink, grown a little
    t = tmpl - tmpl.min(); t /= t.max()
    mask = cv2.dilate((t >= 0.45).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    ys, xs = np.nonzero(t >= 0.45); bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    tag = "_".join(f"{ord(ch):04X}" for ch in label)
    for jp in glob.glob(os.path.join(ROOT, "work", "seg_extra", bid, "*", "instances.json")):   # drop an earlier run's cuts
        d = json.load(open(jp, encoding="utf-8"))
        if any(it["ch"] == label for it in d["instances"]):
            d["instances"] = [it for it in d["instances"] if it["ch"] != label]
            json.dump(d, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    by_page = {}
    for c, s in zip(keep, sorted(r[r >= MIN], reverse=True)):
        by_page.setdefault(c[0], []).append((c, s))
    for stem, L in by_page.items():
        g = book(stem); otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        lines = alto_lines(os.path.join(ROOT, "work", "kraken", bid, f"{stem}_tri1.xml"))
        out = os.path.join(ROOT, "work", "seg_extra", bid, stem); os.makedirs(out, exist_ok=True)
        jp = os.path.join(out, "instances.json")
        d = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else dict(instances=[], otsu=float(otsu), source=stem + ".jpg")
        d["instances"] = [it for it in d["instances"] if it["ch"] != label]
        paper = np.uint8(np.percentile(g, 90))
        for (_, x, y, li, _c), s in L:
            crop = g[y:y + H, x:x + W]
            fn = f"s{tag[:4]}{len(d['instances']):04d}.png"
            cv2.imwrite(os.path.join(out, fn), np.where(mask, crop, paper).astype(np.uint8))
            X0, X1, Y0, Y1 = x + bx0, x + bx1, y + by0, y + by1
            bl = lines[li]["base"]; slope = float((bl[-1, 1] - bl[0, 1]) / max(1.0, bl[-1, 0] - bl[0, 0]))
            d["instances"].append(dict(file=fn, ch=label, line=li, x0=int(X0), x1=int(X1), y0=int(Y0), y1=int(Y1),
                                       crop=[int(x), int(y)], baseline=base_at(lines[li], (X0 + X1) / 2), slope=slope,
                                       conf=float(s), parts=1))
        json.dump(d, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n_keep = len(keep)
    show = list(order[:60]) + [j for j in order[max(60, n_keep - 20):n_keep + 20]]
    tiles = []
    for j in show:
        a = cand[j][4]; a = (a - a.min()) / max(1e-6, np.ptp(a))
        tiles.append(np.pad((255 - a * 255).astype(np.uint8), 1, constant_values=0 if r[j] >= MIN else 200))
    while len(tiles) % 10 or not tiles:
        tiles.append(np.full((H + 2, W + 2), 255, np.uint8))
    os.makedirs(os.path.join(ROOT, "work", "seg_extra", bid), exist_ok=True)
    cv2.imwrite(os.path.join(ROOT, "work", "seg_extra", bid, f"find_{tag}.png"),
                np.vstack([np.hstack(tiles[q:q + 10]) for q in range(0, len(tiles), 10)]))
    print(f"{label}: {len(cand)} candidates >= {LOW}; kept {n_keep} at corr >= {MIN};",
          "score at ranks 1/10/50/100/200/400:", [round(float(r[order[q]]), 2) for q in (0, 9, 49, 99, 199, 399) if q < len(order)])


if __name__ == "__main__":
    main()
