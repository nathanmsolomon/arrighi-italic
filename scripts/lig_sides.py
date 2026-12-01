"""Sidebearings for a ligature sort with no pairs of its own (Nov 10: Trissino's tt and gg).

Usage: python -I lig_sides.py <scaled avg dir> <base metrics dir> <lig>...

Each ligature's left side is its first letter's and its right side its last letter's, from the
base (Rome pilot) metrics, as for ki. The ink width is the scaled average's (0.5 density, Rome
px). Writes <scaled avg dir>/metrics.json (the letters it already has are kept) and
spacing_overrides.json with the reason.
"""
import os, sys, json
import numpy as np, cv2


def main():
    out, base, ligs = sys.argv[1], sys.argv[2], sys.argv[3:]
    g = json.load(open(os.path.join(out, "glyphs.json"), encoding="utf-8"))
    bm = json.load(open(os.path.join(base, "metrics.json"), encoding="utf-8"))["glyphs"]
    mp = os.path.join(out, "metrics.json")
    met = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {"glyphs": {}}
    op = os.path.join(out, "spacing_overrides.json")
    ov = json.load(open(op, encoding="utf-8")) if os.path.exists(op) else {}
    for lig in ligs:
        gid = next(k for k, v in g["glyphs"].items() if v["ch"] == lig)
        a = cv2.imread(os.path.join(out, f"avg_{gid}.png"), -1).astype(np.float32) / 65535
        xs = np.where((a > 0.5).any(0))[0]
        inkw = float(xs[-1] - xs[0] + 1) / g["up"]
        lsb, rsb = bm[lig[0]]["lsb"], bm[lig[-1]]["rsb"]
        met["glyphs"][lig] = dict(adv=lsb + inkw + rsb, lsb=lsb, rsb=rsb, inkw=inkw, pairs=0)
        ov[lig] = dict(lsb=round(lsb, 2), rsb=round(rsb, 2),
                       why=f"Nov 10: the {lig} sort has no pairs (cut from the page ink); left side = "
                           f"{lig[0]}'s, right side = {lig[-1]}'s, from {base} (Rome px), as for ki.")
        print(f"{lig}: inkw {inkw:.1f} lsb {lsb:.2f} rsb {rsb:.2f} adv {lsb + inkw + rsb:.1f}")
    json.dump(met, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(ov, open(op, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
