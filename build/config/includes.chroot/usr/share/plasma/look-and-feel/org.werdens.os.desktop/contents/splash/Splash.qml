// Werdens OS — het scherm tussen aanmelden en bureaublad.
//
// Dezelfde achtergrond als het bureaublad met het beeldmerk erop, en daaronder
// een voortgangsindicator. Dit is het moment waarop het systeem vroeger nog een
// poos zwart beeld gaf; nu is het herkenbaar Werdens OS.
//
// De paden zijn absoluut en niet relatief aan dit pakket: de bestanden staan in
// /usr/share/werdens-os/ en worden door make-wallpaper.py gemaakt, zodat het
// beeldmerk op één plek vandaan komt en niet per thema kan afwijken.

import QtQuick 2.0
import QtQuick.Controls 2.0

Item {
    id: root

    Image {
        anchors.fill: parent
        source: "file:///usr/share/werdens-os/wallpaper.png"
        fillMode: Image.PreserveAspectCrop
        smooth: true
    }

    Item {
        id: merkHouder
        anchors.centerIn: parent
        width: Math.min(root.width, root.height) * 0.28
        height: width

        Image {
            anchors.fill: parent
            source: "file:///usr/share/werdens-os/mark.png"
            fillMode: Image.PreserveAspectFit
            smooth: true
        }
    }

    BusyIndicator {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: merkHouder.bottom
        anchors.topMargin: Math.round(root.height * 0.04)
        width: Math.round(root.height * 0.06)
        height: width
        running: true
    }
}
