"""Label the cut-out glyphs with Kraken's reading, and measure how far to trust it.

Usage: python -I ocr_labels.py <book id> [mc|v5]      (default v5, the ligature model)

Kraken (work/kraken/<book>/<page>_<model>.xml, ALTO) gives each character as a position
along its line. A glyph (work/<book>/glyphs.npz) on an OCR'd page takes the character
whose span along its line (from its position to the next character's) holds the glyph's
centre. Ligature code points are turned into their letters (Ligature OCR/lig_text.py).

Trust is measured per cluster: the share of its labelled members carrying the cluster's
most common label (purity). Clusters are made from shape alone, so a pure cluster means
the OCR reads that shape consistently. Writes work/<book>/ocr_<model>_report.md and
ocr_<model>_labels.npy (label per glyph, "" where none).
"""
import os, sys, re, json, glob
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
from lig_text import to_plain  # noqa: E402


def read_alto(path):
    s = open(path, encoding="utf-8", errors="ignore").read()
    lines = []
    for tl in re.findall(r"<TextLine(.*?)</TextLine>", s, re.S):
        head = tl[:tl.find(">")]
        g = lambda k: int(float(re.search(k + r'="([\d.]+)"', head).group(1)))
        try:
            x, y, w, h = g("HPOS"), g("VPOS"), g("WIDTH"), g("HEIGHT")
        except AttributeError:
            continue
        chars = [(c, int(float(px))) for c, px in re.findall(r'<Glyph [^>]*CONTENT="([^"]*)" HPOS="([\d.]+)"', tl)]
        if chars:
            lines.append(dict(y0=y, y1=y + h, x1=x + w, chars=sorted(chars, key=lambda t: t[1])))
    return lines


def main():
    bid = sys.argv[1]; model = sys.argv[2] if len(sys.argv) > 2 else "v5"
    d = np.load(os.path.join(ROOT, "work", bid, "glyphs.npz"))
    meta, pages = d["meta"], list(d["pages"])
    rank = np.load(os.path.join(ROOT, "work", bid, "assign.npy"))
    labels = np.array([""] * len(meta), dtype=object)
    done_pages = 0
    for xml in sorted(glob.glob(os.path.join(ROOT, "work", "kraken", bid, f"*_{model}.xml"))):
        stem = os.path.basename(xml)[: -len(model) - 5] + ".jpg"
        if stem not in pages:
            continue
        pi = pages.index(stem); done_pages += 1
        lines = read_alto(xml)
        for gi in np.where(meta[:, 0] == pi)[0]:
            _, _, x, y, cw, ch, _, _ = meta[gi]
            cx, cy = x + cw / 2, y + ch / 2
            ln = [l for l in lines if l["y0"] <= cy <= l["y1"]]
            if not ln:
                continue
            l = min(ln, key=lambda l: abs((l["y0"] + l["y1"]) / 2 - cy))
            cs = l["chars"]
            for k, (c, px) in enumerate(cs):
                nxt = cs[k + 1][1] if k + 1 < len(cs) else l["x1"]
                if px <= cx < max(nxt, px + 1):
                    labels[gi] = to_plain(c.replace("&#39;", "'").replace("&amp;", "&"))
                    break
    lab = labels != ""
    rows = []
    for r in range(rank.max() + 1):
        m = (rank == r) & lab
        n_all = int((rank == r).sum())
        if m.sum() < 5:
            continue
        vals, cnt = np.unique(labels[m], return_counts=True)
        top = int(cnt.argmax())
        rows.append((r, n_all, int(m.sum()), vals[top], cnt[top] / m.sum()))
    tot_lab = sum(r[2] for r in rows)
    pure = [r for r in rows if r[4] >= 0.8]
    share = sum(r[2] for r in pure) / max(1, tot_lab)
    rep = [f"# OCR labels for {bid} ({model})", "",
           f"Pages read: {done_pages}. Glyphs on them labelled: {int(lab.sum())} of {int(np.isin(meta[:, 0], [pages.index(os.path.basename(x)[: -len(model) - 5] + '.jpg') for x in glob.glob(os.path.join(ROOT, 'work', 'kraken', bid, f'*_{model}.xml')) if os.path.basename(x)[: -len(model) - 5] + '.jpg' in pages]).sum())}.",
           f"Clusters with ≥ 5 labelled members: {len(rows)}; of these {len(pure)} are ≥ 80 % one label, holding {share:.0%} of the labelled glyphs.", "",
           "| Cluster | Members | Labelled | Main label | Purity |", "|---|---|---|---|---|"]
    rep += [f"| {r} | {n} | {k} | `{v}` | {p:.0%} |" for r, n, k, v, p in rows[:80]]
    open(os.path.join(ROOT, "work", bid, f"ocr_{model}_report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    np.save(os.path.join(ROOT, "work", bid, f"ocr_{model}_labels.npy"), labels.astype(str))
    print("\n".join(rep[:4]))


if __name__ == "__main__":
    main()
