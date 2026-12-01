"""Review sheet for the Columbia cuts: every label's sorts in a row, ordered by how well each
matches its label's mean shape (check_letters.norm window), worst last, with the score.

Usage: python -I -X utf8 columbia_check.py [--min=0.6] [--apply]  -> work/specimen/columbia/check.png,
       check.txt (sorts below --min: likely mislabels or broken cuts). --apply relabels those
       "<label>?" in sheet/instances.json (the original kept in "ocr_ch"), as pick_y.py does.
"""
import os, sys, json
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_letters import norm, H, W  # noqa: E402
from compare_letters import shape  # noqa: E402
from trissino_split import corr  # noqa: E402

D = os.path.join(ROOT, "work", "specimen", "columbia", "sheet")
R = os.path.join(ROOT, "work", "specimen", "columbia")


def main():
    MIN = float(next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--min=")), 0.6))
    d = json.load(open(os.path.join(D, "instances.json"), encoding="utf-8")); xh = d["xheight"]
    per = {}
    for it in d["instances"]:
        im = norm(cv2.imread(os.path.join(D, it["file"]), cv2.IMREAD_GRAYSCALE), it, xh)
        per.setdefault(it["ch"], []).append((it, im, shape(im)))
    rows, bad = [], []
    for ch, L in sorted(per.items(), key=lambda t: -len(t[1])):
        ref = np.mean([s for *_, s in L], 0)
        sc = [corr(s, ref) if len(L) > 1 else 1.0 for *_, s in L]
        order = np.argsort(sc)[::-1]
        tiles = []
        for k in order[:40]:
            t = cv2.cvtColor((255 - L[k][1] * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            if sc[k] < MIN:
                cv2.rectangle(t, (0, 0), (W - 1, H - 1), (0, 0, 230), 2)
            tiles.append(t)
        lab = np.full((H, 70, 3), 255, np.uint8)
        cv2.putText(lab, ch.encode("unicode_escape").decode()[:6], (2, H // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        cv2.putText(lab, str(len(L)), (2, H // 2 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (90, 90, 90), 1)
        rows.append(np.hstack([lab] + tiles))
        bad += [(ch, L[k][0]["file"], round(float(sc[k]), 2), L[k][0]["region"], L[k][0]["rline"], L[k][0]["word"]) for k in range(len(L)) if sc[k] < MIN]
    w = max(r.shape[1] for r in rows)
    cv2.imwrite(os.path.join(R, "check.png"), np.vstack([np.hstack([r, np.full((H, w - r.shape[1], 3), 255, np.uint8)]) for r in rows]))
    open(os.path.join(R, "check.txt"), "w", encoding="utf-8").write("\n".join(map(str, bad)) + "\n")
    if "--apply" in sys.argv:
        flag = {b[1] for b in bad}
        for it in d["instances"]:
            if it["file"] in flag and not it["ch"].endswith("?"):
                it["ocr_ch"] = it["ch"]; it["ch"] += "?"
        json.dump(d, open(os.path.join(D, "instances.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("relabelled", len(flag), "as <label>?")
    print(len(d["instances"]), "sorts,", len(per), "labels;", len(bad), "below", MIN)
    for b in bad[:40]:
        print(b)


if __name__ == "__main__":
    main()
