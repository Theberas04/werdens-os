#!/usr/bin/env python3
"""Werdens OS — neem het opstarten op als filmpje.

    python3 maak-video.py <iso> <uit-map> [--minuten 20] [--interval 3]

Start de ISO in dezelfde UEFI-VM als de test, maakt elke `interval` seconden een
schermafbeelding en zet die met ffmpeg om in een mp4. Zodra het bureaublad in
beeld is, wordt het startmenu geopend, zodat het filmpje ook het uiterlijk laat
zien in plaats van alleen een opstartscherm.

Waarom schermafbeeldingen en geen schermopname: QEMU op een runner zonder
grafische omgeving kan niet opnemen, maar het kan wél losse beelden wegschrijven.
Met een vast tempo wordt dat een filmpje.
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

# De QEMU-regel staat in de test; die wordt hier hergebruikt zodat het filmpje
# dezelfde machine laat zien als de test test.
_spec = importlib.util.spec_from_file_location("werdens_uefi", HERE / "test-iso-uefi.py")
uefi = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(uefi)


def neem_op(iso: Path, out: Path, minuten: float, interval: float) -> int:
    """Neem het opstarten op; geeft het aantal beelden terug."""
    beelden = out / "beelden"
    beelden.mkdir(parents=True, exist_ok=True)
    _, vars_template = uefi.ovmf_bestanden()

    with tempfile.TemporaryDirectory(prefix="werdens-video-") as tijdelijk:
        tijdelijk_pad = Path(tijdelijk)
        vars_kopie = tijdelijk_pad / "OVMF_VARS.fd"
        shutil.copyfile(vars_template, vars_kopie)
        monitor_pad = tijdelijk_pad / "monitor.sock"
        log = out / "qemu-video.log"

        with log.open("wb") as logbestand:
            proces = subprocess.Popen(
                uefi.qemu_opdracht(iso, monitor_pad, vars_kopie, "Werdens-OS-video"),
                stdout=logbestand, stderr=subprocess.STDOUT,
            )
            nummer = 0
            menu_geopend = False
            bureaublad_op: float | None = None
            gezien_sinds: float | None = None
            begin = time.monotonic()
            try:
                monitor = uefi.connect_monitor(monitor_pad, proces)
                einde = begin + minuten * 60
                while time.monotonic() < einde:
                    nummer += 1
                    beeld = beelden / f"beeld-{nummer:05d}.ppm"
                    uefi.command(monitor, f"screendump {beeld}", 2)
                    if beeld.is_file():
                        verstreken = time.monotonic() - begin
                        # Pas na een paar minuten naar het bureaublad kijken: het
                        # opstartscherm van GRUB is kleurrijk genoeg om voor een
                        # bureaublad door te gaan, en een toetsaanslag tijdens de
                        # aftelling laat GRUB juist oneindig wachten. Dat is precies
                        # hoe de eerste opname twintig minuten in het menu bleef.
                        if bureaublad_op is None and verstreken > 240:
                            try:
                                breedte, hoogte, pixels = uefi.read_ppm_pixels(beeld)
                            except SystemExit:
                                breedte, hoogte, pixels = 0, 0, b""
                            if uefi.frame_is_desktop(breedte, hoogte, pixels):
                                if gezien_sinds is None:
                                    gezien_sinds = time.monotonic()
                                elif time.monotonic() - gezien_sinds > 2 * interval:
                                    bureaublad_op = time.monotonic()
                                    print(f"bureaublad in beeld bij beeld {nummer}", flush=True)
                                    uefi.command(monitor, "sendkey esc", 1)
                            else:
                                gezien_sinds = None
                        elif (bureaublad_op is not None and not menu_geopend
                              and time.monotonic() - bureaublad_op > 20):
                            # Even wachten zodat het bureaublad zelf ook in het
                            # filmpje staat, en dan het startmenu openen.
                            uefi.command(monitor, "sendkey alt-f1", 1)
                            menu_geopend = True
                            print(f"startmenu geopend bij beeld {nummer}", flush=True)
                    time.sleep(interval)
            finally:
                proces.terminate()
                try:
                    proces.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proces.kill()
    return nummer


def maak_filmpje(out: Path, aantal_beelden: int, tempo: float) -> Path:
    if aantal_beelden == 0:
        raise SystemExit("geen beelden opgenomen — is QEMU wel gestart?")
    video = out / "werdens-os.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(tempo),
            "-i", str(out / "beelden" / "beeld-%05d.ppm"),
            "-vf", "scale=1280:-2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "28",
            "-movflags", "+faststart",
            str(video),
        ],
        check=True,
    )
    # De losse beelden zijn samen ruim een gigabyte; na het filmpje zijn ze klaar.
    for beeld in (out / "beelden").glob("*.ppm"):
        beeld.unlink()
    return video


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("iso", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--minuten", type=float, default=20)
    parser.add_argument("--interval", type=float, default=3)
    parser.add_argument("--tempo", type=float, default=8,
                        help="beelden per seconde in het filmpje")
    args = parser.parse_args()

    iso = args.iso.resolve()
    if not iso.is_file() or iso.stat().st_size < 100_000_000:
        raise SystemExit(f"ISO ontbreekt of is verdacht klein: {iso}")
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    aantal = neem_op(iso, out, args.minuten, args.interval)
    print(f"{aantal} beelden opgenomen", flush=True)
    video = maak_filmpje(out, aantal, args.tempo)
    print(f"filmpje: {video} ({video.stat().st_size} bytes)", flush=True)


if __name__ == "__main__":
    main()
