#!/usr/bin/env python3
"""
Atmaca Mobilya — görsel küçültme aracı
Mevcut fotoğrafları panele yüklemedekiyle AYNI formata çevirir:
  - <ad>.webp        → en fazla 1200px genişlik, kalite 82 (ızgara/kart için)
  - <ad>-hero.webp   → en fazla 1920px genişlik, kalite 86 (büyük görünüm/lightbox için)
Kaynak dosyalar silinmez; isterseniz siz silersiniz.

Kullanım:
  python3 tools/kucult_webp.py images/            # klasördeki tüm jpg/png/webp
  python3 tools/kucult_webp.py foto1.jpg foto2.png # tek tek dosyalar
  python3 tools/kucult_webp.py images/ --del       # dönüştükten sonra kaynakları sil
  python3 tools/kucult_webp.py images/ --force     # var olan webp'leri yeniden üret
"""
import sys
import argparse
from pathlib import Path

from PIL import Image

Image.MAX_IMAGE_PIXELS = None  # büyük fotoğraflar için limit yok

BASE_MAX, BASE_Q = 1200, 82
HERO_MAX, HERO_Q = 1920, 86
SRC_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def resize_to(img: Image.Image, max_w: int) -> Image.Image:
    """En-boy oranını koruyarak max genişliğe küçült (büyütme yok)."""
    if img.width <= max_w:
        return img.copy()
    ratio = max_w / img.width
    return img.resize((max_w, max(1, round(img.height * ratio))), Image.LANCZOS)


def convert(src: Path, force: bool) -> tuple[Path, Path]:
    img = Image.open(src)
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    mode = "RGBA" if has_alpha else "RGB"
    img = img.convert(mode)

    base_path = src.with_suffix(".webp")
    hero_path = src.with_name(src.stem + "-hero.webp")

    if not force and base_path.exists() and hero_path.exists() and base_path != src:
        print(f"  = atlandı (var): {base_path.name}")
        return base_path, hero_path

    # hero önce yaz, base sonra (hero adı base'i ezmeyecek şekilde ayrı isim)
    hero = resize_to(img, HERO_MAX)
    hero.save(hero_path, "WEBP", quality=HERO_Q, method=6)

    base = resize_to(img, BASE_MAX)
    # base, kaynak .webp ise hero'dan farklı isimde; aynıysa dikkat
    if base_path == src:
        base_path = src.with_name(src.stem + "-1200.webp")
    base.save(base_path, "WEBP", quality=BASE_Q, method=6)

    print(f"  ✓ {src.name} → {base_path.name} ({base.width}px, q{BASE_Q}) + {hero_path.name} ({hero.width}px, q{HERO_Q})")
    return base_path, hero_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Fotoğrafları 1200px + 1920px WebP çiftine çevirir")
    ap.add_argument("paths", nargs="+", help="dosya veya klasör")
    ap.add_argument("--del", dest="delete", action="store_true", help="dönüştükten sonra kaynak dosyayı sil")
    ap.add_argument("--force", action="store_true", help="var olan webp'leri yeniden üret")
    args = ap.parse_args()

    files: list[Path] = []
    for p in args.paths:
        path = Path(p)
        if path.is_dir():
            files += sorted(f for f in path.iterdir() if f.suffix.lower() in SRC_EXT and "-hero" not in f.stem)
        elif path.is_file():
            files.append(path)
        else:
            print(f"! bulunamadı: {path}", file=sys.stderr)

    if not files:
        print("İşlenecek dosya yok.", file=sys.stderr)
        return 1

    print(f"{len(files)} dosya işleniyor…")
    ok = 0
    for f in files:
        try:
            convert(f, args.force)
            ok += 1
            if args.delete and f.suffix.lower() != ".webp":
                f.unlink()
                print(f"    – kaynak silindi: {f.name}")
        except Exception as e:  # noqa: BLE001 — tek dosya hatası tüm işi durdurmasın
            print(f"  ✗ {f.name}: {e}", file=sys.stderr)
    print(f"Bitti: {ok}/{len(files)} başarılı.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
