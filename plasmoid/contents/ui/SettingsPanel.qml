import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

Rectangle {
    id: root
    property var settingsData: ({ weather: ({ name: "" }), feeds: [] })
    property var authStatus: ({ connected: false })
    property string feedFeedback: ""
    property bool feedFeedbackError: false
    property bool busyAddingFeed: false
    property string weatherFeedback: ""
    property bool weatherFeedbackError: false
    property string selectedColor: "#00d4ff"

    readonly property var colorSwatches: [
        "#00d4ff", "#00f5a0", "#c77dff", "#ff4d6d", "#ffbe0b", "#ff7b00", "#f72585"
    ]

    signal backRequested()
    signal addFeedRequested(string title, string url, string color)
    signal deleteFeedRequested(string feedId)
    signal updateWeatherRequested(string query)
    signal disconnectGoogleRequested()

    radius: 14
    color: "#161926"
    border.color: "#2c324a"
    border.width: 1

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 12

        // Header
        RowLayout {
            Layout.fillWidth: true
            Controls.ToolButton {
                text: "← Back to Hub"
                font.pixelSize: 11
                onClicked: root.backRequested()
            }
            Controls.Label {
                text: "⚙  MyHub Plasma Settings"
                font.pixelSize: 14
                font.weight: Font.Bold
                color: "#00d4ff"
            }
            Item { Layout.fillWidth: true }
        }

        // Two-column settings layout: Left = News Feeds, Right = Weather & Google
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // LEFT: News Feeds Manager
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumWidth: 440
                Layout.preferredWidth: 580
                radius: 12
                color: "#1b1e2b"
                border.color: "#2c324a"
                border.width: 1
                clip: true

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        Controls.Label {
                            text: "📰  News Feeds (" + (root.settingsData && root.settingsData.feeds ? root.settingsData.feeds.length : 0) + ")"
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                            color: "#00d4ff"
                        }
                        Item { Layout.fillWidth: true }
                        Controls.Label {
                            text: "Supports RSS & Atom"
                            font.pixelSize: 10
                            color: "#7f8aa8"
                        }
                    }

                    // Add new feed box
                    Rectangle {
                        Layout.fillWidth: true
                        radius: 10
                        color: "#131622"
                        border.color: "#2c324a"
                        border.width: 1
                        implicitHeight: addFeedCol.implicitHeight + 16

                        ColumnLayout {
                            id: addFeedCol
                            anchors.fill: parent
                            anchors.margins: 8
                            spacing: 6

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 6
                                Controls.TextField {
                                    id: feedUrlField
                                    Layout.fillWidth: true
                                    placeholderText: "Paste RSS / Atom URL (https://...)"
                                    font.pixelSize: 11
                                }
                                Controls.TextField {
                                    id: feedTitleField
                                    Layout.preferredWidth: 145
                                    placeholderText: "Name (optional)"
                                    font.pixelSize: 11
                                }
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 6

                                Controls.Label {
                                    text: "Badge:"
                                    font.pixelSize: 10
                                    color: "#8892b0"
                                }

                                Repeater {
                                    model: root.colorSwatches
                                    delegate: Rectangle {
                                        required property string modelData
                                        Layout.preferredWidth: 18
                                        Layout.preferredHeight: 18
                                        radius: 9
                                        color: modelData
                                        border.width: root.selectedColor === modelData ? 2 : 0
                                        border.color: "#ffffff"
                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: root.selectedColor = modelData
                                        }
                                    }
                                }

                                Item { Layout.fillWidth: true }

                                Controls.Button {
                                    text: root.busyAddingFeed ? "Checking..." : "+ Add Feed"
                                    enabled: !root.busyAddingFeed && feedUrlField.text.trim().length > 0
                                    onClicked: {
                                        root.addFeedRequested(
                                            feedTitleField.text.trim(),
                                            feedUrlField.text.trim(),
                                            root.selectedColor
                                        )
                                        feedUrlField.text = ""
                                        feedTitleField.text = ""
                                    }
                                }
                            }

                            Controls.Label {
                                Layout.fillWidth: true
                                visible: root.feedFeedback.length > 0
                                wrapMode: Text.WordWrap
                                text: root.feedFeedback
                                font.pixelSize: 10
                                color: root.feedFeedbackError ? "#ff6b81" : "#00f5a0"
                            }
                        }
                    }

                    // Existing feeds list (ListView for reliable sizing & smooth scroll)
                    ListView {
                        id: feedsListView
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 5
                        model: root.settingsData && root.settingsData.feeds ? root.settingsData.feeds : []
                        Controls.ScrollBar.vertical: Controls.ScrollBar { policy: Controls.ScrollBar.AsNeeded }

                        delegate: Rectangle {
                            required property var modelData
                            width: feedsListView.width - 10
                            height: feedRow.implicitHeight + 12
                            radius: 8
                            color: "#131622"
                            border.color: "#232940"
                            border.width: 1

                            RowLayout {
                                id: feedRow
                                anchors.fill: parent
                                anchors.margins: 6
                                spacing: 8

                                Rectangle {
                                    Layout.preferredWidth: 10
                                    Layout.preferredHeight: 10
                                    radius: 5
                                    color: modelData.color || "#00d4ff"
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Controls.Label {
                                        Layout.fillWidth: true
                                        text: modelData.title
                                        font.pixelSize: 11
                                        font.weight: Font.DemiBold
                                        color: "#eef2ff"
                                        elide: Text.ElideRight
                                    }
                                    Controls.Label {
                                        Layout.fillWidth: true
                                        text: modelData.url
                                        font.pixelSize: 9
                                        color: "#7f8aa8"
                                        elide: Text.ElideRight
                                    }
                                }

                                Controls.ToolButton {
                                    text: "✕"
                                    font.pixelSize: 11
                                    implicitWidth: 26
                                    implicitHeight: 26
                                    onClicked: root.deleteFeedRequested(modelData.id)
                                }
                            }
                        }
                    }
                }
            }

            // RIGHT: Weather Location & Google Account
            ColumnLayout {
                Layout.preferredWidth: 280
                Layout.minimumWidth: 240
                Layout.maximumWidth: 300
                Layout.fillHeight: true
                spacing: 12

                // Weather location card
                Rectangle {
                    Layout.fillWidth: true
                    radius: 12
                    color: "#1b1e2b"
                    border.color: "#2c324a"
                    border.width: 1
                    implicitHeight: locCol.implicitHeight + 24

                    ColumnLayout {
                        id: locCol
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8

                        Controls.Label {
                            text: "📍  Weather Location"
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                            color: "#00d4ff"
                        }

                        Controls.Label {
                            Layout.fillWidth: true
                            text: "Current: " + (root.settingsData && root.settingsData.weather ? root.settingsData.weather.name : "Not set")
                            font.pixelSize: 11
                            color: "#cbd5f5"
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            Controls.TextField {
                                id: cityField
                                Layout.fillWidth: true
                                placeholderText: "City (e.g. Raleigh, NC)"
                                font.pixelSize: 11
                                onAccepted: {
                                    if (text.trim().length > 0) {
                                        root.updateWeatherRequested(text.trim())
                                        text = ""
                                    }
                                }
                            }
                            Controls.Button {
                                text: "Set"
                                enabled: cityField.text.trim().length > 0
                                onClicked: {
                                    root.updateWeatherRequested(cityField.text.trim())
                                    cityField.text = ""
                                }
                            }
                        }

                        Controls.Label {
                            Layout.fillWidth: true
                            visible: root.weatherFeedback.length > 0
                            wrapMode: Text.WordWrap
                            text: root.weatherFeedback
                            font.pixelSize: 10
                            color: root.weatherFeedbackError ? "#ff6b81" : "#00f5a0"
                        }
                    }
                }

                // Google account card
                Rectangle {
                    Layout.fillWidth: true
                    radius: 12
                    color: "#1b1e2b"
                    border.color: "#2c324a"
                    border.width: 1
                    implicitHeight: gCol.implicitHeight + 24

                    ColumnLayout {
                        id: gCol
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8

                        Controls.Label {
                            text: "🔑  Google Account"
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                            color: "#00f5a0"
                        }

                        Controls.Label {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            text: root.authStatus.connected
                                ? "Connected to Google Calendar & Tasks. Disconnect here to switch accounts."
                                : "Not connected. Return to the Hub Calendar card to connect a Google account."
                            font.pixelSize: 11
                            color: "#9aa5c4"
                        }

                        Controls.Button {
                            visible: root.authStatus.connected
                            text: "Disconnect Google"
                            onClicked: root.disconnectGoogleRequested()
                        }
                    }
                }

                Item { Layout.fillHeight: true }
            }
        }
    }
}
