"""Test the Ligature OCR project's Kraken models on a sample of Arrighi pages.

Usage: python -I kraken_sample.py [pages per book, default 12]

For each sample page: Kraken baseline segmentation (lines as baselines and polygons,
which follow flourished letters better than boxes) and McCATMuS reading, then the
ligature model ligocr_v5 on the same lines, as Ligature OCR/overnight.py does. Neither
model has seen 1520s chancery italic, so the readings test how far they carry over;
the line segmentation is useful either way. Output: work/kraken/<book>/<page>_mc.xml and
_v5.xml (ALTO), and work/kraken/summary.md with lines found and sample readings.
"""
import os, sys, glob, json, shutil, subprocess, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = os.environ.get("KRAKEN", "kraken")
MC = os.environ.get("KRAKEN_SEG_MODEL", "McCATMuS_nfd_nofix_V1.mlmodel")
V5 = os.environ.get("LIGOCR_V5", "ligocr_v5.safetensors")
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", MSYS_NO_PATHCONV="1")
BOOKS = ["ARes06407", "epistoladeltriss00tris", "ita-bnc-mag-00000616-001"]


def lines_of(xml):
    s = open(xml, encoding="utf-8", errors="ignore").read()
    out = []
    for tl in re.findall(r"<TextLine.*?</TextLine>", s, re.S):
        words = re.findall(r'CONTENT="([^"]*)"', tl)
        if words:
            out.append(" ".join(words))
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    rep = ["# Kraken on Arrighi pages (sample)", "",
           "McCATMuS (general model) and ligocr_v5 (our ligature model) on the same Kraken lines.", ""]
    for b in BOOKS:
        pages = sorted(glob.glob(os.path.join(ROOT, "source", "books", b, "n*.jpg")))
        if not pages:
            rep.append(f"## {b}: no pages downloaded"); continue
        pick = pages[len(pages) // 5: len(pages) * 4 // 5][:: max(1, (len(pages) * 3 // 5) // n)][:n]
        d = os.path.join(ROOT, "work", "kraken", b); os.makedirs(d, exist_ok=True)
        nl = 0; samples = []
        for p in pick:
            stem = os.path.splitext(os.path.basename(p))[0]
            img = os.path.join(d, stem + ".jpg"); mc = img[:-4] + "_mc.xml"; v5 = img[:-4] + "_v5.xml"
            if not os.path.exists(img):
                shutil.copy(p, img)
            if not os.path.exists(mc):
                subprocess.run([K, "-a", "-i", img, mc, "segment", "-bl", "ocr", "-m", MC], env=ENV, capture_output=True)
            if os.path.exists(mc) and not os.path.exists(v5):
                subprocess.run([K, "-f", "alto", "-a", "-i", mc, v5, "ocr", "-m", V5], env=ENV, capture_output=True)
            a = lines_of(mc) if os.path.exists(mc) else []
            c = lines_of(v5) if os.path.exists(v5) else []
            nl += len(a)
            if a and c and len(samples) < 3:
                samples.append((stem, a[len(a) // 2], c[len(c) // 2] if len(c) > len(a) // 2 else c[-1]))
            print(b, stem, len(a), "lines", flush=True)
        rep.append(f"## {b}: {len(pick)} pages, {nl} lines")
        for stem, a, c in samples:
            rep += [f"- {stem} McCATMuS: `{a}`", f"  ligocr_v5: `{c}`"]
        rep.append("")
    open(os.path.join(ROOT, "work", "kraken", "summary.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("kraken sample done")


if __name__ == "__main__":
    main()
