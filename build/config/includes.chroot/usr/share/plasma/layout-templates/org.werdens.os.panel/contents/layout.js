// Werdens OS — de indeling van het paneel onderaan.
//
// Dit is de standaardindeling van Plasma met drie wijzigingen die het verschil
// maken tussen "een Debian-bureaublad" en een systeem met een eigen gezicht:
//
//   1. Het menu-icoon links is ons eigen beeldmerk in de accentkleur, niet het
//      Debian-schild. Dat schild is het meest zichtbare restje Debian.
//   2. De vijf Werdens-programma's staan als favorieten bovenaan het menu, bij
//      elkaar, in plaats van verspreid over de categorieën.
//   3. De taakbalk toont alleen pictogrammen, wat rustiger is dan volledige
//      venstertitels naast elkaar.
//
// De rest (prullenbak, systeemvak, klok) blijft zoals Plasma het zelf doet: dat
// is bekend terrein voor de gebruiker en er is geen reden om daar van af te
// wijken.

var panel = new Panel
var panelScreen = panel.screen

// Voor een taakbalk met alleen pictogrammen is *3 te veel en *2 te weinig.
panel.height = 2 * Math.floor(gridUnit * 2.5 / 2)

// Houd de balk op een breed scherm gecentreerd in plaats van over de volle
// breedte uit te smeren.
const maximumAspectRatio = 21 / 9;
if (panel.formFactor === "horizontal") {
    const geo = screenGeometry(panelScreen);
    const maximumWidth = Math.ceil(geo.height * maximumAspectRatio);

    if (geo.width > maximumWidth) {
        panel.alignment = "center";
        panel.minimumLength = maximumWidth;
        panel.maximumLength = maximumWidth;
    }
}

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

panel.addWidget("org.kde.plasma.icontasks")
panel.addWidget("org.kde.plasma.marginsseparator")
panel.addWidget("org.kde.plasma.systemtray")
panel.addWidget("org.kde.plasma.digitalclock")
panel.addWidget("org.kde.plasma.showdesktop")
