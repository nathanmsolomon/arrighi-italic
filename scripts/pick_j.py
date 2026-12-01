"""Keep only real j's: the OCR's j label (tri1) is mostly apostrophes, dotted i's and pieces.
A letter stays j when it correlates at least MIN with the specimen sheet's j sort (outlines
at half peak, as trissino_split); the rest become "j?" (left out of averaging), with the OCR
label kept in "ocr_ch". Review: work/<SEG>/pick_j_<book>.png (kept, then dropped).

Usage: ARRIGHI_SEG=seg_tri1 python -I pick_j.py <book> ...
"""
import os, sys, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_letters import norm, H, W, SEG  # noqa: E402
from compare_letters import shape  # noqa: E402
from trissino_split import sheet_letters, corr  # noqa: E402

MIN = 0.45   # 0.6 dropped clear j's (Nov 5 review)


def main():
    ref = shape(sheet_letters()["j"])
    for bid in sys.argv[1:]:
        keep, drop = [], []
        for js in sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json"))):
            d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight"); changed = False
            if not xh:
                continue
            for it in d["instances"]:
                if it.get("ocr_ch", it["ch"]) != "j":
                    continue
                img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), cv2.IMREAD_GRAYSCALE)
                if img is None:
                    continue
                im = norm(img, it, xh); r = corr(shape(im), ref)
                it["ocr_ch"] = "j"; it["ch"] = "j" if r >= MIN else "j?"; changed = True
                (keep if r >= MIN else drop).append((r, im))
            if changed:
                json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        rows = []
        for L in (sorted(keep, key=lambda t: -t[0]), sorted(drop, key=lambda t: -t[0])):
            t = [(255 - im * 255).astype(np.uint8) for _, im in L[:30]] + [np.full((H, W), 255, np.uint8)] * max(0, 30 - len(L))
            rows.append(np.hstack([np.pad(x, 1, constant_values=180) for x in t]))
        cv2.imwrite(os.path.join(ROOT, "work", SEG, f"pick_j_{bid}.png"), np.vstack(rows))
        print(bid, "j kept", len(keep), "dropped", len(drop))


if __name__ == "__main__":
    main()
