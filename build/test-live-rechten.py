#!/usr/bin/env python3
"""Controleer dat de installer in de live-sessie zonder wachtwoord start.

De Debian-wrapper start Calamares met `pkexec`, en de polkit-actie van Calamares
staat op auth_admin. Zonder een regel die de live-gebruiker vrijstelt vraagt
polkit dus om een wachtwoord dat de live-sessie niet heeft. Deze test legt vast
dat die vrijstelling er is — en dat ze alleen op de live-media bestaat.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "config/includes.chroot"
SCRIPT = BASE / "usr/bin/werdens-live-rechten"
SERVICE = BASE / "usr/lib/systemd/system/werdens-live-rechten.service"
HOOK = ROOT / "config/hooks/live/0250-werdens-live-rechten.hook.chroot"
PERMANENT_RULE = BASE / "etc/polkit-1/rules.d/49-werdens-live-installer.rules"

if not SCRIPT.is_file():
    raise SystemExit(f"{SCRIPT} ontbreekt: pkexec blijft dan om een wachtwoord vragen")
script = SCRIPT.read_text(encoding="utf-8")
for needle in ("boot=live", "polkit.Result.YES", "polkit-1/rules.d",
               "adduser \"$user\" sudo", "passwd -d \"$user\"",
               "kscreenlocker_greet",
               "/etc/xdg/kscreenlockerrc", "/etc/skel/.config/kscreenlockerrc",
               "getent passwd \"$user\"", "\"$home/.config/kscreenlockerrc\"",
               "90-werdens-live-autologin.conf", "Session=plasmax11",
               "Autolock=false", "LockOnResume=false"):
    if needle not in script:
        raise SystemExit(f"{SCRIPT}: {needle!r} ontbreekt")

# Een live-medium hoort zonder wachtwoord op te starten: geen wachtwoord op de
# gebruiker, automatisch aanmelden, geen vergrendelscherm. Valt een van die drie
# weg, dan staat de gebruiker voor een scherm waar hij niet doorheen komt.
for needle in ("passwd -d", "90-werdens-live-autologin.conf", "kscreenlocker_greet",
               "useradd -m -s /bin/bash -G sudo", "99-werdens-live", "NOPASSWD"):
    if needle not in script:
        raise SystemExit(f"{SCRIPT}: {needle!r} ontbreekt — dan is er weer een wachtwoorddrempel")

if not SERVICE.is_file():
    raise SystemExit(f"{SERVICE} ontbreekt: het script wordt nooit gestart")
service = SERVICE.read_text(encoding="utf-8")
for needle in ("ConditionKernelCommandLine=boot=live", "ExecStart=/usr/bin/werdens-live-rechten"):
    if needle not in service:
        raise SystemExit(f"{SERVICE}: {needle!r} ontbreekt")

if not HOOK.is_file():
    raise SystemExit(f"{HOOK} ontbreekt: het systemd-onderdeel wordt niet aangezet")
hook = HOOK.read_text(encoding="utf-8")
for needle in ("werdens-live-rechten.service", "/usr/bin/werdens-live-rechten"):
    if needle not in hook:
        raise SystemExit(f"{HOOK}: {needle!r} ontbreekt")

if PERMANENT_RULE.exists():
    raise SystemExit(
        f"{PERMANENT_RULE} staat in de image: dan krijgt een geïnstalleerd systeem "
        "ook een vrijstelling zonder wachtwoord"
    )

print("Installer start in de live-sessie zonder wachtwoord; geïnstalleerd systeem vraagt er wel om.")
