"""Download every page of the survey's candidate scans (SURVEY.md section 3).

Usage: python -I fetch_books.py            (skips files already there; safe to rerun)

Internet Archive: https://archive.org/download/<id>/page/n<k>.jpg (full resolution).
BSB: IIIF https://api.digitale-sammlungen.de/iiif/image/v2/<id>_<5 digits>/full/full/0/default.jpg
Pages go to source/books/<id>/n<k>.jpg; failures are logged and retried on the next run.
"""
import os, sys, json, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Arrighi-research (personal type history project)"}
BOOKS = json.load(open(os.path.join(ROOT, "scripts", "books.json"), encoding="utf-8"))


def get(url, path, tries=4):
    if os.path.exists(path) and os.path.getsize(path) > 2000:
        return True
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                data = r.read()
            if len(data) < 2000:
                raise IOError("tiny response")
            open(path + ".part", "wb").write(data)
            os.replace(path + ".part", path)
            return True
        except Exception as e:
            time.sleep(10 * (t + 1))
            err = e
    print("  FAILED", url, err, flush=True)
    return False


def ia_count(iid):
    with urllib.request.urlopen(urllib.request.Request(f"https://archive.org/metadata/{iid}", headers=UA), timeout=120) as r:
        return int(json.load(r)["metadata"].get("imagecount", 0))


def bsb_count(bid):
    with urllib.request.urlopen(urllib.request.Request(f"https://api.digitale-sammlungen.de/iiif/presentation/v2/{bid}/manifest", headers=UA), timeout=120) as r:
        return len(json.load(r)["sequences"][0]["canvases"])


def main():
    for b in BOOKS:
        d = os.path.join(ROOT, "source", "books", b["id"])
        os.makedirs(d, exist_ok=True)
        try:
            n = ia_count(b["id"]) if b["src"] == "ia" else bsb_count(b["id"])
        except Exception as e:
            print(b["id"], "count failed:", e, flush=True); continue
        ok = 0
        for k in range(n):
            if b["src"] == "ia":
                url = f"https://archive.org/download/{b['id']}/page/n{k}.jpg"
            else:
                url = f"https://api.digitale-sammlungen.de/iiif/image/v2/{b['id']}_{k + 1:05d}/full/full/0/default.jpg"
            ok += get(url, os.path.join(d, f"n{k:04d}.jpg"))
            time.sleep(0.3)        # be gentle with the servers
        print(time.strftime("%H:%M"), b["id"], f"{ok}/{n} pages", flush=True)
    print("fetch done", time.strftime("%Y-%m-%d %H:%M"), flush=True)


if __name__ == "__main__":
    main()
