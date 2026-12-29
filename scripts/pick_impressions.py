"""Choose, for the Impression fonts, another real impression of a sort whose chosen one is much lighter or
heavier than its averaged letter (Dec 2 2026, user: "Let's just go with 2 as more in keeping with our rules":
swap weight outliers for other real impressions; no thinning or thickening of any impression).

Candidates are every impression the average kept, saved by average.py with TYPELIB_DUMP_IMPRESSIONS=1
(<cand dir>/cand/<gid>_<k>.png on that run's canvas). Each is moved onto the font average's canvas (ink
centroid on ink centroid), then put through build.py's own impression_mask (registration, the average's ink
area, components touching the letter), exactly as the build will. Weight = stem thickness: twice the median
of the distance transform along the stroke ridges. The pick is the candidate whose stem is nearest the
averaged letter's, among those overlapping the average at least as well as the impression it replaces
(or 0.80, whichever is lower).

Usage: pick_impressions.py <avg dir> <cand dir> <chars> <picks.json> <sheet.png>
  appends to picks.json ("<avg dir name>/<gid>": png path, relative to the repository root) and writes the
  chosen pngs to work/impression/picked/<avg dir name>/, a log beside picks.json, and a review sheet:
  average (grey) | the current impression | the pick, with stem ratios and overlaps.
"""
import os, sys, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build as B  # noqa: E402  (its main() runs only as a script)


def stem(m):
    m = m.astype(np.uint8)
    if m.sum() < 50:
        return 0.0
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    ridge = (d >= cv2.dilate(d, np.ones((3, 3)))) & (d > 1)
    return 2 * float(np.median(d[ridge]))


def place(c, shape, ref):
    """c (another canvas) onto `shape`, its ink centroid on ref's"""
    def cen(a):
        ys, xs = np.nonzero(a > 0.3); w = a[ys, xs]
        return (ys * w).sum() / w.sum(), (xs * w).sum() / w.sum()
    (cy, cx), (ry, rx) = cen(c), cen(ref)
    M = np.float32([[1, 0, round(rx - cx)], [0, 1, round(ry - cy)]])
    return cv2.warpAffine(c, M, (shape[1], shape[0]), flags=cv2.INTER_NEAREST)


def cmask_for(src, gid, v):
    """the averaged glyph's mask, as build.py makes it"""
    a = cv2.GaussianBlur(cv2.imread(os.path.join(src, f"avg_{gid}.png"), -1).astype(np.float32) / 65535, (0, 0), 1.5)
    thr = B._thr_for_area(a, v["target_area"]) if v.get("target_area") else 0.5
    m = B.open_counters(a > thr, a, src, v["ch"])
    return B.clean(B.recover_hairlines(a, m, thr)), a


def main():
    src, cdir, chars, picks_p, sheet_p = sys.argv[1:6]
    key = os.path.basename(os.path.normpath(src))
    g = json.load(open(os.path.join(src, "glyphs.json"), encoding="utf-8"))["glyphs"]
    picks = json.load(open(picks_p, encoding="utf-8")) if os.path.exists(picks_p) else {}
    outd = os.path.join(ROOT, "work", "impression", "picked", key); os.makedirs(outd, exist_ok=True)
    log, rows = [], []
    for ch in chars.split(","):
        gid, v = next(((k, x) for k, x in g.items() if x["ch"] == ch), (None, None))
        if gid is None:
            print(ch, "not in", src); continue
        cm, avg = cmask_for(src, gid, v)
        wa = stem(cm)
        cur, cur_iou, _ = B.impression_mask(src, gid, v, cm)
        wc = stem(cur) if cur is not None else 0
        info = json.load(open(os.path.join(cdir, "cand", f"{gid}.json"), encoding="utf-8"))
        cands = []
        for k, cid in enumerate(info["ids"]):
            p = os.path.join(cdir, "cand", f"{gid}_{k:03d}.png")
            c = cv2.imread(p, -1).astype(np.float32) / 65535
            c = place(c, avg.shape, avg)
            tmp = os.path.join(outd, f"{gid}_{k:03d}.png")
            cv2.imwrite(tmp, (c * 65535).astype(np.uint16))
            m, iou, _ = B.impression_mask(src, gid, v, cm, tmp)
            if m is None:
                os.remove(tmp); continue
            cands.append(dict(k=k, id=cid, iou=iou, w=stem(m), path=tmp, mask=m))
        floor = min(0.80, cur_iou)
        ok = [c for c in cands if c["iou"] >= floor] or cands
        best = min(ok, key=lambda c: abs(np.log(c["w"] / wa)) if c["w"] else 9)
        for c in cands:
            if c is not best:
                os.remove(c["path"])
        rel = os.path.relpath(best["path"], ROOT).replace("\\", "/")
        picks[f"{key}/{gid}"] = rel
        r = dict(ch=ch, gid=gid, n=len(cands), avg_stem=round(wa, 1), current=dict(stem_ratio=round(wc / wa, 2), iou=round(cur_iou, 3)),
                 pick=dict(id=best["id"], stem_ratio=round(best["w"] / wa, 2), iou=round(best["iou"], 3), png=rel))
        log.append(r); print(json.dumps(r, ensure_ascii=False))
        rows.append((ch, cm, cur, best["mask"], r))
    json.dump(picks, open(picks_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lp = os.path.splitext(picks_p)[0] + "_log.json"
    old = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else {}
    old[key] = log
    json.dump(old, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # review sheet: average | current | pick, cropped to the letter
    font = ImageFont.truetype("times.ttf", 22)
    tiles = []
    for ch, cm, cur, new, r in rows:
        ys, xs = np.nonzero(cm | (cur if cur is not None else cm) | new)
        y0, y1, x0, x1 = ys.min() - 8, ys.max() + 8, xs.min() - 8, xs.max() + 8
        def tile(m, col):
            t = np.full((y1 - y0, x1 - x0, 3), 255, np.uint8)
            t[m[y0:y1, x0:x1]] = col
            return t
        trio = [tile(cm, (150, 150, 150)), tile(cur, (0, 0, 0)), tile(new, (0, 0, 0))]
        s = 160 / trio[0].shape[0]
        trio = [cv2.resize(t, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) for t in trio]
        row = np.hstack([np.pad(t, ((0, 0), (10, 10), (0, 0)), constant_values=255) for t in trio])
        im = Image.new("RGB", (max(row.shape[1], 560), row.shape[0] + 60), "white")
        im.paste(Image.fromarray(row), (0, 60))
        ImageDraw.Draw(im).text((6, 4), f"{ch}   average  |  now: stem {r['current']['stem_ratio']}x, overlap {r['current']['iou']}\n"
                                f"      pick (of {r['n']}): stem {r['pick']['stem_ratio']}x, overlap {r['pick']['iou']}", fill="black", font=font)
        tiles.append(np.array(im))
    W = max(t.shape[1] for t in tiles)
    sheet = np.vstack([np.pad(t, ((0, 10), (0, W - t.shape[1]), (0, 0)), constant_values=255) for t in tiles])
    Image.fromarray(sheet).save(sheet_p)
    print("wrote", picks_p, sheet_p)


if __name__ == "__main__":
    main()
