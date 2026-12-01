"""Descender test (as pick_y.py, any book/label): relabel cuts of a descending letter whose ink does
not reach below the baseline as "<label>?" (the OCR put the label on another letter; ocr_ch keeps it).

Usage: python -I -X utf8 pick_desc.py <book> <label> [--min=0.7] [--dry]
  --min  ink below the baseline, in the page's x-heights, a real cut must reach
Reads/writes work/$ARRIGHI_SEG/<book>/*/instances.json; backup once to
work/$ARRIGHI_SEG/<book>/_backup_before_pick_desc_<label hex>/<page>.json. Rerun-safe: a cut already
"<label>?" is re-tested (it may come back).
Nov 20: the Apologi 1526 "g" (v6): ~200 of 245 cuts were t i o c; the real g descends ~1 x-height.
"""
import os, sys, json, glob, shutil

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
book, label = args
mn = float(opts.get("min", 0.7)); dry = "dry" in opts
seg = os.path.join("work", os.environ.get("ARRIGHI_SEG", "seg_tri1"), book)
bak = os.path.join(seg, "_backup_before_pick_desc_" + "_".join(f"{ord(c):04X}" for c in label))
kept = moved = 0
for js in sorted(glob.glob(os.path.join(seg, "n*", "instances.json"))):
    d = json.load(open(js, encoding="utf-8")); xh = d.get("xheight")
    if not xh:
        continue
    ch = False
    for it in d["instances"]:
        if it["ch"] not in (label, label + "?"):
            continue
        ok = (it["y1"] - it["baseline"]) / xh >= mn
        new = label if ok else label + "?"
        kept += ok; moved += not ok
        if new != it["ch"]:
            it.setdefault("ocr_ch", it["ch"].rstrip("?")); it["ch"] = new; ch = True
    if ch and not dry:
        os.makedirs(bak, exist_ok=True)
        b = os.path.join(bak, os.path.basename(os.path.dirname(js)) + ".json")
        if not os.path.exists(b):
            shutil.copy(js, b)
        json.dump(d, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{book} {label}: {kept} kept, {moved} -> '{label}?' (min {mn} x-height below the baseline){' DRY' if dry else ''}")
