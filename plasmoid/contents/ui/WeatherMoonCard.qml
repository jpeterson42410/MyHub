import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

Rectangle {
    id: root
    property var weather: null
    property var moon: null
    signal refreshRequested()

    radius: 14
    color: "#1b1e2b"
    border.color: "#2c324a"
    border.width: 1
    implicitHeight: contentCol.implicitHeight + 24

    ColumnLayout {
        id: contentCol
        anchors.fill: parent
        anchors.margins: 12
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            // Weather summary (left)
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2

                RowLayout {
                    spacing: 6
                    Controls.Label {
                        text: root.weather ? root.weather.location : "New York, NY"
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                        color: "#00d4ff"
                    }
                    Item { Layout.fillWidth: true }
                }

                RowLayout {
                    spacing: 8
                    Controls.Label {
                        text: root.weather ? root.weather.icon : "⛅"
                        font.pixelSize: 28
                    }
                    Controls.Label {
                        text: root.weather ? (root.weather.temp + "°F") : "--°"
                        font.pixelSize: 28
                        font.weight: Font.Bold
                        color: "#f0f4ff"
                    }
                    ColumnLayout {
                        spacing: 1
                        Controls.Label {
                            text: root.weather ? root.weather.condition : "Loading..."
                            font.pixelSize: 12
                            font.weight: Font.Medium
                            color: "#dce4ff"
                        }
                        Controls.Label {
                            text: root.weather
                                ? ("H:" + root.weather.todayHigh + "°  L:" + root.weather.todayLow + "°  •  Feels " + root.weather.feelsLike + "°")
                                : ""
                            font.pixelSize: 10
                            color: "#9aa5c4"
                        }
                        Controls.Label {
                            text: root.weather
                                ? ("Wind " + root.weather.windMph + " mph  •  Humidity " + root.weather.humidity + "%")
                                : ""
                            font.pixelSize: 10
                            color: "#7f8aa8"
                        }
                        RowLayout {
                            visible: Boolean(root.weather && root.weather.pressureInHg)
                            spacing: 4
                            Controls.Label {
                                text: root.weather && root.weather.pressureInHg
                                    ? ("Pressure " + root.weather.pressureInHg.toFixed(2) + " inHg")
                                    : ""
                                font.pixelSize: 10
                                color: "#7f8aa8"
                            }
                            Controls.Label {
                                text: root.weather && root.weather.pressureTrend
                                    ? ((root.weather.pressureArrow || "→") + " " + root.weather.pressureTrend)
                                    : ""
                                font.pixelSize: 10
                                font.weight: Font.DemiBold
                                color: !root.weather ? "#9aa5c4"
                                    : root.weather.pressureTrend === "Rising" ? "#00f5a0"
                                    : root.weather.pressureTrend === "Falling" ? "#ffbe0b"
                                    : "#9aa5c4"
                            }
                        }
                    }
                }
            }

            // Vertical divider
            Rectangle {
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                color: "#2c324a"
            }

            // Moon phase (right)
            ColumnLayout {
                Layout.preferredWidth: 128
                spacing: 3

                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 8

                    Canvas {
                        id: moonCanvas
                        Layout.preferredWidth: 40
                        Layout.preferredHeight: 40
                        property real phase: root.moon ? root.moon.phase : 0.5
                        onPhaseChanged: requestPaint()
                        onPaint: {
                            var ctx = getContext("2d")
                            ctx.clearRect(0, 0, width, height)
                            var r = 17
                            var cx = width / 2
                            var cy = height / 2

                            // Outer glow
                            var glow = ctx.createRadialGradient(cx, cy, r * 0.6, cx, cy, r + 3)
                            glow.addColorStop(0, "rgba(199, 125, 255, 0.25)")
                            glow.addColorStop(1, "rgba(199, 125, 255, 0)")
                            ctx.fillStyle = glow
                            ctx.beginPath()
                            ctx.arc(cx, cy, r + 3, 0, Math.PI * 2)
                            ctx.fill()

                            // Dark disc base
                            ctx.fillStyle = "#10131e"
                            ctx.beginPath()
                            ctx.arc(cx, cy, r, 0, Math.PI * 2)
                            ctx.fill()

                            // Lit hemisphere + terminator
                            var p = phase
                            ctx.save()
                            ctx.beginPath()
                            ctx.arc(cx, cy, r, 0, Math.PI * 2)
                            ctx.clip()

                            ctx.fillStyle = "#f4e8c1"
                            if (p < 0.5) {
                                // Waxing: right side lit
                                ctx.beginPath()
                                ctx.arc(cx, cy, r, -Math.PI / 2, Math.PI / 2)
                                ctx.fill()
                                var k = Math.cos(p * 2 * Math.PI)
                                ctx.fillStyle = k > 0 ? "#10131e" : "#f4e8c1"
                                ctx.beginPath()
                                ctx.ellipse(cx - Math.abs(k) * r, cy - r, Math.abs(k) * r * 2, r * 2)
                                ctx.fill()
                            } else {
                                // Waning: left side lit
                                ctx.beginPath()
                                ctx.arc(cx, cy, r, Math.PI / 2, -Math.PI / 2)
                                ctx.fill()
                                var k2 = Math.cos(p * 2 * Math.PI)
                                ctx.fillStyle = k2 > 0 ? "#10131e" : "#f4e8c1"
                                ctx.beginPath()
                                ctx.ellipse(cx - Math.abs(k2) * r, cy - r, Math.abs(k2) * r * 2, r * 2)
                                ctx.fill()
                            }
                            ctx.restore()

                            // Subtle rim
                            ctx.strokeStyle = "#484f73"
                            ctx.lineWidth = 1
                            ctx.beginPath()
                            ctx.arc(cx, cy, r, 0, Math.PI * 2)
                            ctx.stroke()
                        }
                    }

                    ColumnLayout {
                        spacing: 1
                        Controls.Label {
                            text: root.moon ? (Math.round(root.moon.illumination) + "%") : "--%"
                            font.pixelSize: 15
                            font.weight: Font.Bold
                            color: "#f4e8c1"
                        }
                        Controls.Label {
                            text: "lit"
                            font.pixelSize: 10
                            color: "#9aa5c4"
                        }
                    }
                }

                Controls.Label {
                    Layout.alignment: Qt.AlignHCenter
                    text: root.moon ? root.moon.name : "Moon Phase"
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    color: "#c77dff"
                }
                Controls.Label {
                    Layout.alignment: Qt.AlignHCenter
                    text: root.moon ? ("Full in " + root.moon.daysToFull + "d") : ""
                    font.pixelSize: 10
                    color: "#8892b0"
                }
            }
        }

        // 5-day forecast strip
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            visible: root.weather && root.weather.forecast && root.weather.forecast.length > 0

            Repeater {
                model: root.weather ? root.weather.forecast : []
                delegate: Rectangle {
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: 54
                    radius: 8
                    color: "#131622"
                    border.color: "#23283d"
                    border.width: 1

                    ColumnLayout {
                        anchors.centerIn: parent
                        spacing: 1
                        Controls.Label {
                            Layout.alignment: Qt.AlignHCenter
                            text: modelData.dayName
                            font.pixelSize: 10
                            color: "#9aa5c4"
                        }
                        Controls.Label {
                            Layout.alignment: Qt.AlignHCenter
                            text: modelData.icon
                            font.pixelSize: 14
                        }
                        Controls.Label {
                            Layout.alignment: Qt.AlignHCenter
                            text: modelData.high + "°/" + modelData.low + "°"
                            font.pixelSize: 10
                            font.weight: Font.Medium
                            color: "#e2e8ff"
                        }
                    }
                }
            }
        }
    }
}
