/* Werdens OS — het scherm dat Calamares toont terwijl de installer werkt.
 *
 * Calamares laadt dit bestand als `show.qml` en verwacht één `Presentation`
 * (een Item) met `onActivate()` en `onLeave()`.
 */
import QtQuick 2.0
import QtQuick.Controls 2.0
import QtQuick.Layouts 1.0

Presentation {
    id: presentation

    property int slideIndex: 0

    function onActivate() {
        timer.running = true
    }

    function onLeave() {
        timer.running = false
    }

    Timer {
        id: timer
        interval: 6000
        repeat: true
        running: false
        onTriggered: presentation.slideIndex = (presentation.slideIndex + 1) % 3
    }

    Rectangle {
        anchors.fill: parent
        color: "#1c2430"

        ColumnLayout {
            anchors.centerIn: parent
            width: parent.width * 0.7
            spacing: 24

            Image {
                Layout.alignment: Qt.AlignHCenter
                source: "werdens-os-logo.png"
                sourceSize.width: 160
                fillMode: Image.PreserveAspectFit
            }

            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                color: "#ffffff"
                font.pixelSize: 34
                font.bold: true
                text: "Werdens OS wordt geïnstalleerd"
            }

            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                color: "#41dbe9"
                font.pixelSize: 19
                wrapMode: Text.WordWrap
                text: [
                    "Even geduld: de bestanden worden gekopieerd.",
                    "Je krijgt KDE Plasma, LibreOffice en de Werdens Media-apps.",
                    "Daarna start Werdens OS vanzelf op."
                ][presentation.slideIndex]
            }

            BusyIndicator {
                Layout.alignment: Qt.AlignHCenter
                running: true
            }
        }
    }
}
