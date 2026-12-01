"""Sidebearings for the accented-vowel sorts (cut whole by cut_accented.py): the vowel's own.

Usage: python -I -X utf8 accent_sides.py <scaled avg dir> <base metrics dir>[,<dir>...] [min_n=5]

An accented vowel is cast on its vowel's body, so its left and right sides are taken from the
plain vowel's measured metrics (first base dir that has the vowel; Rome px). The ink width used is
the LETTER's (ink below the gap under the accent), since the italic grave leans out past it and
kerns. An ESTIMATE, written with its reason to spacing_overrides.json; replace by measured pairs
(word_pos.py + spacing.py) when the sorts are in the OCR word positions.
A sort with fewer than min_n averaged impressions is reported and left out of metrics.json, so
build.py leaves it out of the font (Caslon's rule: no letter from under 5 agreeing impressions).
"""
import os, sys, json, unicodedata
import numpy as np, cv2


def main():
    out, bases = sys.argv[1], sys.argv[2].split(",")
    min_n = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    g = json.load(open(os.path.join(out, "glyphs.json"), encoding="utf-8"))
    bm = {}
    for b in reversed(bases):
        bm.update(json.load(open(os.path.join(b, "metrics.json"), encoding="utf-8"))["glyphs"])
    met, ov = {"glyphs": {}}, {}
    for gid, v in g["glyphs"].items():
        ch = v["ch"]; d = unicodedata.normalize("NFD", ch)
        if len(d) != 2 or d[1] != "̀":
            continue
        code = "U+%04X" % ord(ch)
        if v["n"] < min_n:
            print(f"{code}: only {v['n']} impressions (< {min_n}): LEFT OUT"); continue
        if d[0] not in bm:
            print(f"{code}: no metrics for its vowel: LEFT OUT"); continue
        a = cv2.imread(os.path.join(out, f"avg_{gid}.png"), -1).astype(np.float32) / 65535
        ink = a > 0.5
        rows = np.where(ink.any(1))[0]
        # the letter = the ink below the widest empty band of rows (the gap under the accent)
        empty = [r for r in range(rows[0], rows[-1]) if not ink[r].any()]
        top = max(empty) + 1 if empty else rows[0]
        xs = np.where(ink[top:].any(0))[0]; allx = np.where(ink.any(0))[0]
        inkw_letter = float(xs[-1] - xs[0] + 1) / g["up"]
        lsb = bm[d[0]]["lsb"] - float(xs[0] - allx[0]) / g["up"]          # ink left of the letter's left edge
        rsb = bm[d[0]].get("rsb", bm[d[0]]["adv"] - bm[d[0]]["lsb"] - bm[d[0]]["inkw"]) - float(allx[-1] - xs[-1]) / g["up"]
        inkw = float(allx[-1] - allx[0] + 1) / g["up"]
        met["glyphs"][ch] = dict(adv=lsb + inkw + rsb, lsb=lsb, rsb=rsb, inkw=inkw, pairs=0)
        ov[ch] = dict(lsb=round(lsb, 2), rsb=round(rsb, 2),
                      why=f"Nov 11: accented sort cut whole (cut_accented.py), n={v['n']}; sides = the plain "
                          f"{d[0]}'s measured sides, applied to the letter part (the grave overhangs). Estimate.")
        print(f"{code}: n {v['n']} letter inkw {inkw_letter:.1f} whole {inkw:.1f} lsb {lsb:.2f} rsb {rsb:.2f} adv {lsb + inkw + rsb:.1f}")
    json.dump(met, open(os.path.join(out, "metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(ov, open(os.path.join(out, "spacing_overrides.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
