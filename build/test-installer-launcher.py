#!/usr/bin/env python3
"""Check that the live image's installer entry calls Debian's launcher wrapper."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "config/includes.chroot/usr/share/applications/calamares-install-debian.desktop"
PACKAGES = ROOT / "config/package-lists/werdenos.list.chroot"

lines = ENTRY.read_text(encoding="utf-8").splitlines()
exec_values = [line.partition("=")[2] for line in lines if line.startswith("Exec=")]
if exec_values != ["calamares-install-debian"]:
    raise SystemExit(
        f"{ENTRY}: expected exactly one Exec=calamares-install-debian, found {exec_values!r}"
    )

packages = {
    line.strip()
    for line in PACKAGES.read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.lstrip().startswith("#")
}
if "calamares-settings-debian" not in packages:
    raise SystemExit(f"{PACKAGES}: calamares-settings-debian is required by the launcher wrapper")

print("Installer desktop entry points to the packaged Debian launcher wrapper.")
