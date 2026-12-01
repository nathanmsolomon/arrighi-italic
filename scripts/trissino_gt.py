"""Ground truth for teaching the Ligature OCR Trissino's letters (ε ω Ω ç j z ...).

Step 1 (draft):   python -I trissino_gt.py draft <book> <page> [<page> ...]
    -> work/trissino_gt/<book>_<page>.txt (one numbered line per ALTO line: v6's text with
       the ω/Ω/z relabels from trissino_split.py put back in) and _lines_*.png (the line
       images, numbered) for checking by eye.
Step 2 (by hand): correct the .txt (keep the numbers; delete lines not to use).
Step 3 (export):  python -I trissino_gt.py export <book> <page> [...] [--test]
    -> PageXML in Ligature OCR/gt_trissino/ (train) or gt_trissino_test/ (--test), listed
       in files.txt, with the line geometry from the v6 ALTO.

Text conventions are the Ligature OCR's training code points (ligatures as one code point,
see Garamont/scripts/gt_export.py LIGCP), plus TRI below for letters that NFD would
otherwise split (ç = c + combining cedilla): those get private-use points and
Ligature OCR/lig_text.py maps them back.
"""
import os, sys, re, json, glob, html
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIGOCR = os.environ.get("LIGOCR_DIR", "Ligature OCR")   # the OCR training project
SEG = "seg_v6"
OUT = os.path.join(ROOT, "work", "trissino_gt")
TRI = {"ç": "", "Ç": "",
       "ë": ""}   # ç, Ç; ë in the hand transcriptions = the e with a flick (the specimen sheet's "e" sort)


def alto(path):
    x = open(path, encoding="utf-8", errors="ignore").read()
    L = []
    for m in re.finditer(r"<TextLine([^>]*)>(.*?)</TextLine>", x, re.S):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        poly = re.search(r'<Polygon[^>]*POINTS="([^"]*)"', m.group(2))
        strings = []
        for s in re.finditer(r"<String([^>]*)>(.*?)</String>", m.group(2), re.S):
            glyphs = [(html.unescape(g.group(1)), float(g.group(2))) for g in
                      re.finditer(r'<Glyph [^>]*CONTENT="([^"]*)" HPOS="([\d.]+)"', s.group(2))]
            strings.append(glyphs)
        L.append(dict(hpos=float(a.get("HPOS", 0)), vpos=float(a.get("VPOS", 0)), w=float(a.get("WIDTH", 0)),
                      h=float(a.get("HEIGHT", 0)), baseline=a.get("BASELINE", ""), poly=poly.group(1) if poly else "",
                      strings=strings))
    return L


def page_image(book, page):
    for ext in (".jpg", ".png"):
        p = os.path.join(ROOT, "source", "books", book, page + ext)
        if os.path.exists(p):
            return p


def relabels(book, page):
    js = os.path.join(ROOT, "work", SEG, book, page, "instances.json")
    if not os.path.exists(js):
        return []
    return [it for it in json.load(open(js, encoding="utf-8"))["instances"] if "ocr_ch" in it and it["ch"] != it["ocr_ch"]]


def draft(book, pages):
    os.makedirs(OUT, exist_ok=True)
    for page in pages:
        L = alto(os.path.join(ROOT, "work", "kraken", book, f"{page}_v6.xml"))
        rel = relabels(book, page)
        g = cv2.imread(page_image(book, page), cv2.IMREAD_GRAYSCALE)
        lines, crops = [], []
        for li, ln in enumerate(L):
            words = []
            for glyphs in ln["strings"]:
                w = []
                for c, x in glyphs:
                    for it in rel:
                        if it["line"] == li and it["ocr_ch"] == c and it["x0"] - 3 <= x <= it["x1"]:
                            c = it["ch"]; break
                    w.append(c)
                words.append("".join(w))
            lines.append(f"{li:02d}\t{' '.join(words)}")
            y0, y1 = int(ln["vpos"]), int(ln["vpos"] + ln["h"]); x0, x1 = int(ln["hpos"]), int(ln["hpos"] + ln["w"])
            crop = g[max(0, y0 - 4):y1 + 4, max(0, x0 - 4):x1 + 4]
            lab = np.full((crop.shape[0], 60), 255, np.uint8)
            cv2.putText(lab, f"{li:02d}", (2, crop.shape[0] // 2 + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
            crops.append(np.hstack([lab, crop]))
        open(os.path.join(OUT, f"{book}_{page}.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
        W = max(c.shape[1] for c in crops)
        crops = [np.pad(c, ((2, 2), (0, W - c.shape[1])), constant_values=255) for c in crops]
        for s in range(0, len(crops), 8):
            im = np.vstack(crops[s:s + 8])
            cv2.imwrite(os.path.join(OUT, f"{book}_{page}_lines_{s // 8}.png"), cv2.resize(im, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA))
        print(page, len(lines), "lines")


def pairs(s):
    v = [float(x) for x in s.replace(",", " ").split()]
    return " ".join(f"{int(v[i])},{int(v[i + 1])}" for i in range(0, len(v) - 1, 2))


def export(book, pages, test):
    d = os.path.join(LIGOCR, "gt_trissino_test" if test else "gt_trissino")
    os.makedirs(d, exist_ok=True)
    lst = os.path.join(d, "files.txt")
    have = [l.strip() for l in open(lst, encoding="utf-8")] if os.path.exists(lst) else []
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for page in pages:
        L = alto(os.path.join(ROOT, "work", "kraken", book, f"{page}_v6.xml"))
        txt = {}
        for l in open(os.path.join(OUT, f"{book}_{page}.txt"), encoding="utf-8"):
            if "\t" in l:
                k, t = l.rstrip("\n").split("\t", 1)
                if t.strip():
                    txt[int(k)] = "".join(TRI.get(c, c) for c in t.strip())
        img = page_image(book, page).replace("\\", "/")
        H, W = cv2.imread(img, cv2.IMREAD_GRAYSCALE).shape
        body = "".join(f'<TextLine id="l{k}"><Coords points="{pairs(L[k]["poly"])}"/><Baseline points="{pairs(L[k]["baseline"])}"/>'
                       f'<TextEquiv><Unicode>{esc(t)}</Unicode></TextEquiv></TextLine>' for k, t in sorted(txt.items()) if L[k]["baseline"])
        fn = os.path.join(d, f"{book}_{page}.xml")
        open(fn, "w", encoding="utf-8").write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<PcGts xmlns="http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15">'
            '<Metadata><Creator>trissino_gt.py</Creator><Created>2026-11-04T00:00:00</Created><LastChange>2026-11-04T00:00:00</LastChange></Metadata>'
            f'<Page imageFilename="{img}" imageWidth="{W}" imageHeight="{H}"><TextRegion id="r0">'
            f'<Coords points="0,0 {W-1},0 {W-1},{H-1} 0,{H-1}"/>{body}</TextRegion></Page></PcGts>\n')
        fn = fn.replace("\\", "/")
        if fn not in have:
            have.append(fn)
        print(page, len(txt), "lines ->", fn)
    open(lst, "w", encoding="utf-8").write("\n".join(have) + "\n")


if __name__ == "__main__":
    mode, book, pages = sys.argv[1], sys.argv[2], [a for a in sys.argv[3:] if not a.startswith("--")]
    draft(book, pages) if mode == "draft" else export(book, pages, "--test" in sys.argv)
