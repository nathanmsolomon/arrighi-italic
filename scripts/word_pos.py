"""Add word and position to cut letters, for Caslon's spacing.py.

Usage: python -I word_pos.py <book> [model tri1] [avg dir]   -> work/spacing/<book>/<page>/instances.json
(avg dir: leave out cuts narrower than 0.8 of the letter's averaged ink width)

spacing.py pairs neighbours by (line, word, pos); seg_ocr's instances have only the line.
Each letter is matched to its Kraken character (nearest position with the same label) and
word box (from the same ALTO file seg_ocr cut it from). pos is the character's index on the
line, so a letter that was not cut leaves a gap and its neighbours are not paired across it.
"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg_ocr import alto_lines, ROOT  # noqa: E402

SEG = os.environ.get("ARRIGHI_SEG", "seg_tri1")
# letters cut outside seg_ocr (cut_que.py: work/seg_extra), merged in; their OCR character
EXTRA = os.path.join("work", "seg_extra")
OCR_CH = {"qꝫ": "q", "ꝙ": "q", "ꝙ̃": "q", "C.sw": ("ſ", "C")}   # tri1 reads swash C as ſ or C
# Trissino's ç cut from the Epistola page ink (find_sort.py): tri1 reads it as ε, ç, c or e
OCR_CH["ç"] = ("ç", "ε", "c", "e", "")
# the ki sort (k joined to a dotless i, split_sort.py): tri1 reads k then i; matched to the k, so its
# right side has no pairs (the i's character has no cut): set in the dir's spacing_overrides.json
OCR_CH["ki"] = "k"
# Trissino's capital U, the Ʊ form, cut from the page ink (find_sort.py, Nov 10): tri1 reads it as
# V (the Coryciana sets it for u and v alike), U, or O
OCR_CH["Ʊ"] = ("V", "U", "O")


def ink_widths(avg):
    """Each averaged letter's ink width at the 50% contour, scan px (as spacing.py measures it)."""
    import numpy as np, cv2
    g = json.load(open(os.path.join(avg, "glyphs.json"), encoding="utf-8"))
    out = {}
    for gid, v in g["glyphs"].items():
        a = cv2.imread(os.path.join(avg, f"avg_{gid}.png"), -1)
        xs = np.where((a > 32767).any(0))[0] if a is not None else []
        if len(xs):
            out[v["ch"]] = (xs[-1] - xs[0] + 1) / g["up"]
    return out


def main():
    bid = sys.argv[1]; model = sys.argv[2] if len(sys.argv) > 2 else "tri1"
    # with the averages: drop cuts far narrower than their letter's average. A cut that lost a
    # part (g's loop, which reaches under the letter before) has the wrong left edge, and a
    # letter with few pairs (g: 15) is then solved from the wrong ones (Nov 5: g lsb -0.2 px
    # instead of ~-19)
    inkw = ink_widths(sys.argv[3]) if len(sys.argv) > 3 else {}
    out_root = os.path.join(ROOT, "work", "spacing", bid)
    pages = sorted(glob.glob(os.path.join(ROOT, "work", SEG, bid, "n*", "instances.json")))
    paired = total = 0
    for f in pages:
        page = os.path.basename(os.path.dirname(f))
        xml = os.path.join(ROOT, "work", "kraken", bid, f"{page}_{model}.xml")
        if not os.path.exists(xml):
            continue
        d = json.load(open(f, encoding="utf-8"))
        ex = os.path.join(ROOT, EXTRA, bid, page, "instances.json")
        if os.path.exists(ex):   # same file numbers as seg_tri1's: only spacing.py's rejection list could mix them up
            E = [e for e in json.load(open(ex, encoding="utf-8"))["instances"] if not e["ch"].endswith("?")]
            # an extra cut is the true reading of ink seg_ocr cut under tri1's label (the swash C
            # it cut as ſ): drop the seg_ocr cut, or the two share one character and both go
            over = lambda i, e: i["line"] == e["line"] and min(i["x1"], e["x1"]) - max(i["x0"], e["x0"]) > 0.5 * min(i["x1"] - i["x0"], e["x1"] - e["x0"])
            d["instances"] = [i for i in d["instances"] if not any(over(i, e) for e in E)] + E
        lines = alto_lines(xml)
        keep = []
        for i in d["instances"]:
            if i["line"] >= len(lines):
                continue
            if i["ch"] in inkw and i["x1"] - i["x0"] < 0.8 * inkw[i["ch"]]:
                continue
            ln = lines[i["line"]]
            want = OCR_CH.get(i["ch"], i["ch"]); want = want if isinstance(want, tuple) else (want,)
            cands = [k for k, (c, x, _) in enumerate(ln["chars"]) if c in want]
            if not cands:
                continue
            k = min(cands, key=lambda k: abs(ln["chars"][k][1] - i["x0"]))
            x = ln["chars"][k][1]
            w = [n for n, (w0, w1) in enumerate(ln["words"]) if w0 - 2 <= x <= w1 + 2]
            if not w:
                continue
            # a capital opening a line is set apart from the rest of its word in the Coryciana
            # ("V eſtro"); pairing it would put that gap into every capital's right sidebearing
            if k == min(kk for kk, (c, _, _) in enumerate(ln["chars"]) if c.strip()) and i["ch"][:1].isupper():
                w = [-1 - k]
            keep.append(dict(i, word=w[0], pos=k))
        # a capital inside an OCR word is almost always two words run together ("atqAd"): it
        # starts a new word, so the word space never lands in its left sidebearing
        fresh = 10 ** 6   # new word numbers, past any ALTO word index
        for c in sorted([i for i in keep if i["ch"][:1].isupper() and i["word"] >= 0], key=lambda i: (i["line"], i["pos"])):
            old = c["word"]
            for i in keep:
                if i["line"] == c["line"] and i["word"] == old and i["pos"] >= c["pos"]:
                    i["word"] = fresh
            fresh += 1
        # one letter per (line, pos): two cut letters matched to one character are ambiguous
        seen = {}
        for i in keep:
            seen.setdefault((i["line"], i["pos"]), []).append(i)
        keep = [v[0] for v in seen.values() if len(v) == 1]
        S = {(i["line"], i["pos"]) for i in keep}
        paired += sum((i["line"], i["pos"] + 1) in S for i in keep); total += len(d["instances"])
        os.makedirs(os.path.join(out_root, page), exist_ok=True)
        json.dump(dict(d, instances=keep), open(os.path.join(out_root, page, "instances.json"), "w", encoding="utf-8"),
                  ensure_ascii=False)
    print(bid, len(pages), "pages;", total, "letters;", paired, "with a cut right-hand neighbour")


if __name__ == "__main__":
    main()
