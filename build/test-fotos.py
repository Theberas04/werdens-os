#!/usr/bin/env python3
"""Controleer het hulpmiddel dat schermafbeeldingen in de sessie zelf maakt.

Twee dingen mogen niet stukgaan: het mag op een normale machine niets doen, en de
beelden moeten de deur uit kunnen. Een fout daarin is pas te zien in een opname
van een kwartier, dus het staat hier vast.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "config/includes.chroot"
SCRIPT = BASE / "usr/bin/werdens-fotos"
SERVICE = BASE / "usr/lib/systemd/system/werdens-fotos.service"
HOOK = ROOT / "config/hooks/live/0250-werdens-live-rechten.hook.chroot"

if not SCRIPT.is_file():
    raise SystemExit(f"{SCRIPT} ontbreekt")
script = SCRIPT.read_text(encoding="utf-8")
for needle in ("werdens.foto=1", "werdens.foto.doen", "werdens.foto.poort",
               "spectacle", "runuser", "curl", "/proc/cmdline"):
    if needle not in script:
        raise SystemExit(f"{SCRIPT}: {needle!r} ontbreekt")
if "grep -qw 'werdens.foto=1' /proc/cmdline 2>/dev/null || exit 0" not in script:
    raise SystemExit(f"{SCRIPT}: de voorwaarde staat niet vooraan, dus het draait ook op een normale machine")

if not SERVICE.is_file():
    raise SystemExit(f"{SERVICE} ontbreekt: het hulpmiddel wordt nooit gestart")
service = SERVICE.read_text(encoding="utf-8")
for needle in ("ConditionKernelCommandLine=werdens.foto=1",
               "ExecStart=/usr/bin/werdens-fotos",
               "WantedBy=graphical.target"):
    if needle not in service:
        raise SystemExit(f"{SERVICE}: {needle!r} ontbreekt")

hook = HOOK.read_text(encoding="utf-8")
for needle in ("werdens-fotos", "graphical.target.wants"):
    if needle not in hook:
        raise SystemExit(f"{HOOK}: {needle!r} ontbreekt")

print("Schermafbeeldingen in de sessie: alleen op verzoek, en de beelden gaan de deur uit.")
