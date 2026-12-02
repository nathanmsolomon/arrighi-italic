"""Pilot font: trace the averaged letters (Caslon build.py's "clean" route) and compile an OTF.

Usage: python -I -X utf8 build.py <avg dir> <out.otf> [--pitch=103.2] [--space=135]
         [--family="Arrighi 1524"] [--extra=<avg dir>,...]
         [--vicenza=work/vicenza/sources.json]   (Vicenza forms as .vic in ss03 + Trissino's letters)
         [--dots=i,j,?] [--desc=...]   (dots=i,j,?: these letters keep detached parts the threshold drops (the i dot); desc: name-table text)
         [--variant=impression [--picks=work/impression/picks.json]]   (Dec 2: the Impression version, see impression_mask)

Traced, not fitted (the user's choice, Nov 5: the two looked identical). Steps per letter, as
in Caslon: blur 1.5 px, threshold to the real impressions' ink area, open counters the average
filled in (outline_trial.open_counters: the e's eye), recover hairlines, fill specks, drop
stray components, potrace (alphamax 1.0, opttolerance 0.3).
Spacing is spacing.py's metrics.json (word_pos.py first). The letters are traced as printed
(italic, not deslanted), so nothing is sheared; italicAngle is measured from the l's stem.
pitch = line pitch in scan px = the body = 1000 units (Coryciana pages: 102-104 px, set solid).
space = the measured word space (median 13.9 px on Coryciana -> 135 units).
"""
import os, sys, json
import numpy as np, cv2
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

HERE = os.path.dirname(os.path.abspath(__file__))
CASLON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib")   # the shared library's build.py etc.
sys.path.insert(0, HERE)
sys.path.insert(1, CASLON)
from outline_trial import open_counters  # noqa: E402
from glyphnames import glyph_name  # noqa: E402  (Caslon's)
import importlib.util  # noqa: E402   Caslon's build.py shares this file's name: load it by path
_spec = importlib.util.spec_from_file_location("caslon_build", os.path.join(CASLON, "build.py"))
_cb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_cb)
trace, draw, recover_hairlines, _thr_for_area = _cb.trace, _cb.draw, _cb.recover_hairlines, _cb._thr_for_area

UPM = 1000
# left out of the pilot (Rome averages, checked by eye Nov 5): ' U ffi (seen once, garbled);
# j: 4 impressions averaging to a blur; ε: OCR mislabel (a c). Q X Y are single impressions
# (all the Coryciana has) and look right, so they stay. y comes from pick_y.py's 25 real y's.
# J is kept: it is Arrighi's tall descending I ("Iouis" on n0050), which tri1 reads as J.
DROP = set("'Ujε") | {"ffi"}
NAMES = {"ë": ("e.flick", 0xE012),   # Arrighi's flicked final e; the PUA code tri1/lig_text use
         "qꝫ": ("q_uniA76B", None),   # the q; (-que) sort, cut by cut_que.py
         "ꝙ": ("uniA759", 0xA759),   # q with a stroke through the descender (quod/quia), split_sort.py
         "ꝙ̃": ("uniA759_tildecomb", None),   # the same with a tilde above, split_tilde.py
         "C.sw": ("C.swash", 0xE013),   # swash italic C (find_sort.py); next free PUA after tri1's E010-E012
         # Trissino's letters (Vicenza 1529, --vicenza): ASCII glyph names, the codes tri1 reads
         "ç": ("ccedilla", 0xE7), "ε": ("epsilon", 0x3B5), "ω": ("omega", 0x3C9), "Ω": ("Omega", 0x3A9),
         # Vicenza characters (Nov 5 late night): the apostrophe (on U+2019, what Word types; U+0027 is
         # an ALIAS), Trissino's line-end double hyphen (U+2E17; "=" as tri1 reads it, an ALIAS), the
         # ki sort (a liga), and the grave, cut on its own: a zero-width mark (GPOS mark + precomposed)
         "'": ("quoteright", 0x2019), "=": ("uni2E17", 0x2E17), "ki": ("k_i", None),
         "\u0300": ("gravecomb", 0x300),
         # Trissino's tt (one crossbar over both stems) and gg (the second tail looped under the
         # first): ligature sorts on the Columbia sheet and in the Epistola (Nov 10)
         "tt": ("t_t", None), "gg": ("g_g", None),
         # Trissino's capitals, only on the Columbia specimen sheet (Nov 10): under \u017f, u, \u00e7 and the
         # e of "ch e gh" in its alphabet rows. U types it (ALIAS)
         "\u03a3": ("Sigma", 0x3A3), "\u01b1": ("uni01B1", 0x1B1), "\u01b7": ("uni01B7", 0x1B7), "\u0404": ("uni0404", 0x404)}
# marks typed after a letter, only to ligate with it into one sort: zero-width stand-ins
STAND_INS = {"q_uniA76B": ("uniA76B", 0xA76B), "uniA759_tildecomb": ("tildecomb", 0x0303)}
# U types Trissino's capital vowel U, the Ʊ form (Nov 10, user's choice): the compositors set it in
# Rome 1524 ("Ʊt", "Ʊsq;") and Vicenza 1529 ("QƱARTA", "Ʊngari"); tri1 reads it as U
ALIAS = {0x55: "uni01B1", 0x27: "quoteright", 0x3D: "uni2E17"}
# the grave over its vowel: precomposed glyphs (Word) and GPOS mark-to-base anchors. dx (Rome px,
# accent ink centre right of the vowel's) measured on the Epistola page by accent_offsets.py
GRAVE_BASES = {"a": 0xE0, "e": 0xE8, "i": 0xEC, "o": 0xF2, "u": 0xF9, "epsilon": None, "omega": None}   # unused since Nov 11
# accented vowels cut as whole sorts (cut_accented.py, Nov 11): labels are NFC; ASCII glyph names
NAMES.update({"à": ("agrave", 0xE0), "è": ("egrave", 0xE8), "ì": ("igrave", 0xEC),
              "ò": ("ograve", 0xF2), "ù": ("ugrave", 0xF9),
              "ὲ": ("uni1F72", 0x1F72), "ὼ": ("uni1F7C", 0x1F7C)})
ACCENTED = [("a", "agrave"), ("e", "egrave"), ("i", "igrave"), ("o", "ograve"), ("u", "ugrave"),
            ("epsilon", "uni1F72"), ("omega", "uni1F7C")]
ACCENT_OFFSETS = os.path.join(os.path.dirname(HERE), "work", "avg", "epistoladeltriss00tris_chars", "accent_offsets.json")

FEATURES = """
languagesystem DFLT dflt;
languagesystem latn dflt;
feature liga {
{liga}
} liga;
feature ss01 {
  featureNames { name "Flicked final e"; };
{ss01}
} ss01;
feature ss02 {
  featureNames { name "Swash C"; };
{ss02}
} ss02;
feature swsh {
{ss02}
} swsh;
feature ss03 {
  featureNames { name "Vicenza forms"; };
{ss03}
} ss03;
{mark}
"""
OVERHANG = {"gg"}   # sorts whose tail kerns below the body: left out of the body's placement

LIGS = [("longs longs i", "longs_longs_i"), ("longs longs", "longs_longs"), ("longs i", "longs_i"),
        ("longs t", "longs_t"), ("f f", "f_f"), ("f i", "f_i"), ("c t", "c_t"), ("q uniA76B", "q_uniA76B"),
        ("uniA759 tildecomb", "uniA759_tildecomb"), ("k i", "k_i"), ("t t", "t_t"), ("g g", "g_g")]


def italic_angle(mask):
    """Lean of a stem from its second moments (degrees, positive = leaning right)."""
    ys, xs = np.nonzero(mask)
    c = np.cov(np.vstack([xs, -ys]).astype(np.float64))
    vx, vy = np.linalg.eigh(c)[1][:, -1]
    return float(np.degrees(np.arctan2(vx, vy) if vy > 0 else np.arctan2(-vx, -vy)))


def keep_detached(a, mask, ch, lo=0.15, minpk=0.25):
    """--dots (Nov 20, later 1526 font): a detached part of the average (an i's dot) whose position
    varies between impressions is spread thin, so the glyph's ink-area threshold drops it. Each
    part of (a > lo) that the mask does not reach, peaking above minpk, is thresholded on its own
    at half its peak (as open_counters re-thresholds a counter): the averaged dot, not a drawn one."""
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > lo).astype(np.uint8), 8)
    for i in range(1, n):
        part = lab == i
        if mask[part].any() or st[i, 4] < 150:
            continue
        pk = float(a[part].max())
        if pk < minpk:
            continue
        add = part & (a > 0.5 * pk)
        mask = mask | add
        print(f"{ch}: detached part kept (peak {pk:.2f}, {int(add.sum())} px)")
    return mask


def clean(mask):
    """Caslon build.py's clean-up: fill specks far smaller than any counter; keep components
    that belong to the letter."""
    dist = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    ridge = dist[(dist > 0) & (dist >= cv2.dilate(dist, np.ones((3, 3), np.uint8)) - 1e-3)]
    half = float(np.percentile(ridge, 50)) if ridge.size else 4.0
    nh, lh, sh, _ = cv2.connectedComponentsWithStats((~mask).astype(np.uint8), 4)
    for i in range(1, nh):
        x, y, w, h, area = sh[i]
        if x > 0 and y > 0 and x + w < mask.shape[1] and y + h < mask.shape[0] and area <= (0.8 * half) ** 2 * np.pi:
            mask = mask | (lh == i)
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    big = max(st[1:, 4]) if n > 1 else 0
    return np.isin(lab, [i for i in range(1, n) if st[i, 4] > max(150, 0.02 * big)])


IMPRESSION = False   # --variant=impression
IMP_PICK = {}        # --picks=<json>: "<avg dir name>/<gid>" -> another real impression (png, on the average's canvas)
imp_log = []


def impression_mask(src, gid, v, cmask, pick=None):
    """The Impression version (Dec 2 2026, as Caslon/Colines/Kis): one real, typical impression of the
    sort instead of the average. average.py saved it as inst_<gid>.png on the average's canvas (the
    impression that departs least from the consensus; or `pick`, chosen by eye in review). It is
    registered onto the averaged glyph (integer shifts up to 4 scan px, best overlap), thresholded to
    the real impressions' mean ink area, and only components touching the averaged glyph are kept
    (a speck from the line above, a neighbour's edge). Sidebearings, body and italic angle stay the
    averaged font's, so the two versions set line for line alike."""
    p = pick or os.path.join(src, f"inst_{gid}.png")
    b = cv2.imread(p, -1)
    if b is None:
        return None, 0.0, (0, 0)
    b = b.astype(np.float32) / (65535 if b.dtype == np.uint16 else 255)
    if b.shape != cmask.shape:
        return None, 0.0, (0, 0)
    up = 4
    thr = _thr_for_area(b, v["target_area"]) if v.get("target_area") else 0.5
    raw = b > thr
    if not raw.any():
        return None, 0.0, (0, 0)
    best = (-1.0, 0, 0)
    R = 4 * up
    ys, xs = np.nonzero(raw | cmask)   # search on the letter's own box (+R), not the whole canvas
    y0, y1 = max(0, ys.min() - R), min(raw.shape[0], ys.max() + R + 1)
    x0, x1 = max(0, xs.min() - R), min(raw.shape[1], xs.max() + R + 1)
    rc, cc = raw[y0:y1, x0:x1], cmask[y0:y1, x0:x1]
    for dy in range(-R, R + 1, 2):
        for dx in range(-R, R + 1, 2):
            s = np.roll(np.roll(rc, dy, 0), dx, 1)
            iou = (s & cc).sum() / ((s | cc).sum() + 1e-9)
            if iou > best[0]:
                best = (iou, dy, dx)
    iou, dy, dx = best
    b = np.roll(np.roll(b, dy, 0), dx, 1)
    m = b > thr
    near = cv2.dilate(cmask.astype(np.uint8), np.ones((3 * up, 3 * up), np.uint8)).astype(bool)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    m = np.isin(lab, [i for i in range(1, n) if near[lab == i].any() and st[i, 4] >= 40])
    m = clean(m)
    return m, float(iou), (int(dx), int(dy))


def main():
    global IMPRESSION, IMP_PICK
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    IMPRESSION = opts.get("variant") == "impression"
    if opts.get("picks") and os.path.exists(opts["picks"]):
        IMP_PICK = {k: os.path.join(os.path.dirname(HERE), p) for k, p in json.load(open(opts["picks"], encoding="utf-8")).items()}
    avg, outp = args
    pitch = float(opts.get("pitch", 103.2)); k = UPM / pitch
    fam = opts.get("family", "Arrighi 1524")
    order, cmap, cs, adv_, = [".notdef", "space"], {0x20: "space"}, {}, {}
    pen = T2CharStringPen(500, None)
    for (x0, y0, x1, y1) in ((50, -200, 450, 500), (100, -150, 400, 450)):
        pen.moveTo((x0, y0)); pen.lineTo((x1, y0)); pen.lineTo((x1, y1)); pen.lineTo((x0, y1)); pen.closePath()
    cs[".notdef"] = pen.getCharString(); adv_[".notdef"] = 500
    adv_["space"] = int(opts.get("space", 135)); cs["space"] = T2CharStringPen(adv_["space"], None).getCharString()
    lows, highs, angle, done, vic = [], [], 0.0, set(), []
    all_lows, deep_ = [], []
    srcs = [(avg, None)] + [(e, None) for e in opts.get("extra", "").split(",") if e]   # extras add only new letters
    if opts.get("vicenza"):
        # work/vicenza/sources.json (step 3): letter -> scaled Vicenza avg dir. A letter the base
        # already has becomes an alternate <name>.vic (ss03); a new one (Trissino's) is cmap'd
        by = {}
        for c, d in json.load(open(opts["vicenza"], encoding="utf-8"))["letters"].items():
            by.setdefault(os.path.join(os.path.dirname(HERE), d), set()).add(c)
        srcs += sorted(by.items())
    for src, allowed in srcs:
        g = json.load(open(os.path.join(src, "glyphs.json"), encoding="utf-8"))
        met = json.load(open(os.path.join(src, "metrics.json"), encoding="utf-8"))["glyphs"]
        up, base_row = g["up"], g["base_row"]; ku = k / up
        # hand-checked sidebearings where spacing.py's solve is known wrong (reason in the file);
        # the solved right side (adv - lsb) is kept
        # (work/avg/spacing_overrides.json, then the dir's own: vicenza_sides.py writes those)
        for ov in (os.path.join(os.path.dirname(os.path.abspath(src)), "spacing_overrides.json"),
                   os.path.join(src, "spacing_overrides.json")):
            if not os.path.exists(ov):
                continue
            for c, o in json.load(open(ov, encoding="utf-8")).items():
                if c in met and "lsb" in o:
                    r = met[c]["inkw"] + o["rsb"] if "rsb" in o else met[c]["adv"] - met[c]["lsb"]
                    met[c] = dict(met[c], lsb=o["lsb"], adv=o["lsb"] + r)
                    print(f"{c}: sidebearings set by spacing_overrides.json")
        if "(" in met and ")" in met:
            # "(" never sits inside an OCR word (find_paren.py cut it from the page ink), so it has
            # no pairs: its sidebearings are ")"'s, swapped (the two are mirror images, 0.9+ corr)
            r = met[")"]
            met["("] = dict(met["("], lsb=r["rsb"], adv=r["rsb"] + met["("]["inkw"] + r["lsb"])
        if "Q" in met and "O" in met:   # Q: body as wide as O, its tail kerns over the next sort (as Caslon)
            met["Q"] = dict(met["Q"], adv=met["O"]["adv"], lsb=met["O"]["lsb"])
        for gid, v in sorted(g["glyphs"].items(), key=lambda t: t[1]["ch"]):
            ch = v["ch"]
            if ch not in met or (ch not in allowed if allowed else ch in DROP or ch in done):
                continue
            name, uni = NAMES.get(ch) or glyph_name(ch)
            if allowed and ch in done:   # a Vicenza form of a base letter
                vic.append((name, name + ".vic")); name, uni = name + ".vic", None
            a = cv2.GaussianBlur(cv2.imread(os.path.join(src, f"avg_{gid}.png"), -1).astype(np.float32) / 65535, (0, 0), 1.5)
            thr = _thr_for_area(a, v["target_area"]) if v.get("target_area") else 0.5
            mask = open_counters(a > thr, a, src, ch)
            mask = clean(recover_hairlines(a, mask, thr))
            if ch in opts.get("dots", "").split(","):
                mask = keep_detached(a, mask, ch)
            ys = np.where(mask.any(1))[0]
            if not len(ys):
                print("WARNING", ch, "empty"); continue
            ref = cv2.imread(os.path.join(src, f"avg_{gid}.png"), -1).astype(np.float32) / 65535
            inkleft = np.where((ref > 0.5).any(0))[0][0]   # spacing.py's reference edge
            m = met[ch]; adv = max(round(m["adv"] * k), round(0.3 * m["inkw"] * k))
            if name == "gravecomb":   # a mark: no advance; its solved lsb puts it over the letter before
                adv = 0
            dx = m["lsb"] * k - inkleft * ku
            variant = "clean"; cmask = mask
            if IMPRESSION:
                imask, iou, sh = impression_mask(src, gid, v, mask, IMP_PICK.get(f"{os.path.basename(os.path.normpath(src))}/{gid}"))
                if imask is None:
                    print(f"IMP {ch}: no usable impression, left out of the Impression font"); continue
                mask, variant = imask, "impression"
                imp_log.append({"ch": ch, "name": name, "dir": os.path.relpath(src, os.path.dirname(HERE)).replace("\\", "/"),
                                "gid": gid, "iou": round(iou, 3), "shift": sh})
            pen = T2CharStringPen(adv, None); path = trace(mask, variant); mat = (ku, 0, 0, -ku, dx, base_row * ku)
            draw(path, TransformPen(pen, mat))
            if name == "parenright":
                paren = (path, mat)
            cs[name] = pen.getCharString(); adv_[name] = adv; order.append(name); done.add(ch)
            if uni:
                cmap[uni] = name
            # a sort whose tail hangs below the body (kerns) must not set it: gg's second loop
            # reaches ~0.45 pitch, set solid where the other descenders end at ~0.37 (Nov 11)
            # nor may a one-off impression (ffi n=1 hangs to 43 px where the sets end at ~39): the
            # body is placed by letters averaged from 5+ impressions (Nov 11)
            if ch not in OVERHANG and v.get("n", 5) >= 5:
                lows.append((base_row - ys[-1]) * ku)
            highs.append((base_row - ys[0]) * ku); all_lows.append((base_row - ys[-1]) * ku); deep_.append(((base_row - ys[-1]) * ku, name, v.get('n')))
            if ch == "l":
                angle = italic_angle(cmask)   # from the average, so both versions share one angle
            print(f"{ch:4} {name:16} adv {adv:4}  n {v['n']}")
    for lig, (nm, uni) in STAND_INS.items():
        if lig in cs and nm not in cs:
            order.append(nm); cmap[uni] = nm; adv_[nm] = 0; cs[nm] = T2CharStringPen(0, None).getCharString()
    for uni, nm in ALIAS.items():
        if nm in cs and uni not in cmap:
            cmap[uni] = nm
    mark = ""
    # Nov 11 (user: no fabricated characters): accented vowels are WHOLE SORTS averaged from the
    # page (cut_accented.py -> work/avg/<book>_accent_rome, in sources.json). Nothing is composed:
    # the old precomposed glyphs and the GPOS mark feature (a loose grave placed over a e i o u)
    # are gone. A vowel with no averaged accented sort simply has none. Typed decomposed (vowel +
    # U+0300, as tri1 reads), the pair ligates into the sort; U+0300 alone is an empty stand-in.
    acc_ligs = [(f"{b} gravecomb", n) for b, n in ACCENTED if n in cs and b in cs]
    if acc_ligs and "gravecomb" not in cs:
        order.append("gravecomb"); cmap[0x300] = "gravecomb"; adv_["gravecomb"] = 0
        cs["gravecomb"] = T2CharStringPen(0, None).getCharString()
    for b, n in ACCENTED:
        print(f"{n:16} {'whole sort' if n in cs else 'not in the sources: left out'}")
    if "parenright" in cs and "parenleft" not in cs:
        # Nov 11 (user: no fabricated characters): "(" is no longer mirrored from ")". It comes only
        # from its own page-ink average (work/avg/ARes06407_paren); without one it is left out.
        print("(    parenleft        MISSING: no averaged '(' in the sources; not mirrored, left out")
    print("deepest:", ", ".join(f"{nm} {lo:.0f} (n={n})" for lo, nm, n in sorted(deep_)[:6]))
    descent = int(round(min(lows) - 10)); ascent = UPM + descent
    print(f"ink {min(all_lows):.0f}..{max(highs):.0f} units (without overhanging {''.join(sorted(OVERHANG))}: "
          f"{min(lows):.0f}); body {descent}..{ascent}; italic angle {angle:.1f}")
    fb = FontBuilder(UPM, isTTF=False)
    fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap)
    fb.setupCFF(fam.replace(" ", ""), {"FullName": fam}, cs, {})
    lsb = {}
    for n_ in order:
        bp = BoundsPen(None); cs[n_].draw(bp); lsb[n_] = int(bp.bounds[0]) if bp.bounds else 0
    fb.setupHorizontalMetrics({n_: (adv_[n_], lsb[n_]) for n_ in order})
    fb.setupHorizontalHeader(ascent=ascent, descent=descent, lineGap=0)
    fb.setupNameTable(dict(familyName=fam, styleName="Italic", uniqueFontIdentifier=fam + " 0.1",
                           fullName=f"{fam} Italic", psName=fam.replace(" ", "") + "-Italic",
                           version="Version 0.100",
                           description=opts.get("desc") or ("Pilot reconstruction of Ludovico degli Arrighi's first italic "
                                        "(Coryciana, Rome 1524). Each glyph is the registered average of "
                                        "~70-85 impressions; spacing solved from printed neighbours. Vicenza 1529 forms "
                                        "(ss03) and Trissino's letters, apostrophe, double hyphen, k, ki, Z and grave-accented vowels (whole sorts) from his "
                                        "Epistola and Sophonisba. "
                                        "Not for release.")))
    fb.setupOS2(sTypoAscender=ascent, sTypoDescender=descent, sTypoLineGap=0,
                usWinAscent=max(ascent, int(max(highs)) + 10), usWinDescent=max(-descent, int(-min(all_lows)) + 10),
                fsSelection=0x01 | 0x80,
                # Word substitutes Arial for a TrueType font with no code-page bits (Colines, Nov 5)
                ulCodePageRange1=0x1, ulCodePageRange2=0, fsType=0)
    fb.font["head"].macStyle = 0x02   # italic
    fb.setupPost(italicAngle=-round(angle, 1))
    have = set(order)
    liga = "\n".join(f"  sub {s} by {l};" for s, l in LIGS + acc_ligs if l in have and all(x in have for x in s.split()))
    ss01 = "  sub e by e.flick;" if "e.flick" in have else "  sub space by space;"
    ss02 = "  sub C by C.swash;" if "C.swash" in have and "C" in have else "  sub space by space;"
    addOpenTypeFeaturesFromString(fb.font, FEATURES.replace("{liga}", liga or "  sub space by space;")
                                  .replace("{ss01}", ss01).replace("{ss02}", ss02)
                                  .replace("{ss03}", "\n".join(f"  sub {a} by {b};" for a, b in vic) or "  sub space by space;")
                                  .replace("{mark}", mark))
    fb.save(outp)
    print("saved", outp, len(order), "glyphs")
    if IMPRESSION:   # which impression each glyph is, and how well it sat on the average: the review sheet reads this
        json.dump(imp_log, open(os.path.splitext(outp)[0] + ".impressions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        low = [f"{r['ch']} {r['iou']:.2f}" for r in sorted(imp_log, key=lambda r: r["iou"]) if r["iou"] < 0.6]
        print("impressions overlapping their average below 0.6:", ", ".join(low) or "none")


if __name__ == "__main__":
    main()
