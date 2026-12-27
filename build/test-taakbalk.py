#!/usr/bin/env python3
"""Controleer de Windows 11-achtige taakbalk in de paneelindeling.

De taakbalk is een keten van widgets in `layout.js`, en een fout daarin is pas in
een sessie te zien (een lege balk, of een balk die niet de volle breedte vult).
Deze test legt de opbouw vast: volle breedte onderaan, Start en de vastgemaakte
apps in het midden, systeemvak en klok rechts.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAYOUT = ROOT / "config/includes.chroot/usr/share/plasma/layout-templates/org.werdens.os.panel/contents/layout.js"

if not LAYOUT.is_file():
    raise SystemExit(f"{LAYOUT} ontbreekt: de taakbalk wordt dan niet opgebouwd")

js = LAYOUT.read_text(encoding="utf-8")

for needle in ('panel.location = "bottom"',
               'panel.lengthMode = "fill"',
               "panel.floating = false",
               'panel.opacity = "opaque"',
               'panel.addWidget("org.kde.plasma.kickoff")',
               'panel.addWidget("org.kde.plasma.icontasks")',
               'panel.addWidget("org.kde.plasma.panelspacer")',
               'panel.addWidget("org.kde.plasma.systemtray")',
               'panel.addWidget("org.kde.plasma.digitalclock")',
               'panel.addWidget("org.kde.plasma.showdesktop")',
               'writeConfig("icon", "werdens")'):
    if needle not in js:
        raise SystemExit(f"{LAYOUT}: {needle!r} ontbreekt")

# Windows 11 zet Start en de vastgemaakte apps in het midden: er moet dus een
# uitrekbare tussenruimte vóór Start staan, en één ná de appknoppen.
eerste_spacer = js.index('panel.addWidget("org.kde.plasma.panelspacer")')
start = js.index('panel.addWidget("org.kde.plasma.kickoff")')
laatste_spacer = js.rindex('panel.addWidget("org.kde.plasma.panelspacer")')
if not eerste_spacer < start < laatste_spacer:
    raise SystemExit(f"{LAYOUT}: Start staat niet tussen twee uitrekbare tussenruimtes")

if js.count('writeConfig("expanding", true)') < 2:
    raise SystemExit(f"{LAYOUT}: de tussenruimtes rekken niet allebei uit")

print("Taakbalk: volle breedte onderaan, Start en apps in het midden, systeemvak rechts.")
