#!/bin/sh
# Zips for a GitHub Release, from the assembled release folder (make_release.sh); Caslon 1734's
# make_release_assets.sh is the model (Dec 2 2026):
#   Arrighi-<v>-OpenType.zip   fonts/*.otf + INSTALL.txt, OFL.txt, README.md
#   Arrighi-<v>-TrueType.zip   fonts/ttf/*.ttf + the same texts
# Usage: sh scripts/make_release_assets.sh <version>   -> ../arrighi-dist/
# Then (only on the user's go-ahead), from ../arrighi-release:
#   gh release create v<version> ../arrighi-dist/*.zip --title ... --notes-file ... [--prerelease]
cd "$(dirname "$0")/.."
V=${1:?version}
R=../arrighi-release
D=../arrighi-dist
rm -rf $D; mkdir -p $D
python -I -X utf8 - "$R" "$D" "$V" <<'EOF'
import sys, os, glob, zipfile
R, D, V = sys.argv[1:4]
texts = ["release/INSTALL.txt", f"{R}/OFL.txt", f"{R}/README.md"]
def z(name, files, root):
    with zipfile.ZipFile(os.path.join(D, name), "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            zf.write(f, os.path.join(root, os.path.basename(f)))
        for t in texts:
            zf.write(t, os.path.join(root, os.path.basename(t)))
    print(name, len(files), "fonts")
z(f"Arrighi-{V}-OpenType.zip", sorted(glob.glob(f"{R}/fonts/*.otf")), f"Arrighi-{V}-OpenType")
z(f"Arrighi-{V}-TrueType.zip", sorted(glob.glob(f"{R}/fonts/ttf/*.ttf")), f"Arrighi-{V}-TrueType")
EOF
ls -l $D
