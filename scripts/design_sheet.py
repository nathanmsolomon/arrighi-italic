"""One design or two? A sheet for judging by eye, plus proportion measurements.

Usage: ARRIGHI_SEG=seg_v6 python -I design_sheet.py   -> work/<SEG>/design_sheet.png, design.md

Per letter (rows, most Rome-vs-Vicenza-different first): the median letter of four books,
two Rome 1524 copies of the Coryciana and two Vicenza 1529 books, each in the window fixed to
baseline and x-height, then three overlays (red = first book only, blue = second only,
black = both):
  Rome vs Vicenza (Seville Coryciana / Getty Epistola), the question;
  Vicenza vs Vicenza (Epistola / Sophonisba), what one design in two books looks like;
  Rome vs Rome (two Coryciana copies), what one edition in two scans looks like.
A real difference shows as a consistent red/blue fringe in the first overlay that the two
control overlays lack. Uniform fringes all round (thicker / thinner) are inking, not design.
Last two columns: the 1529 specimen sheet's sort (Harvard copy, about 300 ppi, so softer) and
its overlay on the Getty Epistola median (red = sheet only, blue = Epistola only).

design.md: ascender and descender lengths in x-heights (b d h l k, p q, f ſ) per book, which
scale and inking hardly affect; different proportions mean a different cut.
"""
import os, sys, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_letters import H, W, SEG  # noqa: E402
from compare_letters import load, skel_dist  # noqa: E402
from trissino_split import sheet_letters  # noqa: E402

BOOKS = [("ARes06407", "Rome 1524 Coryciana (Seville)"), ("bub_gb_jgQWxZ0d7gYC", "Rome 1524 Coryciana (BNC Roma)"),
         ("epistoladeltriss00tris", "Vicenza 1529 Epistola (Getty)"), ("lasophonisbadelt00tris", "Vicenza 1529 Sophonisba (Getty)")]
SKIP = set(",.;:-?()'&")


def overlay(a, b):
    a = a >= 0.5 * a.max(); b = b >= 0.5 * b.max()
    im = np.full((H, W, 3), 255, np.uint8)
    im[a & ~b] = (40, 40, 230); im[b & ~a] = (230, 120, 30); im[a & b] = (0, 0, 0)   # BGR: red, blue, black
    return im


def proportions():
    rows = []
    for bid, name in BOOKS:
        asc, desc, fl = [], [], []
        for js in glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json")):
            d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
            if not xh:
                continue
            for it in d["instances"]:
                up = (it["baseline"] - it["y0"]) / xh; down = (it["y1"] - it["baseline"]) / xh
                if it["ch"] in "bdhlk":
                    asc.append(up)
                elif it["ch"] in "pq":
                    desc.append(down)
                elif it["ch"] in "fſ":
                    fl.append(up + down)
        md = lambda v: f"{np.median(v):.2f} (n {len(v)})" if v else "-"
        rows.append(f"| {name} | {md(asc)} | {md(desc)} | {md(fl)} |")
    return rows


def main():
    L = [load(b) for b, _ in BOOKS]
    sheet = sheet_letters()
    rows = []
    for ch in set(L[0]) & set(L[2]):
        if ch in SKIP or any(len(l.get(ch, [])) < 10 for l in L):
            continue
        m = [np.median([x for _, x in l[ch]], 0) for l in L]
        d_q, d_v, d_r = skel_dist(m[0], m[2]), skel_dist(m[2], m[3]), skel_dist(m[0], m[1])
        rows.append((d_q - max(d_v, d_r), ch, m, d_q, d_v, d_r))
    rows.sort(key=lambda t: -t[0])
    gap = np.full((H, 6, 3), 255, np.uint8); sep = np.full((H, 16, 3), 255, np.uint8)
    lines = []
    for ex, ch, m, d_q, d_v, d_r in rows:
        tiles = [cv2.cvtColor((255 - x * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR) for x in m]
        lab = np.full((H, 120, 3), 255, np.uint8)
        cv2.putText(lab, ch, (4, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2)
        cv2.putText(lab, f"{d_q:.1f}/{d_v:.1f}/{d_r:.1f}", (34, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
        parts = [lab]
        for t in tiles:
            parts += [t, gap]
        parts += [sep, overlay(m[0], m[2]), gap, overlay(m[2], m[3]), gap, overlay(m[0], m[1]), sep]
        if ch in sheet:
            parts += [cv2.cvtColor((255 - sheet[ch] * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR), gap, overlay(sheet[ch], m[2])]
        else:
            parts += [np.full((H, 2 * W + 6, 3), 255, np.uint8)]
        lines.append(np.pad(np.hstack(parts), ((2, 2), (0, 0), (0, 0)), constant_values=255))
    head = np.full((40, lines[0].shape[1], 3), 255, np.uint8)
    for x, t in [(124, "Rome"), (124 + 2 * (W + 6), "Vicenza"), (124 + 4 * (W + 6) + 16, "R/V"),
                 (124 + 5 * (W + 6) + 16, "V/V"), (124 + 6 * (W + 6) + 16, "R/R"),
                 (124 + 7 * (W + 6) + 32, "sheet"), (124 + 8 * (W + 6) + 32, "S/V")]:
        cv2.putText(head, t, (x, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    half = (len(lines) + 1) // 2
    cols = [np.vstack([head] + lines[:half]), np.vstack([head] + lines[half:] + [np.full_like(lines[0], 255)] * (2 * half - len(lines)))]
    sheet = np.hstack([cols[0], np.full((cols[0].shape[0], 30, 3), 255, np.uint8), cols[1]])
    out = os.path.join(ROOT, "work", SEG)
    cv2.imwrite(os.path.join(out, "design_sheet.png"), cv2.resize(sheet, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
    rep = ["# One design or two: proportions and per-letter distances", "",
           "Proportions in x-heights (medians): a different cut shows here; inking and scan scale hardly do.", "",
           "| Book | ascender b d h l k (above baseline) | descender p q (below baseline) | f ſ total length |", "|---|---|---|---|"]
    rep += proportions()
    rep += ["", "Skeleton distance per letter (px in a 64-px window): Rome vs Vicenza / Vicenza vs Vicenza / Rome vs Rome, most different first.", "",
            "| Letter | R/V | V/V | R/R | excess |", "|---|---|---|---|---|"]
    rep += [f"| `{ch}` | {a:.2f} | {b:.2f} | {c:.2f} | {e:+.2f} |" for e, ch, _, a, b, c in rows]
    open(os.path.join(out, "design.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("\n".join(rep[:12]))


if __name__ == "__main__":
    main()
