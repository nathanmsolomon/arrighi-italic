"""Specimen sheet for a release font (Dec 1 2026; run by make_release.sh): sample lines shaped with
HarfBuzz (liga on, plus the features each line names), drawn from the font's own outlines. No scan
material is used, so the PNG can ship with the fonts.

Usage: python -I -X utf8 specimen.py <font.otf> <out.png> 1524|1526
"""
import sys
import numpy as np, cv2, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from PIL import Image, ImageDraw, ImageFont

S = "ſ"
LINES = {
    "1524": [
        ("Lowercase", "abcdefghilmnopqrstuxyz " + S, {}),
        ("Capitals", "ABCDEFGHIKLMNOPQRSTVXY", {}),
        ("Sorts and ligatures", S + "t " + S + S + " " + S + "i " + S + S + "i ff fi ct tt gg qꝫ ꝙ ꝙ̃ & ( ) . , : ; ? -", {}),
        ("Trissino's letters", "ε ω Ω ç z j k ki ’ ⸗ Ʊ à ò ì ὲ è ù", {}),
        ("Vicenza forms off / on (ss03)", "p q v G " + S + "t", {}),
        ("", "p q v G " + S + "t", {"ss03": True}),
        ("Flicked e (ss01), swash C (ss02)", "fine, Corycio", {"ss01": True, "ss02": True}),
        ("Coryciana, Rome 1524", "Ve" + S + "tro, atqꝫ ho" + S + "tium adepta, inqꝫ feretry", {}),
        ("", "Templo appen" + S + "a Iouis, heic melior locus", {}),
        ("Trissino, Vicenza 1529", "Giω Giωrgiω Tri" + S + S + "inω a l’illu" + S + "tri" + S + S + "imi", {"ss03": True}),
    ],
    "1526": [
        ("Lowercase", "abcdefghilmnopqrstuvxy " + S, {}),
        ("Capitals", "ABCDEFGHILMNOPRSTV", {}),
        ("Sorts and ligatures", S + "t " + S + "i fi ff ffi ct æ œ ) . , - ?", {}),
        ("Collenuccio, Apologi, 1526", "trin" + S + "ecus. MIS. Recte tu quide Sophia, " + S + "ed", {}),
        ("", "si ego te præoptauero, Chry" + S + "ium non emam", {}),
        ("", "quando mihi i" + S + "ta quæ polliceris præ" + S + "tabis? ui-", {}),
    ],
}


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
        if self.cur:
            self.polys.append(self.cur)
        self.cur = []
    _endPath = _closePath


def main():
    fp, out, which = sys.argv[1:4]
    tt = TTFont(fp); gs = tt.getGlyphSet(); order = tt.getGlyphOrder()
    font = hb.Font(hb.Face(open(fp, "rb").read()))
    upm = tt["head"].unitsPerEm; px = 64 / upm          # 64 px em
    W, lh, x0 = 2400, 150, 40
    rows = LINES[which]
    img = np.full((150 + lh * len(rows), W), 255, np.uint8)
    pil = Image.fromarray(img); d = ImageDraw.Draw(pil)
    try:
        lab = ImageFont.load_default(size=22); big = ImageFont.load_default(size=34)
    except TypeError:
        lab = big = ImageFont.load_default()
    nm = tt["name"]
    d.text((x0, 30), f"{nm.getDebugName(4)}  ·  version {nm.getDebugName(5).replace('Version ', '')}  ·  {len(order)} glyphs", fill=0, font=big)
    img = np.array(pil); y = 150
    for label, text, feats in rows:
        if label:
            pil = Image.fromarray(img); ImageDraw.Draw(pil).text((x0, y - 34), label, fill=110, font=lab); img = np.array(pil)
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties()
        hb.shape(font, b, dict({"liga": True}, **feats))
        x = x0; base = y + 50
        acc = np.zeros(img.shape, np.int32)
        for info, pos in zip(b.glyph_infos, b.glyph_positions):
            g = order[info.codepoint]; pen = Poly(gs); gs[g].draw(pen)
            for poly in pen.polys:
                pts = np.array([[x + (pos.x_offset + px_) * px, base - (pos.y_offset + py_) * px] for px_, py_ in poly], np.int32)
                t = np.zeros(img.shape, np.uint8); cv2.fillPoly(t, [pts], 1, lineType=cv2.LINE_8); acc += t
            x += pos.x_advance * px
        img[(acc % 2) == 1] = 0
        y += lh
    xs = np.where((img < 128).any(0))[0]
    img = img[:, :min(W, xs.max() + 60)] if len(xs) else img
    cv2.imwrite(out, img)
    print("wrote", out)


if __name__ == "__main__":
    main()
