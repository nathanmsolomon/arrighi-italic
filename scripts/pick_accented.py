"""The rare accented sorts (e-grave, u-grave): impressions picked BY EYE from cut_accented.py's cuts.

Usage: python -I -X utf8 pick_accented.py   -> work/seg_accent_pick/<book>_<page>/ (seg_ocr format)

Nov 11 (the user asked why 3 good samples were not enough: they are). The two Vicenza books print
"perche`" / "merce`" and "virtu`" only a dozen times, so the automatic count (3 each in the Epistola)
mixed good cuts with bad ones and fell under the 5-impression floor. Every cut was looked at with
its word (sheet: work/vicenza/accent_e_u_cuts.png, from the list below); the good ones are listed
here, the others with the reason they are out. Sophonisba cuts are resized to the Epistola's scale
(0.836 / 1.174 of Rome, see work/vicenza/sources.json) so the two books average together.
"""
import os, json
import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E, S = "epistoladeltriss00tris", "lasophonisbadelt00tris"
SCALE = {E: 1.0, S: 0.836 / 1.174}
GOOD = {  # (book, page, file): word
    (E, "n0011", "0004.png"): "perche`", (E, "n0138", "0002.png"): "merce`",
    (S, "n0016", "0000.png"): "Perche`", (S, "n0054", "0003.png"): "Perche`",
    (E, "n0120", "0001.png"): "virtu`", (E, "n0255", "0003.png"): "virtu`", (S, "n0084", "0000.png"): "u` (alone)",
}
OUT_REASONS = {
    (E, "n0013", "0008.png"): "u-grave: the cut lost the u's first stroke",
    (E, "n0180", "0000.png"): "u-grave: touches the full stop after it",
    (E, "n0169", "0001.png"): "read as e-grave, is an o under an UPRIGHT accent (another mark)",
    (S, "n0040", "0001.png"): "u under an UPRIGHT accent (another mark, not the grave)",
    (S, "n0060", "0000.png"): "e under an UPRIGHT accent (another mark, not the grave)",
}


def main():
    n = {}
    for (b, page, fn), word in GOOD.items():
        src = os.path.join(ROOT, "work", "seg_accent", b, page)
        d = json.load(open(os.path.join(src, "instances.json"), encoding="utf-8"))
        it = next(i for i in d["instances"] if i["file"] == fn)
        f = SCALE[b]
        im = cv2.imread(os.path.join(src, fn), 0)
        if f != 1.0:
            im = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        out = os.path.join(ROOT, "work", "seg_accent_pick", f"{b}_{page}"); os.makedirs(out, exist_ok=True)
        cv2.imwrite(os.path.join(out, fn), im)
        it2 = dict(it, x0=int(round(it["x0"] * f)), x1=int(round(it["x1"] * f)), y0=int(round(it["y0"] * f)),
                   y1=int(round(it["y1"] * f)), crop=[int(round(it["crop"][0] * f)), int(round(it["crop"][1] * f))],
                   baseline=it["baseline"] * f, word=word, picked_from=f"{b}/{page}/{fn}", resized=round(f, 4))
        jp = os.path.join(out, "instances.json")
        dd = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else dict(instances=[], otsu=d["otsu"], source=d["source"], xheight=None)
        dd["instances"] = [i for i in dd["instances"] if i["file"] != fn] + [it2]
        json.dump(dd, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        n[it["ch"]] = n.get(it["ch"], 0) + 1
    print({("U+%04X" % ord(k)): v for k, v in n.items()})


if __name__ == "__main__":
    main()
