"""Merge averaged-letter folders into one, for build.py and spacing.py.

Usage: python -I merge_avg.py <out dir> <base avg dir> <extra avg dir> ...

Later folders win for a letter they also have (re-averaged letters: y from pick_y, q; from
cut_que). The first folder's canvas (Caslon average.py's up, base_row, width, height) is kept;
a later folder with a smaller canvas is pasted into it with the baselines on the same row.
Paper is 0 in these density images, so the padding is blank.
"""
import os, sys, json, shutil
import numpy as np, cv2


def main():
    out, srcs = sys.argv[1], sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    merged, head = {}, None
    for s in srcs:
        g = json.load(open(os.path.join(s, "glyphs.json"), encoding="utf-8"))
        h = {k: v for k, v in g.items() if k != "glyphs"}
        head = head or h
        if h["up"] != head["up"]:
            sys.exit(f"{s}: upsampling {h['up']} differs from {head['up']}")
        same = all(h[k] == head[k] for k in ("base_row", "width", "height"))
        # a smaller canvas (fewer, smaller letters averaged) is pasted in, baselines on one row
        dy = head["base_row"] - h["base_row"]; dx = (head["width"] - h["width"]) // 2
        if not same and (dy < 0 or dx < 0 or dy + h["height"] > head["height"]):
            sys.exit(f"{s}: canvas {h} does not fit inside {head}")
        for gid, v in g["glyphs"].items():
            for pre in ("avg_", "std_", "inst_"):
                p = os.path.join(s, f"{pre}{gid}.png")
                if not os.path.exists(p):
                    continue
                q = os.path.join(out, f"{pre}{gid}.png")
                if same:
                    shutil.copy2(p, q); continue
                im = cv2.imread(p, -1)
                big = np.zeros((head["height"], head["width"]) + im.shape[2:], im.dtype)
                big[dy:dy + im.shape[0], dx:dx + im.shape[1]] = im
                cv2.imwrite(q, big)
            merged[gid] = dict(v, source=os.path.basename(os.path.normpath(s)))
    json.dump(dict(head, glyphs=merged), open(os.path.join(out, "glyphs.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(out, len(merged), "letters from", len(srcs), "folders")


if __name__ == "__main__":
    main()
