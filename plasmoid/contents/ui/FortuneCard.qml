import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

Rectangle {
    id: root
    property var fortune: null
    signal rerollRequested()

    radius: 14
    color: "#1f1b24"
    border.color: "#4a3b2c"
    border.width: 1
    implicitHeight: col.implicitHeight + 22

    ColumnLayout {
        id: col
        anchors.fill: parent
        anchors.margins: 11
        spacing: 6

        RowLayout {
            Layout.fillWidth: true
            Controls.Label {
                text: "🥠  Daily Fortune Cookie"
                font.pixelSize: 12
                font.weight: Font.DemiBold
                color: "#ffbe0b"
            }
            Item { Layout.fillWidth: true }
            Controls.ToolButton {
                text: "Crack another"
                font.pixelSize: 10
                implicitHeight: 24
                onClicked: root.rerollRequested()
            }
        }

        Controls.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: root.fortune ? ("“" + root.fortune.fortune + "”") : "Cracking today's fortune..."
            font.pixelSize: 12
            font.italic: true
            color: "#f7eed6"
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 4
            visible: root.fortune && root.fortune.luckyNumbers && root.fortune.luckyNumbers.length > 0

            Controls.Label {
                text: "Lucky:"
                font.pixelSize: 10
                color: "#a89878"
            }

            Repeater {
                model: root.fortune ? root.fortune.luckyNumbers : []
                delegate: Rectangle {
                    required property var modelData
                    implicitWidth: 22
                    implicitHeight: 18
                    radius: 9
                    color: "#2e261f"
                    border.color: "#6b5438"
                    border.width: 1
                    Controls.Label {
                        anchors.centerIn: parent
                        text: String(modelData)
                        font.pixelSize: 10
                        font.weight: Font.DemiBold
                        color: "#ffd166"
                    }
                }
            }
        }
    }
}
