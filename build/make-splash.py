#!/usr/bin/env python3
"""Maakt de opstartschermen (splash) voor Werdens OS.

live-build pakt `config/bootloaders/syslinux_common/splash.png` (640x480, BIOS)
en `config/bootloaders/grub-pc/splash.png` (800x600, EFI) en gebruikt die in
plaats van de standaard Debian-splash met het Debian-logo en de tekst
"Debian GNU/Linux 13 (trixie)". Zonder deze bestanden blijft dat staan.

    python3 make-splash.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).resolve().parent
UIT = HIER / "config" / "bootloaders"

ACHTERGROND = (17, 21, 28)
ACCENT = (94, 158, 214)
WIT = (245, 247, 250)
GRIJS = (150, 160, 175)

FONTPADEN = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def font(grootte):
    for pad in FONTPADEN:
        if Path(pad).exists():
            return ImageFont.truetype(pad, grootte)
    return ImageFont.load_default()


def maak(breedte, hoogte, titel_grootte, pad):
    img = Image.new("RGB", (breedte, hoogte), ACHTERGROND)
    d = ImageDraw.Draw(img)

    # Accentbalk links, zodat het niet kaal oogt.
    d.rectangle([0, 0, max(6, breedte // 90), hoogte], fill=ACCENT)

    f_klein = font(int(hoogte * 0.045))
    f_titel = font(titel_grootte)
    f_sub = font(int(hoogte * 0.050))

    regels = [
        ("WERDENS MEDIA", f_klein, GRIJS, int(hoogte * 0.055)),
        ("Werdens OS", f_titel, WIT, int(hoogte * 0.045)),
        ("Debian 13 · KDE Plasma", f_sub, ACCENT, int(hoogte * 0.050)),
    ]

    # Alles in één gemeten blok, zodat de regels niet in elkaar schuiven.
    maten = []
    for tekst, f, _, ruimte in regels:
        kader = d.textbbox((0, 0), tekst, font=f)
        maten.append((kader[3] - kader[1], ruimte))

    # Niet verticaal centreren: live-build tekent het menu vanaf ongeveer de
    # helft van het scherm (stdmenu.cfg: vshift 12, rows 10). Zet het blok in de
    # bovenste 40%, anders schuift het door de menu-items heen.
    blokhoogte = sum(h + r for h, r in maten) - maten[-1][1]
    y = int(hoogte * 0.08)

    for (tekst, f, kleur, _), (h, ruimte) in zip(regels, maten):
        kader = d.textbbox((0, 0), tekst, font=f)
        x = (breedte - (kader[2] - kader[0])) // 2 - kader[0]
        d.text((x, y - kader[1]), tekst, font=f, fill=kleur)
        y += h + ruimte

    pad.parent.mkdir(parents=True, exist_ok=True)
    img.save(pad)
    print(f"{pad.relative_to(HIER)}  {breedte}x{hoogte}")


if __name__ == "__main__":
    maak(640, 480, int(480 * 0.115), UIT / "syslinux_common" / "splash.png")
    maak(800, 600, int(600 * 0.115), UIT / "grub-pc" / "splash.png")
