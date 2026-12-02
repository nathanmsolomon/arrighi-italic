"""Fidelity of a release font against the printed impressions it was averaged from (Dec 2 2026).

The measure the other revivals publish (Kis 1691, Colines, Christoffel 1768): for each sort, the
median IoU between the font's glyph and its printed impressions, against the median IoU of the
impressions with each other. Both are measured the same way: crop level, sub-pixel aligned by
phase correlation.

Labels are the OCR's (ligocr_tri1, or v6 for 1526), not a hand-checked transcription. To measure
against the impressions the font was actually averaged from, give a book its average directory
(book@avgdir): only pages that average drew on are read, and the impressions it rejected are left
out. Without one, every label with OCR confidence >= 0.9 is used, and misreads pull both numbers down.

Scale: the font's 1000 units are the base book's measured line pitch (Rome 103.2 px; Apologi
189 px). Other books are scaled by their median x-height against the base book's.

Usage (from the repository root, Python with numpy, opencv-python, fonttools, uharfbuzz):
  python -I -X utf8 scripts/fidelity.py <font.otf> <base pitch px> <seg dir>/<base book>[@<avg dir>] [<seg dir>/<book>[:ss03][@<avg dir>[,<avg dir>...]] ...]
        [--pages=40] [--per=30] [--json=out.json]
The first book is the base. ":ss03" shapes that book with the Vicenza forms (Arrighi 1524).
"""
import sys, os, json, random, itertools, glob, statistics
import cv2, numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

SKIP = set(",.-:;'’=⸗")  # tiny marks: IoU of a few pixels says little (Kis skips , . - : as well)


class PolyPen(BasePen):
    def __init__(self, gs):
        super().__init__(gs); self.polys = []; self.cur = []
    def _moveTo(self, p): self.cur = [p]
    def _lineTo(self, p): self.cur.append(p)
    def _curveToOne(self, a, b, c):
        p0 = self.cur[-1]
        for t in np.linspace(0, 1, 9)[1:]:
            u = 1 - t
            self.cur.append(tuple(u**3*np.array(p0) + 3*u*u*t*np.array(a) + 3*u*t*t*np.array(b) + t**3*np.array(c)))
    def _qCurveToOne(self, a, b):
        p0 = self.cur[-1]
        for t in np.linspace(0, 1, 9)[1:]:
            u = 1 - t
            self.cur.append(tuple(u*u*np.array(p0) + 2*u*t*np.array(a) + t*t*np.array(b)))
    def _closePath(self):
        if len(self.cur) > 2: self.polys.append(self.cur)
        self.cur = []
    _endPath = _closePath


def render(gs, name, s, SS=8):
    pp = PolyPen(gs); gs[name].draw(pp)
    if not pp.polys:
        return None
    pts = np.concatenate([np.array(p) for p in pp.polys])
    xmin, ymin = pts.min(0); xmax, ymax = pts.max(0)
    W = int((xmax - xmin) * s) + 4; H = int((ymax - ymin) * s) + 4
    m = np.zeros((H * SS, W * SS), np.uint8)
    for p in pp.polys:
        q = np.array([[((x - xmin) * s + 2) * SS, ((ymax - y) * s + 2) * SS] for x, y in p], np.int32)
        t = np.zeros_like(m); cv2.fillPoly(t, [q], 255); m ^= t
    return (cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA) > 127).astype(np.float32)


def iou_aligned(A, B):
    H = max(A.shape[0], B.shape[0]) + 12; W = max(A.shape[1], B.shape[1]) + 12
    pa = np.zeros((H, W), np.float32); pb = pa.copy()
    pa[:A.shape[0], :A.shape[1]] = A; pb[:B.shape[0], :B.shape[1]] = B
    (dx, dy), _ = cv2.phaseCorrelate(pa, pb)
    pb = cv2.warpAffine(pb, np.float32([[1, 0, -dx], [0, 1, -dy]]), (W, H)) > 0.5
    pa = pa > 0.5
    return (pa & pb).sum() / ((pa | pb).sum() + 1e-9)


def ink(path, otsu):
    im = cv2.imread(path, 0)
    m = (cv2.GaussianBlur(im, (3, 3), 0) < otsu).astype(np.uint8)
    # keep the components that touch the central third (drop neighbours' edges in the crop)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    h, w = m.shape; keep = np.zeros_like(m)
    for i in range(1, n):
        x, y, bw, bh, a = st[i]
        if a >= 4 and x < w * 2 / 3 and x + bw > w / 3:
            keep[lab == i] = 1
    ys, xs = np.nonzero(keep)
    if len(xs) == 0:
        return None
    return keep[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    opt = dict(x[2:].split("=", 1) for x in sys.argv[1:] if x.startswith("--"))
    fontp, pitch, books = a[0], float(a[1]), a[2:]
    NP, PER = int(opt.get("pages", 40)), int(opt.get("per", 30))
    blob = hb.Blob.from_file_path(fontp); face = hb.Face(blob); hfont = hb.Font(face)
    tt = TTFont(fontp); gs = tt.getGlyphSet(); order = tt.getGlyphOrder()

    def glyph_for(ch, feats):
        buf = hb.Buffer(); buf.add_str(ch); buf.guess_segment_properties()
        hb.shape(hfont, buf, feats)
        gl = [order[i.codepoint] for i in buf.glyph_infos]
        return gl[0] if len(gl) == 1 and gl[0] != ".notdef" else None

    random.seed(0)
    base_xh = None; book_xh = {}
    per_font, per_ref, cnt = {}, {}, {}
    for bk in books:
        bk, _, avgd = bk.partition("@")
        d, _, tag = bk.partition(":")
        keep = None  # ch -> (pages the average drew on, files it rejected)
        if avgd:  # one or more average dirs, comma-separated: their pages and rejections are pooled
            keep = {}
            for ad in avgd.split(","):
                gj = json.load(open(os.path.join(ad, "glyphs.json"), encoding="utf-8"))["glyphs"]
                for v in gj.values():
                    if v.get("ch") and v.get("copies"):
                        k = keep.setdefault(v["ch"], (set(), set()))
                        k[0].update(v["copies"]); k[1].update(r["file"].replace("\\", "/") for r in v.get("rejected", []))
        feats = {"liga": True, "ss03": True} if tag == "ss03" else {"liga": True}
        pages = sorted(glob.glob(os.path.join(d, "*", "instances.json")))
        random.shuffle(pages); pages = pages[:NP]
        metas = [(os.path.dirname(p), json.load(open(p, encoding="utf-8"))) for p in pages]
        name = os.path.basename(os.path.normpath(d))
        xs = [m["xheight"] for _, m in metas if m.get("xheight")]
        if name in book_xh:      # the same book's other cuts (seg_extra, seg_accent): its seg_tri1 scale
            xh = book_xh[name]
        else:
            xh = book_xh[name] = statistics.median(xs)
        if base_xh is None:
            base_xh = xh
        s = pitch / 1000 * xh / base_xh
        by = {}
        for pd, m in metas:
            for i in m["instances"]:
                if i.get("conf", 1) < 0.9 or "?" in i["ch"] or "~" in i["ch"]:
                    continue
                if keep is not None:
                    if i["ch"] not in keep:
                        continue
                    pg = os.path.basename(pd)
                    if pg not in keep[i["ch"]][0] or f"{pg}/{i['file']}" in keep[i["ch"]][1]:
                        continue
                by.setdefault(i["ch"], []).append((pd, i["file"], m["otsu"]))
        for ch, L in by.items():
            if ch in SKIP:
                continue
            g = glyph_for(ch, feats)
            if g is None:
                continue
            gm = render(gs, g, s)
            if gm is None:
                continue
            random.shuffle(L)
            # broken or mis-cut crops (a fragment, two letters): outside 0.6-1.6x the glyph's box in
            # either direction is not a usable impression of this sort (average.py's area test does the same)
            ims = []
            for pd, f, o in L:
                x = ink(os.path.join(pd, f), o)
                if x is not None and all(0.6 <= x.shape[k] / gm.shape[k] <= 1.6 for k in (0, 1)):
                    ims.append(x)
                if len(ims) >= PER:
                    break
            if not ims:
                continue
            key = g
            per_font.setdefault(key, []).extend(iou_aligned(gm, im) for im in ims)
            pairs = list(itertools.combinations(range(len(ims)), 2))
            per_ref.setdefault(key, []).extend(iou_aligned(ims[x], ims[y]) for x, y in random.sample(pairs, min(PER, len(pairs))))
            cnt[key] = cnt.get(key, 0) + len(ims)
        print(f"{os.path.basename(d)}: {len(metas)} pages, x-height {xh:.1f} px, scale {s:.4f} px/unit", flush=True)

    allf = [v for L in per_font.values() for v in L]; allr = [v for L in per_ref.values() for v in L]
    print(f"font vs impression       IoU median {np.median(allf):.3f}  ({len(allf)} comparisons, {len(per_font)} glyphs)")
    print(f"impression vs impression IoU median {np.median(allr):.3f}  ({len(allr)} pairs)")
    worst = sorted(per_font, key=lambda k: np.median(per_font[k]))[:10]
    print("lowest:", ", ".join(f"{k} {np.median(per_font[k]):.2f}" for k in worst))
    if "json" in opt:
        out = {"font_vs_print": round(float(np.median(allf)), 3), "print_vs_print": round(float(np.median(allr)), 3),
               "glyphs": {k: {"font": round(float(np.median(v)), 3),
                              "print": round(float(np.median(per_ref[k])), 3) if per_ref.get(k) else None,
                              "n": cnt[k]} for k, v in per_font.items()}}
        json.dump(out, open(opt["json"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
