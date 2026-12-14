// Werdens OS — een vertrouwde, Windows-achtige taakbalk.
//
// De balk vult de schermbreedte en staat onderaan: Start en vastgemaakte apps
// links, systeemvak en klok rechts. Het is een eigen Werdens-ontwerp op Plasma,
// geen kopie van Windows-bestanden of -pictogrammen.
var panel = new Panel
panel.location = "bottom"
panel.alignment = "left"
panel.lengthMode = "fill"
panel.height = 2 * Math.floor(gridUnit * 2.5 / 2)
panel.floating = false
panel.floatingApplets = false
panel.opacity = "opaque"

var menu = panel.addWidget("org.kde.plasma.kickoff")
menu.currentConfigGroup = ["General"]
menu.writeConfig("icon", "werdens")
menu.writeConfig("favorites", [
    "preferred://filemanager",
    "preferred://browser",
    "applications:nl.werdensmedia.werdenskantoor.desktop",
    "applications:nl.werdensmedia.werdenstekst.desktop",
    "applications:nl.werdensmedia.werdensreken.desktop",
    "applications:nl.werdensmedia.werdenspresentatie.desktop",
    "applications:nl.werdensmedia.werdenspdf.desktop",
    "applications:calamares-install-debian.desktop",
    "applications:nl.werdensmedia.chrome-installeren.desktop",
    "applications:systemsettings.desktop",
].join(","))

// Vastgemaakte apps staan naast Start, zoals op een klassieke Windows-taakbalk.
// preferred://browser volgt de standaardbrowser en wordt Chrome zodra de gebruiker
// de officiële Chrome-installatie uitvoert.
var tasks = panel.addWidget("org.kde.plasma.icontasks")
tasks.currentConfigGroup = ["General"]
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "preferred://browser",
    "applications:nl.werdensmedia.werdenskantoor.desktop",
    "applications:nl.werdensmedia.werdenstekst.desktop",
    "applications:nl.werdensmedia.werdensreken.desktop",
    "applications:nl.werdensmedia.werdenspresentatie.desktop",
    "applications:nl.werdensmedia.werdenspdf.desktop",
].join(","))
tasks.writeConfig("maxStripes", 1)
tasks.writeConfig("showOnlyCurrentDesktop", false)
tasks.writeConfig("showOnlyCurrentScreen", false)
tasks.reloadConfig()

// De uitrekbare tussenruimte duwt het systeemvak, de klok en 'Bureaublad tonen'
// naar rechts, terwijl Start en de appknoppen links gegroepeerd blijven.
var spacer = panel.addWidget("org.kde.plasma.panelspacer")
spacer.currentConfigGroup = ["General"]
spacer.writeConfig("expanding", true)

panel.addWidget("org.kde.plasma.systemtray")
panel.addWidget("org.kde.plasma.digitalclock")
panel.addWidget("org.kde.plasma.showdesktop")
