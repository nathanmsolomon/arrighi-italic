"""Same fount or not? Compare two books letter by letter.

Usage: python -I compare_letters.py <book A> <book B> [min letters per label, default 15]

For every label both books have (from seg_ocr.py), the median letter image is built in a
window fixed to the baseline and x-height (check_letters.norm), separately for each
book and for each book's two halves of pages. Per letter: correlation between the books'
medians, against the correlation between each book's own halves (what "identical"
looks like at this sample size and scan). A letter that falls clearly below its
baseline differs in design or size. Writes work/seg/compare_<A>_<B>.md and a sheet
pairing the medians.
"""
import os, sys, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_letters import norm, H, W, SEG  # noqa: E402


def load(bid):
    by = {}
    files = sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json")))
    for pi, js in enumerate(files):
        d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
        if not xh:
            continue
        for it in d["instances"]:
            img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), cv2.IMREAD_GRAYSCALE)
            if img is not None:
                by.setdefault(it["ch"], []).append((pi % 2, norm(img, it, xh)))
    return by


def shape(m):
    """The median's outline, independent of how dark it printed: thresholded at half its
    own peak, lightly blurred (a 1-2 px registration error should not count)."""
    b = (m >= 0.5 * m.max()).astype(np.float32)
    return cv2.GaussianBlur(b, (0, 0), 1.2)


def thin(b):
    """Zhang-Suen thinning: the stroke's centreline, so stroke weight (inking, wear) drops out."""
    im = b.astype(np.uint8).copy()
    while True:
        changed = False
        for step in (0, 1):
            P = np.pad(im, 1)
            n = [P[:-2, 1:-1], P[:-2, 2:], P[1:-1, 2:], P[2:, 2:], P[2:, 1:-1], P[2:, :-2], P[1:-1, :-2], P[:-2, :-2]]
            B = sum(n)
            A = sum(((n[i] == 0) & (n[(i + 1) % 8] == 1)).astype(np.uint8) for i in range(8))
            if step == 0:
                c = (n[0] * n[2] * n[4] == 0) & (n[2] * n[4] * n[6] == 0)
            else:
                c = (n[0] * n[2] * n[6] == 0) & (n[0] * n[4] * n[6] == 0)
            rm = (im == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if rm.any():
                im[rm] = 0; changed = True
        if not changed:
            return im


def skel_dist(a, b):
    """Mean distance (px, in the 64-px window) from each centreline to the other's: 0 for
    identical designs; the Caslon skeleton test in miniature."""
    sa = thin(a >= 0.5 * a.max()); sb = thin(b >= 0.5 * b.max())
    if sa.sum() == 0 or sb.sum() == 0:
        return float("nan")
    da = cv2.distanceTransform((1 - sa).astype(np.uint8), cv2.DIST_L2, 3)
    db = cv2.distanceTransform((1 - sb).astype(np.uint8), cv2.DIST_L2, 3)
    return float((db[sa == 1].mean() + da[sb == 1].mean()) / 2)


def r(a, b):
    a = shape(a).reshape(-1); b = shape(b).reshape(-1)
    a = a - a.mean(); b = b - b.mean()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def main():
    A, B = sys.argv[1], sys.argv[2]; mn = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    la, lb = load(A), load(B)
    rows, tiles = [], []
    for ch in sorted(set(la) & set(lb), key=lambda c: -min(len(la[c]), len(lb[c]))):
        if len(la[ch]) < mn or len(lb[ch]) < mn:
            continue
        ma = np.median([x for _, x in la[ch]], 0); mb = np.median([x for _, x in lb[ch]], 0)
        halves, skh = [], []
        for L in (la[ch], lb[ch]):
            h0 = [x for p, x in L if p == 0]; h1 = [x for p, x in L if p == 1]
            if len(h0) >= mn // 2 and len(h1) >= mn // 2:
                m0, m1 = np.median(h0, 0), np.median(h1, 0)
                halves.append(r(m0, m1)); skh.append(skel_dist(m0, m1))
        base = min(halves) if halves else float("nan")
        rows.append((ch, len(la[ch]), len(lb[ch]), r(ma, mb), base, skel_dist(ma, mb), max(skh) if skh else float("nan")))
        if len(tiles) < 40:
            tiles.append(np.hstack([255 - ma * 255, np.full((H, 4), 180), 255 - mb * 255]).astype(np.uint8))
    rep = [f"# Letter-by-letter comparison: {A} against {B}", "",
           "Correlation of the two books' median letter outlines (thresholded at half their peak, so inking weight does not count), against the lower of the books' own split-half correlations (baseline for identical).", "",
           "Skeleton: mean distance between centrelines (px in a 64-px window, independent of stroke weight), against the books' own split halves.", "",
           "| Letter | n A | n B | outline A vs B | baseline | gap | skeleton A vs B | skeleton baseline |", "|---|---|---|---|---|---|---|---|"]
    for ch, na, nb, x, base, sd, sb in rows:
        rep.append(f"| `{ch}` | {na} | {nb} | {x:.3f} | {base:.3f} | {x - base:+.3f} | {sd:.2f} | {sb:.2f} |")
    gaps = [x - b for _, _, _, x, b, _, _ in rows if b == b]
    sk = [(sd, sb) for *_, sd, sb in rows if sd == sd and sb == sb]
    rep += ["", f"Median outline gap over {len(gaps)} letters: {np.median(gaps):+.3f}" if gaps else "No letters to compare.",
            f"Median skeleton distance: between books {np.median([a for a, _ in sk]):.2f} px, within books (halves) {np.median([b for _, b in sk]):.2f} px" if sk else ""]
    out = os.path.join(ROOT, "work", SEG, f"compare_{A}_{B}")
    open(out + ".md", "w", encoding="utf-8").write("\n".join(rep) + "\n")
    if tiles:
        per = 8; rows_img = [np.hstack([np.pad(t, 3, constant_values=255) for t in tiles[s:s + per]] +
                                       [np.full((H + 6, (2 * W + 4 + 6)), 255, np.uint8)] * (per - len(tiles[s:s + per])))
                             for s in range(0, len(tiles), per)]
        cv2.imwrite(out + ".png", cv2.resize(np.vstack(rows_img), None, fx=1.5, fy=1.5, interpolation=cv2.INTER_NEAREST))
    print("\n".join(rep[-1:]))


if __name__ == "__main__":
    main()
