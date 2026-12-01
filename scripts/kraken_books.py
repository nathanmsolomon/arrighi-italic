"""Read whole books with Kraken (baseline segmentation + McCATMuS, then ligocr_v5 on the
same lines), as kraken_sample.py does for a sample. Skips pages already read; safe to
restart after a power cut.

Usage: python -I kraken_books.py [--every=N] [--model=v6] <book id> ...   (--every: only every Nth page)
Output: work/kraken/<book>/<page>_mc.xml and _v5.xml (ALTO); progress in work/kraken/books.log
--model=v6 reads with ligocr_v6 instead (current from Nov 4), into _v6.xml, reusing the
segmentation in _mc.xml. --model=tri1: ligocr_tri1, which also reads Trissino's ε ω Ω ç j z.
"""
import os, sys, glob, shutil, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = os.environ.get("KRAKEN", "kraken")
MC = os.environ.get("KRAKEN_SEG_MODEL", "McCATMuS_nfd_nofix_V1.mlmodel")   # line model: CATMuS (HTR-United)
LIGM = {"v5": os.environ.get("LIGOCR_V5", "ligocr_v5.safetensors"), "v6": os.environ.get("LIGOCR_V6", "ligocr_v6.safetensors"),
        "tri1": os.environ.get("LIGOCR_TRI1", "ligocr_tri1.safetensors")}   # Trissino's letters (Nov 4)
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", MSYS_NO_PATHCONV="1")


def log(*a):
    with open(os.path.join(ROOT, "work", "kraken", "books.log"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M ") + " ".join(map(str, a)) + "\n")


def run(cmd, limit=900):
    """Kraken with a time limit: one page hung segmentation for 2 h (Nov 5); on timeout kill
    that kraken's own process tree (by its PID) and let the page be marked failed."""
    p = subprocess.Popen(cmd, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        p.wait(limit)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        log("timeout", os.path.basename(cmd[cmd.index("-i") + 1]))


def main():
    os.makedirs(os.path.join(ROOT, "work", "kraken"), exist_ok=True)
    every = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--every=")), 1)
    model = next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--model=")), "v5")
    for b in [a for a in sys.argv[1:] if not a.startswith("--")]:
        pages = sorted(glob.glob(os.path.join(ROOT, "source", "books", b, "n*.jpg")))[::every]
        d = os.path.join(ROOT, "work", "kraken", b); os.makedirs(d, exist_ok=True)
        done = 0
        for p in pages:
            stem = os.path.splitext(os.path.basename(p))[0]
            img = os.path.join(d, stem + ".jpg"); mc = img[:-4] + "_mc.xml"; v5 = img[:-4] + f"_{model}.xml"
            fail = img[:-4] + (".fail" if model == "v5" else f".{model}.fail")
            if not os.path.exists(v5) and not os.path.exists(fail):
                if not os.path.exists(img):
                    shutil.copy(p, img)
                if not os.path.exists(mc):
                    run([K, "-a", "-i", img, mc, "segment", "-bl", "ocr", "-m", MC])
                if os.path.exists(mc):
                    run([K, "-f", "alto", "-a", "-i", mc, v5, "ocr", "-m", LIGM[model]])
                if not os.path.exists(v5):
                    open(fail, "w").close(); log("failed", model, b, stem)
            done += 1
            if done % 20 == 0:
                log(model, b, f"{done}/{len(pages)} pages")
        log(model, b, "finished", len(pages), "pages")
    log(model, "all books finished")


if __name__ == "__main__":
    main()
