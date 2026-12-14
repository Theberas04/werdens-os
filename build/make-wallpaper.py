#!/usr/bin/env python3
"""Werdens OS — genereer de bureaubladachtergrond.

    python3 make-wallpaper.py            # 1920x1080
    python3 make-wallpaper.py 3840 2160  # 4K

Schrijft config/includes.chroot/usr/share/werdens-os/wallpaper.png, dat de
branding-hook naar /usr/share/wallpapers/WerdensOS/ kopieert.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "config" / "includes.chroot" / "usr" / "share" / "werdens-os" / "wallpaper.png"
FONT = Path("/home/hermes/werdens-media-encoder/ui/fonts/ibm-plex-sans-bold.ttf")
GRADIENT = ("#41DBE9", "#2E6BFF", "#3B3BF5")


def gradient(width: int, height: int) -> Image.Image:
    stops = np.array([0.0, 0.55, 1.0])
    colours = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in GRADIENT], dtype=float)
    # Diagonaal van linksboven naar rechtsonder.
    x = np.linspace(0.0, 1.0, width)[None, :]
    y = np.linspace(0.0, 1.0, height)[:, None]
    t = (x + y) / 2.0
    pixels = np.stack([np.interp(t, stops, colours[:, ch]) for ch in range(3)], axis=-1)
    alpha = np.full((height, width, 1), 255.0)
    return Image.fromarray(np.concatenate([pixels, alpha], axis=-1).astype(np.uint8), mode="RGBA")


def beeldmerk(pad: Path) -> list[list[tuple[float, float]]]:
    """Leest de polygonen uit het beeldmerk-SVG.

    Het merk bestaat uit vier <polygon>-elementen met een points-lijst. Dat is
    eenvoudig genoeg om zelf te ontleden — een SVG-rasterizer is hier niet nodig
    en die is op deze machine ook niet aanwezig.
    """
    import re

    tekst = pad.read_text()
    vormen = []
    for punten in re.findall(r'points="([^"]+)"', tekst):
        paar = []
        for deel in punten.split():
            x, y = deel.split(",")
            paar.append((float(x), float(y)))
        if len(paar) >= 3:
            vormen.append(paar)
    return vormen


def teken_merk(draw: ImageDraw.ImageDraw, vormen, x: float, y: float, grootte: float,
               kleur=(255, 255, 255, 235)) -> None:
    """Tekent het beeldmerk geschaald naar `grootte`, met de linkerbovenhoek op (x, y)."""
    for vorm in vormen:
        draw.polygon([(x + px * grootte / 512.0, y + py * grootte / 512.0)
                      for px, py in vorm], fill=kleur)


def main() -> None:
    width = int(sys.argv[1]) if len(sys.argv) > 1 else 1920
    height = int(sys.argv[2]) if len(sys.argv) > 2 else 1080

    image = gradient(width, height).convert("RGBA")
    draw = ImageDraw.Draw(image, "RGBA")

    # Het eigen beeldmerk, boven de naam. Werdens Media's mark, niet het
    # app-pictogram: dit is de huisstijl van het systeem zelf.
    merk_pad = Path("/home/hermes/werdens-kantoor/docs/brand/werdensmedia-mark.svg")
    vormen = beeldmerk(merk_pad) if merk_pad.exists() else []
    if not vormen:
        print(f"let op: {merk_pad} niet gevonden of zonder polygonen — achtergrond zonder merk")

    if FONT.exists():
        title = "Werdens OS"
        sub = "Werdens Media"
        title_size = height // 9
        sub_size = max(18, title_size // 3)
        title_font = ImageFont.truetype(str(FONT), title_size)
        sub_font = ImageFont.truetype(str(FONT), sub_size)

        tl, tt, tr, tb = title_font.getbbox(title)
        sl, st, sr, sb = sub_font.getbbox(sub)
        title_h, sub_h = tb - tt, sb - st

        merk_grootte = height // 4.5
        gap = title_size // 2
        gap_merk = title_size // 2.2
        blok_h = (merk_grootte if vormen else 0) + (gap_merk if vormen else 0) + title_h + gap + sub_h
        top_y = (height - blok_h) / 2

        if vormen:
            teken_merk(draw, vormen, (width - merk_grootte) / 2, top_y, merk_grootte)
            top_y += merk_grootte + gap_merk

        draw.text(((width - (tr - tl)) / 2 - tl, top_y - tt), title, font=title_font,
                  fill=(255, 255, 255, 240))
        draw.text(
            ((width - (sr - sl)) / 2 - sl, top_y + title_h + gap - st),
            sub,
            font=sub_font,
            fill=(255, 255, 255, 175),
        )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(OUT, "PNG")
    print(f"achtergrond: {OUT.relative_to(HERE)} ({width}x{height})")

    # Dezelfde achtergrond achter het opstartmenu van het geïnstalleerde systeem.
    # /etc/default/grub verwijst naar dit bestand via GRUB_BACKGROUND.
    grub_achtergrond = (HERE / "config" / "includes.chroot" / "boot" / "grub"
                        / "werdens-achtergrond.png")
    grub_achtergrond.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(grub_achtergrond, "PNG")
    print(f"achtergrond (grub): {grub_achtergrond.relative_to(HERE)}")

    # Het beeldmerk als losse PNG: het opstartscherm (Plymouth), de avatar op het
    # inlogscherm en het Calamares-merk gebruiken alle drie hetzelfde plaatje.
    if vormen:
        canvas = 512
        merk = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
        teken_merk(ImageDraw.Draw(merk, "RGBA"), vormen, 0, 0, canvas,
                   kleur=(255, 255, 255, 255))
        for doel in (
            HERE / "config" / "includes.chroot" / "usr" / "share" / "plymouth"
                 / "themes" / "werdens" / "logo.png",
            HERE / "config" / "includes.chroot" / "usr" / "share" / "werdens-os" / "mark.png",
            HERE / "config" / "includes.chroot" / "etc" / "skel" / ".face.icon",
        ):
            doel.parent.mkdir(parents=True, exist_ok=True)
            merk.save(doel, "PNG")
            print(f"beeldmerk: {doel.relative_to(HERE)}")

        # Hetzelfde merk als SVG. Plasma-icoonthemabestanden zijn SVG, dus dit is
        # de vorm die het menu-icoon en de overige systeemiconen gebruiken.
        #
        # Het bronmerk bestaat uit <polygon>-elementen in een ruimte van 512 bij
        # 512, dus dat blijft hier één op één staan.
        sporen = []
        for vorm in vormen:
            punten = " ".join(f"{px:.2f},{py:.2f}" for px, py in vorm)
            sporen.append(f'<polygon points="{punten}"/>')
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" '
            'width="512" height="512" fill="#2e6bff">\n  '
            + "\n  ".join(sporen)
            + "\n</svg>\n"
        )
        for doel in (
            HERE / "config" / "includes.chroot" / "usr" / "share" / "werdens-os" / "mark.svg",
            # Het menu-icoon: de widget zoekt de naam "werdens" op, dus het
            # bestand moet zo heten en in places staan.
            HERE / "config" / "includes.chroot" / "usr" / "share" / "icons" / "werdens"
                 / "scalable" / "places" / "werdens.svg",
            HERE / "config" / "includes.chroot" / "usr" / "share" / "icons" / "werdens"
                 / "scalable" / "places" / "werdens-os.svg",
            # Voor de widgets die de standaardnaam gebruiken in plaats van "werdens".
            HERE / "config" / "includes.chroot" / "usr" / "share" / "icons" / "werdens"
                 / "scalable" / "places" / "start-here-kde.svg",
            HERE / "config" / "includes.chroot" / "usr" / "share" / "icons" / "werdens"
                 / "scalable" / "apps" / "werdens-os.svg",
        ):
            doel.parent.mkdir(parents=True, exist_ok=True)
            doel.write_text(svg, encoding="utf-8")
            print(f"beeldmerk (svg): {doel.relative_to(HERE)}")
    else:
        print("beeldmerk overgeslagen: geen polygonen gevonden")

    # Calamares' merk gebruikt hetzelfde beeldmerk als de hub.
    logo_src = Path("/home/hermes/werdens-kantoor/assets/app-icon/werdenskantoor-1024.png")
    logo_out = HERE / "config" / "includes.chroot" / "etc" / "calamares" / "branding" / "werdens" / "werdens-os-logo.png"
    if logo_src.exists():
        Image.open(logo_src).convert("RGBA").resize((512, 512), Image.LANCZOS).save(logo_out, "PNG")
        print(f"calamares-logo: {logo_out.relative_to(HERE)}")
    else:
        print(f"calamares-logo overgeslagen: {logo_src} bestaat niet (bouw eerst de hub)")


if __name__ == "__main__":
    main()
