// Werdens OS — de bureaubladindeling.
//
// Deze twee regels zijn het hele uiterlijk: het paneel van Werdens OS (eigen
// menu-icoon, eigen favorieten) en onze achtergrond op elke virtuele tafel.
//
// De achtergrond wordt hier expliciet gezet en niet aan de gebruikersthema's
// overgelaten: anders kan een themawissel het logo laten verdwijnen.

loadTemplate("org.werdens.os.panel")

var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
    desktopsArray[j].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktopsArray[j].writeConfig("Image", "file:///usr/share/werdens-os/wallpaper.png");
}
