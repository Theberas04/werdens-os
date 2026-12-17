#!/usr/bin/env python3
"""Controleer dat het opstartmenu automatisch doorstart.

live-build zet `timeout 0`, en in GRUB én syslinux betekent dat: oneindig
wachten. Zonder time-out blijft het menu staan tot iemand op Enter drukt, en
dan moet je dus elke keer kiezen. Deze test legt vast dat de hook een echte
time-out zet en de standaardkeuze op de eerste regel zet.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOOK = ROOT / "config/hooks/live/0300-werdens-grub.hook.binary"

if not HOOK.is_file():
    raise SystemExit(f"{HOOK} ontbreekt: het opstartmenu krijgt dan geen time-out")

hook = HOOK.read_text(encoding="utf-8")
for needle in ("TIMEOUT=10",
               "boot/grub/grub.cfg", "boot/grub/config.cfg",
               "boot/syslinux/syslinux.cfg", "boot/syslinux/stdmenu.cfg",
               "set timeout=%s", "set default=0",
               "timeout %s", "prompt 0",
               "TIMEOUT * 10"):
    if needle not in hook:
        raise SystemExit(f"{HOOK}: {needle!r} ontbreekt")

print("Opstartmenu start automatisch door; kiezen kan nog binnen de time-out.")
