"""Cut each accented vowel as ONE sort (vowel + its grave), instead of a vowel and a loose accent.

Usage: python -I -X utf8 cut_accented.py <book id> [model=tri1]
  -> work/seg_accent/<book>/<page>/instances.json + PNGs (seg_ocr format, for Caslon average.py)
  -> work/seg_accent/<book>/review_<label hex>.png (up to 200 random cuts per label), counts.json

Nov 11 (user: no fabricated characters): the pilot's a/e/i/o/u-grave were composed from a grave
cut on its own and placed over the vowel. In metal the accented vowel is one sort, so it is cut
as one. tri1 reads NFD (vowel, then U+0300): the pair owns the span from the vowel's position to
the next character's, and every ink piece on the line whose centre falls in that span is the sort
(seg_ocr's rule, for two characters). Kept only when
  - both characters reach 0.9 confidence,
  - no piece runs across a neighbour's span (touching letters),
  - the ink really has an accent: a piece lying wholly above the top of the largest piece.
Labels are NFC (a-grave ... U+1F72 for epsilon + grave, U+1F7C for omega + grave). Only sorts the
books actually print come out; nothing is composed.
"""
import os, sys, json, glob, random, unicodedata, collections
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import ROOT, alto_lines, base_at  # noqa: E402

GRAVE = "̀"
BASES = set("aeiouεωAEIOU")
OUT = "seg_accent"


def main():
    bid = sys.argv[1]; model = sys.argv[2] if len(sys.argv) > 2 else "tri1"
    kdir = os.path.join(ROOT, "work", "kraken", bid)
    counts = collections.Counter(); why = collections.Counter(); files = collections.defaultdict(list)
    for xml in sorted(glob.glob(os.path.join(kdir, f"*_{model}.xml"))):
        stem = os.path.basename(xml)[: -len(model) - 5]
        lines = alto_lines(xml)
        if not any(c[0] == GRAVE for ln in lines for c in ln["chars"]):
            continue
        g = cv2.imread(os.path.join(ROOT, "source", "books", bid, stem + ".jpg"), cv2.IMREAD_GRAYSCALE)
        if g is None:
            continue
        otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        paper = int(np.percentile(g, 90))
        n, lab, st, _ = cv2.connectedComponentsWithStats((g < otsu).astype(np.uint8), 8)
        cx = st[:, 0] + st[:, 2] / 2; cy = st[:, 1] + st[:, 3] / 2
        out = os.path.join(ROOT, "work", OUT, bid, stem)
        inst = []
        for li, line in enumerate(lines):
            h = line["y1"] - line["y0"]
            chars = line["chars"]
            band = np.where((cy >= line["y0"] - 0.25 * h) & (cy <= line["y1"] + 0.25 * h) &
                            (cx >= line["x0"] - 5) & (cx <= line["x1"] + 5) & (st[:, 4] >= 4))[0]
            band = band[band > 0]
            ends = [chars[k + 1][1] for k in range(len(chars) - 1)] + [line["x1"]]
            for k, (c, x, _) in enumerate(chars):
                for w0, w1 in line["words"]:
                    if w0 - 2 <= x <= w1 and ends[k] > w1 + 2:
                        ends[k] = w1 + 2
            for k in range(1, len(chars)):
                if chars[k][0] != GRAVE:
                    continue
                b, bx, bconf = chars[k - 1]
                if b not in BASES:
                    why["base not a vowel"] += 1; continue
                if min(bconf, chars[k][2]) < 0.9:
                    why["confidence < 0.9"] += 1; continue
                x0s, x1s = bx - 2, ends[k]
                parts = [i for i in band if x0s <= cx[i] < x1s]
                if len(parts) < 2:
                    why["one ink piece or none"] += 1; continue
                # a piece reaching well into another character's span joins two letters
                touch = False
                for j, (c, x, _) in enumerate(chars):
                    if j in (k - 1, k) or not c.strip():
                        continue
                    for i in parts:
                        if st[i, 0] < ends[j] - 0.35 * (ends[j] - x) and st[i, 0] + st[i, 2] > x + 0.35 * (ends[j] - x):
                            touch = True
                if touch:
                    why["touches a neighbour"] += 1; continue
                big = max(parts, key=lambda i: st[i, 4])
                # the accent: pieces wholly above the letter, but no further up than the line itself
                # (the band also takes in the line above's descenders and apostrophes: first sheet,
                # Nov 11, showed them stacked over some cuts). The grave's top is ~2 letter-heights up.
                top_ok = st[big, 1] - 2.3 * st[big, 3]
                acc = [i for i in parts if i != big and st[i, 1] + st[i, 3] <= st[big, 1] + 1 and st[i, 1] >= top_ok]
                if not acc:
                    why["no piece above the letter"] += 1; continue
                # only the letter and what lies above it: specks beside it, and anything below it
                # (the next line's dots), are left out
                parts = [big] + acc + [i for i in parts if i != big and i not in acc and st[i, 4] >= 0.05 * st[big, 4]
                                       and st[i, 0] >= st[big, 0] - 2 and st[i, 0] + st[i, 2] <= st[big, 0] + st[big, 2] + 2
                                       and st[i, 1] >= st[big, 1] and st[i, 1] + st[i, 3] <= st[big, 1] + st[big, 3] + 1]
                xs0 = min(st[i, 0] for i in parts); ys0 = min(st[i, 1] for i in parts)
                xs1 = max(st[i, 0] + st[i, 2] for i in parts); ys1 = max(st[i, 1] + st[i, 3] for i in parts)
                pad = 6
                gx0, gy0 = max(0, xs0 - pad), max(0, ys0 - pad)
                crop = g[gy0:ys1 + pad, gx0:xs1 + pad]
                m = np.isin(lab[gy0:ys1 + pad, gx0:xs1 + pad], parts)
                m = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
                label = unicodedata.normalize("NFC", b + GRAVE)
                os.makedirs(out, exist_ok=True)
                fn = f"{len(inst):04d}.png"
                cv2.imwrite(os.path.join(out, fn), np.where(m, crop, np.uint8(paper)).astype(np.uint8))
                bl = line["base"]
                slope = float((bl[-1, 1] - bl[0, 1]) / max(1.0, bl[-1, 0] - bl[0, 0]))
                inst.append(dict(file=fn, ch=label, line=li, x0=int(xs0), x1=int(xs1), y0=int(ys0), y1=int(ys1),
                                 crop=[int(gx0), int(gy0)], baseline=base_at(line, (xs0 + xs1) / 2), slope=slope,
                                 conf=float(min(bconf, chars[k][2])), parts=len(parts)))
                counts[label] += 1; files[label].append(os.path.join(out, fn))
        if inst:
            json.dump(dict(instances=inst, otsu=float(otsu), source=stem + ".jpg", xheight=None),
                      open(os.path.join(out, "instances.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(stem, len(inst), flush=True)
    root = os.path.join(ROOT, "work", OUT, bid); os.makedirs(root, exist_ok=True)
    random.seed(1); T = 72
    for label, L in files.items():
        tiles = []
        for f in random.sample(L, min(200, len(L))):
            a = cv2.imread(f, 0); s = T / max(a.shape)
            a = cv2.resize(a, (max(1, int(a.shape[1] * s)), max(1, int(a.shape[0] * s))))
            t = np.full((T, T), 255, np.uint8); t[:a.shape[0], :a.shape[1]] = a; tiles.append(np.pad(t, 1, constant_values=150))
        while len(tiles) % 20:
            tiles.append(np.full((T + 2, T + 2), 255, np.uint8))
        cv2.imwrite(os.path.join(root, "review_" + "_".join(f"{ord(c):04X}" for c in label) + ".png"),
                    np.vstack([np.hstack(tiles[k:k + 20]) for k in range(0, len(tiles), 20)]))
    json.dump(dict(kept={f"U+{ord(k):04X}": v for k, v in counts.items()}, left_out=dict(why)),
              open(os.path.join(root, "counts.json"), "w", encoding="utf-8"), indent=1)
    print(bid, "kept", {f"U+{ord(k):04X}": v for k, v in counts.items()}, "left out", dict(why))


if __name__ == "__main__":
    main()
