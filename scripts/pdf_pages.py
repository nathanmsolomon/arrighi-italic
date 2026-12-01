"""Unpack a scanned book PDF (Google Books, Gallica, ...) into page images for kraken_books.py.

  pdf_pages.py <pdf> <book id> [--skip=N]   -> source/books/<book id>/n####.jpg

Each page's largest embedded image is written as it is (no re-rendering; JPEG stays JPEG, other
formats are saved as JPEG quality 95). Pages without a large image (the Google notice page,
Gallica's cover sheet) are skipped and listed. --skip drops the first N PDF pages outright.
Writes source/books/<book id>/FROM_PDF.txt with the source PDF and the page mapping.
"""
import os, sys
import numpy as np, cv2, pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    pdf, bid = args; skip = int(opts.get("skip", 0))
    out = os.path.join(ROOT, "source", "books", bid); os.makedirs(out, exist_ok=True)
    d = pymupdf.open(pdf); n = 0; skipped, mapping = [], []
    for k in range(skip, len(d)):
        imgs = d[k].get_images(full=True)
        best = max(imgs, key=lambda i: i[2] * i[3], default=None)
        if not best or best[2] * best[3] < 1000 * 1000:
            skipped.append(k); continue
        x = d.extract_image(best[0]); p = os.path.join(out, f"n{n:04d}.jpg")
        if x["ext"] in ("jpg", "jpeg") and x.get("cs-name", "") in ("DeviceRGB", "DeviceGray", ""):
            open(p, "wb").write(x["image"])
        else:
            a = cv2.imdecode(np.frombuffer(x["image"], np.uint8), cv2.IMREAD_UNCHANGED)
            if a is None:   # e.g. JBIG2 or CMYK JPEG: render the page instead, at the image's own size
                pix = d[k].get_pixmap(matrix=pymupdf.Matrix(best[2] / d[k].rect.width, best[3] / d[k].rect.height))
                a = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n)[..., :3][..., ::-1]
            cv2.imwrite(p, a, [cv2.IMWRITE_JPEG_QUALITY, 95])
        mapping.append(f"n{n:04d} <- pdf page {k + 1} ({best[2]} x {best[3]} {x['ext']})"); n += 1
    with open(os.path.join(out, "FROM_PDF.txt"), "w", encoding="utf-8") as f:
        f.write(f"Pages unpacked from {pdf} by scripts/pdf_pages.py\n")
        f.write(f"skipped PDF pages (no large image): {[s + 1 for s in skipped]}\n" + "\n".join(mapping) + "\n")
    print(bid, n, "pages;", len(skipped), "skipped", [s + 1 for s in skipped][:10])


if __name__ == "__main__":
    main()
