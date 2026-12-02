"""Optimiza las fotos reales de fotos-reales/ para la web y crea hojas de contactos para elegir.

Uso:
    py scripts/optimizar_fotos_reales.py

- Lee fotos-reales/ (raíz y subcarpetas por proyecto); ignora PDF, desktop.ini y la carpeta _web/.
- Escribe en fotos-reales/_web/ (no se publica ni se sube a GitHub): {ID}.webp (1600 px el lado largo)
  y {ID}-800.webp, en WebP calidad 80, con la orientación corregida y SIN metadatos (EXIF, GPS).
- IDs por carpeta: R = raíz y A, B, C… para cada carpeta de proyecto (orden alfabético), p. ej. A03.
- fotos-reales/_web/indice.csv: ID, carpeta y archivo original. Las hojas de contactos van en _web/contactos-*.jpg.
Las fotos elegidas se copian después a web/public/img/ con un nombre público sin datos de clientes.
"""
from __future__ import annotations

import csv
import string
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "fotos-reales"
OUT = SRC / "_web"
EXT = {".jpg", ".jpeg", ".png", ".webp"}
LONG, SMALL, QUALITY = 1600, 800, 80


def save(img: Image.Image, path: Path, long_side: int) -> None:
    im = img.copy()
    im.thumbnail((long_side, long_side), Image.LANCZOS)
    im.save(path, "WEBP", quality=QUALITY, method=6)  # sin exif=…: no se copian metadatos


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(exist_ok=True)
    folders = [("R", SRC)] + list(zip(string.ascii_uppercase,
                                      sorted(p for p in SRC.iterdir() if p.is_dir() and p.name != "_web")))
    rows, before, after = [], 0, 0
    for prefix, folder in folders:
        files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in EXT)
        for n, f in enumerate(files, 1):
            pid = f"{prefix}{n:02d}"
            with Image.open(f) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                w, h = im.size
                save(im, OUT / f"{pid}.webp", LONG)
                save(im, OUT / f"{pid}-800.webp", SMALL)
            before += f.stat().st_size
            after += (OUT / f"{pid}.webp").stat().st_size
            rows.append({"id": pid, "carpeta": folder.name if folder != SRC else "(raíz)", "archivo": f.name,
                         "original": f"{w}×{h}", "kb_web": (OUT / f"{pid}.webp").stat().st_size // 1024})
    with (OUT / "indice.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter=";")
        wr.writeheader()
        wr.writerows(rows)
    contact_sheets(rows)
    print(f"✓ {len(rows)} fotos · {before / 1048576:.1f} MB → {after / 1048576:.1f} MB (WebP 1600 px, sin metadatos)")


def contact_sheets(rows: list[dict]) -> None:
    """Hojas de 4 columnas con miniatura e ID, agrupadas por carpeta, para elegir."""
    try:
        font = ImageFont.truetype("arialbd.ttf", 22)
        small = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = small = ImageFont.load_default()
    W, H, cols, per = 300, 225, 4, 16
    for s, start in enumerate(range(0, len(rows), per), 1):
        chunk = rows[start:start + per]
        lines = -(-len(chunk) // cols)
        sheet = Image.new("RGB", (cols * W, lines * (H + 30)), (244, 241, 234))
        d = ImageDraw.Draw(sheet)
        for i, r in enumerate(chunk):
            x, y = (i % cols) * W, (i // cols) * (H + 30)
            with Image.open(OUT / f"{r['id']}-800.webp") as im:
                im = ImageOps.fit(im, (W - 8, H - 8))
                sheet.paste(im, (x + 4, y + 4))
            d.rectangle((x + 4, y + 4, x + 64, y + 34), fill=(27, 25, 21))
            d.text((x + 10, y + 7), r["id"], font=font, fill=(255, 255, 255))
            d.text((x + 6, y + H + 4), r["carpeta"][:38], font=small, fill=(60, 55, 48))
        sheet.save(OUT / f"contactos-{s}.jpg", quality=82)


if __name__ == "__main__":
    main()
