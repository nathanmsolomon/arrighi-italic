"""Re-cut letters that reach past their neighbours (g's loop, f's and ſ's kerned tails) by
matching against a template, instead of by the OCR span alone.

Usage: ARRIGHI_SEG=seg_v6 python -I recut.py <book> [model v6]   (run twice: the second pass
       uses templates built from the first pass's cleaner letters)

seg_ocr.py gives each character the ink whose centre lies in its own span (its OCR position
to the next character's). g's lower loop swings left under the previous letter, and f and
ſ hang their tails left and their heads right, so that ink went to neighbours or was
dropped. Here, for the labels in TARGET: the template is the book's median of its current
letters of that label (the better-matching half); candidate ink pieces are those within
0.9 x-heights left and 0.5 right of the span; starting from the pieces in the span, pieces
are added or removed one at a time while that raises the correlation with the template
(in check_letters.norm's window). Pieces wider than 2.5 x-heights (touching letters) are not
candidates. Results replace the label's letters in instances.json ("recut": 1); a letter
correlating below 0.5 with its template is dropped.
RECUT_FROM (env) takes some labels' templates from another book, for a set too mixed for its
own median to be a good template (the Epistola ſ, Nov 5).
"""
import os, sys, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_letters import norm, SEG  # noqa: E402
from seg_ocr import alto_lines, base_at  # noqa: E402

TARGET = {"g", "f", "ſ", "ſt", "ſſ", "ff", "fi", "y"}


def corr(a, b):
    a = a.reshape(-1) - a.mean(); b = b.reshape(-1) - b.mean()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def templates(bid):
    by = {}
    for js in glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json")):
        d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
        if not xh:
            continue
        for it in d["instances"]:
            if it["ch"] in TARGET:
                img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    by.setdefault(it["ch"], []).append(norm(img, it, xh))
    out = {}
    for c, v in by.items():
        if len(v) < 5:
            continue
        m = np.median(v, 0); r = np.array([corr(x, m) for x in v])
        out[c] = np.median([x for x, q in zip(v, r) if q >= np.median(r)], 0)
    return out


def main():
    bid = sys.argv[1]; model = sys.argv[2] if len(sys.argv) > 2 else "v6"
    T = templates(bid)
    # RECUT_FROM=<book>:<label>,<label>: those labels' templates from another book's (cleaner) letters
    src = os.environ.get("RECUT_FROM")
    if src:
        other, labels = src.split(":"); To = templates(other)
        T.update({c: To[c] for c in labels.split(",") if c in To})
    kept = dropped = 0
    for js in sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json"))):
        d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight"); out = os.path.dirname(js)
        stem = os.path.basename(out)
        xml = os.path.join(ROOT, "work", "kraken", bid, f"{stem}_{model}.xml")
        g = cv2.imread(os.path.join(ROOT, "source", "books", bid, stem + ".jpg"), cv2.IMREAD_GRAYSCALE)
        if not xh or g is None or not os.path.exists(xml):
            continue
        b = (g < d["otsu"]).astype(np.uint8); paper = int(np.percentile(g, 90))
        n, lab, st, _ = cv2.connectedComponentsWithStats(b, 8)
        cx = st[:, 0] + st[:, 2] / 2; cy = st[:, 1] + st[:, 3] / 2
        inst = [it for it in d["instances"] if it["ch"] not in TARGET]
        for li, line in enumerate(alto_lines(xml)):
            h = line["y1"] - line["y0"]
            band = np.where((cy >= line["y0"] - 0.25 * h) & (cy <= line["y1"] + 0.25 * h) &
                            (cx >= line["x0"] - 5) & (cx <= line["x1"] + 5) & (st[:, 4] >= 4) & (st[:, 2] <= 2.5 * xh))[0]
            band = band[band > 0]
            chars = line["chars"]
            ends = [chars[k + 1][1] for k in range(len(chars) - 1)] + [line["x1"]]
            for k, (c, x, _) in enumerate(chars):
                for w0, w1 in line["words"]:
                    if w0 - 2 <= x <= w1 and ends[k] > w1 + 2:
                        ends[k] = w1 + 2
            for k, (c, x, conf) in enumerate(chars):
                if c not in T or conf < 0.9:
                    continue
                cand = [i for i in band if st[i, 0] + st[i, 2] > x - 0.9 * xh and st[i, 0] < ends[k] + 0.5 * xh]
                sel = {i for i in cand if x - 2 <= cx[i] < ends[k]}
                if not sel:
                    continue

                def cut(parts):
                    xs0 = min(st[i, 0] for i in parts); ys0 = min(st[i, 1] for i in parts)
                    xs1 = max(st[i, 0] + st[i, 2] for i in parts); ys1 = max(st[i, 1] + st[i, 3] for i in parts)
                    gx0, gy0 = max(0, xs0 - 6), max(0, ys0 - 6)
                    crop = g[gy0:ys1 + 6, gx0:xs1 + 6]
                    m = cv2.dilate(np.isin(lab[gy0:ys1 + 6, gx0:xs1 + 6], list(parts)).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
                    clean = np.where(m, crop, np.uint8(paper)).astype(np.uint8)
                    it = dict(ch=c, line=li, x0=int(xs0), x1=int(xs1), y0=int(ys0), y1=int(ys1), crop=[int(gx0), int(gy0)],
                              baseline=base_at(line, (xs0 + xs1) / 2), conf=conf, parts=len(parts), recut=1)
                    return clean, it, corr(norm(clean, it, xh), T[c])

                best = cut(sel)
                for _ in range(8):
                    trials = [(cut(sel ^ {i}), sel ^ {i}) for i in cand if sel ^ {i}]
                    if not trials:
                        break
                    (res, s2) = max(trials, key=lambda t: t[0][2])
                    if res[2] <= best[2] + 0.002:
                        break
                    best, sel = res, s2
                clean, it, r = best
                if r < 0.5:
                    dropped += 1; continue
                it["file"] = f"r{len(inst):04d}.png"; it["r"] = round(r, 3)
                cv2.imwrite(os.path.join(out, it["file"]), clean)
                inst.append(it); kept += 1
        d["instances"] = inst
        json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(bid, "recut", kept, "letters, dropped", dropped)


if __name__ == "__main__":
    main()
