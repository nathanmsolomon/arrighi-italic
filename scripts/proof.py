"""Proof sheet: re-set page lines with the font, at the scan's own scale, under the scan.

Usage: python -I -X utf8 proof.py <font> <book> <page> <out.png> [--pitch=103.2] [--lines=0-8]
         [--features=ss03,...]   (on top of liga: ss03 = Vicenza forms; a Vicenza page wants
         --pitch=103.2/scale, scale from work/vicenza/sources.json, since the font is at Rome's x-height)

Text comes from the tri1 OCR (ALTO): each word is shaped with HarfBuzz (so liga makes ſt, ct
...) and placed at the scan word's ink-left on the line's baseline; inside a word only the
font's advances place the letters, so this tests the spacing as well as the shapes.
Per line: scan, font, overlay (black = both, red = scan only, blue = font only).
Glyphs the pilot lacks show as .notdef boxes.
"""
import os, sys, json
import numpy as np, cv2, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import alto_lines, base_at, ROOT  # noqa: E402

SS = 4
PLAIN = {"ë": "", "C.sw": "",
         "": "ç"}   # tri1's c-cedilla -> the font's U+00E7 (Trissino's letter)   # labels -> the font's PUA (flicked e, swash C)


class PolyPen(BasePen):
    def __init__(self, gs):
        super().__init__(gs); self.polys = []; self.cur = []
    def _moveTo(self, p): self.cur = [p]
    def _lineTo(self, p): self.cur.append(p)
    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur[-1]
        for t in np.linspace(0, 1, 10)[1:]:
            u = 1 - t
            self.cur.append(tuple(u**3*p0[k]+3*u*u*t*p1[k]+3*u*t*t*p2[k]+t**3*p3[k] for k in (0, 1)))
    def _closePath(self):
        if self.cur: self.polys.append(self.cur)
        self.cur = []


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    fontp, book, page, outp = args
    s = float(opts.get("pitch", 103.2)) / 1000
    l0, l1 = (int(v) for v in opts.get("lines", "0-8").split("-"))
    tt = TTFont(fontp); gs = tt.getGlyphSet(); order = tt.getGlyphOrder()
    blob = hb.Blob.from_file_path(fontp); hbf = hb.Font(hb.Face(blob))
    im = cv2.imread(os.path.join(ROOT, "source", "books", book, page + ".jpg"), cv2.IMREAD_GRAYSCALE)
    _, bw = cv2.threshold(cv2.GaussianBlur(im, (3, 3), 0), 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    lines = alto_lines(os.path.join(ROOT, "work", "kraken", book, f"{page}_{opts.get('model', 'tri1')}.xml"))
    # sorts tri1 cannot read, found on the page ink (work/seg_extra): q; (cut_que.py), the stroked
    # q and its tilde form (split_sort/split_tilde), "(" (find_paren.py; tri1 says ſ or C). Each
    # replaces the OCR character nearest its left edge.
    exf = os.path.join(ROOT, "work", "seg_extra", book, page, "instances.json")
    extra = json.load(open(exf, encoding="utf-8"))["instances"] if os.path.exists(exf) else []
    for i in extra:
        if i["ch"].endswith("?") or i["line"] >= len(lines):
            continue
        cs = lines[i["line"]]["chars"]
        k = min(range(len(cs)), key=lambda k: abs(cs[k][1] - i["x0"]), default=None)
        if k is not None and abs(cs[k][1] - i["x0"]) <= 25:
            cs[k] = (i["ch"],) + tuple(cs[k][1:])
    rows, ious = [], []
    for li in range(l0, min(l1, len(lines))):
        ln = lines[li]
        h = ln["y1"] - ln["y0"]; y0, y1 = int(ln["y0"] - 0.35 * h), int(ln["y1"] + 0.35 * h)
        x0, x1 = ln["x0"] - 20, ln["x1"] + 20
        fr = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS), np.uint8)
        for w0, w1 in ln["words"]:
            text = "".join(PLAIN.get(c, c) for c, x, _ in ln["chars"] if w0 - 2 <= x <= w1 and c.strip())
            if not text:
                continue
            cols = np.where(bw[y0:y1, max(0, w0 - 4):w1 + 2].any(0))[0]
            if not len(cols):
                continue
            ink_left = w0 - 4 + cols[0]
            buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
            hb.shape(hbf, buf, dict({"liga": True}, **{f: True for f in opts.get("features", "").split(",") if f}))
            glyphs = [(order[i.codepoint], p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
            pp = PolyPen(gs); gs[glyphs[0][0]].draw(pp)
            lft = min(p[0] for poly in pp.polys for p in poly) if pp.polys else 0
            pen_x = ink_left - lft * s
            for nm, adv in glyphs:
                base = base_at(ln, pen_x)
                pp = PolyPen(gs); gs[nm].draw(pp)
                m = np.zeros_like(fr)
                for poly in pp.polys:
                    t = np.zeros_like(fr)
                    cv2.fillPoly(t, [np.array([[(pen_x + x * s - x0) * SS, (base - y * s - y0) * SS] for x, y in poly], np.int32)], 255)
                    m ^= t
                fr |= m; pen_x += adv * s
        font_bw = cv2.resize(fr, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) > 127
        sc = bw[y0:y1, x0:x1] > 0
        # score only this line's ink: pieces centred inside the line box (not the lines above/below)
        n, lab, st, cen = cv2.connectedComponentsWithStats(sc.astype(np.uint8), 8)
        own = np.isin(lab, [i for i in range(1, n) if ln["y0"] - y0 <= cen[i, 1] <= ln["y1"] - y0])
        sc_own = sc & own
        both, so, fo = (sc_own & font_bw).sum(), (sc_own & ~font_bw).sum(), (~sc & font_bw).sum()
        ious.append(both / max(1, both + so + fo))
        ov = np.full(sc.shape + (3,), 255, np.uint8)
        ov[sc & font_bw] = (40, 40, 40); ov[sc & ~font_bw] = (40, 40, 230); ov[~sc & font_bw] = (230, 120, 30)
        fnt = np.where(font_bw, 0, 255).astype(np.uint8)
        strip = [cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_GRAY2BGR), cv2.cvtColor(fnt, cv2.COLOR_GRAY2BGR), ov]
        rows.append(np.vstack(strip + [np.full((14, x1 - x0, 3), 200, np.uint8)]))
    W = max(r.shape[1] for r in rows)
    cv2.imwrite(outp, np.vstack([np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0)), constant_values=255) for r in rows]))
    print(f"{page}: {len(rows)} lines, overlap (IoU) per line", " ".join(f"{v:.2f}" for v in ious), f"mean {np.mean(ious):.3f}")


if __name__ == "__main__":
    main()
