"""How consistent are the OCR-labelled letters? Per label: a median image, each letter's
correlation with it, and a contact sheet.

Usage: python -I check_letters.py <book id>   -> work/seg/<book>_check.md, _check_*.png

Each letter is placed in a window fixed to its baseline and the page's x-height (1.6
x-heights above the baseline, 0.9 below, 2.2 wide, centred on its ink), so letters of
the same label line up without registration. Consistency = share of a label's letters
whose correlation with the label's median is at least 0.6.
"""
import os, sys, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H, W = 64, 56
SEG = os.environ.get("ARRIGHI_SEG", "seg")   # seg_v6 for the v6 run


def norm(img, inst, xh):
    top = inst["baseline"] - 1.6 * xh; bot = inst["baseline"] + 0.9 * xh
    cxp = (inst["x0"] + inst["x1"]) / 2; half = 1.1 * xh
    # window in page coordinates -> crop coordinates
    gx0, gy0 = inst["crop"]
    y0, y1 = int(round(top - gy0)), int(round(bot - gy0)); x0, x1 = int(round(cxp - half - gx0)), int(round(cxp + half - gx0))
    pad = max(0, -y0, -x0, y1 - img.shape[0], x1 - img.shape[1]) + 1
    im = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=255)
    win = im[y0 + pad:y1 + pad, x0 + pad:x1 + pad]
    return cv2.resize(255 - win, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def main():
    bid = sys.argv[1]
    by = {}
    for js in sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "*", "instances.json"))):
        d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
        if not xh:
            continue
        for it in d["instances"]:
            img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), cv2.IMREAD_GRAYSCALE)
            if img is None:
                continue
            by.setdefault(it["ch"], []).append(norm(img, it, xh))
    rows, sheet = [], []
    for ch, ims in sorted(by.items(), key=lambda t: -len(t[1])):
        A = np.array(ims); med = np.median(A, 0)
        a = A.reshape(len(A), -1); m = med.reshape(-1)
        a = a - a.mean(1, keepdims=True); m = m - m.mean()
        r = (a @ m) / (np.linalg.norm(a, axis=1) * np.linalg.norm(m) + 1e-9)
        ok = float((r >= 0.6).mean())
        rows.append((ch, len(A), ok, float(np.median(r))))
        if len(A) >= 5 and len(sheet) < 60:
            pick = np.argsort(r)[np.linspace(0, len(A) - 1, min(24, len(A))).astype(int)]   # worst to best
            tiles = [255 - med * 255] + [255 - A[i] * 255 for i in pick]
            tiles += [np.full((H, W), 255.0)] * (25 - len(tiles))
            lab = np.full((H + 2, 90), 255, np.uint8)
            cv2.putText(lab, repr(ch)[1:-1][:6], (2, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, 0, 1)
            cv2.putText(lab, f"n{len(A)} {ok:.0%}", (2, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.4, 0, 1)
            sheet.append(np.hstack([lab] + [np.pad(t.astype(np.uint8), 1, constant_values=180) for t in tiles]))
    for s in range(0, len(sheet), 20):
        cv2.imwrite(os.path.join(ROOT, "work", SEG, f"{bid}_check_{s // 20}.png"), np.vstack(sheet[s:s + 20]))
    tot = sum(n for _, n, _, _ in rows); good = sum(n * ok for _, n, ok, _ in rows)
    rep = [f"# Letter consistency, {bid}", "", f"{tot} letters, {len(rows)} labels; {good / tot:.0%} correlate ≥ 0.6 with their label's median.", "",
           "| Label | Letters | ≥ 0.6 | Median r |", "|---|---|---|---|"]
    rep += [f"| `{c}` | {n} | {ok:.0%} | {mr:.2f} |" for c, n, ok, mr in rows if n >= 5]
    open(os.path.join(ROOT, "work", SEG, f"{bid}_check.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("\n".join(rep[:3]))


if __name__ == "__main__":
    main()
