"""Measure a book's type, cut out every glyph-sized ink shape, and cluster them for
labelling by eye.

Usage: python -I analyze_book.py <book id> [k clusters, default 400]

Writes work/<id>/:
  stats.json      line pitch, x-height (px), pages used, glyph count
  glyphs.npz      every shape as a 32x32 thumbnail in a window fixed to its line
                  (so position against the baseline counts: p, d and o differ), with page, box
  clusters.json   cluster sizes and members; centres in centers.npy
  sheets/*.png    contact sheets: per cluster its mean, then up to 30 members cut from the
                  page at full resolution, largest clusters first

Shapes are connected ink components, not letters: touching letters, ligatures and broken
sorts appear as their own clusters, which is what labelling by eye sorts out.
"""
import os, sys, json, glob, time
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = 32


def binarize(g):
    bg = cv2.medianBlur(cv2.resize(g, None, fx=0.125, fy=0.125, interpolation=cv2.INTER_AREA), 9)
    bg = cv2.resize(bg, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) + 1
    norm = np.clip(g.astype(np.float32) / bg * 255, 0, 255).astype(np.uint8)
    _, b = cv2.threshold(norm, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return b, norm


def line_pitch(b):
    h, w = b.shape
    best = None
    for y0 in range(int(h * .1), int(h * .7), max(1, int(h * .12))):
        reg = b[y0:y0 + int(h * .28), int(w * .12):int(w * .88)].astype(np.float32)
        prof = reg.sum(1)
        if prof.max() <= 0:
            continue
        p = prof - prof.mean(); ac = np.correlate(p, p, "full")[len(p) - 1:]
        if ac[0] <= 0:
            continue
        ac /= ac[0]
        lo, hi = 20, min(450, len(ac) - 1)
        if hi <= lo:
            continue
        lag = lo + int(np.argmax(ac[lo:hi])); sc = float(ac[lag])
        if best is None or sc > best[1]:
            best = (lag, sc)
    return best


def page_glyphs(path, L):
    g = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if g is None:
        return []
    b, norm = binarize(g)
    n, lab, st, cen = cv2.connectedComponentsWithStats(b, 8)
    h, w = b.shape
    keep = []
    for i in range(1, n):
        x, y, cw, ch, a = st[i]
        # generous upper limits: Arrighi's swash capitals and long kerned f/ſ, flourished
        # ascenders and descenders reach far beyond an ordinary letter's box
        if ch < 0.12 * L or ch > 2.6 * L or cw < 0.04 * L or cw > 3.5 * L or a < 0.004 * L * L:
            continue
        if x <= 2 or y <= 2 or x + cw >= w - 2 or y + ch >= h - 2:
            continue
        if a > 0.85 * cw * ch:          # solid blocks: borders, stains
            continue
        keep.append((i, x, y, cw, ch))
    if len(keep) < 20:
        return []
    # lines: group by vertical centre; baseline = 80th percentile of bottoms in the group
    ys = np.array([y + ch / 2 for _, _, y, _, ch in keep])
    order = np.argsort(ys)
    lines, cur = [], [order[0]]
    for a_, b_ in zip(order, order[1:]):
        if ys[b_] - ys[a_] > 0.45 * L:
            lines.append(cur); cur = []
        cur.append(b_)
    lines.append(cur)
    out = []
    for li, members in enumerate(lines):
        if len(members) < 4:
            continue
        bottoms = np.array([keep[m][2] + keep[m][4] for m in members])
        base = float(np.percentile(bottoms, 70))
        top = int(round(base - 1.3 * L)); bot = int(round(base + 0.7 * L))   # room for flourishes above and below
        H = bot - top
        for m in members:
            i, x, y, cw, ch = keep[m]
            if y + ch < top or y > bot:      # belongs to another line
                continue
            x0 = int(x + cw / 2 - H / 2)
            win = np.zeros((H, H), np.uint8)
            sy0, sy1 = max(0, top), min(h, bot); sx0, sx1 = max(0, x0), min(w, x0 + H)
            sub = (lab[sy0:sy1, sx0:sx1] == i).astype(np.uint8) * 255
            win[sy0 - top:sy0 - top + sub.shape[0], sx0 - x0:sx0 - x0 + sub.shape[1]] = sub
            out.append((cv2.resize(win, (T, T), interpolation=cv2.INTER_AREA), li, x, y, cw, ch, top, H))
    return out


def kmeans(X, k, iters=25, seed=0):
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), k, replace=False)].copy()
    for _ in range(iters):
        d = (X ** 2).sum(1)[:, None] - 2 * X @ C.T + (C ** 2).sum(1)[None]
        a = d.argmin(1)
        for j in range(k):
            m = a == j
            C[j] = X[m].mean(0) if m.any() else X[rng.integers(len(X))]
    return C


def assign(X, C, chunk=50000):
    out = np.empty(len(X), np.int32)
    cc = (C ** 2).sum(1)[None]
    for s in range(0, len(X), chunk):
        x = X[s:s + chunk]
        out[s:s + chunk] = ((x ** 2).sum(1)[:, None] - 2 * x @ C.T + cc).argmin(1)
    return out


def main():
    bid = sys.argv[1]; k = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    src = os.path.join(ROOT, "source", "books", bid)
    out = os.path.join(ROOT, "work", bid); os.makedirs(os.path.join(out, "sheets"), exist_ok=True)
    pages = sorted(glob.glob(os.path.join(src, "n*.jpg")))
    # 1. line pitch from a sample of pages
    samp = pages[len(pages) // 6: len(pages) * 5 // 6: max(1, len(pages) // 30)]
    pitches = []
    for p in samp:
        g = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
        if g is None:
            continue
        r = line_pitch(binarize(g)[0])
        if r and r[1] > 0.55:
            pitches.append(r[0])
    if not pitches:
        print(bid, "no text pages found"); return
    L = float(np.median(pitches))
    print(bid, len(pages), "pages; line pitch", L, "px from", len(pitches), "pages", flush=True)
    # 2. glyphs
    thumbs, meta = [], []
    for pi, p in enumerate(pages):
        for (t, li, x, y, cw, ch, top, H) in page_glyphs(p, L):
            thumbs.append(t); meta.append((pi, li, x, y, cw, ch, top, H))
        if pi % 25 == 0:
            print(time.strftime("%H:%M"), bid, "page", pi, "glyphs", len(thumbs), flush=True)
    if len(thumbs) < 500:
        print(bid, "too few glyphs:", len(thumbs)); return
    thumbs = np.array(thumbs, np.uint8); meta = np.array(meta, np.int32)
    np.savez_compressed(os.path.join(out, "glyphs.npz"), thumbs=thumbs, meta=meta, pages=np.array([os.path.basename(p) for p in pages]))
    hs = meta[:, 5].astype(float)
    xh = float(np.median(hs[(hs > 0.2 * L) & (hs < 0.5 * L)])) if ((hs > 0.2 * L) & (hs < 0.5 * L)).any() else None
    # 3. PCA + k-means
    X = thumbs.reshape(len(thumbs), -1).astype(np.float32) / 255
    mu = X.mean(0); rng = np.random.default_rng(1)
    sub = X[rng.choice(len(X), min(60000, len(X)), replace=False)] - mu
    _, _, Vt = np.linalg.svd(sub, full_matrices=False); P = Vt[:64]
    Z = (X - mu) @ P.T
    fit = Z[rng.choice(len(Z), min(120000, len(Z)), replace=False)]
    k = min(k, max(20, len(Z) // 50))
    C = kmeans(fit, k)
    a = assign(Z, C)
    sizes = np.bincount(a, minlength=k); order = np.argsort(-sizes)
    centers = np.array([X[a == j].mean(0).reshape(T, T) if sizes[j] else np.zeros((T, T)) for j in range(k)], np.float32)
    np.save(os.path.join(out, "centers.npy"), centers[order])
    json.dump(dict(order=order.tolist(), sizes=sizes[order].tolist()),
              open(os.path.join(out, "clusters.json"), "w"))
    np.save(os.path.join(out, "assign.npy"), np.argsort(order)[a].astype(np.int32))   # cluster rank per glyph
    # 4. contact sheets, 20 clusters per sheet; members cut from the page at full resolution
    cache = {}
    def crop(m):
        pi, li, x, y, cw, ch, top, H = m
        if pi not in cache:
            if len(cache) > 40:
                cache.clear()
            cache[pi] = cv2.imread(pages[pi], cv2.IMREAD_GRAYSCALE)
        # the glyph's own box plus a small margin, letterboxed (its position against the
        # baseline is in the cluster mean, the first tile)
        g = cache[pi]; mx = max(2, cw // 10); my = max(3, H // 9)
        c = g[max(0, y - my):y + ch + my, max(0, x - mx):x + cw + mx]
        if not c.size:
            return np.full((48, 48), 255, np.uint8)
        s = 48 / max(c.shape)
        c = cv2.resize(c, (max(1, int(c.shape[1] * s)), max(1, int(c.shape[0] * s))), interpolation=cv2.INTER_AREA)
        tile = np.full((48, 48), 255, np.uint8)
        oy, ox = (48 - c.shape[0]) // 2, (48 - c.shape[1]) // 2
        tile[oy:oy + c.shape[0], ox:ox + c.shape[1]] = c
        return tile
    rank = np.argsort(order)[a]
    for s in range(0, k, 20):
        rows = []
        for r in range(s, min(k, s + 20)):
            idx = np.where(rank == r)[0]
            if len(idx) == 0:
                continue
            pick = idx[np.linspace(0, len(idx) - 1, min(30, len(idx))).astype(int)]
            mean = cv2.resize((255 - centers[order[r]] * 255).astype(np.uint8), (48, 48))
            tiles = [mean] + [crop(meta[i]) for i in pick]
            tiles += [np.full((48, 48), 255, np.uint8)] * (31 - len(tiles))
            lab_ = np.full((50, 70), 255, np.uint8)
            cv2.putText(lab_, f"{r}", (2, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 0, 1)
            cv2.putText(lab_, f"n{len(idx)}", (2, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.4, 0, 1)
            rows.append(np.hstack([lab_] + [np.pad(t, 1, constant_values=200) for t in tiles]))
        if rows:
            cv2.imwrite(os.path.join(out, "sheets", f"clusters_{s:03d}-{s + 19:03d}.png"), np.vstack(rows))
    stats = dict(book=bid, pages=len(pages), line_pitch_px=L, pitch_pages=len(pitches),
                 xheight_px=xh, glyphs=int(len(thumbs)), clusters=int(k), largest=sizes[order][:10].tolist())
    json.dump(stats, open(os.path.join(out, "stats.json"), "w"), indent=1)
    print(bid, "done:", stats, flush=True)


if __name__ == "__main__":
    main()
