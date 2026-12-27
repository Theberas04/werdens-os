#!/usr/bin/env python3
"""Werdens OS — schermafbeeldingen van het bureaublad en de programma's.

    python3 maak-fotos.py <iso> <uit-map> [--gebruiker user]

Start de ISO in dezelfde UEFI-VM als de test, meldt zich aan zoals een gebruiker
dat doet en opent de programma's één voor één. Van elk moment wordt een
schermafbeelding bewaard.

Waarom aanmelden en niet vooraf inloggen: de live-gebruiker hoort zonder
wachtwoord aan te melden, maar tot die configuratie klopt is er een aanmeldscherm.
Door hetzelfde te doen als een gebruiker werkt dit script in beide gevallen, en
laat het bovendien zien of het aanmelden lukt.
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

_spec = importlib.util.spec_from_file_location("werdens_uefi", HERE / "test-iso-uefi.py")
uefi = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(uefi)

# Wat er in het startmenu getypt wordt, en hoe het beeld heet.
PROGRAMMAS = (
    ("dolphin", "verkenner"),
    ("kantoor", "werdens-kantoor"),
    ("tekst", "werdens-tekst"),
    ("reken", "werdens-reken"),
    ("presentatie", "werdens-presentatie"),
    ("pdf", "werdens-pdf"),
    ("instellingen", "instellingen"),
    ("kate", "kate"),
)


def bewaar(monitor, uit: Path, naam: str) -> None:
    """Schermafbeelding maken en als PNG bewaren."""
    ppm = uit / f"{naam}.ppm"
    uefi.command(monitor, f"screendump {ppm}", 2)
    if not ppm.is_file() or ppm.stat().st_size < 100_000:
        print(f"geen beeld voor {naam}", flush=True)
        return
    png = uit / f"{naam}.png"
    uefi.ppm_to_png(ppm, png)
    ppm.unlink(missing_ok=True)
    print(f"bewaard: {png.name} ({png.stat().st_size} bytes)", flush=True)


def wacht_op_bureaublad(monitor, uit: Path, proces, minuten: float = 9.0) -> bool:
    """Wachten tot er iets grafisch staat (aanmeldscherm of bureaublad)."""
    begin = time.monotonic()
    probe = uit / "probe.ppm"
    while time.monotonic() - begin < minuten * 60:
        if proces.poll() is not None:
            raise SystemExit(f"QEMU stopte (exit {proces.returncode})")
        uefi.command(monitor, f"screendump {probe}", 2)
        if probe.is_file():
            try:
                breedte, hoogte, pixels = uefi.read_ppm_pixels(probe)
            except SystemExit:
                breedte, hoogte, pixels = 0, 0, b""
            # Niet meteen: het opstartscherm van GRUB is ook kleurrijk.
            if time.monotonic() - begin > 180 and uefi.frame_is_desktop(breedte, hoogte, pixels):
                probe.unlink(missing_ok=True)
                return True
        time.sleep(6)
    probe.unlink(missing_ok=True)
    return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("iso", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--gebruiker", default="user")
    args = parser.parse_args()

    iso = args.iso.resolve()
    if not iso.is_file() or iso.stat().st_size < 100_000_000:
        raise SystemExit(f"ISO ontbreekt of is verdacht klein: {iso}")
    uit = args.output_dir.resolve()
    uit.mkdir(parents=True, exist_ok=True)

    _, vars_template = uefi.ovmf_bestanden()
    with tempfile.TemporaryDirectory(prefix="werdens-fotos-") as tijdelijk:
        tijdelijk_pad = Path(tijdelijk)
        vars_kopie = tijdelijk_pad / "OVMF_VARS.fd"
        shutil.copyfile(vars_template, vars_kopie)
        monitor_pad = tijdelijk_pad / "monitor.sock"
        log = uit / "qemu-fotos.log"
        with log.open("wb") as logbestand:
            proces = subprocess.Popen(
                uefi.qemu_opdracht(iso, monitor_pad, vars_kopie, "Werdens-OS-fotos"),
                stdout=logbestand, stderr=subprocess.STDOUT,
            )
            try:
                monitor = uefi.connect_monitor(monitor_pad, proces)
                if not wacht_op_bureaublad(monitor, uit, proces):
                    raise SystemExit("geen grafisch scherm binnen de tijd")
                bewaar(monitor, uit, "01-aanmeldscherm")

                # Aanmelden zoals een gebruiker: naam intypen, dan twee keer Enter
                # (het wachtwoord van de live-gebruiker hoort leeg te zijn).
                uefi.send_text(monitor, args.gebruiker)
                uefi.command(monitor, "sendkey ret", 3)
                uefi.command(monitor, "sendkey ret", 5)
                time.sleep(50)
                bewaar(monitor, uit, "02-na-aanmelden")

                bewaar(monitor, uit, "03-bureaublad")

                uefi.command(monitor, "sendkey alt-f1", 4)
                bewaar(monitor, uit, "04-startmenu")
                uefi.command(monitor, "sendkey esc", 2)

                for nummer, (zoekterm, naam) in enumerate(PROGRAMMAS, start=5):
                    uefi.command(monitor, "sendkey alt-f1", 4)
                    uefi.send_text(monitor, zoekterm)
                    time.sleep(4)
                    uefi.command(monitor, "sendkey ret", 2)
                    time.sleep(25)
                    bewaar(monitor, uit, f"{nummer:02d}-{naam}")
                    uefi.command(monitor, "sendkey esc", 2)
                    uefi.command(monitor, "sendkey alt-f4", 3)
            finally:
                proces.terminate()
                try:
                    proces.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proces.kill()

    print("klaar", flush=True)


if __name__ == "__main__":
    main()
