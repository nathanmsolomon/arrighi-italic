"""Make the release copies of the pilot fonts (Dec 1 2026; run by make_release.sh).

Usage: python -I -X utf8 release_fonts.py <in.otf> <out.otf> --family="Arrighi 1524" --url=<repo url>
         [--version=0.900] [--drop=Sigma,uni01B7,uni0404] [--desc="..."] [--rfn="Arrighi 1524"]
- --rfn: the Reserved Font Name, when it is not the family (the Impression fonts reserve the base name)

- --drop: glyphs left out of the release (the Columbia specimen sheet's Σ Ʒ Є until its terms of use
  are confirmed). They are removed with fontTools.subset, keeping every layout feature, name and
  glyph name; a ligature or alternate that needs a dropped glyph goes with it.
- Name records as Caslon 1734's release_names.py writes them: copyright with Reserved Font Name =
  the family, OFL licence and URL, version, description, URL; the "Pilot" family name and the
  "Not for release" description of the working fonts are replaced.
- Header fixes for Windows (as Caslon): CFF name = PostScript name, macStyle italic, OS/2 v4,
  Latin-1 code page, fsType 0 (installable embedding, as the OFL allows).
"""
import sys
from fontTools.ttLib import TTFont
from fontTools import subset

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
src, dst = args
fam, url = opts["family"], opts["url"]
version = opts.get("version", "0.900")
drop = [g for g in opts.get("drop", "").split(",") if g]

f = TTFont(src)
if drop:
    keep = [g for g in f.getGlyphOrder() if g not in drop]
    missing = [g for g in drop if g not in f.getGlyphOrder()]
    o = subset.Options()
    o.layout_features = ["*"]; o.name_IDs = ["*"]; o.name_languages = ["*"]; o.name_legacy = True
    o.glyph_names = True; o.notdef_outline = True; o.notdef_glyph = True; o.recalc_bounds = False
    o.hinting = True; o.legacy_kern = True; o.drop_tables = []; o.symbol_cmap = True; o.layout_closure = False
    s = subset.Subsetter(o); s.populate(glyphs=keep); s.subset(f)
    print(f"{dst}: left out {[g for g in drop if g not in missing]}" + (f" (not in the font: {missing})" if missing else ""))

style = "Italic"
ps = fam.replace(" ", "") + "-" + style
recs = {0: f'Copyright (c) 2026, Nathan Solomon ({url}), with Reserved Font Name "{opts.get('rfn', fam)}".',
        1: fam, 2: style, 3: f"{version};{ps}", 4: f"{fam} {style}", 5: f"Version {version}", 6: ps,
        10: opts.get("desc", ""), 11: url,
        13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
            "This license is available with a FAQ at: https://openfontlicense.org",
        14: "https://openfontlicense.org", 16: fam, 17: style}
name = f["name"]
for nid, s_ in recs.items():
    if s_:
        name.setName(s_, nid, 3, 1, 0x409); name.setName(s_, nid, 1, 0, 0)
name.names = [n for n in name.names if n.nameID != 10 or n.toUnicode() == recs[10]] if recs[10] else name.names
f["head"].fontRevision = float(version)
if "CFF " in f:
    f["CFF "].cff.fontNames = [ps]
f["head"].macStyle = 2
o2 = f["OS/2"]
o2.version = 4; o2.ulCodePageRange1 |= 1; o2.fsType = 0; o2.fsSelection |= 1
f.save(dst)
print(f"{dst}: {fam} {style} {version}, {len(f.getGlyphOrder())} glyphs")
