#!/usr/bin/env python3
"""Controle: de uitgedunde opzet blijft zoals afgesproken.

Twee dingen worden hier bewaakt:

1. Wat er wél in zit: zram (wisselruimte in het geheugen).
2. Wat er níet in zit: een meegeleverd e-mailprogramma en een mediaspeler. Die
   zijn er met opzet uit gelaten — het is de bedoeling dat Werdens OS zelf die
   taken invult, niet dat er een tweede programma naast staat.

En de grens die niet overschreden mag worden: het uitdunnen haalt handleidingen
en vertalingen weg, maar laat de copyright- en licentiebestanden staan. Die horen
bij de software en zijn de naamsvermelding waar de licenties om vragen.
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
PAKKETTEN = HERE / "config" / "package-lists" / "werdenos.list.chroot"
UITDUNNEN = HERE / "config" / "hooks" / "normal" / "0350-werdens-uitdunnen.hook.chroot"
ZRAM = HERE / "config" / "includes.chroot" / "etc" / "default" / "zramswap"


def pakketten() -> list[str]:
    regels = []
    for regel in PAKKETTEN.read_text(encoding="utf-8").splitlines():
        regel = regel.strip()
        if regel and not regel.startswith("#"):
            regels.append(regel)
    return regels


def main() -> None:
    lijst = pakketten()
    for verboden in ("thunderbird", "vlc"):
        if verboden in lijst:
            raise SystemExit(
                f"{PAKKETTEN.name}: {verboden} staat er nog in — e-mail en de "
                "mediaspeler horen niet meegeleverd te worden"
            )

    if "zram-tools" not in lijst:
        raise SystemExit(f"{PAKKETTEN.name}: zram-tools ontbreekt")

    if not UITDUNNEN.is_file():
        raise SystemExit(f"{UITDUNNEN.name}: de uitdun-hook ontbreekt")
    hook = UITDUNNEN.read_text(encoding="utf-8")
    for needle in ("/usr/share/man", "/usr/share/locale", "zramswap.service"):
        if needle not in hook:
            raise SystemExit(f"{UITDUNNEN.name}: {needle!r} ontbreekt")

    # De grens: nooit de copyright-bestanden mee weghalen. Die zijn de
    # naamsvermelding die de licenties van derden vragen. Elke regel die iets met
    # /usr/share/doc doet, moet dus bij name om een veranderlogboek of
    # nieuwsbericht vragen — niet om de map zelf.
    for regel in hook.splitlines():
        if "/usr/share/doc" in regel and not any(
            woord in regel for woord in ("changelog", "NEWS")
        ):
            raise SystemExit(
                f"{UITDUNNEN.name}: deze regel raakt /usr/share/doc zonder een "
                f"veranderlogboek of nieuwsbericht te noemen: {regel.strip()!r} — "
                "dan verdwijnen de licentie- en copyrightbestanden en dat mag niet"
            )

    if not ZRAM.is_file():
        raise SystemExit(f"{ZRAM.name}: de zram-instellingen ontbreken")
    instellingen = ZRAM.read_text(encoding="utf-8")
    for needle in ("ALGO=zstd", "PERCENT=50"):
        if needle not in instellingen:
            raise SystemExit(f"{ZRAM.name}: {needle!r} ontbreekt")

    print("Uitgedunde opzet: zram aanwezig, geen meegeleverde mail of speler, "
          "licentiebestanden blijven staan.")


if __name__ == "__main__":
    main()
