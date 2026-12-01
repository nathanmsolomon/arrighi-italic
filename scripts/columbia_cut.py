"""Cut and label every sort on the Columbia 1529 specimen sheet (600 ppi), from a transcription.

Usage: python -I -X utf8 columbia_cut.py   -> work/specimen/columbia/sheet/instances.json + PNGs,
                                              lines.png (review), report.txt

1. Text lines: peaks of ink density (the x-height band) in three regions (top block, full width;
   the Pater noster column; the Ave Maria column), at least 95 px apart.
2. Ink: darker than the local paper (median-filtered background) by 60 grey levels; pieces of
   under 60 px dropped (paper specks). A piece belongs to the line whose x-height band it
   overlaps (ascenders and descenders of neighbouring lines do not reach it).
3. Pieces -> sorts: a small piece (i's dot, an accent, the dot of ;) joins the piece it sits
   over (horizontal overlap >= half its width, no vertical overlap); otherwise each piece is
   one sort. Sorts -> words: split at gaps wider than 0.42 x-height; a word of small pieces only
   (a full stop set apart) joins the word before.
4. Labels from work/specimen/columbia/transcription.txt: a line is used only if its word count
   matches; within a word, the sorts are labelled in order only if their count matches the
   word's tokens (ſt and ff are one token, as are à and the other graved vowels). Words that
   do not match (kerned or touching sorts, a ligature not in the token list) are skipped and
   listed in report.txt.
Output: the seg_ocr / word_pos format (line, word, pos), so the averaging and spacing scripts
take it as one more "page". Every e is labelled e; split plain/flicked by shape afterwards.
"""
import os, sys, json
import numpy as np, cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source", "specimen_1529_columbia", "columbia_2603230001.tif")
OUT = os.path.join(ROOT, "work", "specimen", "columbia")   # transcription, report, review
PAGE = os.path.join(OUT, "sheet")   # the cuts: one "page", as work/specimen/sheet (Harvard), for split_sort / average
# regions in a 2000-px-wide preview (x scale W/2000): x range, y range
REGIONS = {"top": (270, 1730, 120, 640), "left": (340, 780, 620, 1110), "right": (1240, 1700, 620, 1110)}
LIGS = ["ſt", "ff"]
INK = int(os.environ.get("COL_INK", 55))      # grey levels darker than the local paper
CLOSE = int(os.environ.get("COL_CLOSE", 0))   # closing (px) to rejoin broken strokes; joins touching sorts too
RATIO = float(os.environ.get("COL_RATIO", 1.0))   # narrowest word space / widest letter gap (1.0: the widest gaps are always taken; the per-word sort count still has to match)
SMALL = 0.12   # a piece under this fraction of the line's median sort area is "small"


def tokens(word):
    out, k = [], 0
    while k < len(word):
        if word[k:k + 2] in LIGS:
            out.append(word[k:k + 2]); k += 2
        elif k + 1 < len(word) and word[k + 1] == "̀":
            out.append(word[k:k + 2]); k += 2
        else:
            out.append(word[k]); k += 1
    return [t.replace("̀", "") + "̀" if "̀" in t else t for t in out]


def peaks(ink, x0, x1, y0, y1, mind=95, rel=0.25):
    prof = ink[y0:y1, x0:x1].sum(1).astype(float)
    sm = np.convolve(prof, np.ones(41) / 41, "same")
    cand = [k for k in range(1, len(sm) - 1) if sm[k] >= sm[k - 1] and sm[k] > sm[k + 1] and sm[k] > rel * sm.max()]
    cand.sort(key=lambda k: -sm[k]); keep = []
    for k in cand:
        if all(abs(k - j) >= mind for j in keep):
            keep.append(k)
    return sorted(y0 + k for k in keep)


def main():
    os.makedirs(PAGE, exist_ok=True)
    g = np.array(Image.open(SRC).convert("L")); H, W = g.shape; f = W / 2000
    bg = cv2.resize(cv2.medianBlur(cv2.resize(g, (W // 16, H // 16)), 21), (W, H))
    ink = (bg.astype(np.int16) - g) > INK
    if CLOSE:
        ink = cv2.morphologyEx(ink.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((CLOSE, CLOSE), np.uint8)) > 0
    trans = {}
    for ln in open(os.path.join(OUT, "transcription.txt"), encoding="utf-8"):
        if ln.strip() and not ln.startswith("#"):
            key, text = ln.split("|", 1); r, k = key.split()
            trans[(r, int(k))] = text.split()
    inst, report, review = [], [], []
    paper = int(np.percentile(g, 90))
    for r, (xa, xb, ya, yb) in REGIONS.items():
        x0, x1 = int(xa * f), int(xb * f)
        P = peaks(ink, x0, x1, int(ya * f), int(yb * f))
        for li, yc in enumerate(P):
            words = trans.get((r, li))
            if not words:
                continue
            # x-height band: about +-0.45 of the line pitch's x-height around the density peak
            band = (yc - 22, yc + 22)
            ya_, yb_ = yc - 150, yc + 110
            sub = ink[ya_:yb_, x0:x1].astype(np.uint8)
            n, lab, st, _ = cv2.connectedComponentsWithStats(sub, 8)
            comps = [i for i in range(1, n) if st[i, 4] >= 60]
            core = [i for i in comps if st[i, 1] + ya_ <= band[1] and st[i, 1] + st[i, 3] + ya_ >= band[0]]
            free = [i for i in comps if i not in core]   # dots and accents above, or other lines' ink
            if not core:
                continue
            med = float(np.median([st[i, 4] for i in core]))
            big = [i for i in core if st[i, 4] >= SMALL * med]
            # marks above the x-height (i's dot, accents) sit close over their letter; a descender
            # tip of the line above is higher and is left out
            small = [i for i in core if st[i, 4] < SMALL * med] + [i for i in free if band[0] - 26 <= st[i, 1] + st[i, 3] + ya_ < band[0] and st[i, 4] < SMALL * med * 3]
            groups = [[i] for i in sorted(big, key=lambda i: st[i, 0])]
            def hov(i, grp):
                a0, a1 = st[i, 0], st[i, 0] + st[i, 2]
                b0 = min(st[j, 0] for j in grp); b1 = max(st[j, 0] + st[j, 2] for j in grp)
                return max(0, min(a1, b1) - max(a0, b0)) / max(1, st[i, 2])
            def vsep(i, grp):
                a0, a1 = st[i, 1], st[i, 1] + st[i, 3]
                return all(a1 <= st[j, 1] + 2 or a0 >= st[j, 1] + st[j, 3] - 2 for j in grp)
            loose = []
            for i in sorted(small, key=lambda i: -st[i, 4]):
                best = max(groups + [[j] for j in loose], key=lambda grp: hov(i, grp), default=None)
                tgt = next((grp for grp in groups if best is not None and grp == best), None)
                if tgt is not None and hov(i, tgt) >= 0.5 and vsep(i, tgt):
                    tgt.append(i)
                elif st[i, 1] + st[i, 3] + ya_ >= band[0]:   # a full stop, comma: a sort of its own
                    groups.append([i])
            groups.sort(key=lambda grp: min(st[j, 0] for j in grp))
            gx0 = lambda grp: min(st[j, 0] for j in grp); gx1 = lambda grp: max(st[j, 0] + st[j, 2] for j in grp)
            issmall = lambda grp: max(st[j, 4] for j in grp) < SMALL * med * 2.5
            # words: punctuation set apart joins the sort before; then the line's (number of
            # transcribed words - 1) widest gaps are the word spaces
            units = []
            for grp in groups:
                if units and issmall(grp):
                    units[-1].append(grp)
                else:
                    units.append([grp])
            gaps = [gx0(units[k + 1][0]) - max(gx1(q) for q in units[k]) for k in range(len(units) - 1)]
            nb = len(words) - 1
            cut = set(sorted(range(len(gaps)), key=lambda k: -gaps[k])[:nb]) if 0 <= nb <= len(gaps) else set()
            wds = []
            for k, u in enumerate(units):
                if k == 0 or (k - 1) in cut:
                    wds.append(list(u))
                else:
                    wds[-1].extend(u)
            if nb > len(gaps) or (nb > 0 and len(gaps) > nb and min(gaps[k] for k in cut) < RATIO * max([gaps[k] for k in range(len(gaps)) if k not in cut] + [0])):
                report.append(f"{r} {li}: word spaces not clear (or too few sorts): line skipped")
                review.append((r, li, x0, ya_, sub, [], wds, st)); continue
            if len(wds) != len(words):
                report.append(f"{r} {li}: {len(wds)} words on the sheet, {len(words)} transcribed: line skipped")
                review.append((r, li, x0, ya_, sub, [], wds, st)); continue
            # baseline: median bottom of the x-height sorts' main pieces
            bots = [st[grp[0], 1] + st[grp[0], 3] for w in wds for grp in w if abs(st[grp[0], 3] - 44) < 12]
            base = float(np.median(bots)) + ya_ if bots else yc + 22.0
            pos, kept = 0, []
            for wi, (w, text) in enumerate(zip(wds, words)):
                tk = tokens(text)
                # pieces of one broken sort overlap side by side: merge the most overlapping
                # neighbours (>= half the narrower) until the count matches
                w = [list(q) for q in w]
                while len(w) > len(tk):
                    ov = [(max(0, min(gx1(w[k]), gx1(w[k + 1])) - max(gx0(w[k]), gx0(w[k + 1])))
                           / max(1, min(gx1(w[k]) - gx0(w[k]), gx1(w[k + 1]) - gx0(w[k + 1]))), k) for k in range(len(w) - 1)]
                    best, k = max(ov)
                    if best < 0.5:
                        break
                    w[k:k + 2] = [w[k] + w[k + 1]]
                if len(tk) != len(w):
                    report.append(f"{r} {li} word {wi} {text!r}: {len(w)} sorts, {len(tk)} tokens: skipped")
                    pos += len(tk); continue
                for grp, c in zip(w, tk):
                    X0, X1 = gx0(grp) + x0, gx1(grp) + x0
                    Y0 = min(st[j, 1] for j in grp) + ya_; Y1 = max(st[j, 1] + st[j, 3] for j in grp) + ya_
                    cx0, cy0 = max(0, X0 - 10), max(0, Y0 - 10)
                    crop = g[cy0:Y1 + 10, cx0:X1 + 10]
                    m = np.zeros(crop.shape, bool)
                    # the line's label image covers ya_.. and x0..: clamp (a negative start would wrap)
                    ly0, lx0 = max(0, cy0 - ya_), max(0, cx0 - x0)
                    L = lab[ly0:Y1 + 10 - ya_, lx0:X1 + 10 - x0]
                    oy, ox = ly0 - (cy0 - ya_), lx0 - (cx0 - x0)
                    m[oy:oy + L.shape[0], ox:ox + L.shape[1]] = np.isin(L, grp)[:m.shape[0] - oy, :m.shape[1] - ox]
                    m = cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
                    clean = np.where(m, crop, np.uint8(paper)).astype(np.uint8)
                    fn = f"{len(inst):04d}.png"; cv2.imwrite(os.path.join(PAGE, fn), clean)
                    inst.append(dict(file=fn, ch=c, line=len(set((i["region"], i["rline"]) for i in inst)) if False else None,
                                     region=r, rline=li, word=wi, pos=pos, x0=int(X0), x1=int(X1), y0=int(Y0), y1=int(Y1),
                                     crop=[int(cx0), int(cy0)], baseline=base, slope=0.0, conf=1.0, parts=len(grp)))
                    kept.append(grp); pos += 1
            review.append((r, li, x0, ya_, sub, kept, wds, st))
    # one line number per (region, line), in reading order
    order = {k: n for n, k in enumerate(sorted({(i["region"], i["rline"]) for i in inst}, key=lambda t: ("top", "left", "right").index(t[0]) * 100 + t[1]))}
    for i in inst:
        i["line"] = order[(i["region"], i["rline"])]
    xhs = [i["y1"] - i["y0"] for i in inst if i["ch"] in set("acemnorsuvxzωε")]
    xh = float(np.median(xhs)) if xhs else None
    # Otsu over the text areas (average.py sets each impression's paper/ink levels from it)
    txt = np.concatenate([g[int(ya * f):int(yb * f), int(xa * f):int(xb * f)].ravel() for xa, xb, ya, yb in REGIONS.values()])
    otsu, _ = cv2.threshold(txt.reshape(1, -1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    json.dump(dict(instances=inst, otsu=float(otsu), source=os.path.basename(SRC), xheight=xh),
              open(os.path.join(PAGE, "instances.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8").write("\n".join(report) + "\n")
    # review: each line, kept sorts green, skipped words red
    rows = []
    for r, li, x0, ya_, sub, kept, wds, st in review:
        img = cv2.cvtColor(np.where(sub > 0, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        ks = {id(grp) for grp in kept}
        for w in wds:
            for grp in w:
                col = (0, 160, 0) if id(grp) in ks else (0, 0, 220)
                a = min(st[j, 0] for j in grp); b = max(st[j, 0] + st[j, 2] for j in grp)
                c = min(st[j, 1] for j in grp); d = max(st[j, 1] + st[j, 3] for j in grp)
                cv2.rectangle(img, (a, c), (b, d), col, 2)
        rows.append(cv2.resize(img, (2400, int(img.shape[0] * 2400 / img.shape[1]))))
    cv2.imwrite(os.path.join(OUT, "lines.png"), np.vstack(rows))
    from collections import Counter
    print(len(inst), "sorts cut; x-height", xh, "; skipped:", len(report))
    print(Counter(i["ch"] for i in inst).most_common())


if __name__ == "__main__":
    main()
