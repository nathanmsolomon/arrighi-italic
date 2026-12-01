"""Pull Trissino's letters out of the OCR labels they hide under.

Usage: ARRIGHI_SEG=seg_v6 python -I trissino_split.py <reference book (no Trissino letters)> <book> ...
       -> relabels in work/<SEG>/<book>/*/instances.json, review sheet work/<SEG>/trissino_<book>.png

The OCR has no ω, Ω, ε or Trissino's z, so it calls them o (or u), O, e and x. For each such
label, the letters are split in two by shape (on outlines thresholded at half their peak so
inking weight does not drive the split): a two-template assignment, one template starting
from the reference book's median of the label (the Rome Coryciana, which has none of
Trissino's letters), the other from a Trissino starting shape (INIT); each letter goes to the
template it correlates with better, templates are re-medianed, six rounds. Labels are only changed when that
cluster is clearly different (correlation with the reference lower by at least GAP) and not
tiny. The original OCR label is kept in "ocr_ch", so reruns start from it.
"""
import os, sys, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_letters import norm, H, W, SEG  # noqa: E402
from compare_letters import shape  # noqa: E402

# Not here: ε, ç and Trissino's j. Tried Nov 4 with the specimen sheet's sorts as templates:
# the OCR reads the small Vicenza ε as t or e (and j as f) with full confidence, and outline
# correlation cannot tell ε from this type's short t, so splits caught ordinary letters.
# They need labelled examples in the OCR's training (or by hand), not a template split.
SPLIT = {"o": "ω", "u": "ω", "O": "Ω", "x": "z"}
if os.environ.get("TRISSINO_ONLY"):   # e.g. "O" on seg_tri1, where the OCR already reads ω and z
    SPLIT = {c: SPLIT[c] for c in os.environ["TRISSINO_ONLY"].split(",")}
MARGIN = 0.1   # a letter changes side only when it matches the other template this much better
FLOOR = 0.75   # and matches Trissino's template at least this well
GAP = 0.08     # the Trissino cluster must correlate this much worse with the reference median
MIN = 0.03     # and hold at least this share of the label
REJECT = 0.5   # letters matching neither template this well keep the OCR label (mis-cut pieces)
# Where the Trissino template starts: "far" = the k-means cluster farthest from the reference;
# "all" = the median of the whole label (when the OCR label is mostly Trissino's letter, as
# Vicenza's O and x are); "ω" = the ω template found under o (ω read as u).
# "sheet" = the specimen sheet's sort of that letter.
INIT = {"o": "far", "u": "ω", "O": "all", "e": "sheet", "x": "all", "c": "sheet"}
SHEET = os.path.join(ROOT, "work", "specimen", "sheet", "instances.json")


def sheet_letters():
    d = json.load(open(SHEET, encoding="utf-8")); out = {}
    for it in d["instances"]:
        img = cv2.imread(os.path.join(os.path.dirname(SHEET), it["file"]), cv2.IMREAD_GRAYSCALE)
        out.setdefault(it["ch"], []).append(norm(img, it, d["xheight"]))
    return {c: np.median(v, 0) for c, v in out.items()}


def corr(a, b):
    a = a.reshape(-1) - a.mean(); b = b.reshape(-1) - b.mean()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def letters(bid, labels):
    out = []   # (json path, index, label, image)
    for js in sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json"))):
        d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
        if not xh:
            continue
        for i, it in enumerate(d["instances"]):
            c = it.get("ocr_ch", it["ch"])
            if c in labels or "ocr_ch" in it:
                img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    out.append((js, i, c, norm(img, it, xh)))
    return out


def main():
    ref, books = sys.argv[1], sys.argv[2:]
    refl = {}
    for _, _, c, im in letters(ref, set(SPLIT)):
        refl.setdefault(c, []).append(im)
    refm = {c: np.median(v, 0) for c, v in refl.items()}
    sheet = sheet_letters() if os.path.exists(SHEET) else {}
    for bid in books:
        L = letters(bid, set(SPLIT))
        new = {}       # (json, index) -> label
        rep, tiles, tmpl = [], [], {}
        for c in SPLIT:
            items = [t for t in L if t[2] == c]
            if len(items) < 20 or c not in refm:
                continue
            X = np.array([shape(t[3]).reshape(-1) for t in items], np.float32)
            X = X - X.mean(1, keepdims=True); X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-9
            if INIT[c] == "far":
                _, lab, _ = cv2.kmeans(X, 2, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 1e-3), 8, cv2.KMEANS_PP_CENTERS)
                lab = lab.ravel()
                meds = [np.median([items[j][3] for j in np.where(lab == q)[0]], 0) for q in (0, 1)]
                tri = min(meds, key=lambda m: corr(shape(m), shape(refm[c])))
            elif INIT[c] == "sheet":
                tri = sheet.get(SPLIT[c])
                if tri is None:
                    continue
            elif INIT[c] == "all":
                tri = np.median([t[3] for t in items], 0)
            else:
                tri = tmpl.get(INIT[c])
                if tri is None:
                    continue
            temps = [refm[c], tri]   # 0 = the ordinary letter, 1 = Trissino's
            for _ in range(6):
                T = np.array([shape(t).reshape(-1) for t in temps]); T = T - T.mean(1, keepdims=True)
                T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
                R = X @ T.T; lab = R.argmax(1)
                for q in (0, 1):
                    if (lab == q).sum() >= 5:
                        temps[q] = np.median([items[j][3] for j in np.where(lab == q)[0]], 0)
            k = 1; meds = temps
            rs = [corr(shape(m), shape(refm[c])) for m in meds]
            share = float((lab == k).mean())
            ok = rs[1 - k] - rs[k] >= GAP and share >= MIN
            if ok:
                tmpl[SPLIT[c]] = meds[k]
                # the default side is the label's majority: Trissino's for "all" labels (Vicenza O
                # and x are mostly Ω and z), the ordinary letter otherwise
                if INIT[c] == "all":
                    lab = np.where(R[:, 0] - R[:, 1] > MARGIN, 0, 1)
                else:
                    lab = np.where((R[:, 1] - R[:, 0] > MARGIN) & (R[:, 1] >= FLOOR), 1, 0)
                lab = np.where(R.max(1) < REJECT, -1, lab)
                share = float((lab == k).mean())
            rep.append(f"| `{c}` | {len(items)} | {share:.0%} | {rs[k]:.2f} | {rs[1 - k]:.2f} | {'→ ' + SPLIT[c] if ok else 'kept'} |")
            if ok:
                for j in np.where(lab == k)[0]:
                    new[(items[j][0], items[j][1])] = SPLIT[c]
            # review: reference median, kept cluster, split cluster, then 10 members of the split
            sel = np.where(lab == k)[0]; mem = [items[j][3] for j in sel[np.linspace(0, len(sel) - 1, min(10, len(sel))).astype(int)]] if len(sel) else []
            row = [refm[c], meds[1 - k], meds[k]] + mem + [np.zeros((H, W))] * (10 - len(mem))
            tiles.append(np.hstack([np.pad((255 - t * 255).astype(np.uint8), 2, constant_values=200 if n < 3 else 255) for n, t in enumerate(row)]))
        # write labels: Trissino letters get the new label, all others go back to the OCR's
        for js in sorted({t[0] for t in L}):
            d = json.load(open(js, encoding="utf-8"))
            for i, it in enumerate(d["instances"]):
                if "ocr_ch" in it or it["ch"] in SPLIT:   # also undoes labels from earlier runs
                    it["ocr_ch"] = it.get("ocr_ch", it["ch"])
                    it["ch"] = new.get((js, i), it["ocr_ch"])
            json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if tiles:
            cv2.imwrite(os.path.join(ROOT, "work", SEG, f"trissino_{bid}.png"), cv2.resize(np.vstack(tiles), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
        print(f"## {bid}\n\n| OCR label | letters | split share | split r vs reference | rest r vs reference | result |\n|---|---|---|---|---|---|")
        print("\n".join(rep) + "\n")


if __name__ == "__main__":
    main()
