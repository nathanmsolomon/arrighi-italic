"""Cut Arrighi's q; sort ("q" with a 3-shaped mark, -que: atq; = atque), which tri1 reads as a
plain q (the mark gets no character) and seg_ocr then leaves out (the joined mark spans past the
q's position). For each OCR word ending in q: every ink piece on the line whose centre lies
between the q's position and the word's end + MARK x-heights (never into the next word); kept
only when some piece reaches right of the q's bowl at x-height (the mark), else it is a bare q.
Label "qꝫ" (U+A76B, MUFI's et/-que sign, written after the q). Caslon instances format.

Usage: python -I cut_que.py <book> [model tri1]   -> work/seg_extra/<book>/<page>/
"""
import os, sys, glob, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import alto_lines, base_at, ROOT  # noqa: E402

MARK = 0.9
LABEL = "qꝫ"


def main():
    bid = sys.argv[1]; model = sys.argv[2] if len(sys.argv) > 2 else "tri1"
    total = 0
    for xml in sorted(glob.glob(os.path.join(ROOT, "work", "kraken", bid, f"*_{model}.xml"))):
        stem = os.path.basename(xml)[: -len(model) - 5]
        g = cv2.imread(os.path.join(ROOT, "source", "books", bid, stem + ".jpg"), cv2.IMREAD_GRAYSCALE)
        seg = os.path.join(ROOT, "work", "seg_tri1", bid, stem, "instances.json")
        if g is None or not os.path.exists(seg):
            continue
        xh = json.load(open(seg, encoding="utf-8")).get("xheight") or 34.0
        otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        paper = int(np.percentile(g, 90))
        n, lab, st, _ = cv2.connectedComponentsWithStats((g < otsu).astype(np.uint8), 8)
        cx = st[:, 0] + st[:, 2] / 2; cy = st[:, 1] + st[:, 3] / 2
        out = os.path.join(ROOT, "work", "seg_extra", bid, stem); inst = []
        for li, ln in enumerate(alto_lines(xml)):
            words = ln["words"]
            for wi, (w0, w1) in enumerate(words):
                cs = [(c, x, conf) for c, x, conf in ln["chars"] if w0 - 2 <= x <= w1 and c.strip()]
                if not cs or cs[-1][0] != "q" or cs[-1][2] < 0.9:
                    continue
                qx = cs[-1][1]
                stop = min(w1 + MARK * xh, words[wi + 1][0] - 2 if wi + 1 < len(words) else 1e9)
                base = base_at(ln, qx)
                parts = [i for i in range(1, n) if qx - 2 <= cx[i] < stop and base - 1.2 * xh <= cy[i] <= base + 1.0 * xh
                         and st[i, 4] >= 4]
                if not parts:
                    continue
                xs0 = min(st[i, 0] for i in parts); xs1 = max(st[i, 0] + st[i, 2] for i in parts)
                ys0 = min(st[i, 1] for i in parts); ys1 = max(st[i, 1] + st[i, 3] for i in parts)
                # the mark: ink right of the q's bowl (q is ~0.75 x-height wide) in the x-height band
                band = (g[int(base - xh):int(base), int(xs0 + 0.8 * xh):int(xs1) + 1] < otsu)
                if xs1 - xs0 < 1.05 * xh or band.sum() < 0.04 * xh * xh:
                    continue
                pad = 6; gx0, gy0 = max(0, xs0 - pad), max(0, ys0 - pad)
                crop = g[gy0:ys1 + pad, gx0:xs1 + pad]
                m = cv2.dilate(np.isin(lab[gy0:ys1 + pad, gx0:xs1 + pad], parts).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                os.makedirs(out, exist_ok=True)
                fn = f"{len(inst):04d}.png"
                cv2.imwrite(os.path.join(out, fn), np.where(m, crop, np.uint8(paper)).astype(np.uint8))
                bl = ln["base"]; slope = float((bl[-1, 1] - bl[0, 1]) / max(1.0, bl[-1, 0] - bl[0, 0]))
                inst.append(dict(file=fn, ch=LABEL, line=li, x0=int(xs0), x1=int(xs1), y0=int(ys0), y1=int(ys1),
                                 crop=[int(gx0), int(gy0)], baseline=base_at(ln, (xs0 + xs1) / 2), slope=slope,
                                 conf=cs[-1][2], parts=len(parts)))
        if inst:
            json.dump(dict(instances=inst, otsu=float(otsu), source=stem + ".jpg", xheight=xh),
                      open(os.path.join(out, "instances.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            total += len(inst)
    print(bid, LABEL, total)


if __name__ == "__main__":
    main()
