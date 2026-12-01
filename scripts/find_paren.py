"""Find "(" on the page ink: tri1 never reads it (it says ſ, and those cuts hold no "(": Nov 5,
2314 ſ cuts, none above 0.45 against a mirrored ")"). Every ink piece the size of the book's
")" cuts is compared with their mean shape mirrored and sheared back to the italic lean; pieces
at corr >= MIN are cut as "(" (Caslon instances format, baseline from the ALTO line they sit on).

Usage: python -I find_paren.py <book> [--min=0.75] [--angle=10.6]   -> work/seg_extra/<book>/<page>/
Review: work/seg_extra/<book>/find_paren.png (best first; the line under the kept ones is MIN).
"""
import os, sys, json, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import alto_lines, base_at, ROOT  # noqa: E402

S = 48   # comparison size, px


def norm(crop):
    """Ink piece -> S x S, height filling the square, centred."""
    h, w = crop.shape; k = S / h
    im = cv2.resize(crop, (max(1, int(round(w * k))), S), interpolation=cv2.INTER_AREA)[:, :S]
    out = np.zeros((S, S), np.float32); x = (S - im.shape[1]) // 2
    out[:, x:x + im.shape[1]] = im
    return cv2.GaussianBlur(out, (0, 0), 1.0)


def corr(a, b):
    a = a.reshape(-1) - a.mean(); b = b.reshape(-1) - b.mean()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    bid = args[0]; MIN = float(opts.get("min", 0.75)); ang = float(opts.get("angle", 10.6))
    seg = os.path.join(ROOT, "work", "seg_tri1", bid)
    # the ")" cuts: their size and mean shape
    rs, hs, ws = [], [], []
    for js in glob.glob(os.path.join(seg, "*", "instances.json")):
        for it in json.load(open(js, encoding="utf-8"))["instances"]:
            if it["ch"] == ")":
                img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), 0)
                b = (img < json.load(open(js, encoding="utf-8"))["otsu"]).astype(np.float32)
                ys, xs = np.where(b > 0)
                b = b[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
                rs.append(norm(b)); hs.append(b.shape[0]); ws.append(b.shape[1])
    H0, W0 = np.median(hs), np.median(ws)
    ref = np.mean(rs, 0)[:, ::-1].copy()
    # shear back: x += 2 tan(a) (y - S/2) in the piece's own scale (height = S)
    t = 2 * np.tan(np.radians(ang))
    ref = cv2.warpAffine(ref, np.float32([[1, -t, t * S / 2], [0, 1, 0]]), (S, S))
    found = []
    for xml in sorted(glob.glob(os.path.join(ROOT, "work", "kraken", bid, "*_tri1.xml"))):
        stem = os.path.basename(xml)[:-9]
        g = cv2.imread(os.path.join(ROOT, "source", "books", bid, stem + ".jpg"), 0)
        if g is None:
            continue
        otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        b = (g < otsu).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(b, 8)
        lines = alto_lines(xml)
        for i in range(1, n):
            x, y, w, h, a = st[i]
            if not (0.8 * H0 <= h <= 1.25 * H0 and 0.6 * W0 <= w <= 1.6 * W0):
                continue
            r = corr(norm((lab[y:y + h, x:x + w] == i).astype(np.float32)), ref)
            if r < MIN - 0.1:
                continue
            ln = [k for k, L in enumerate(lines) if L["x0"] - 10 <= x + w / 2 <= L["x1"] + 10 and L["y0"] - 10 <= y + h / 2 <= L["y1"] + 10]
            found.append((r, stem, i, (x, y, w, h), ln[0] if ln else None, g, lab, float(otsu)))
    found.sort(key=lambda t: -t[0])
    keep = [f for f in found if f[0] >= MIN and f[4] is not None]
    by_page = {}
    for r, stem, i, (x, y, w, h), li, g, lab, otsu in keep:
        by_page.setdefault(stem, []).append((r, i, x, y, w, h, li, g, lab, otsu))
    for stem, L in by_page.items():
        out = os.path.join(ROOT, "work", "seg_extra", bid, stem); os.makedirs(out, exist_ok=True)
        jp = os.path.join(out, "instances.json")
        d = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else dict(instances=[], otsu=L[0][9], source=stem + ".jpg")
        d["instances"] = [it for it in d["instances"] if it["ch"] != "("]
        lines = alto_lines(os.path.join(ROOT, "work", "kraken", bid, f"{stem}_tri1.xml"))
        for r, i, x, y, w, h, li, g, lab, otsu in L:
            pad = 6; gx0, gy0 = max(0, x - pad), max(0, y - pad)
            crop = g[gy0:y + h + pad, gx0:x + w + pad]
            m = cv2.dilate((lab[gy0:y + h + pad, gx0:x + w + pad] == i).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            fn = f"p{len(d['instances']):04d}.png"
            cv2.imwrite(os.path.join(out, fn), np.where(m, crop, np.uint8(np.percentile(g, 90))).astype(np.uint8))
            bl = lines[li]["base"]; slope = float((bl[-1, 1] - bl[0, 1]) / max(1.0, bl[-1, 0] - bl[0, 0]))
            d["instances"].append(dict(file=fn, ch="(", line=li, x0=int(x), x1=int(x + w), y0=int(y), y1=int(y + h),
                                       crop=[int(gx0), int(gy0)], baseline=base_at(lines[li], x + w / 2), slope=slope,
                                       conf=r, parts=1))
        json.dump(d, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tiles = []
    for r, stem, i, (x, y, w, h), *_ in found[:80]:
        t = (255 - norm((_[2][y:y + h, x:x + w] == i).astype(np.float32)) * 255).astype(np.uint8)
        t = np.pad(t, 1, constant_values=0 if r >= MIN else 180); tiles.append(t)
    while len(tiles) % 20 or not tiles:
        tiles.append(np.full((S + 2, S + 2), 255, np.uint8))
    cv2.imwrite(os.path.join(ROOT, "work", "seg_extra", bid, "find_paren.png"),
                np.vstack([np.hstack(tiles[k:k + 20]) for k in range(0, len(tiles), 20)]))
    print("best", [(round(f[0], 2), f[1], f[3][:2]) for f in found[:8]])
    print(f"')' cuts {len(rs)} (median {H0:.0f} x {W0:.0f} px); candidates {len(found)}; kept {len(keep)} at corr >= {MIN}")


if __name__ == "__main__":
    main()
