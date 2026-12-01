"""Score OCR models on the held-out Trissino test page: CER and per-letter precision/recall
for Trissino's letters.

Usage: python -I eval_trissino.py <gt .txt (trissino_gt format)> <alto.xml> [<alto.xml> ...]

The ALTO files must come from the same segmentation as the transcription (line k of the
.txt = ALTO line k). Both sides go through the training code points (TRI) and NFC; each
line pair is aligned with difflib, and a letter counts as found where it is aligned to
itself.
"""
import sys, os, re, html, difflib, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trissino_gt import TRI  # noqa: E402

LETTERS = {"ε": "ε", "ω": "ω", "": "ç", "": "e (flick)", "j": "j", "z": "z", "ſ": "ſ", "ﬅ": "ſt"}


def norm(s):
    s = unicodedata.normalize("NFC", s)
    return "".join(TRI.get(c, c) for c in s)


def alto_lines(path):
    x = open(path, encoding="utf-8").read()
    return [norm(html.unescape(" ".join(re.findall(r'<String[^>]*CONTENT="([^"]*)"', l))))
            for l in re.findall(r"<TextLine[^>]*>(.*?)</TextLine>", x, re.S)]


def main():
    gt = {}
    for l in open(sys.argv[1], encoding="utf-8"):
        if "\t" in l:
            k, t = l.rstrip("\n").split("\t", 1)
            gt[int(k)] = norm(t.strip())
    print(f"| Model | CER | " + " | ".join(f"{n} P/R" for n in LETTERS.values()) + " |")
    print("|---|---|" + "---|" * len(LETTERS))
    for path in sys.argv[2:]:
        hyp = alto_lines(path)
        errs = tot = 0
        tp = {c: 0 for c in LETTERS}; ng = dict(tp); nh = dict(tp)
        for k, g in gt.items():
            h = hyp[k] if k < len(hyp) else ""
            sm = difflib.SequenceMatcher(None, g, h, autojunk=False)
            errs += sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"); tot += len(g)
            for c in LETTERS:
                ng[c] += g.count(c); nh[c] += h.count(c)
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == "equal":
                    for c in g[i1:i2]:
                        if c in tp:
                            tp[c] += 1
        cell = lambda c: f"{tp[c] / nh[c]:.2f}/{tp[c] / ng[c]:.2f}" if ng[c] and nh[c] else (f"-/0.00 (n {ng[c]})" if ng[c] else "-")
        print(f"| {os.path.basename(path)} | {errs / tot:.1%} | " + " | ".join(cell(c) for c in LETTERS) + " |")
    print(f"\nTest lines: {len(gt)}; letters in the transcription: " + ", ".join(f"{n} {sum(g.count(c) for g in gt.values())}" for c, n in LETTERS.items()))


if __name__ == "__main__":
    main()
