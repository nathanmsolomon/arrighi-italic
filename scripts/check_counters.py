"""Which letters of an avg dir have counters the average closes, and what open_counters makes of them.

  check_counters.py <avg dir> <out.png> [chars]   (chars: comma list; default every glyph)

One row per letter: the typical impression, the average at its area-matched threshold, the same
after open_counters (reopened pixels in red). Prints open_counters' own report for each letter.
"""
import os, sys, json
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outline_trial import load, open_counters, gid, _thr_for_area  # noqa: E402

H = 160   # row height, px


def tile(img):
    s = H / img.shape[0]
    return cv2.resize(img, (max(1, round(img.shape[1] * s)), H), interpolation=cv2.INTER_AREA)


def main(avg, out, chars=None):
    g = json.load(open(os.path.join(avg, "glyphs.json"), encoding="utf-8"))["glyphs"]
    chars = chars or [v["ch"] for v in g.values()]
    rows = []
    for ch in chars:
        a, thr, _ = load(avg, ch)
        m0 = a > thr
        print(f"-- {ch} (n={g[gid(ch)]['n']})", flush=True)
        m1 = open_counters(m0, a, avg, ch)
        p = os.path.join(avg, f"inst_{gid(ch)}.png")
        im = cv2.imread(p, -1).astype(np.float32) / 65535 if os.path.exists(p) else np.zeros_like(a)
        mi = im > _thr_for_area(im, g[gid(ch)]["target_area"]) if im.any() else np.zeros(im.shape, bool)
        w = lambda m: np.where(m, 0, 255).astype(np.uint8)
        c0 = cv2.cvtColor(w(m0), cv2.COLOR_GRAY2BGR); c1 = c0.copy()
        c1[m0 & ~m1] = (0, 0, 230)
        ci = cv2.cvtColor(w(mi), cv2.COLOR_GRAY2BGR)
        ys, xs = np.nonzero(m0 | (mi if mi.shape == m0.shape else False))   # crop to the ink
        y0, y1, x0, x1 = max(ys.min() - 6, 0), ys.max() + 7, max(xs.min() - 6, 0), xs.max() + 7
        ci, c0, c1 = (c[y0:y1, x0:x1] for c in (ci, c0, c1))
        gap = np.full((H, 12, 3), 200, np.uint8)
        row = np.hstack([tile(ci), gap, tile(c0), gap, tile(c1)])
        lab = np.full((H, 70, 3), 255, np.uint8)
        cv2.putText(lab, f"{gid(ch)}", (4, H // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        if (m0 & ~m1).any():
            cv2.putText(lab, "opened", (4, H // 2 + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 230), 1)
        rows.append(np.hstack([lab, row]))
    wd = max(r.shape[1] for r in rows)
    sheet = np.vstack([np.hstack([r, np.full((H, wd - r.shape[1], 3), 255, np.uint8)]) for r in rows]
                      + [])
    sheet = np.vstack([np.vstack([r, np.full((6, wd, 3), 220, np.uint8)]) for r in
                       [sheet[i * H:(i + 1) * H] for i in range(len(rows))]])
    cv2.imwrite(out, sheet)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 else None)
