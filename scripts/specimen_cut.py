"""Cut the labelled letters out of the 1529 specimen sheet (Harvard copy) alphabet rows.

Usage: python -I specimen_cut.py   -> work/specimen/instances.json + PNGs, specimen_rows.png

The sheet prints the alphabet as single sorts with wide spaces between them, so each row is
cut by connected ink grouped across small gaps (letters of a digraph, i's dot), and the
groups are labelled in order from ROWS (read off the sheet by eye at full size). A row whose
group count does not match its labels is reported and skipped. Output is the same format as
seg_ocr.py (one page "sheet"), so check_letters.norm and the comparison scripts can use it.
"""
import os, json
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source", "specimen_1529_harvard", "drs_23223666_full.png")
OUT = os.path.join(ROOT, "work", "specimen", "sheet")
S = 4358 / 2000   # the row positions below were read on a 2000-px preview
ROWS = [  # (y range in the preview, x range in the preview, labels)
    ((165, 205), (200, 1800), "a b c d ε f g ch e gh k i l j m n o p q r ω s t ſ u z v ç x y th ph h".split()),
    ((210, 240), (200, 1800), "A B C D E F G CH Є GH K I L J M N O P Q R Ω S T Σ Ʊ Z V Ʒ X Y TH PH H".split()),
    ((310, 345), (200, 900), "a ε e i o ω u".split()),
]
XH_LETTERS = set("acemnorsuvxzωε")
# extra cuts (page px) where sorts touch or nearly do: Q's tail runs into R; PH into H
SPLITS = {1: [2365, 3637]}


def main():
    g = cv2.imread(SRC, cv2.IMREAD_GRAYSCALE)
    os.makedirs(OUT, exist_ok=True)
    otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    paper = int(np.percentile(g, 90))
    inst, xhs, review = [], [], []
    for li, ((ya, yb), (xa, xb), labels) in enumerate(ROWS):
        y0, y1 = int((ya - 8) * S), int((yb + 8) * S)
        sub = (g[y0:y1] < otsu).astype(np.uint8)
        n, lab0, st, _ = cv2.connectedComponentsWithStats(sub, 8)
        lab = np.zeros(g.shape, lab0.dtype); lab[y0:y1] = lab0   # page coordinates
        cyc = st[:, 1] + st[:, 3] / 2 + y0   # a piece belongs to the row its centre is in
        comps = [i for i in range(1, n) if st[i, 4] >= 12 and xa * S < st[i, 0] < xb * S and ya * S <= cyc[i] <= yb * S]
        comps.sort(key=lambda i: st[i, 0])
        groups = []
        for i in comps:
            if groups and st[i, 0] - max(st[j, 0] + st[j, 2] for j in groups[-1]) < 30:
                groups[-1].append(i)
            else:
                groups.append([i])
        for x in SPLITS.get(li, []):
            groups = [part for grp in groups for part in ([j for j in grp if st[j, 0] < x], [j for j in grp if st[j, 0] >= x]) if part]
        # a full stop after a sort (ç. h. u.) is a small piece right of the letter on the baseline
        big = lambda grp: max(st[j, 4] for j in grp)
        low = lambda grp: max(st[k, 1] + st[k, 3] for k in grp)
        groups = [[j for j in grp if not (st[j, 2] <= 12 and st[j, 3] <= 12 and low(grp) - (st[j, 1] + st[j, 3]) <= 8
                                          and st[j, 0] > min(st[k, 0] for k in grp) + 0.5 * (max(st[k, 0] + st[k, 2] for k in grp) - min(st[k, 0] for k in grp)))]
                  for grp in groups]
        groups = [grp for grp in groups if big(grp) >= 60]
        print(f"row {li}: {len(groups)} groups, {len(labels)} labels")
        if len(groups) != len(labels):
            continue
        bottoms = [max(st[j, 1] + st[j, 3] for j in grp) for grp, c in zip(groups, labels) if c in XH_LETTERS or c.isupper()]
        base = float(np.median(bottoms)) + y0
        for grp, c in zip(groups, labels):
            xs0 = min(st[j, 0] for j in grp); ys0 = min(st[j, 1] for j in grp) + y0
            xs1 = max(st[j, 0] + st[j, 2] for j in grp); ys1 = max(st[j, 1] + st[j, 3] for j in grp) + y0
            gx0, gy0 = max(0, xs0 - 6), max(0, ys0 - 6)
            crop = g[gy0:ys1 + 6, gx0:xs1 + 6]
            m = np.isin(lab[gy0:ys1 + 6, gx0:xs1 + 6], grp)
            m = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
            clean = np.where(m, crop, np.uint8(paper)).astype(np.uint8)
            fn = f"{len(inst):04d}.png"
            cv2.imwrite(os.path.join(OUT, fn), clean)
            inst.append(dict(file=fn, ch=c, line=li, x0=int(xs0), x1=int(xs1), y0=int(ys0), y1=int(ys1),
                             crop=[int(gx0), int(gy0)], baseline=base, slope=0.0, conf=1.0, parts=len(grp)))
            if c in XH_LETTERS and li != 1:
                xhs.append(ys1 - ys0)
            review.append((c, clean))
    xh = float(np.median(xhs)) if xhs else None
    json.dump(dict(instances=inst, otsu=float(otsu), source=os.path.basename(SRC), xheight=xh),
              open(os.path.join(OUT, "instances.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(inst), "letters; x-height", xh)


if __name__ == "__main__":
    main()
