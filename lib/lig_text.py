"""Convert ligocr model output to plain diplomatic text.

The model emits one code point per ligature sort (see LIGCP in
Garamont/scripts/gt_export.py): Unicode presentation ligatures (U+FB00-FB06) and
private-use points U+E000-E008. This turns them into the shared convention: the
ligature's letters joined by U+200D ZERO WIDTH JOINER (ſ‍t, c‍t ...), or, with --plain,
just the letters (for search or spell checking).

Usage: python -I lig_text.py [--plain] < in.txt > out.txt
       or import: to_zwj(text), to_plain(text)
"""
import sys

ZWJ = "‍"
LIG = {"ﬅ": "ſt", "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl",
       "ﬆ": "st", "": "ct", "": "ſi", "": "ſſ", "": "ſſi", "": "ſh",
       "": "ſl", "": "ſk", "": "ſb", "": "Qu",
       # Trissino's letters that NFD would split, and the flicked e (Arrighi project, Nov 4)
       "": "ç", "": "Ç", "": "e"}


def to_zwj(s):
    return "".join(ZWJ.join(LIG[c]) if c in LIG else c for c in s)


def to_plain(s):
    return "".join(LIG.get(c, c) for c in s)


if __name__ == "__main__":
    f = to_plain if "--plain" in sys.argv else to_zwj
    sys.stdout.reconfigure(encoding="utf-8"); sys.stdin.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        sys.stdout.write(f(line))
