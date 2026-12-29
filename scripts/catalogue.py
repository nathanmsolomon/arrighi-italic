"""Catalogue and specimen of the release fonts, as Typst sources (Dec 2 2026; run by make_release.sh).

Writes, in <release>/specimen/:
  catalogue.typ   every glyph of Arrighi 1524 and Arrighi 1526 at 24 pt, with the number of printed
                  impressions it was averaged from and its fidelity (median IoU of the glyph against
                  its impressions, from scripts/fidelity.py), and what each font lacks
  catalogue.json  the same numbers, for reading by machine
  specimen.typ    the specimen lines of scripts/specimen.py, set by Typst in the fonts
then compile both:
  typst compile --ignore-system-fonts --font-path <release>/fonts specimen/catalogue.typ specimen/Arrighi_catalogue.pdf

Usage: python -I -X utf8 scripts/catalogue.py <release dir>
Reads the release fonts (cmap, GSUB), the averages' glyphs.json (impression counts: the Rome base
work/avg/ARes06407_pilot, the Vicenza letters in work/vicenza/sources.json, the 1526 base
work/avg/later1526/font) and work/fidelity/1524.json, 1526.json. Nothing is set in a fallback font.
"""
import os, sys, json, unicodedata
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specimen import LINES  # noqa: E402

FACES = [  # (key, heading, file, family, base averages, Vicenza sources, source line, fidelity line)
    ("1524", "Arrighi 1524", "Arrighi1524-Italic.otf", "Arrighi 1524", "work/avg/ARes06407_pilot",
     "work/vicenza/sources.json",
     "Base: the Coryciana (Rome: Arrighi, 1524), Seville copy, all 282 pages. Vicenza forms (ss03), Trissino's "
     "letters and the accented sorts: Trissino's Epistola and Sophonisba (Vicenza: Arrighi for Trissino, 1529), "
     "Getty copies; tt from the Coryciana, gg from the Epistola. Body 103.2 px line pitch = 1000 units."),
    ("1526", "Arrighi 1526", "Arrighi1526-Italic.otf", "Arrighi 1526", "work/avg/later1526/font", None,
     "Collenuccio, Apologi (Rome: Arrighi, 1526), BNC Firenze copy, with the Specchio di Esopo (1526) pooled in "
     "letter by letter. Body 189 px line pitch = 1000 units."),
]
# what a Latin or Italian text of the 1520s could call for; anything here a font lacks is listed
EXPECTED = list("ABCDEFGHILMNOPQRSTVXYZabcdefghijklmnopqrstuvxyzàèìòù0123456789") + list(".,;:?!()&-’") + ["ſ"]
PRES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬅ": "ſt"}  # presentation forms: averaged under their letters
SS = {"ss01": "flicked e", "ss02": "swash", "ss03": "Vicenza form"}
NEEDS_FEATURE = {"swsh"}


def esc(s):
    return "".join("\\" + c if c in '\\#*_[]$@<>`"~=/+-' else c for c in s)


def lit(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def inventory(path):
    """glyph name -> (string to type, features to turn on)."""
    t = TTFont(path)
    cmap = t.getBestCmap(); rev = {}
    for u, g in sorted(cmap.items()):
        rev.setdefault(g, chr(u))
    items = {}
    for u, g in sorted(cmap.items()):
        if u == 0x20 or g == ".notdef" or 0xE000 <= u <= 0xF8FF:
            continue
        if chr(u) in "JUv" and g == cmap.get(ord({"J": "I", "U": "V", "v": "u"}[chr(u)])):   # stand-in, shown under its own letter
            continue
        if t["hmtx"][g][0] == 0:  # zero-width stand-in (U+0300, U+0303, U+A76B): reached through a ligature
            continue
        items.setdefault(g, (chr(u), ()))
    gsub = t["GSUB"].table
    lk_feat = {}
    for fr in gsub.FeatureList.FeatureRecord:
        for i in fr.Feature.LookupListIndex:
            lk_feat.setdefault(i, fr.FeatureTag)
    for i, L in enumerate(gsub.LookupList.Lookup):
        tag = lk_feat.get(i)
        for st in L.SubTable:
            st = getattr(st, "ExtSubTable", st)
            for first, ligs in getattr(st, "ligatures", {}).items():
                for l in ligs:
                    s = rev.get(first, "") + "".join(rev.get(c, "") for c in l.Component)
                    items.setdefault(l.LigGlyph, (s, ()))
            if tag in SS or tag == "swsh":
                for a, b in getattr(st, "mapping", {}).items():
                    if a in items and b not in items:
                        items[b] = (items[a][0], (tag,))
    return items


def counts(avg):
    g = json.load(open(os.path.join(ROOT, avg, "glyphs.json"), encoding="utf-8"))["glyphs"]
    return {unicodedata.normalize("NFC", v["ch"]): v["n"] for v in g.values() if v.get("ch")}


def sort_key(item):
    g, (s, feats) = item
    c = s[0]
    grp = 0 if c.isupper() else 1 if c.islower() or c == "ſ" else 3
    if ord(c) > 0x24F and c.isalpha():
        grp = 2
    return (grp, unicodedata.normalize("NFD", s)[0].lower(), len(s), s, feats)


def main():
    R = sys.argv[1]
    out = ['#set page(paper: "a4", margin: (x: 16mm, y: 15mm), footer: context align(center, text(size: 8pt, fill: luma(110), counter(page).display())))',
           '#set text(font: "Libertinus Serif", size: 9pt)',
           '#let lab(t) = text(size: 6.5pt, fill: luma(90), t)',
           '#align(center)[#text(size: 20pt)[Arrighi 1524 and Arrighi 1526] #linebreak() #text(size: 10pt)[Catalogue of the fonts: every glyph, and what each lacks]]',
           '#v(4mm)',
           '#text(size: 8.5pt)[Each cell shows a glyph at 24 pt. Under it: its name or code point, the number of printed impressions it was averaged from (not given for the Impression fonts, where each glyph is one impression), and its fidelity, the median overlap (IoU) of the glyph with those impressions at the size they printed (– where not measured: marks too small to measure, and sorts the OCR does not label). Ligatures and accented sorts are reached by typing their letters; alternates are marked with the feature that sets them. Nothing is set in a fallback font.]',
           '#v(3mm)']
    data, summary = {}, []
    versions = []   # each face, then its Impression version (Dec 2) when the release has it
    for key, head, fn, fam, base, vic, src in FACES:
        versions.append((key, head, fn, fam, base, vic, src, False))
        fi = fn.replace("-Italic", "Impression-Italic")
        if os.path.exists(os.path.join(R, "fonts", fi)):
            versions.append((key + "i", head + " Impression", fi, fam + " Impression", base, vic,
                             "As above, but each glyph is one real, typical impression of its sort (the one that departs "
                             "least from the average), with its own ink spread and wear. Spacing, body and angle are the "
                             "averaged font's.", True))
    for key, head, fn, fam, base, vic, src, imp in versions:
        fp = os.path.join(R, "fonts", fn)
        items = inventory(fp)
        n = counts(base)
        vn = {}
        if vic:
            V = json.load(open(os.path.join(ROOT, vic), encoding="utf-8"))["letters"]
            for ch, d in V.items():
                c = counts(d)
                ch = unicodedata.normalize("NFC", ch)
                if ch in c:
                    vn[ch] = c[ch]
        REP = json.load(open(os.path.join(ROOT, "scripts", "repairs.json"), encoding="utf-8")).get("Arrighi " + key[:4], {})   # 1.000: rebuilt letters
        fid = json.load(open(os.path.join(ROOT, "work", "fidelity", key + ".json"), encoding="utf-8"))
        rows = {}
        cells = []
        for g, (s, feats) in sorted(items.items(), key=sort_key):
            sN = PRES.get(s, unicodedata.normalize("NFC", s))
            vicform = "ss03" in feats
            if vicform or (sN in vn and sN not in n):
                k = vn.get(sN)
            elif sN in n:
                k = n[sN]
            else:
                k = vn.get(sN)
            if REP.get(g, {}).get("impressions_used"):
                k = REP[g]["impressions_used"]
            f = fid["glyphs"].get(g, {}).get("font")
            rows[g] = {"text": s, "features": list(feats), "impressions": 1 if imp else k, "fidelity": f}
            name = ("U+" + f"{ord(s):04X}") if len(s) == 1 else esc(s)
            if feats:
                name += " " + "+".join(feats)
            fs = f"{f:.2f}" if f is not None else "–"
            lab = f"{name} · {fs}" if imp else f"{name} · {k if k else '–'} · {fs}"
            fe = '("liga", ' + ", ".join(f'"{x}"' for x in feats) + ")" if feats else '("liga",)'
            cells.append(f'box(width: 100%)[#align(center)[#text(font: "{fam}", size: 24pt, features: {fe}, top-edge: "ascender", bottom-edge: "descender", "{lit(s)}") #linebreak() #lab[{lab}]]]')
        chars = {chr(u) for u in TTFont(fp).getBestCmap()} | {unicodedata.normalize("NFC", v[0]) for v in items.values()}
        missing = [c for c in EXPECTED if c not in chars]
        summary.append((head, len(items), missing))
        data[head] = {"font_vs_print": fid["font_vs_print"], "print_vs_print": fid["print_vs_print"],
                      "glyphs": rows, "missing": missing}
        out.append(f'#block(breakable: false)[#heading(level: 2)[{esc(head)}: {len(items)} glyphs] #text(size: 8pt)[{esc(src)} Fidelity, all measured glyphs: *{fid["font_vs_print"]:.3f}* font against print ({fid["print_vs_print"]:.3f} print against print).]]')
        out.append("#grid(columns: 8, row-gutter: 2.5mm, column-gutter: 1mm,\n  " + ",\n  ".join(cells) + ")")
        ms = ", ".join(esc(c) for c in missing)
        out.append(f'#v(2mm) #text(size: 8.5pt)[*Not in this font:* {ms or "nothing"}. (Not printed in the books used, or too rarely or too badly to average.)]')
        out.append("#pagebreak(weak: true)")
    sp = os.path.join(R, "specimen")
    os.makedirs(sp, exist_ok=True)
    open(os.path.join(sp, "catalogue.typ"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    json.dump(data, open(os.path.join(sp, "catalogue.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

    # specimen: the lines of specimen.py, set by Typst
    S = ['#set page(paper: "a4", margin: (x: 18mm, y: 16mm))',
         '#set text(font: "Libertinus Serif", size: 9pt)',
         '#let lab(t) = text(size: 7.5pt, fill: luma(100), t)']
    for key, head, fn, fam, *_ in versions:
        S.append(f'#text(size: 16pt)[{esc(head)}] #v(1mm) #lab[{esc(data[head]["glyphs"] and str(len(data[head]["glyphs"])))} glyphs · fidelity {data[head]["font_vs_print"]:.3f} (print against print {data[head]["print_vs_print"]:.3f})]')
        S.append("#v(3mm)")
        for label, text, feats in LINES[key[:4]]:
            fe = '("liga", ' + ", ".join(f'"{x}"' for x in feats) + ")" if feats else '("liga",)'
            if label:
                S.append(f"#v(3mm) #lab[{esc(label)}]")
            S.append(f'#block(above: 5mm, below: 2.5mm)[#text(font: "{fam}", size: 26pt, features: {fe}, "{lit(text)}")]')
        S.append("#v(3mm) #lab[The same text at about actual size]")
        prose, on = [], False   # the book lines: a label with a year, and the unlabelled lines after it
        for label, text, feats in LINES[key[:4]]:
            if label:
                on = any(ch.isdigit() for ch in label)
            if on and not feats:
                prose.append(text)
        S.append(f'#block(above: 4.5mm)[#text(font: "{fam}", size: {18.5 if key[:4] == "1524" else 22.7}pt, features: ("liga",))[' + esc(" ".join(prose)) + "]]")
        S.append("#pagebreak(weak: true)")
    open(os.path.join(sp, "specimen.typ"), "w", encoding="utf-8", newline="\n").write("\n".join(S) + "\n")
    for h, k, m in summary:
        print(f"{h}: {k} glyphs; missing {' '.join(m)}")


if __name__ == "__main__":
    main()
