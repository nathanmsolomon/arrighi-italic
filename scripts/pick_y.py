"""Keep only real y's: tri1's y label on the Coryciana is mostly t, c, r, m and e (a sample of 40
on Nov 5 had ~8 real y's), so the y average came out a t. Two passes, as pick_j.py but with no
specimen y to compare against:
  1. a y descends: ink at least DESC x-heights below the baseline, at most TOP above it
     (this alone still lets through p, g and t's with a speck under them);
  2. the mean shape (check_letters.norm + compare_letters.shape) of the pass-1 letters is the
     template, refined twice from the letters that correlate at least MIN with it.
The rest become "y?" (left out of averaging), with the OCR label kept in "ocr_ch".
Review: work/<SEG>/pick_y_<book>.png (kept best first, then dropped best first).

Usage: ARRIGHI_SEG=seg_tri1 python -I pick_y.py <book> ...
"""
import os, sys, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_letters import norm, H, W, SEG  # noqa: E402
from compare_letters import shape  # noqa: E402
from trissino_split import corr  # noqa: E402

DESC, TOP, MIN = 0.35, 1.3, float(os.environ.get("PICK_Y_MIN", 0.7))
XH_ROWS = H / 2.5; BASE = int(round(1.6 * XH_ROWS))   # norm's window: 1.6 x-heights above, 0.9 below


def main():
    for bid in sys.argv[1:]:
        items = []   # (json path, instance, normalised image, shape, passes descender test)
        for js in sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json"))):
            d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
            if not xh:
                continue
            for it in d["instances"]:
                if it.get("ocr_ch", it["ch"]) != "y":
                    continue
                img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), cv2.IMREAD_GRAYSCALE)
                if img is None:
                    continue
                im = norm(img, it, xh); b = im >= 0.5 * max(im.max(), 1e-3)
                # measured on the normalised window (baseline at row BASE): the instance's own
                # y1 counts specks under a t as a descender
                below = b[BASE + int(DESC * XH_ROWS):].sum() / max(1, b.sum())
                above = b[:BASE - int(TOP * XH_ROWS)].sum() / max(1, b.sum())
                items.append((js, it, im, shape(im), below >= 0.12 and above <= 0.02))
        # seed the template with the most y-like descenders only (the plain mean drifts to p/t)
        ref = np.mean([s for *_, s, ok in items if ok], 0)
        r = np.array([corr(s, ref) if ok else -1 for *_, s, ok in items])
        ref = np.mean([items[k][3] for k in np.argsort(-r)[:15]], 0)
        for _ in range(3):
            r = np.array([corr(s, ref) for *_, s, _ in items])
            ok = np.array([t[4] for t in items]) & (r >= MIN)
            ref = np.mean([items[k][3] for k in np.where(ok)[0]], 0)
        print(bid, "corr percentiles (descending ones)", np.round(np.percentile(r[[t[4] for t in items]], [10, 25, 50, 75, 90]), 2))
        changed = {}
        for (js, it, *_), k in zip(items, ok):
            it["ocr_ch"] = "y"; it["ch"] = "y" if k else "y?"; changed[js] = True
        docs = {}
        for js, it, *_ in items:
            docs.setdefault(js, json.load(open(js, encoding="utf-8")))
            for x in docs[js]["instances"]:
                if x["file"] == it["file"]:
                    x["ch"], x["ocr_ch"] = it["ch"], "y"
        for js, d in docs.items():
            json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        keep = sorted([(r[k], items[k][2]) for k in range(len(items)) if ok[k]], key=lambda t: -t[0])
        drop = sorted([(r[k], items[k][2]) for k in range(len(items)) if not ok[k]], key=lambda t: -t[0])
        rows = []
        for L in (keep[:60], drop[:60]):
            t = [(255 - im * 255).astype(np.uint8) for _, im in L] + [np.full((H, W), 255, np.uint8)] * (60 - len(L))
            rows += [np.hstack([np.pad(x, 1, constant_values=180) for x in t[k:k + 30]]) for k in (0, 30)]
        cv2.imwrite(os.path.join(ROOT, "work", SEG, f"pick_y_{bid}.png"), np.vstack(rows))
        print(bid, "y kept", len(keep), "dropped", len(drop), f"(MIN {MIN})")


if __name__ == "__main__":
    main()
