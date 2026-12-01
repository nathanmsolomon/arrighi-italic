"""Outline trial: Caslon's tracing against fitting the curves to the averaged letter directly.

  prep   <avg dir> <chars> -> work/outline_trial/<id>.npz   (main Python: OpenCV + potrace)
  (fit)  scripts/fit_outline.py, run with the kraken venv's Python (PyTorch, GPU)
  render <avg dir> <chars> -> work/outline_trial/trial.png + trial.md

A (traced): Caslon build.py's "clean" variant: average blurred 1.5 px, thresholded to the real
  letters' ink area, potrace alphamax 1.0, opttolerance 0.3.
B (fitted): potrace run coarse (alphamax 1.3, opttolerance 1.5: fewer, longer curves), then every
  control point moved by gradient descent until the drawn outline matches the grey edge of the
  average itself (sub-pixel, not the thresholded mask). See fit_outline.py.
Both are scored against the average's own threshold contour: points, mean and worst boundary
deviation (scan px), area error.
"""
import os, sys, json
import numpy as np, cv2, potrace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "outline_trial")


def gid(ch):
    return "_".join(f"{ord(c):04X}" for c in ch)


def load(avg, ch):
    g = json.load(open(os.path.join(avg, "glyphs.json"), encoding="utf-8"))
    v = g["glyphs"][gid(ch)]
    a = cv2.imread(os.path.join(avg, f"avg_{gid(ch)}.png"), -1).astype(np.float32) / 65535
    a = cv2.GaussianBlur(a, (0, 0), 1.5)
    tgt = v.get("target_area"); lo, hi = 0.02, 0.98
    for _ in range(30):
        t = (lo + hi) / 2
        lo, hi = (t, hi) if (a > t).sum() > tgt else (lo, t)
    return a, (lo + hi) / 2 if tgt else 0.5, g["up"]


def _thr_for_area(a, tgt):
    lo, hi = 0.02, 0.98
    for _ in range(30):
        t = (lo + hi) / 2
        lo, hi = (t, hi) if (a > t).sum() > tgt else (lo, t)
    return (lo + hi) / 2


def open_counters(m, a, avg, ch, grow=8):
    """Small counters (the e's eye) sit a little differently on each impression, so the average
    fills them in and the area-matched threshold (set by the strokes) leaves a speck that potrace
    drops. For each counter of the typical real impression (inst_*.png) that the average has
    shrunk below 60% of its area, re-threshold the average alone near that counter (the counter
    grown by `grow` px) until the averaged counter has the impression's area; the averaged
    position and shape are kept. Same idea as Caslon build.py's _j_dot."""
    p = os.path.join(avg, f"inst_{gid(ch)}.png")
    tgt = json.load(open(os.path.join(avg, "glyphs.json"), encoding="utf-8"))["glyphs"][gid(ch)].get("target_area")
    if not os.path.exists(p) or not tgt:
        return m
    im = cv2.imread(p, -1).astype(np.float32) / 65535
    mi = im > _thr_for_area(im, tgt)
    n, lab, st, _ = cv2.connectedComponentsWithStats((~mi).astype(np.uint8), 4)
    m = m.copy()
    for i in range(1, n):
        x, y, w, h, want = st[i]
        if x == 0 or y == 0 or x + w == mi.shape[1] or y + h == mi.shape[0] or want < 60:
            continue   # the background, or a speck
        hole = lab == i
        near = cv2.dilate(hole.astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8)) > 0
        seed = np.unravel_index(np.argmin(np.where(near, a, 9)), a.shape)   # lightest point there

        def area(t):   # the counter holding the seed; t None = the mask as it is
            bg = ~(m if t is None else np.where(near, a > t, m))
            if not bg[seed]:
                return 0, None
            k, lb = cv2.connectedComponents(bg.astype(np.uint8), connectivity=4)
            c = lb == lb[seed]
            return (1 << 30) if c[0].any() or c[-1].any() or c[:, 0].any() or c[:, -1].any() else int(c.sum()), c
        have = area(None)[0]
        if have >= 0.6 * want:
            continue
        lo, hi = float(a[seed]), 1.0   # higher threshold -> bigger counter
        for _ in range(30):
            t = (lo + hi) / 2
            lo, hi = (lo, t) if area(t)[0] > want else (t, hi)
        got, c = area((lo + hi) / 2)
        m[c] = False
        print(f"{ch}: counter thresholded on its own to the impression's area ({have} -> {got}, want {want} px)")
    return m


def segments(path):
    """potrace path -> list of contours, each a list of cubics [(p0, c1, c2, p1), ...] and a
    per-join flag (True = corner: the join may stay sharp)."""
    out = []
    for curve in path:
        p = np.array([curve.start_point.x, curve.start_point.y]); segs, corner = [], []
        for s in curve.segments:
            if s.is_corner:
                c, e = np.array([s.c.x, s.c.y]), np.array([s.end_point.x, s.end_point.y])
                for q0, q1 in ((p, c), (c, e)):
                    segs.append([q0, q0 + (q1 - q0) / 3, q0 + 2 * (q1 - q0) / 3, q1]); corner.append(True)
                p = e
            else:
                c1, c2, e = (np.array([q.x, q.y]) for q in (s.c1, s.c2, s.end_point))
                segs.append([p, c1, c2, e]); corner.append(False); p = e
        out.append((np.array(segs, np.float32), np.array(corner)))
    return out


def trace(mask, alphamax, opttol):
    return segments(potrace.Bitmap(~mask).trace(turdsize=60, turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY,
                                                alphamax=alphamax, opticurve=True, opttolerance=opttol))


def pack(contours):
    segs = np.concatenate([c[0] for c in contours]); corner = np.concatenate([c[1] for c in contours])
    ids = np.concatenate([np.full(len(c[0]), k) for k, c in enumerate(contours)])
    return segs, corner, ids


def prep(avg, chars):
    os.makedirs(OUT, exist_ok=True)
    for ch in chars:
        a, thr, up = load(avg, ch)
        m = open_counters(a > thr, a, avg, ch)
        A = pack(trace(m, 1.0, 0.3)); B = pack(trace(m, 1.3, 1.5))
        np.savez(os.path.join(OUT, f"{gid(ch)}.npz"), a=a, thr=thr, up=up, mask=m,
                 A_segs=A[0], A_corner=A[1], A_ids=A[2], B_segs=B[0], B_corner=B[1], B_ids=B[2])
        print(ch, "A", len(A[0]), "segments; B start", len(B[0]))


def poly(segs, ids, k=24):
    t = np.linspace(0, 1, k, endpoint=False)[:, None]
    out = []
    for c in np.unique(ids):
        pts = []
        for p0, c1, c2, p1 in segs[ids == c]:
            pts.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * p1)
        out.append(np.concatenate(pts))
    return out


def score(polys, a, thr, up, m=None):
    """mean / max distance (scan px) from the average's threshold contour (or the traced mask,
    counters opened) to the outline, and the filled outline's area error against it."""
    m = (a > thr if m is None else m).astype(np.uint8)
    fill = np.zeros_like(m)   # even-odd: each contour XORed in
    for p in polys:
        one = np.zeros_like(m); cv2.fillPoly(one, [np.round(p * 8).astype(np.int32)], 1, shift=3); fill ^= one
    cs, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    ref = np.concatenate([c[:, 0, :] for c in cs]).astype(np.float32)
    P = np.concatenate(polys)
    d = np.array([np.sqrt(((P - r) ** 2).sum(1)).min() for r in ref[:: max(1, len(ref) // 1500)]])
    return d.mean() / up, d.max() / up, (fill.sum() - m.sum()) / m.sum()


def render(avg, chars):
    rows, md = [], ["| Letter | traced points | fitted points | traced mean/max dev (scan px) | fitted mean/max dev | traced area err | fitted area err |", "|---|---|---|---|---|---|---|"]
    for ch in chars:
        f = os.path.join(OUT, f"{gid(ch)}.npz"); z = np.load(f)
        fit = os.path.join(OUT, f"{gid(ch)}_fit.npz")
        if not os.path.exists(fit):
            print(ch, "no fit yet"); continue
        zf = np.load(fit); a, thr, up = z["a"], float(z["thr"]), int(z["up"])
        PA = poly(z["A_segs"], z["A_ids"]); PB = poly(zf["segs"], z["B_ids"])
        mk = z["mask"] if "mask" in z else None
        sA, sB = score(PA, a, thr, up, mk), score(PB, a, thr, up, mk)
        md.append(f"| `{ch}` | {len(z['A_segs'])} | {len(zf['segs'])} | {sA[0]:.2f} / {sA[1]:.2f} | {sB[0]:.2f} / {sB[1]:.2f} | {sA[2]:+.1%} | {sB[2]:+.1%} |")
        ys, xs = np.where(a > 0.05); y0, y1, x0, x1 = max(0, ys.min() - 20), ys.max() + 20, max(0, xs.min() - 20), xs.max() + 20
        tiles = []
        for P, segs, col in ((PA, z["A_segs"], (0, 90, 220)), (PB, zf["segs"], (200, 60, 0))):   # BGR: orange, blue
            im = cv2.cvtColor((255 - a[y0:y1, x0:x1] * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            for p in P:
                cv2.polylines(im, [np.round((p - [x0, y0]) * 8).astype(np.int32)], True, col, 1, cv2.LINE_AA, shift=3)
            for s in segs:
                cv2.circle(im, tuple(int(round(v)) for v in (s[0] - [x0, y0])), 3, col, -1, cv2.LINE_AA)
            tiles.append(im)
        h = max(t.shape[0] for t in tiles)
        rows.append(np.hstack([np.pad(t, ((0, h - t.shape[0]), (4, 4), (0, 0)), constant_values=255) for t in tiles]))
    W = max(r.shape[1] for r in rows)
    cv2.imwrite(os.path.join(OUT, "trial.png"), np.vstack([np.pad(r, ((4, 4), (0, W - r.shape[1]), (0, 0)), constant_values=255) for r in rows]))
    open(os.path.join(OUT, "trial.md"), "w", encoding="utf-8").write("\n".join(md) + "\n\nOrange = traced (Caslon method), blue = fitted; dots are on-curve points.\n")
    print("\n".join(md))


if __name__ == "__main__":
    {"prep": prep, "render": render}[sys.argv[1]](sys.argv[2], list(sys.argv[3].split(",")))
