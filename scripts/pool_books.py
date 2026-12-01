"""Pool one letter's averages from several books (all on Rome's canvas, scale_avg.py make) into one
average of all their impressions, placed where the font's current average sits.

  pool_books.py <ref dir> <out dir> <chars comma list> <candidate dir>...

ref dir = the font's current source for these letters (e.g. ARes06407_pilot, or a Vicenza _rome
dir); it is a candidate too. For each letter:
  1. every candidate's average is registered (shift only, sub-pixel phase correlation of the
     blurred density) to the medoid: the candidate that agrees best with the others;
  2. LABEL CHECK: a candidate whose registered correlation with the medoid is under MIN_CORR is
     left out (the OCR put other letters under that label in that book). With only two
     candidates, both must pass against each other or the letter is not pooled;
  3. the kept averages are combined, weight n / scale^2 (scale = the book's scale_avg factor: a
     lower-resolution scan, scale > 1, carries less detail per impression; Rome = 1);
  4. the result is shifted to the ref's position (registered to the ref when the ref passed the
     check, else to the medoid's place on the ref: ink edges then move and swap_letters.py
     corrects the metrics ink width).
Writes avg_ (pooled), std_ (medoid's, registered), inst_ (the ref's if kept, else the medoid's)
and glyphs.json (n = sum of kept n, target_area = weighted mean; "pooled_from" lists each book,
its n, weight and correlation). A letter that is not pooled is left out of the out dir.
Report: <out dir>/pool_report.txt. Nothing is composed: every pixel is an average of impressions.
"""
import os, sys, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outline_trial import gid  # noqa: E402

MIN_CORR = float(os.environ.get("POOL_MIN_CORR", "0.85"))


def head(d):
    g = json.load(open(os.path.join(d, "glyphs.json"), encoding="utf-8"))
    return {k: v for k, v in g.items() if k != "glyphs"}, g["glyphs"]


def img(d, pre, k):
    f = os.path.join(d, f"{pre}_{k}.png")
    return cv2.imread(f, -1).astype(np.float32) / 65535 if os.path.exists(f) else None


def shift_of(a, b):
    """Shift (dx, dy) that moves b onto a, and the correlation after it."""
    ys, xs = np.nonzero((a > 0.05) | (b > 0.05))
    if len(ys) == 0:
        return (0.0, 0.0), 0.0
    m = 60
    y0, y1 = max(0, ys.min() - m), min(a.shape[0], ys.max() + m)
    x0, x1 = max(0, xs.min() - m), min(a.shape[1], xs.max() + m)
    A = cv2.GaussianBlur(a[y0:y1, x0:x1], (0, 0), 3); B = cv2.GaussianBlur(b[y0:y1, x0:x1], (0, 0), 3)
    win = cv2.createHanningWindow((A.shape[1], A.shape[0]), cv2.CV_32F)
    (dx, dy), _ = cv2.phaseCorrelate(B, A, win)
    return (dx, dy), corr(a, move(b, dx, dy))


def move(b, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(b, M, (b.shape[1], b.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)


def corr(a, b):
    m = (a > 0.05) | (b > 0.05)
    if m.sum() < 10:
        return 0.0
    x, y = a[m] - a[m].mean(), b[m] - b[m].mean()
    return float((x * y).sum() / (np.sqrt((x * x).sum() * (y * y).sum()) + 1e-9))


def main():
    ref, out, chars, cands = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4:]
    hr, _ = head(ref)
    dirs = [ref] + [c for c in cands if os.path.abspath(c) != os.path.abspath(ref)]
    heads = {d: head(d) for d in dirs}
    for d, (h, _) in heads.items():
        if any(h[x] != hr[x] for x in ("up", "base_row", "width", "height")):
            sys.exit(f"{d}: canvas differs from {ref}")
    os.makedirs(out, exist_ok=True)
    keep, rep = {}, []
    for ch in chars:
        k = gid(ch)
        have = [d for d in dirs if k in heads[d][1] and img(d, "avg", k) is not None]
        rep.append(f"== {ch}  ({len(have)} books have it)")
        if len(have) < 2:
            rep.append("   fewer than two sources: not pooled"); continue
        A = {d: img(d, "avg", k) for d in have}
        # pairwise registered correlations -> medoid
        C = np.eye(len(have))
        for i in range(len(have)):
            for j in range(i + 1, len(have)):
                C[i, j] = C[j, i] = shift_of(A[have[i]], A[have[j]])[1]
        # medoid: best impression-weighted agreement with the others (a book with many impressions
        # counts more than a single stray one)
        wn = np.array([np.sqrt(max(heads[d][1][k].get('n', 0), 1)) for d in have])
        mi = int(np.argmax([(np.delete(C[i], i) * np.delete(wn, i)).sum() / np.delete(wn, i).sum() for i in range(len(have))]))
        med = have[mi]
        kept, info = [], []
        for i, d in enumerate(have):
            g = heads[d][1][k]; s = heads[d][0].get("scale", 1.0)
            (dx, dy), r = ((0.0, 0.0), 1.0) if d == med else shift_of(A[med], A[d])
            ok = r >= MIN_CORR
            info.append(dict(book=heads[d][0].get("scaled_from", os.path.basename(d.rstrip("/\\"))),
                             n=g.get("n", 0), weight=round(g.get("n", 0) / s ** 2, 2), corr=round(r, 3), kept=ok))
            rep.append(f"   {'KEPT' if ok else 'out '} {info[-1]['book']:28} n {g.get('n', 0):4}  scale {s:.3f}"
                       f"  corr {r:.3f}  shift {dx:+.1f},{dy:+.1f}{'  (medoid)' if d == med else ''}{'  (ref)' if d == ref else ''}")
            if ok:
                kept.append((d, g, g.get("n", 0) / s ** 2, move(A[d], dx, dy)))
        if len(kept) < 2:
            rep.append("   fewer than two pass the label check: not pooled"); continue
        W = sum(w for *_, w, _ in kept)
        pooled = sum(w * a for *_, w, a in kept) / W
        # place: on the ref if it passed (its registration to the pooled average), else the medoid's place
        ref_ok = any(d == ref for d, *_ in kept)
        if ref_ok:
            (dx, dy), _ = shift_of(A[ref], pooled); pooled = move(pooled, dx, dy)
        else:
            (dx, dy), _ = shift_of(A[ref], A[med]); pooled = move(pooled, dx, dy)
            rep.append(f"   ref left out: pooled average placed at the medoid's registration to the ref ({dx:+.1f},{dy:+.1f}): ink edges move")
        cv2.imwrite(os.path.join(out, f"avg_{k}.png"), np.clip(pooled * 65535, 0, 65535).astype(np.uint16))
        (sx, sy), _ = shift_of(pooled, A[med])
        sd = img(med, "std", k)
        if sd is not None:
            cv2.imwrite(os.path.join(out, f"std_{k}.png"), np.clip(move(sd, sx, sy) * 65535, 0, 65535).astype(np.uint16))
        isrc = ref if ref_ok else med
        ins = img(isrc, "inst", k)
        if ins is not None:
            (ix, iy), _ = shift_of(pooled, A[isrc])
            cv2.imwrite(os.path.join(out, f"inst_{k}.png"), np.clip(move(ins, ix, iy) * 65535, 0, 65535).astype(np.uint16))
        tas = [(w, g.get("target_area")) for _, g, w, _ in kept if g.get("target_area")]
        v = dict(heads[ref][1].get(k) or heads[med][1][k])
        v.update(ch=ch, n=int(sum(g.get("n", 0) for _, g, _, _ in kept)), pooled_from=info, source="pool_books.py")
        if tas:
            v["target_area"] = sum(w * t for w, t in tas) / sum(w for w, _ in tas)
        v["rejected"] = []; v.pop("copies", None)   # spacing.py reads "rejected" (names the source book's files)
        keep[k] = v
        rep.append(f"   POOLED: n {v['n']} from {len(kept)} books (was n {heads[ref][1].get(k, {}).get('n', '-')})")
    json.dump(dict(hr, glyphs=keep), open(os.path.join(out, "glyphs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "pool_report.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
