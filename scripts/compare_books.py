"""First evidence on fount identity: how closely each book's glyph clusters match
another book's, against how closely a book matches itself.

Usage: python -I compare_books.py <book id> ...   -> work/compare.md

Cluster centres are line-normalised thumbnails, so different scan resolutions compare
directly. For each pair (A, B) and each of A's 120 largest clusters, the best match among
B's centres (correlation) is taken; the median over clusters is the pair's score. A
book's self-baseline compares two halves of its own pages, re-clustered separately.
Same cut: close to the self-baselines. Different cut or size: clearly lower. This only
indicates; the proper test is skeleton matching of labelled letters (skel_match.py).
"""
import os, sys, json
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from analyze_book import kmeans, assign  # noqa: E402


def ncc(a, b):
    a = a - a.mean(axis=-1, keepdims=True); b = b - b.mean(axis=-1, keepdims=True)
    a /= np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9; b /= np.linalg.norm(b, axis=-1, keepdims=True) + 1e-9
    return a @ b.T


def centres(bid):
    c = np.load(os.path.join(ROOT, "work", bid, "centers.npy"))
    s = json.load(open(os.path.join(ROOT, "work", bid, "clusters.json")))["sizes"]
    return c.reshape(len(c), -1)[:120], s[:120]


def halves(bid, k=200):
    d = np.load(os.path.join(ROOT, "work", bid, "glyphs.npz"))
    X = d["thumbs"].reshape(len(d["thumbs"]), -1).astype(np.float32) / 255
    pg = d["meta"][:, 0]; mid = np.median(pg)
    out = []
    for m in (pg < mid, pg >= mid):
        Y = X[m]
        C = kmeans(Y[np.random.default_rng(2).choice(len(Y), min(60000, len(Y)), replace=False)], k, iters=15)
        a = assign(Y, C); sz = np.bincount(a, minlength=k); o = np.argsort(-sz)
        out.append(np.array([Y[a == j].mean(0) for j in o[:120] if sz[j]]))
    return out


def score(A, B):
    return float(np.median(ncc(A, B).max(1)))


def main():
    ids = [i for i in sys.argv[1:] if os.path.exists(os.path.join(ROOT, "work", i, "centers.npy"))]
    C = {i: centres(i)[0] for i in ids}
    lines = ["# Cluster comparison between books", "",
             "Median best-match correlation of each book's 120 largest glyph clusters against another book's.",
             "Diagonal: the book's two halves against each other (self-baseline).", "",
             "| A \\ B | " + " | ".join(ids) + " |", "|---|" + "---|" * len(ids)]
    for a in ids:
        row = []
        for b in ids:
            if a == b:
                h1, h2 = halves(a)
                row.append(f"**{score(h1, h2):.3f}**")
            else:
                row.append(f"{score(C[a], C[b]):.3f}")
        lines.append(f"| {a} | " + " | ".join(row) + " |")
    open(os.path.join(ROOT, "work", "compare.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
