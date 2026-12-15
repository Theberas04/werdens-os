#!/usr/bin/env python3
"""Controleer dat de live-sessie niet vergrendelt, en het geïnstalleerde systeem wel.

De live-media hebben geen wachtwoord; een vergrendelscherm vraagt dan om iets dat
niet bestaat. Daarom moet de live-sessie het vergrendelscherm uitzetten, terwijl
een geïnstalleerd systeem (met een eigen wachtwoord) gewoon blijft vergrendelen.
Deze test legt dat verschil vast.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "config/includes.chroot/usr/bin/werdens-live-nolock"
AUTOSTART = ROOT / "config/includes.chroot/etc/xdg/autostart/werdens-live-nolock.desktop"
HOOK = ROOT / "config/hooks/live/0200-werdens-branding.hook.chroot"
SKEL_LOCK = ROOT / "config/includes.chroot/etc/skel/.config/kscreenlockerrc"

if not SCRIPT.is_file():
    raise SystemExit(f"{SCRIPT} ontbreekt: de live-sessie vergrendelt dan alsnog")

script = SCRIPT.read_text(encoding="utf-8")
for needle in ("Autolock=false", "LockOnResume=false"):
    if needle not in script:
        raise SystemExit(f"{SCRIPT}: {needle} ontbreekt, het scherm vergrendelt nog")
if "boot=live" not in script:
    raise SystemExit(f"{SCRIPT}: geen controle op de live-media; zou ook het geïnstalleerde systeem raken")
if "${XDG_CONFIG_HOME:-$HOME/.config}" not in script:
    raise SystemExit(f"{SCRIPT}: schrijft niet naar de configuratie van de gebruiker zelf")

if not AUTOSTART.is_file():
    raise SystemExit(f"{AUTOSTART} ontbreekt: het script wordt nooit gestart")
exec_values = [
    line.partition("=")[2]
    for line in AUTOSTART.read_text(encoding="utf-8").splitlines()
    if line.startswith("Exec=")
]
if exec_values != ["werdens-live-nolock"]:
    raise SystemExit(f"{AUTOSTART}: verwacht Exec=werdens-live-nolock, gevonden {exec_values!r}")

hook = HOOK.read_text(encoding="utf-8")
if "/usr/bin/werdens-live-nolock" not in hook:
    raise SystemExit(f"{HOOK}: zet de uitvoerbit niet op het live-script")

if SKEL_LOCK.exists():
    raise SystemExit(
        f"{SKEL_LOCK} bestaat: dan krijgt een geïnstalleerd systeem ook geen vergrendeling"
    )

print("Live-sessie vergrendelt niet; geïnstalleerd systeem houdt zijn vergrendeling.")
