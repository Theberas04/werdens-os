// Werdens OS — een vertrouwde, Windows 11-achtige taakbalk.
//
// Zoals in Windows 11: de balk vult de schermbreedte en staat onderaan, Start en
// de vastgemaakte apps staan in het midden, en systeemvak, klok en 'Bureaublad
// tonen' staan rechts. Het is een eigen Werdens-ontwerp op Plasma, geen kopie van
// Windows-bestanden of -pictogrammen.
var panel = new Panel
panel.location = "bottom"
panel.alignment = "left"
panel.lengthMode = "fill"
// Ongeveer 48 px: iets ruimer dan de klassieke balk, zoals Windows 11.
panel.height = 2 * Math.floor(gridUnit * 2.7 / 2)
panel.floating = false
panel.floatingApplets = false
panel.opacity = "opaque"

// De eerste uitrekbare tussenruimte duwt Start en de appknoppen naar het midden.
var links = panel.addWidget("org.kde.plasma.panelspacer")
links.currentConfigGroup = ["General"]
links.writeConfig("expanding", true)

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

// Vastgemaakte apps staan naast Start, zoals op de Windows 11-taakbalk.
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

// De tweede uitrekbare tussenruimte duwt het systeemvak, de klok en 'Bureaublad
// tonen' naar rechts; samen met de eerste blijft de middengroep gecentreerd.
var spacer = panel.addWidget("org.kde.plasma.panelspacer")
spacer.currentConfigGroup = ["General"]
spacer.writeConfig("expanding", true)

panel.addWidget("org.kde.plasma.systemtray")
panel.addWidget("org.kde.plasma.digitalclock")
panel.addWidget("org.kde.plasma.showdesktop")
