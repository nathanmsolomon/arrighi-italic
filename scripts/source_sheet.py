"""Side-by-side of one letter from several averaged books on one canvas (scale_avg.py first), as
build.py would trace it (area threshold, open_counters, hairlines, clean), to choose a source.

  source_sheet.py <out.png> <chars> <avg dir>...     (chars: comma list; a book lacking one is blank)

Each row shares one window, baseline (blue) and the first book's x-height (grey); the
impression count is printed under each.
"""
import os, sys, json
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import clean, recover_hairlines, _thr_for_area  # noqa: E402
from outline_trial import open_counters, gid  # noqa: E402

XH = 33.58   # Rome x-height, scan px (ink height of n m u, Nov 5)
S = 0.35     # display scale of the 4x-upsampled canvas


def mask(d, ch):
    g = json.load(open(os.path.join(d, "glyphs.json"), encoding="utf-8"))
    v = g["glyphs"].get(gid(ch))
    if not v:
        return None, None, g
    a = cv2.GaussianBlur(cv2.imread(os.path.join(d, f"avg_{gid(ch)}.png"), -1).astype(np.float32) / 65535, (0, 0), 1.5)
    thr = _thr_for_area(a, v["target_area"]) if v.get("target_area") else 0.5
    return clean(recover_hairlines(a, open_counters(a > thr, a, d, ch), thr)), v["n"], g


def main(out, chars, dirs):
    rows = []
    for ch in chars:
        ms = [mask(d, ch) for d in dirs]
        have = [m for m, _, _ in ms if m is not None]
        u = np.any(have, axis=0)
        ys, xs = np.nonzero(u)
        y0, y1, x0, x1 = ys.min() - 30, ys.max() + 30, xs.min() - 30, xs.max() + 30
        tiles = []
        for (m, n, g), d in zip(ms, dirs):
            t = np.full((y1 - y0, x1 - x0, 3), 255, np.uint8)
            if m is not None:
                t[m[y0:y1, x0:x1]] = 0
            br = g["base_row"] - y0; up = g["up"]
            cv2.line(t, (0, br), (t.shape[1], br), (230, 120, 0), 2)
            cv2.line(t, (0, br - round(XH * up)), (t.shape[1], br - round(XH * up)), (170, 170, 170), 2)
            t = cv2.resize(t, None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
            lab = np.full((34, t.shape[1], 3), 255, np.uint8)
            cv2.putText(lab, f"{ch!r}"[1:-1].encode("ascii", "backslashreplace").decode() + f"  n={n or '-'}",
                        (4, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
            tiles += [np.vstack([t, lab]), np.full((t.shape[0] + 34, 10, 3), 200, np.uint8)]
        rows.append(np.hstack(tiles))
    wd = max(r.shape[1] for r in rows)
    sheet = np.vstack([np.vstack([np.hstack([r, np.full((r.shape[0], wd - r.shape[1], 3), 255, np.uint8)]),
                                  np.full((8, wd, 3), 200, np.uint8)]) for r in rows])
    hdr = np.full((30, wd, 3), 255, np.uint8)
    cv2.putText(hdr, "  |  ".join(os.path.basename(os.path.normpath(d)) for d in dirs), (4, 22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1)
    cv2.imwrite(out, np.vstack([hdr, sheet]))
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2].split(","), sys.argv[3:])
