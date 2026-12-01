"""Sidebearings for Vicenza letters that the page pairs cannot measure, by the x-band rule.

  vicenza_sides.py   -> work/avg/<book>_rome/spacing_overrides.json (read by build.py)

A Vicenza letter whose part between baseline and x-height is a Rome letter's (p and q differ only
in a longer descender foot; j is i with a tail; c-cedilla is c with a tail below) gets that Rome
letter's body, placed by the x-height band: the body edges keep the same offsets from the band's
ink as in Rome, whatever the descender does. Needed because the descender foot is in some cuts
and not in others, so the cut's ink-left (what spacing.py measures from) wanders: Vicenza q solved
to 34.5 px against Rome's 25.0 though its bowl is the same width (24.0 vs 23.8 px).
Omega has one pair: round both sides, spacing.py's round-capital prior (2.6 px).
All values Rome scan px (the _rome dirs are at Rome's scale).
"""
import os, json
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AVG = os.path.join(ROOT, "work", "avg")
XH = 33.58   # Rome x-height, scan px
ROME = "ARes06407_pilot"
RULE = {   # Vicenza dir, letter -> Rome letter it shares the x-band with
    ("lasophonisbadelt00tris_rome", "p"): "p",
    ("lasophonisbadelt00tris_rome", "q"): "q",
    ("epistoladeltriss00tris_rome", "j"): "i",
    ("epistoladeltriss00tris_ccedilla_rome", "ç"): "c",   # the 98 page-ink cuts (find_sort.py)
}
ROUND = {("epistoladeltriss00tris_rome", "Ω"): 2.6}


def gid(ch):
    return "_".join(f"{ord(c):04X}" for c in ch)


def ink(d, ch):
    """ink left/right of the whole letter and of the x-height band (0.15-0.85 x-height), scan px"""
    g = json.load(open(os.path.join(AVG, d, "glyphs.json"), encoding="utf-8"))
    m = cv2.imread(os.path.join(AVG, d, f"avg_{gid(ch)}.png"), -1) > 32767
    up, br = g["up"], g["base_row"]
    xs = np.where(m.any(0))[0]
    bx = np.where(m[br - round(0.85 * XH * up):br - round(0.15 * XH * up)].any(0))[0]
    return xs[0] / up, xs[-1] / up, bx[0] / up, bx[-1] / up


def main():
    met = json.load(open(os.path.join(AVG, ROME, "metrics.json"), encoding="utf-8"))["glyphs"]
    out = {}
    for (d, ch), ref in RULE.items():
        l, r, bl, brt = ink(ROME, ref)
        left, right = l - met[ref]["lsb"], r + met[ref]["rsb"]   # Rome body edges
        vl, vr, vbl, vbr = ink(d, ch)
        L, R = vbl + (left - bl), vbr + (right - brt)
        out.setdefault(d, {})[ch] = dict(lsb=round(vl - L, 2), rsb=round(R - vr, 2), why=(
            f"Nov 5, vicenza_sides.py: x-band rule from Rome {ref} (body {left - bl:+.2f} px from the band's "
            f"left ink, {right - brt:+.2f} from its right; adv {R - L:.1f}, Rome {ref} {met[ref]['adv']:.1f}). "
            "The page pairs are too few or measure from a cut ink-left that wanders with the descender foot."))
    for (d, ch), s in ROUND.items():
        out.setdefault(d, {})[ch] = dict(lsb=s, rsb=s, why="Nov 5, vicenza_sides.py: 1 pair; round capital, "
                                         "spacing.py's round-side prior on both sides.")
    for d, o in out.items():
        json.dump(o, open(os.path.join(AVG, d, "spacing_overrides.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        for ch, v in o.items():
            print(d, ch, v["lsb"], v["rsb"], v["why"][:120])


if __name__ == "__main__":
    main()
