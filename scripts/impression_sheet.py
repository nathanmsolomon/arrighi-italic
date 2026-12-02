"""Review sheet for the Impression fonts (Dec 2 2026): for every glyph, the averaged glyph (grey) and
the chosen real impression (black) drawn over it, with its overlap with the average. Glyphs whose
impression overlaps the average below 0.6 are framed in red: look at those first.

Usage: python -I -X utf8 scripts/impression_sheet.py <Impression.otf> <clean.otf> <out.png>
Reads <Impression>.impressions.json, which build.py --variant=impression writes beside the font.
"""
import sys, os, json
import numpy as np, cv2
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from PIL import Image, ImageDraw, ImageFont


class Poly(BasePen):
    def __init__(self, gs):
        super().__init__(gs); self.polys = []; self.cur = []
    def _moveTo(self, p): self.cur = [p]
    def _lineTo(self, p): self.cur.append(p)
    def _curveToOne(self, a, b, c):
        p0 = np.array(self.cur[-1], float)
        for t in np.linspace(0, 1, 10)[1:]:
            self.cur.append(tuple((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * np.array(a) + 3 * (1 - t) * t ** 2 * np.array(b) + t ** 3 * np.array(c)))
    def _closePath(self):
        if self.cur: self.polys.append(self.cur)
        self.cur = []
    _endPath = _closePath


def raster(gs, name, s, W, H, base):
    m = np.zeros((H, W), np.int32)
    if name not in gs:
        return m.astype(bool)
    p = Poly(gs); gs[name].draw(p)
    for poly in p.polys:
        pts = np.array([[20 + x * s, base - y * s] for x, y in poly], np.int32)
        t = np.zeros((H, W), np.uint8); cv2.fillPoly(t, [pts], 1); m += t
    return (m % 2) == 1


def main():
    imp, cln, out = sys.argv[1:4]
    log = json.load(open(os.path.splitext(imp)[0] + ".impressions.json", encoding="utf-8"))
    gi, gc = TTFont(imp).getGlyphSet(), TTFont(cln).getGlyphSet()
    s, W, H, base, cols = 0.16, 200, 230, 160, 10
    rows = (len(log) + cols - 1) // cols
    sheet = np.full((rows * (H + 30) + 60, cols * W), 255, np.uint8)
    rgb = cv2.cvtColor(sheet, cv2.COLOR_GRAY2BGR)
    for k, r in enumerate(log):
        y, x = 60 + (k // cols) * (H + 30), (k % cols) * W
        a = raster(gc, r["name"], s, W, H, base); b = raster(gi, r["name"], s, W, H, base)
        cell = rgb[y:y + H, x:x + W]
        cell[a] = (200, 200, 200)
        cell[b] = (0, 0, 0)
        cell[a & ~b] = (150, 150, 235)   # average only: pink
        if r["iou"] < 0.6:
            cv2.rectangle(rgb, (x + 2, y + 2), (x + W - 3, y + H + 26), (0, 0, 220), 3)
    pil = Image.fromarray(cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil)
    try:
        f = ImageFont.truetype("times.ttf", 20); fb = ImageFont.truetype("times.ttf", 24)
    except OSError:
        f = fb = ImageFont.load_default()
    d.text((10, 15), f"{os.path.basename(imp)}: black = the real impression, pink = where only the average has ink. "
                     f"Red frame: overlap with the average below 0.6.", fill=0, font=fb)
    for k, r in enumerate(log):
        y, x = 60 + (k // cols) * (H + 30), (k % cols) * W
        d.text((x + 8, y + H + 2), f"{k + 1}. {r['ch']}  {r['iou']:.2f}", fill=(200, 0, 0) if r["iou"] < 0.6 else 0, font=f)
    pil.save(out)
    print("wrote", out, len(log), "glyphs;", sum(r["iou"] < 0.6 for r in log), "flagged")


if __name__ == "__main__":
    main()
