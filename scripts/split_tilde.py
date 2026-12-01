"""Separate the stroked q with a tilde above (q-stroke + tilde, a further abbreviation) from the
plain stroked q (U+A759): ink in the normalised window above TOP x-heights over the baseline.
Labels "\ua759" -> "\ua759\u0303" when the tilde is there. Usage: python -I split_tilde.py <seg root> <book>
"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_sort import cuts, ROOT  # noqa: E402
from check_letters import H  # noqa: E402

XH_ROWS = H / 2.5; BASE = int(round(1.6 * XH_ROWS)); TOP = 1.1
seg, book = sys.argv[1:3]; seg = seg if os.path.isabs(seg) else os.path.join(ROOT, seg)
PLAIN, TILDE = "\ua759", "\ua759\u0303"
n = {PLAIN: 0, TILDE: 0}; docs = {}
for js, it, im, _ in cuts(seg, book, PLAIN) + cuts(seg, book, TILDE):
    if it["ch"] not in (PLAIN, TILDE):
        continue
    b = im >= 0.5 * max(im.max(), 1e-3)
    lab = TILDE if b[:BASE - int(TOP * XH_ROWS)].sum() > 0.008 * b.sum() else PLAIN
    n[lab] += 1
    d = docs.setdefault(js, json.load(open(js, encoding="utf-8")))
    for x in d["instances"]:
        if x["file"] == it["file"]:
            x["ch"] = lab
for js, d in docs.items():
    json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print({k.encode("unicode_escape").decode(): v for k, v in n.items()})
