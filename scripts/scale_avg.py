"""Bring another book's averages to the base book's scale, for merge_avg.py and build.py.

  scale_avg.py fit <base avg> <other avg> <chars>        scale that best registers shared letters
  scale_avg.py make <base avg> <other avg> <out> <scale> [chars]
  scale_avg.py space <base avg> <other avg> <out> <scale>
  scale_avg.py metrics <space dir> <scaled dir> <scale>

fit: for each letter (one design in both books: t, ë), the other book's average is resized by s
  and matched against the base's (normalised cross-correlation, any shift); prints the best s per
  letter. Line pitch and x-height give the expected range (body set solid in both cities).
make: resizes avg_/std_/inst_ images by `scale`, pastes them into the base's canvas with the
  baselines on one row, scales target_area by scale^2, and writes glyphs.json with the base's
  header plus scaled_from/scale. merge_avg.py then sees an identical canvas.
space: an avg dir for spacing the other book on its own pages (word_pos.py, spacing.py): its own
  letters as they are, plus every base letter it lacks resized by 1/scale (spacing.py only needs
  their ink widths, and pairs with them). The base letters' rejection lists are dropped (they
  name the base book's files).
metrics: the space dir's metrics.json (other book's px) times scale -> the scaled dir's
  metrics.json, for the letters that dir has (build.py reads it next to the averages).
"""
import os, sys, json
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outline_trial import gid  # noqa: E402


def head(d):
    g = json.load(open(os.path.join(d, "glyphs.json"), encoding="utf-8"))
    return {k: v for k, v in g.items() if k != "glyphs"}, g["glyphs"]


def img(d, pre, ch):
    return cv2.imread(os.path.join(d, f"{pre}_{gid(ch)}.png"), -1)


def crop(a, pad):
    ys, xs = np.nonzero(a > 0.15)
    return a[max(ys.min() - pad, 0):ys.max() + pad + 1, max(xs.min() - pad, 0):xs.max() + pad + 1]


def fit(base, other, chars):
    for ch in chars:
        # whole frames, background included: a template smaller than the letter would otherwise
        # fit inside a stroke and score well
        sh = 24
        b = crop(img(base, "avg", ch).astype(np.float32) / 65535, 80)
        bp = cv2.copyMakeBorder(b, sh, sh, sh, sh, cv2.BORDER_CONSTANT, value=0)
        o = crop(img(other, "avg", ch).astype(np.float32) / 65535, 0)
        best = []
        # search range: SCALE_FIT_RANGE=lo,hi (default 0.70,1.40; the Lyon Rime's 4778 px scan needs
        # less than 0.70, Nov 13)
        lo, hi = map(float, os.environ.get("SCALE_FIT_RANGE", "0.70,1.40").split(","))
        for s in np.arange(lo, hi, 0.0025):
            t = cv2.resize(o, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
            if t.shape[0] > b.shape[0] or t.shape[1] > b.shape[1]:
                continue
            f = np.zeros_like(b); y, x = (b.shape[0] - t.shape[0]) // 2, (b.shape[1] - t.shape[1]) // 2
            f[y:y + t.shape[0], x:x + t.shape[1]] = t
            # the base frame centred on its ink bbox too, so the shift search stays within +-sh
            best.append((float(cv2.matchTemplate(bp, f, cv2.TM_CCORR_NORMED).max()), float(s)))
        r, s = max(best)
        near = [x for x in best if x[0] > r - 0.005]
        print(f"{ch}: best scale {s:.4f} (corr {r:.3f}; within 0.005 of it: "
              f"{min(x[1] for x in near):.3f}-{max(x[1] for x in near):.3f})")


def make(base, other, out, scale, chars=None):
    hb, _ = head(base); ho, go = head(other)
    if hb["up"] != ho["up"]:
        sys.exit("upsampling differs")
    os.makedirs(out, exist_ok=True)
    keep = {}
    for k, v in go.items():
        if chars and v["ch"] not in chars:
            continue
        for pre in ("avg", "std", "inst"):
            im = img(other, pre, v["ch"])
            if im is None:
                continue
            # baseline row r -> r*scale; place it on the base canvas's baseline row
            t = cv2.resize(im, None, fx=scale, fy=scale,
                           interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
            big = np.zeros((hb["height"], hb["width"]) + im.shape[2:], im.dtype)
            dy = hb["base_row"] - round(ho["base_row"] * scale); dx = (hb["width"] - t.shape[1]) // 2
            ys, xs = max(dy, 0), max(dx, 0)                    # clip what overhangs the canvas
            sy, sx = ys - dy, xs - dx
            h = min(t.shape[0] - sy, hb["height"] - ys); w = min(t.shape[1] - sx, hb["width"] - xs)
            big[ys:ys + h, xs:xs + w] = t[sy:sy + h, sx:sx + w]
            lost = float(t.astype(np.float64).sum() - big.astype(np.float64).sum()) / max(float(t.sum()), 1)
            if pre == "avg" and lost > 0.001:
                print(f"WARNING {v['ch']}: {lost:.1%} of the ink falls outside the base canvas")
            cv2.imwrite(os.path.join(out, f"{pre}_{k}.png"), big)
        keep[k] = dict(v, target_area=v["target_area"] * scale ** 2 if v.get("target_area") else None)
    json.dump(dict(hb, glyphs=keep, scaled_from=os.path.basename(os.path.normpath(other)), scale=scale),
              open(os.path.join(out, "glyphs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(out, len(keep), "letters at scale", scale)


def space(base, other, out, scale):
    hb, gb = head(base); ho, go = head(other)
    os.makedirs(out, exist_ok=True)
    have = {v["ch"] for v in go.values()}
    keep = {}
    for k, v in go.items():
        cv2.imwrite(os.path.join(out, f"avg_{k}.png"), img(other, "avg", v["ch"])); keep[k] = v
    for k, v in gb.items():
        if v["ch"] in have:
            continue
        im = img(base, "avg", v["ch"])
        cv2.imwrite(os.path.join(out, f"avg_{k}.png"), cv2.resize(im, None, fx=1 / scale, fy=1 / scale,
                    interpolation=cv2.INTER_AREA if scale > 1 else cv2.INTER_CUBIC))
        keep[k] = dict(v, rejected=[], from_base=True)
    json.dump(dict(ho, glyphs=keep), open(os.path.join(out, "glyphs.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(out, len(keep), "letters,", len(keep) - len(go), "from the base at 1 /", scale)


def metrics(sdir, scaled, scale):
    m = json.load(open(os.path.join(sdir, "metrics.json"), encoding="utf-8"))
    want = {v["ch"] for v in head(scaled)[1].values()}
    g = {c: dict(o, **{f: o[f] * scale for f in ("adv", "lsb", "rsb", "inkw")}) for c, o in m["glyphs"].items() if c in want}
    json.dump(dict(m, glyphs=g, scaled_from=sdir, scale=scale),
              open(os.path.join(scaled, "metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(scaled, len(g), "letters' metrics at scale", scale)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "fit":
        fit(a[1], a[2], a[3].split(","))
    elif a[0] == "space":
        space(a[1], a[2], a[3], float(a[4]))
    elif a[0] == "metrics":
        metrics(a[1], a[2], float(a[3]))
    else:
        make(a[1], a[2], a[3], float(a[4]), a[5].split(",") if len(a) > 5 else None)
