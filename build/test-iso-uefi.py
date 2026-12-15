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


def boot_live_desktop(monitor: socket.socket, process: subprocess.Popen[bytes], seconds: int,
                      boot_menu_delay: int = 12) -> None:
    # GRUB waits at the default Werdens OS entry; explicitly start it before the boot wait.
    time.sleep(boot_menu_delay)
    command(monitor, "sendkey ret", 2)
    wait_for_live_desktop(process, seconds)


# Vroeg in het opstarten levert QEMU een 640x480-scherm met de tekst "Guest has
# not initialized the display (yet)". De grafische sessie komt pas op 800x600 of
# groter. Op een vaste wachttijd vertrouwen ging mis toen een VM langzamer was.
READY_MIN_WIDTH = 800


def display_is_ready(width: int, height: int) -> bool:
    return width >= READY_MIN_WIDTH


def wait_for_graphical_display(monitor: socket.socket, out: Path,
                               process: subprocess.Popen[bytes],
                               timeout: int = 600, poll: int = 15) -> None:
    deadline = time.monotonic() + timeout
    probe = out / "display-probe.ppm"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit(
                f"QEMU stopte tijdens het wachten op het bureaublad (exit {process.returncode})"
            )
        command(monitor, f"screendump {probe}", 3)
        width, height = 0, 0
        if probe.is_file():
            try:
                width, height, _ = read_ppm_pixels(probe)
            except SystemExit:
                width, height = 0, 0
        if display_is_ready(width, height):
            print(f"Grafisch scherm actief: {width}x{height}", flush=True)
            probe.unlink(missing_ok=True)
            return
        time.sleep(poll)
    raise SystemExit(f"De grafische omgeving kwam niet op binnen {timeout} seconden")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("iso", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--wait-seconds", type=int, default=720)
    args = parser.parse_args()

    iso = args.iso.resolve()
    out = args.output_dir.resolve()
    if not iso.is_file() or iso.stat().st_size < 100_000_000:
        raise SystemExit(f"ISO ontbreekt of is verdacht klein: {iso}")
    qemu = shutil.which("qemu-system-x86_64")
    if not qemu:
        raise SystemExit("qemu-system-x86_64 ontbreekt")
    code = first_existing([
        "/usr/share/OVMF/OVMF_CODE_4M.fd",
        "/usr/share/OVMF/OVMF_CODE.fd",
    ])
    vars_template = first_existing([
        "/usr/share/OVMF/OVMF_VARS_4M.fd",
        "/usr/share/OVMF/OVMF_VARS.fd",
    ])
    out.mkdir(parents=True, exist_ok=True)
    log = out / "qemu-uefi.log"
    with tempfile.TemporaryDirectory(prefix="werdens-uefi-") as temp:
        tempdir = Path(temp)
        vars_copy = tempdir / "OVMF_VARS.fd"
        shutil.copyfile(vars_template, vars_copy)
        monitor_path = tempdir / "monitor.sock"
        with log.open("wb") as logfile:
            proc = subprocess.Popen([
                qemu,
                "-machine", "q35",
                "-accel", "tcg,thread=multi",
                "-cpu", "max",
                "-smp", "4",
                "-m", "4096",
                "-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={code}",
                "-drive", f"if=pflash,format=raw,unit=1,file={vars_copy}",
                "-cdrom", str(iso),
                "-boot", "order=d",
                "-display", "none",
                "-vga", "std",
                "-netdev", "user,id=net0",
                "-device", "e1000,netdev=net0",
                "-monitor", f"unix:{monitor_path},server,nowait",
                "-no-reboot",
                "-name", "Werdens-OS-UEFI-smoke-test",
            ], stdout=logfile, stderr=subprocess.STDOUT)
            try:
                monitor = connect_monitor(monitor_path, proc)
                boot_live_desktop(monitor, proc, args.wait_seconds)
                wait_for_graphical_display(monitor, out, proc)
                command(monitor, "sendkey shift", 2)
                command(monitor, "sendkey shift", 2)
                desktop_ppm = out / "werdens-os-desktop.ppm"
                command(monitor, f"screendump {desktop_ppm}", 3)
                if not desktop_ppm.is_file() or desktop_ppm.stat().st_size < 100_000:
                    raise SystemExit("QEMU leverde geen bruikbare desktopscreenshot")
                desktop = out / "werdens-os-desktop.png"
                ppm_to_png(desktop_ppm, desktop)
                command(monitor, "sendkey alt-f1", 4)
                menu_ppm = out / "werdens-os-startmenu.ppm"
                command(monitor, f"screendump {menu_ppm}", 3)
                if not menu_ppm.is_file() or menu_ppm.stat().st_size < 100_000:
                    raise SystemExit("QEMU leverde geen bruikbare startmenuscreenshot")
                # Alleen ter informatie: het startmenu met toetsaanslagen openen is
                # niet betrouwbaar genoeg om de hele bouw op te laten vallen.
                try:
                    change_ratio = frame_difference_ratio(desktop_ppm, menu_ppm)
                except ValueError as comparison:
                    print(f"Startmenuvergelijking overgeslagen: {comparison}")
                else:
                    print(f"Startmenuscherm verschilt {change_ratio:.2%} van het bureaublad")
                desktop_ppm.unlink()
                menu = out / "werdens-os-startmenu.png"
                ppm_to_png(menu_ppm, menu)
                menu_ppm.unlink()
                monitor.close()
                print(f"UEFI-screenshots: {desktop} en {menu}")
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
