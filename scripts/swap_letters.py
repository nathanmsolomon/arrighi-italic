"""Copy chosen letters' averages (avg_/std_/inst_ + glyphs.json entry) from one avg dir to another.

  swap_letters.py subset <out dir> <src dir> <chars comma list>
      a new dir holding only those letters (src's canvas); merge_avg.py can then add it last.
  swap_letters.py swap <dst dir> <src dir> <chars comma list>
      replace those letters in dst (same canvas required: both scale_avg.py make'd onto Rome).
      dst is backed up once to <dst>_prev_deep; every run starts from that backup, so a rerun
      gives the same result. dst's metrics.json / spacing_overrides.json are kept: prints how far
      each letter's ink edges move (Rome px, 0.5 density) so a side that moves can be re-set.
Letters missing from src are reported and skipped.
"""
import os, sys, json, shutil
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outline_trial import gid  # noqa: E402

PRE = ("avg", "std", "inst")


def load(d):
    return json.load(open(os.path.join(d, "glyphs.json"), encoding="utf-8"))


def edges(d, k, up):
    f = os.path.join(d, f"avg_{k}.png")
    if not os.path.exists(f):
        return None
    a = cv2.imread(f, -1).astype(np.float32) / 65535
    xs = np.where((a > 0.5).any(0))[0]; ys = np.where((a > 0.5).any(1))[0]
    return xs[0] / up, xs[-1] / up, ys[-1] / up


def copy(src, dst, k):
    for p in PRE:
        f = os.path.join(src, f"{p}_{k}.png")
        if os.path.exists(f):
            shutil.copy2(f, os.path.join(dst, f"{p}_{k}.png"))


def main():
    mode, dst, src, chars = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
    gs = load(src)
    if mode == "subset":
        os.makedirs(dst, exist_ok=True)
        keep = {}
        for ch in chars:
            k = gid(ch)
            if k not in gs["glyphs"]:
                print(f"{ch}: not in {src}, skipped"); continue
            copy(src, dst, k); keep[k] = gs["glyphs"][k]; print(f"{ch}: n={gs['glyphs'][k].get('n')}")
        json.dump(dict(gs, glyphs=keep), open(os.path.join(dst, "glyphs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return
    bak = dst.rstrip("/\\") + os.environ.get("SWAP_BAK", "_prev_deep")   # SWAP_BAK=_prev_pool (Nov 13)
    if not os.path.exists(bak):
        shutil.copytree(dst, bak)
    gb = load(bak)
    if any(gb[x] != gs[x] for x in ("up", "base_row", "width", "height")):
        sys.exit(f"{src} and {dst}: canvases differ")
    for f in os.listdir(bak):   # start from the backup every run
        shutil.copy2(os.path.join(bak, f), os.path.join(dst, f))
    gd = load(dst); up = gd["up"]
    for ch in chars:
        k = gid(ch)
        if k not in gs["glyphs"]:
            print(f"{ch}: not in {src}, skipped"); continue
        e0 = edges(dst, k, up); copy(src, dst, k); e1 = edges(dst, k, up)
        gd["glyphs"][k] = gs["glyphs"][k]
        if e0 and e1:
            print(f"{ch}: n={gs['glyphs'][k].get('n')}  left {e1[0] - e0[0]:+.1f}  right {e1[1] - e0[1]:+.1f}"
                  f"  depth {(e1[2] - e0[2]):+.1f} px" + ("   EDGE MOVED > 0.5 px" if max(abs(e1[0] - e0[0]), abs(e1[1] - e0[1])) > 0.5 else ""))
        # build.py's advance = lsb + metrics inkw + rsb: the ink width must follow the new average
        # (Nov 11: Sophonisba p's clipped foot had reached 11.8 px further left; p.vic set 13 px wide)
        mp = os.path.join(dst, "metrics.json")
        if e0 and e1 and os.path.exists(mp):
            met = json.load(open(mp, encoding="utf-8"))
            if ch in met["glyphs"]:
                m = met["glyphs"][ch]; dw = (e1[1] - e1[0]) - (e0[1] - e0[0])
                m["inkw"] += dw; m["adv"] += dw
                json.dump(met, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(f"   {ch}: metrics inkw {dw:+.1f} px")
    json.dump(gd, open(os.path.join(dst, "glyphs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
