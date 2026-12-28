import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

ColumnLayout {
    id: root
    property var newsData: ({ sources: [], articles: [] })
    property string activeFilter: "all"
    property bool loading: false

    signal refreshRequested()

    spacing: 8

    readonly property var filteredArticles: {
        if (!newsData || !newsData.articles) return []
        if (activeFilter === "all") return newsData.articles
        return newsData.articles.filter(a => a.feedId === activeFilter)
    }

    // Header + filter pills
    RowLayout {
        Layout.fillWidth: true
        spacing: 6

        Controls.Label {
            text: "📰  News Feed"
            font.pixelSize: 13
            font.weight: Font.DemiBold
            color: "#00d4ff"
        }

        Item { Layout.fillWidth: true }

        Controls.Label {
            visible: Boolean(root.newsData && root.newsData.updatedAt)
            text: root.newsData && root.newsData.updatedAt ? ("Updated " + root.newsData.updatedAt) : ""
            font.pixelSize: 10
            color: "#7f8aa8"
        }

        Controls.ToolButton {
            text: root.loading ? "Refreshing..." : "🔀 Shuffle"
            font.pixelSize: 10
            implicitHeight: 24
            enabled: !root.loading
            onClicked: root.refreshRequested()
        }
    }

    Flow {
        Layout.fillWidth: true
        spacing: 5

        Rectangle {
            implicitWidth: allLbl.implicitWidth + 14
            implicitHeight: 22
            radius: 11
            color: root.activeFilter === "all" ? "#00d4ff" : "#1b1e2b"
            border.color: root.activeFilter === "all" ? "#00d4ff" : "#2c324a"
            border.width: 1
            Controls.Label {
                id: allLbl
                anchors.centerIn: parent
                text: "All (Shuffled)"
                font.pixelSize: 10
                font.weight: Font.DemiBold
                color: root.activeFilter === "all" ? "#0b0e18" : "#aeb8d6"
            }
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.activeFilter = "all"
            }
        }

        Repeater {
            model: root.newsData ? root.newsData.sources : []
            delegate: Rectangle {
                required property var modelData
                implicitWidth: srcLbl.implicitWidth + 14
                implicitHeight: 22
                radius: 11
                color: root.activeFilter === modelData.id ? (modelData.color || "#00d4ff") : "#1b1e2b"
                border.color: modelData.color || "#2c324a"
                border.width: 1
                Controls.Label {
                    id: srcLbl
                    anchors.centerIn: parent
                    text: modelData.title
                    font.pixelSize: 10
                    font.weight: Font.DemiBold
                    color: root.activeFilter === modelData.id ? "#0b0e18" : "#dce4ff"
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.activeFilter = modelData.id
                }
            }
        }
    }

    // 2-column card grid
    GridLayout {
        Layout.fillWidth: true
        columns: 2
        rowSpacing: 10
        columnSpacing: 10

        Repeater {
            model: root.filteredArticles.slice(0, 40)
            delegate: Rectangle {
                required property var modelData
                Layout.fillWidth: true
                implicitHeight: 215
                radius: 12
                color: hoverArea.containsMouse ? "#23283d" : "#1b1e2b"
                border.color: hoverArea.containsMouse ? (modelData.sourceColor || "#00d4ff") : "#2c324a"
                border.width: 1
                clip: true

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 0

                    // Top image or sleek neon header fallback
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 104
                        color: "#121521"
                        clip: true

                        Rectangle {
                            anchors.fill: parent
                            visible: cardImg.status !== Image.Ready
                            gradient: Gradient {
                                GradientStop { position: 0.0; color: "#1d2238" }
                                GradientStop { position: 1.0; color: "#111420" }
                            }
                            Controls.Label {
                                anchors.centerIn: parent
                                text: modelData.source
                                font.pixelSize: 15
                                font.weight: Font.Bold
                                opacity: 0.35
                                color: modelData.sourceColor || "#00d4ff"
                            }
                        }

                        Image {
                            id: cardImg
                            anchors.fill: parent
                            source: modelData.image || ""
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            cache: true
                            visible: status === Image.Ready
                        }

                        // Source pill overlay
                        Rectangle {
                            anchors.left: parent.left
                            anchors.top: parent.top
                            anchors.margins: 6
                            implicitWidth: badgeLbl.implicitWidth + 10
                            implicitHeight: 18
                            radius: 9
                            color: "#cc0d101b"
                            border.color: modelData.sourceColor || "#00d4ff"
                            border.width: 1

                            Controls.Label {
                                id: badgeLbl
                                anchors.centerIn: parent
                                text: modelData.source
                                font.pixelSize: 9
                                font.weight: Font.Bold
                                color: modelData.sourceColor || "#00d4ff"
                            }
                        }
                    }

                    // Card text body
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.margins: 8
                        spacing: 4

                        Controls.Label {
                            Layout.fillWidth: true
                            text: modelData.title
                            font.pixelSize: 11
                            font.weight: Font.DemiBold
                            color: "#eef2ff"
                            wrapMode: Text.WordWrap
                            maximumLineCount: 3
                            elide: Text.ElideRight
                        }

                        Item { Layout.fillHeight: true }

                        Controls.Label {
                            Layout.fillWidth: true
                            text: modelData.age || ""
                            font.pixelSize: 9
                            color: "#7f8aa8"
                        }
                    }
                }

                MouseArea {
                    id: hoverArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: Qt.openUrlExternally(modelData.link)
                }
            }
        }
    }
}
