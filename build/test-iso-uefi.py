#!/usr/bin/env python3
"""Boot the Werdens OS live ISO under UEFI/TCG and capture desktop/menu frames."""
from __future__ import annotations

import argparse
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import zlib
from pathlib import Path


def first_existing(paths: list[str]) -> Path:
    for value in paths:
        candidate = Path(value)
        if candidate.is_file():
            return candidate
    raise SystemExit("OVMF-bestand ontbreekt: " + ", ".join(paths))


def command(sock: socket.socket, text: str, delay: float = 1.0) -> None:
    sock.sendall((text + "\n").encode())
    time.sleep(delay)
    try:
        sock.recv(65536)
    except TimeoutError:
        pass


def ppm_to_png(source: Path, destination: Path) -> None:
    data = source.read_bytes()
    position = 0

    def token() -> bytes:
        nonlocal position
        while position < len(data):
            if data[position] in b" \t\r\n":
                position += 1
            elif data[position] == ord("#"):
                end = data.find(b"\n", position)
                position = len(data) if end < 0 else end + 1
            else:
                break
        start = position
        while position < len(data) and data[position] not in b" \t\r\n#":
            position += 1
        return data[start:position]

    magic, width_raw, height_raw, maximum_raw = (token(), token(), token(), token())
    if magic != b"P6":
        raise SystemExit(f"QEMU-screenshot is geen binair PPM-bestand: {source}")
    width, height, maximum = int(width_raw), int(height_raw), int(maximum_raw)
    if maximum != 255:
        raise SystemExit(f"Onverwachte PPM-kleurdiepte: {maximum}")
    if position < len(data) and data[position] == 13 and data[position:position + 2] == b"\r\n":
        position += 2
    elif position < len(data) and data[position] in b" \t\r\n":
        position += 1
    pixels = data[position:]
    if len(pixels) != width * height * 3:
        raise SystemExit(f"PPM-pixellengte klopt niet: {source}")

    def chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    rows = b"".join(b"\x00" + pixels[y * width * 3:(y + 1) * width * 3]
                    for y in range(height))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(rows, 6))
           + chunk(b"IEND", b""))
    destination.write_bytes(png)


def read_ppm_pixels(source: Path) -> tuple[int, int, bytes]:
    data = source.read_bytes()
    position = 0

    def token() -> bytes:
        nonlocal position
        while position < len(data):
            if data[position] in (32, 9, 13, 10):
                position += 1
            elif data[position] == 35:
                end = data.find(bytes([10]), position)
                position = len(data) if end < 0 else end + 1
            else:
                break
        start = position
        while position < len(data) and data[position] not in (32, 9, 13, 10, 35):
            position += 1
        return data[start:position]

    magic, width_raw, height_raw, maximum_raw = (token(), token(), token(), token())
    if magic != b"P6":
        raise SystemExit(f"QEMU-screenshot is geen binair PPM-bestand: {source}")
    width, height, maximum = int(width_raw), int(height_raw), int(maximum_raw)
    if maximum != 255:
        raise SystemExit(f"Onverwachte PPM-kleurdiepte: {maximum}")
    if data[position:position + 2] == bytes([13, 10]):
        position += 2
    elif position < len(data) and data[position] in (32, 9, 13, 10):
        position += 1
    pixels = data[position:]
    if len(pixels) != width * height * 3:
        raise SystemExit(f"PPM-pixellengte klopt niet: {source}")
    return width, height, pixels


def frame_difference_ratio(first: Path, second: Path) -> float:
    width, height, first_pixels = read_ppm_pixels(first)
    other_width, other_height, second_pixels = read_ppm_pixels(second)
    if (width, height) != (other_width, other_height):
        raise ValueError("de twee schermafbeeldingen hebben verschillende afmetingen")
    changed = sum(first_pixels[i:i + 3] != second_pixels[i:i + 3]
                  for i in range(0, len(first_pixels), 3))
    return changed / (width * height)


def connect_monitor(path: Path, process: subprocess.Popen[bytes]) -> socket.socket:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit(f"QEMU stopte voortijdig (exit {process.returncode})")
        try:
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            sock.settimeout(1)
            sock.connect(str(path))
            try:
                sock.recv(4096)
            except TimeoutError:
                pass
            return sock
        except OSError:
            time.sleep(0.25)
    raise SystemExit("QEMU-monitor kwam niet beschikbaar")


def wait_for_live_desktop(process: subprocess.Popen[bytes], seconds: int) -> None:
    deadline = time.monotonic() + seconds
    last_notice = 0
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit(f"QEMU stopte tijdens het opstarten (exit {process.returncode})")
        elapsed = seconds - int(deadline - time.monotonic())
        if elapsed - last_notice >= 60:
            print(f"UEFI-live-desktop starten: {elapsed // 60} minuten", flush=True)
            last_notice = elapsed
        time.sleep(5)


def boot_live_desktop(monitor: socket.socket, process: subprocess.Popen[bytes], seconds: int) -> None:
    # Het opstartmenu start zelf door (zie de time-out in de grub-hook), dus de
    # test drukt hier bewust NIET op Enter: zo bewijst hij dat het echt zonder
    # keuze opstart — precies wat er gevraagd is.
    wait_for_live_desktop(process, seconds)


# Vroeg in het opstarten levert QEMU een 640x480-scherm met de tekst "Guest has
# not initialized the display (yet)". De grafische sessie komt pas op 800x600 of
# groter. Op een vaste wachttijd vertrouwen ging mis toen een VM langzamer was.
READY_MIN_WIDTH = 800
# Een bureaublad heeft veel kleuren; de opstarttekst op een console heeft er
# twee (zwart en wit) en een leeg scherm één. Op alleen de schermbreedte
# vertrouwen ging mis: de framebuffer staat al op 1280x800 voordat de sessie
# begint, waardoor de test een zwart scherm als bureaublad aanzag.
READY_MIN_COLOURS = 24


def display_is_ready(width: int, height: int) -> bool:
    return width >= READY_MIN_WIDTH


def count_colours(pixels: bytes, limit: int = READY_MIN_COLOURS) -> int:
    seen = set()
    for index in range(0, len(pixels) - 2, 3 * 5):
        seen.add(pixels[index:index + 3])
        if len(seen) >= limit:
            break
    return len(seen)


def frame_is_desktop(width: int, height: int, pixels: bytes) -> bool:
    return display_is_ready(width, height) and count_colours(pixels) >= READY_MIN_COLOURS


def wait_for_graphical_display(monitor: socket.socket, out: Path,
                               process: subprocess.Popen[bytes],
                               timeout: int = 900, poll: int = 15) -> None:
    deadline = time.monotonic() + timeout
    probe = out / "display-probe.ppm"
    rounds = 0
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit(
                f"QEMU stopte tijdens het wachten op het bureaublad (exit {process.returncode})"
            )
        rounds += 1
        command(monitor, f"screendump {probe}", 3)
        width, height, pixels = 0, 0, b""
        if probe.is_file():
            try:
                width, height, pixels = read_ppm_pixels(probe)
            except SystemExit:
                width, height, pixels = 0, 0, b""
        if frame_is_desktop(width, height, pixels):
            print(f"Grafisch scherm actief: {width}x{height}", flush=True)
            probe.unlink(missing_ok=True)
            return
        # Bewaar af en toe een tussenstand: mislukt de test, dan is in het
        # artifact te zien waar de VM bleef steken.
        if rounds % 4 == 0:
            snapshot = out / f"wacht-{rounds:02d}.png"
            ppm_to_png(probe, snapshot)
            print(f"nog geen grafisch scherm ({width}x{height}) — {snapshot}", flush=True)
        time.sleep(poll)
    raise SystemExit(f"De grafische omgeving kwam niet op binnen {timeout} seconden")


# QEMU's `sendkey` neemt toetsnamen, geen tekst. Deze tabel vertaalt de tekens
# die in de test voorkomen; letters en cijfers gaan gewoon op hun eigen naam.
KEY_NAMES = {" ": "spc", "/": "slash", "-": "minus", ".": "dot", ",": "comma",
             "_": "shift-minus", "=": "equal", "*": "shift-8",
             "(": "shift-9", ")": "shift-0", "'": "apostrophe"}


def key_sequence(text: str) -> str:
    keys = []
    for character in text:
        if character.isalnum():
            keys.append(character.lower())
        elif character in KEY_NAMES:
            keys.append(KEY_NAMES[character])
        else:
            raise ValueError(f"kan {character!r} niet als toetsaanslag versturen")
    return "-".join(keys)


def send_text(monitor: socket.socket, text: str) -> None:
    command(monitor, "sendkey " + key_sequence(text), 1)


def text_console_probe(monitor: socket.socket, out: Path, user: str = "user") -> None:
    """Log in op een tekstconsole en toon de rechten- en polkit-toestand.

    De grafische sessie in de VM wordt soms geblokkeerd door een vastgelopen
    venster (KWallet), waardoor het startmenu niet opent. Via een tekstconsole
    is wel te zien of de live-gebruiker in groep sudo zit en of `pkexec` zonder
    wachtwoord werkt — precies wat de installer nodig heeft.
    """
    command(monitor, "sendkey ctrl-alt-f3", 3)
    capture(monitor, out, "tty-1-login")
    send_text(monitor, user)
    command(monitor, "sendkey ret", 3)
    command(monitor, "sendkey ret", 6)
    capture(monitor, out, "tty-2-ingelogd")
    for stem, line in (("tty-3-id", "id"),
                       ("tty-4-polkit", "pkexec true"),
                       ("tty-5-onderdeel", "systemctl is-active werdens-live-rechten"),
                       ("tty-6-vergrendeling", "cat /etc/xdg/kscreenlockerrc"),
                       ("tty-7-greeter-uit", "ls /usr/lib/x86_64-linux-gnu/libexec/kscreenlocker_greet.uit")):
        send_text(monitor, line)
        command(monitor, "sendkey ret", 4)
        capture(monitor, out, stem)


def capture(monitor: socket.socket, out: Path, stem: str) -> Path:
    """Schermafbeelding maken en als PNG bewaren; geeft het PPM-pad terug.

    Het PPM blijft staan zodat er nog mee gerekend kan worden; de aanroeper
    ruimt het op.
    """
    ppm = out / f"{stem}.ppm"
    command(monitor, f"screendump {ppm}", 3)
    if not ppm.is_file() or ppm.stat().st_size < 100_000:
        raise SystemExit(f"QEMU leverde geen bruikbare schermafbeelding voor {stem}")
    png = out / f"{stem}.png"
    ppm_to_png(ppm, png)
    print(f"schermafbeelding: {png}", flush=True)
    return ppm


def ovmf_bestanden() -> tuple[str, str]:
    """De UEFI-firmware die op deze machine staat (code en variabelen)."""
    return (
        first_existing([
            "/usr/share/OVMF/OVMF_CODE_4M.fd",
            "/usr/share/OVMF/OVMF_CODE.fd",
        ]),
        first_existing([
            "/usr/share/OVMF/OVMF_VARS_4M.fd",
            "/usr/share/OVMF/OVMF_VARS.fd",
        ]),
    )


def qemu_opdracht(iso: Path, monitor_path: Path, vars_copy: Path,
                  naam: str = "Werdens-OS") -> list[str]:
    """De QEMU-regel waarmee de ISO als UEFI-VM opstart.

    Staat hier zodat de test én de video-opname dezelfde machine opstarten; twee
    losse regels lopen vroeg of laat uit elkaar en dan test je iets anders dan je
    filmt.
    """
    qemu = shutil.which("qemu-system-x86_64")
    if not qemu:
        raise SystemExit("qemu-system-x86_64 ontbreekt")
    code, _ = ovmf_bestanden()
    return [
        qemu,
        "-machine", "q35",
        "-accel", "tcg,thread=multi",
        # Geen `-cpu max` kaal: onder emulatie biedt die AVX-instructies die Mesa's
        # software-renderer (llvmpipe) laten crashen — 'llvmpipe segfault ... likely
        # on CPU 3' in het opstartlog, waarna de sessie omvalt en het scherm zwart
        # blijft. Alleen AVX eraf dus; een kaal `Nehalem` bleek te karig, want dan
        # komt de machine niet eens tot de grafische sessie.
        "-cpu", "max,-avx,-avx2",
        "-smp", "4",
        "-m", "4096",
        "-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={code}",
        "-drive", f"if=pflash,format=raw,unit=1,file={vars_copy}",
        "-cdrom", str(iso),
        "-boot", "order=d",
        "-display", "none",
        # virtio-vga in plaats van de standaardkaart: met de standaard VGA
        # bevriest het beeld in deze VM's soms op een vroege frame (het
        # opstartmenu blijft staan terwijl de sessie al loopt), en dan liegen
        # zowel de schermafbeeldingen als de controle erop.
        "-device", "virtio-vga",
        "-netdev", "user,id=net0",
        "-device", "e1000,netdev=net0",
        "-monitor", f"unix:{monitor_path},server,nowait",
        "-no-reboot",
        "-name", naam,
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("iso", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--wait-seconds", type=int, default=420)
    args = parser.parse_args()

    iso = args.iso.resolve()
    out = args.output_dir.resolve()
    if not iso.is_file() or iso.stat().st_size < 100_000_000:
        raise SystemExit(f"ISO ontbreekt of is verdacht klein: {iso}")
    _, vars_template = ovmf_bestanden()
    out.mkdir(parents=True, exist_ok=True)
    log = out / "qemu-uefi.log"
    with tempfile.TemporaryDirectory(prefix="werdens-uefi-") as temp:
        tempdir = Path(temp)
        vars_copy = tempdir / "OVMF_VARS.fd"
        shutil.copyfile(vars_template, vars_copy)
        monitor_path = tempdir / "monitor.sock"
        with log.open("wb") as logfile:
            proc = subprocess.Popen(
                qemu_opdracht(iso, monitor_path, vars_copy, "Werdens-OS-UEFI-smoke-test"),
                stdout=logfile, stderr=subprocess.STDOUT,
            )
            try:
                monitor = connect_monitor(monitor_path, proc)
                boot_live_desktop(monitor, proc, args.wait_seconds)
                try:
                    wait_for_graphical_display(monitor, out, proc, timeout=420)
                except SystemExit as failure:
                    # Bleef het menu toch staan, dan alsnog op Enter drukken. Dat
                    # wordt wel gemeld, want dan startte het niet vanzelf — en dat
                    # is juist wat er gevraagd is.
                    print(f"Zonder keuze geen bureaublad ({failure}); nu met Enter", flush=True)
                    for _ in range(4):
                        command(monitor, "sendkey ret", 1)
                        time.sleep(15)
                    wait_for_graphical_display(monitor, out, proc, timeout=420)
                # Een crashvenster van plasmashell kan het startmenu blokkeren.
                command(monitor, "sendkey esc", 1)
                command(monitor, "sendkey esc", 1)
                desktop_ppm = capture(monitor, out, "werdens-os-desktop")

                # Precies doen wat een gebruiker doet: de installer starten. Werkt de
                # polkit-vrijstelling, dan komt Calamares op. Vraagt polkit om een
                # wachtwoord, dan blijft er een wachtwoordvenster staan — en dat is
                # nou juist het probleem dat gemeld werd.
                command(monitor, "sendkey alt-f1", 5)
                send_text(monitor, "installeren")
                time.sleep(3)
                command(monitor, "sendkey ret", 2)
                time.sleep(25)
                installer_ppm = capture(monitor, out, "werdens-os-installer")
                try:
                    changed = frame_difference_ratio(desktop_ppm, installer_ppm)
                except ValueError as comparison:
                    print(f"Vergelijking overgeslagen: {comparison}")
                else:
                    print(f"Het scherm na het starten van de installer verschilt {changed:.1%}")
                command(monitor, "sendkey esc", 2)

                # En de rechtenkant hard controleren, buiten de grafische sessie om.
                text_console_probe(monitor, out)

                # Terug naar de grafische sessie: vergrendelt hij nog?
                command(monitor, "sendkey ctrl-alt-f1", 5)
                command(monitor, "sendkey ctrl-alt-l", 3)
                time.sleep(8)
                lock_ppm = capture(monitor, out, "werdens-os-lock")
                try:
                    locked = frame_difference_ratio(installer_ppm, lock_ppm)
                except ValueError as comparison:
                    print(f"Vergrendelingsvergelijking overgeslagen: {comparison}")
                else:
                    print(f"Na Ctrl+Alt+L verschilt het scherm {locked:.1%}")

                for leftover in out.glob("*.ppm"):
                    leftover.unlink(missing_ok=True)
                monitor.close()
                print(f"UEFI-screenshots staan in {out}")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=5)


if __name__ == "__main__":
    main()
