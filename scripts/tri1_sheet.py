"""Review sheet for the ligocr_tri1 letters: per label and book, the median then 24 letters
from worst to best fit (as check_letters' sheets), with the v6 ſ for comparison.

Usage: python -I tri1_sheet.py   -> work/seg_tri1/tri1_letters.png
"""
import os, sys, json, glob
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_letters import norm, W, H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS = [("ε", "epsilon"), ("ω", "omega"), ("z", "z"), ("ë", "e flick"), ("j", "j"), ("ç", "c cedil"),
        ("e", "e"), ("o", "o"), ("ſ", "long s"), ("ſt", "s-t"), ("s", "s"), ("l", "l")]
BOOKS = [("seg_tri1", "epistoladeltriss00tris", "Epi"), ("seg_tri1", "lasophonisbadelt00tris", "Sof")]


def letters(seg, bid, ch):
    out = []
    for js in sorted(glob.glob(os.path.join(ROOT, "work", seg, bid, "*", "instances.json"))):
        d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
        if not xh:
            continue
        for it in d["instances"]:
            if it["ch"] == ch:
                img = cv2.imread(os.path.join(os.path.dirname(js), it["file"]), cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    out.append(norm(img, it, xh))
    return out


def row(ims, name):
    A = np.array(ims); med = np.median(A, 0)
    a = A.reshape(len(A), -1); m = med.reshape(-1)
    a = a - a.mean(1, keepdims=True); m = m - m.mean()
    r = (a @ m) / (np.linalg.norm(a, axis=1) * np.linalg.norm(m) + 1e-9)
    pick = np.argsort(r)[np.linspace(0, len(A) - 1, min(24, len(A))).astype(int)]
    tiles = [255 - med * 255] + [255 - A[i] * 255 for i in pick]
    tiles += [np.full((H, W), 255.0)] * (25 - len(tiles))
    lab = np.full((H + 2, 120), 255, np.uint8)
    cv2.putText(lab, name, (2, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.45, 0, 1)
    cv2.putText(lab, f"n{len(A)} {(r >= 0.6).mean():.0%}", (2, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.4, 0, 1)
    return np.hstack([lab] + [np.pad(t.astype(np.uint8), 1, constant_values=180) for t in tiles])


def main():
    out = []
    for ch, name in ROWS:
        for seg, bid, short in BOOKS:
            ims = letters(seg, bid, ch)
            if len(ims) >= 3:
                out.append(row(ims, f"{name} {short}"))
    ims = letters("seg_v6", "epistoladeltriss00tris", "ſ")
    out.append(row(ims, "long s Epi v6"))
    cv2.imwrite(os.path.join(ROOT, "work", "seg_tri1", "tri1_letters.png"), np.vstack(out))
    print(len(out), "rows")


if __name__ == "__main__":
    main()
