"""Cut out labelled letters using Kraken's character positions (instead of connected ink).

Usage: python -I seg_ocr.py <book id> [model v5|mc]   -> work/seg/<book>/<page>/

At 300-500 ppi Arrighi's hairlines often break, so one letter can be several ink pieces;
cutting by connected ink split letters into fragments. Here each line's characters come
from Kraken (ALTO from kraken_books.py; v5 = our ligature model, so ſ and ligature sorts
arrive as their own labels). A character owns the span along its line from its position
to the next character's; every ink piece on the line whose centre falls in that span
belongs to it, so broken letters are put back together.
Left out (for now): characters below 0.9 confidence, characters with no ink, and pieces
that run across two characters' spans (touching letters; those need alignment against
templates, as in Caslon's segment_ocr).
Output is the Caslon harvester's format (instances.json + one PNG per letter, other ink
whitened), so Caslon's average.py can use it directly.
"""
import os, sys, re, json, glob
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
from lig_text import to_plain  # noqa: E402
XH = set("acemnorsuvwxzεω")
SEG = os.environ.get("ARRIGHI_SEG", "seg")   # seg_v6 for the v6 run, kept apart from v5
FLICK = {"": "ë"}   # tri1's flicked e: its own label here (to_plain would make it e)


def alto_lines(path):
    s = open(path, encoding="utf-8", errors="ignore").read()
    out = []
    for tl in re.findall(r"<TextLine(.*?)</TextLine>", s, re.S):
        head = tl[:tl.find(">")]
        try:
            x, y, w, h = (int(float(re.search(k + r'="([\d.]+)"', head).group(1))) for k in ("HPOS", "VPOS", "WIDTH", "HEIGHT"))
            bl = [float(v) for v in re.search(r'BASELINE="([^"]+)"', head).group(1).split()]
        except AttributeError:
            continue
        chars = []
        for g in re.finditer(r'<Glyph [^>]*CONTENT="([^"]*)" HPOS="([\d.]+)"[^>]*GC="([\d.]+)"', tl):
            c = g.group(1).replace("&#39;", "'").replace("&amp;", "&").replace("&quot;", '"')
            chars.append((FLICK.get(c) or to_plain(c),float(g.group(2)), float(g.group(3))))
        # word gaps: a String ends where the next begins; the gap belongs to no character
        words = [(int(float(a)), int(float(a)) + int(float(b))) for a, b in re.findall(r'<String [^>]*HPOS="([\d.]+)" VPOS="[\d.]+" WIDTH="([\d.]+)"', tl)]
        if chars:
            out.append(dict(x0=x, y0=y, x1=x + w, y1=y + h, base=np.array(bl).reshape(-1, 2),
                            chars=sorted(chars, key=lambda t: t[1]), words=words))
    return out


def base_at(line, x):
    b = line["base"]
    return float(np.interp(x, b[:, 0], b[:, 1]))


def main():
    bid = sys.argv[1]; model = sys.argv[2] if len(sys.argv) > 2 else "v5"
    kdir = os.path.join(ROOT, "work", "kraken", bid)
    total = 0
    for xml in sorted(glob.glob(os.path.join(kdir, f"*_{model}.xml"))):
        stem = os.path.basename(xml)[: -len(model) - 5]
        out = os.path.join(ROOT, "work", SEG, bid, stem)
        if os.path.exists(os.path.join(out, "instances.json")):
            continue
        g = cv2.imread(os.path.join(ROOT, "source", "books", bid, stem + ".jpg"), cv2.IMREAD_GRAYSCALE)
        if g is None:
            continue
        otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        paper = int(np.percentile(g, 90))
        b = (g < otsu).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(b, 8)
        cx = st[:, 0] + st[:, 2] / 2; cy = st[:, 1] + st[:, 3] / 2
        os.makedirs(out, exist_ok=True)
        inst, xhs = [], []
        for li, line in enumerate(alto_lines(xml)):
            h = line["y1"] - line["y0"]
            band = np.where((cy >= line["y0"] - 0.25 * h) & (cy <= line["y1"] + 0.25 * h) &
                            (cx >= line["x0"] - 5) & (cx <= line["x1"] + 5) & (st[:, 4] >= 4))[0]
            band = band[band > 0]
            chars = line["chars"]
            ends = [chars[k + 1][1] for k in range(len(chars) - 1)] + [line["x1"]]
            # a word's last character ends at its word box, not at the next word's start
            for k, (c, x, _) in enumerate(chars):
                for w0, w1 in line["words"]:
                    if w0 - 2 <= x <= w1 and ends[k] > w1 + 2:
                        ends[k] = w1 + 2
            owner = {}
            bad = set()
            for i in band:
                hit = [k for k, (c, x, _) in enumerate(chars) if c.strip() and x - 2 <= cx[i] < ends[k]]
                if not hit:
                    continue
                k = hit[0]
                # a piece reaching well into the next character's span joins two letters
                spanned = [j for j, (c, x, _) in enumerate(chars) if c.strip() and j != k and
                           st[i, 0] < ends[j] - 0.35 * (ends[j] - x) and st[i, 0] + st[i, 2] > x + 0.35 * (ends[j] - x)]
                if spanned and len(chars[k][0]) == 1:
                    bad.add(k); bad.update(spanned); continue
                owner.setdefault(k, []).append(i)
            for k, parts in owner.items():
                c, x, conf = chars[k]
                if k in bad or conf < 0.9 or not c.strip():
                    continue
                xs0 = min(st[i, 0] for i in parts); ys0 = min(st[i, 1] for i in parts)
                xs1 = max(st[i, 0] + st[i, 2] for i in parts); ys1 = max(st[i, 1] + st[i, 3] for i in parts)
                if ys1 - ys0 < 0.15 * h:
                    continue
                pad = 6
                gx0, gy0 = max(0, xs0 - pad), max(0, ys0 - pad)
                crop = g[gy0:ys1 + pad, gx0:xs1 + pad]
                m = np.isin(lab[gy0:ys1 + pad, gx0:xs1 + pad], parts)
                m = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
                clean = np.where(m, crop, np.uint8(paper)).astype(np.uint8)
                fn = f"{len(inst):04d}.png"
                cv2.imwrite(os.path.join(out, fn), clean)
                bx = (xs0 + xs1) / 2
                bl = line["base"]
                slope = float((bl[-1, 1] - bl[0, 1]) / max(1.0, bl[-1, 0] - bl[0, 0]))
                inst.append(dict(file=fn, ch=c, line=li, x0=int(xs0), x1=int(xs1), y0=int(ys0), y1=int(ys1),
                                 crop=[int(gx0), int(gy0)], baseline=base_at(line, bx), slope=slope, conf=conf,
                                 parts=len(parts)))
                if c in XH:
                    xhs.append(ys1 - ys0)
        json.dump(dict(instances=inst, otsu=float(otsu), source=stem + ".jpg",
                       xheight=float(np.median(xhs)) if xhs else None),
                  open(os.path.join(out, "instances.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        total += len(inst)
        print(stem, len(inst), "letters", flush=True)
    print(bid, "new letters:", total)


if __name__ == "__main__":
    main()
