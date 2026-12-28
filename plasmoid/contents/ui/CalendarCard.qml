import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

Rectangle {
    id: root
    property var authStatus: ({ hasCredentials: false, connected: false, inProgress: false, lastError: null })
    property var calendarData: ({ connected: false, eventsByDate: ({}) })
    property int viewYear: new Date().getFullYear()
    property int viewMonth: new Date().getMonth() + 1 // 1..12
    property string selectedDate: formatIso(new Date())
    property string viewMode: "month" // "month" or "day"
    property bool showAddForm: false
    property string statusMsg: ""

    signal monthChanged(int year, int month)
    signal saveCredentialsRequested(string clientId, string clientSecret)
    signal connectGoogleRequested()
    signal createEventRequested(string title, string dateStr, string startTime, bool allDay)

    radius: 14
    color: "#1b1e2b"
    border.color: "#2c324a"
    border.width: 1
    implicitHeight: mainCol.implicitHeight + 24

    readonly property var monthNames: [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]
    readonly property var dayHeaders: ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"]
    readonly property string todayIso: formatIso(new Date())

    function pad2(n) { return n < 10 ? "0" + n : String(n) }
    function formatIso(d) { return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate()) }

    function parseIso(s) {
        var parts = s.split("-")
        return new Date(parseInt(parts[0]), parseInt(parts[1]) - 1, parseInt(parts[2]))
    }

    function formatPrettyDate(iso) {
        var d = parseIso(iso)
        var days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        return days[d.getDay()] + ", " + monthNames[d.getMonth()].slice(0, 3) + " " + d.getDate() + ", " + d.getFullYear()
    }

    function shiftMonth(delta) {
        var m = viewMonth + delta
        var y = viewYear
        if (m < 1) { m = 12; y -= 1 }
        if (m > 12) { m = 1; y += 1 }
        viewYear = y
        viewMonth = m
        monthChanged(y, m)
    }

    function shiftSelectedDay(delta) {
        var d = parseIso(selectedDate)
        d.setDate(d.getDate() + delta)
        selectedDate = formatIso(d)
        if (d.getFullYear() !== viewYear || (d.getMonth() + 1) !== viewMonth) {
            viewYear = d.getFullYear()
            viewMonth = d.getMonth() + 1
            monthChanged(viewYear, viewMonth)
        }
    }

    function jumpToday() {
        var now = new Date()
        selectedDate = formatIso(now)
        var needFetch = (now.getFullYear() !== viewYear || (now.getMonth() + 1) !== viewMonth)
        viewYear = now.getFullYear()
        viewMonth = now.getMonth() + 1
        if (needFetch) monthChanged(viewYear, viewMonth)
    }

    readonly property var gridDays: {
        var first = new Date(viewYear, viewMonth - 1, 1)
        var startOffset = first.getDay()
        var start = new Date(viewYear, viewMonth - 1, 1 - startOffset)
        var out = []
        for (var i = 0; i < 42; i++) {
            var d = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i)
            var iso = formatIso(d)
            out.push({
                iso: iso,
                day: d.getDate(),
                inMonth: (d.getMonth() + 1) === viewMonth,
                isToday: iso === todayIso
            })
        }
        return out
    }

    readonly property var selectedEvents: {
        if (!calendarData || !calendarData.eventsByDate) return []
        return calendarData.eventsByDate[selectedDate] || []
    }

    ColumnLayout {
        id: mainCol
        anchors.fill: parent
        anchors.margins: 12
        spacing: 8

        // Header row
        RowLayout {
            Layout.fillWidth: true
            spacing: 6

            Controls.Label {
                text: "📅  Calendar"
                font.pixelSize: 13
                font.weight: Font.DemiBold
                color: "#00d4ff"
            }

            Item { Layout.fillWidth: true }

            // Month / Day segmented toggle
            Rectangle {
                implicitHeight: 24
                implicitWidth: toggleRow.implicitWidth + 6
                radius: 7
                color: "#111420"
                border.color: "#2c324a"
                border.width: 1

                RowLayout {
                    id: toggleRow
                    anchors.centerIn: parent
                    spacing: 2

                    Rectangle {
                        implicitWidth: 50
                        implicitHeight: 18
                        radius: 5
                        color: root.viewMode === "month" ? "#00d4ff" : "transparent"
                        Controls.Label {
                            anchors.centerIn: parent
                            text: "Month"
                            font.pixelSize: 10
                            font.weight: Font.DemiBold
                            color: root.viewMode === "month" ? "#0b0e18" : "#9aa5c4"
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.viewMode = "month"
                        }
                    }

                    Rectangle {
                        implicitWidth: 42
                        implicitHeight: 18
                        radius: 5
                        color: root.viewMode === "day" ? "#00d4ff" : "transparent"
                        Controls.Label {
                            anchors.centerIn: parent
                            text: "Day"
                            font.pixelSize: 10
                            font.weight: Font.DemiBold
                            color: root.viewMode === "day" ? "#0b0e18" : "#9aa5c4"
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.viewMode = "day"
                        }
                    }
                }
            }

            Controls.ToolButton {
                text: "Today"
                font.pixelSize: 10
                implicitHeight: 24
                onClicked: root.jumpToday()
            }
        }

        // Google connect prompt when not authenticated
        Rectangle {
            Layout.fillWidth: true
            visible: !root.authStatus.connected
            radius: 10
            color: "#141826"
            border.color: "#344063"
            border.width: 1
            implicitHeight: authCol.implicitHeight + 18

            ColumnLayout {
                id: authCol
                anchors.fill: parent
                anchors.margins: 9
                spacing: 6

                Controls.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: root.authStatus.hasCredentials
                        ? "Google credentials saved! Click below to sign in for Calendar & Tasks."
                        : "Paste your Google Cloud Desktop OAuth Client ID & Secret (or save credentials.json to ~/.config/myhub-plasma/):"
                    font.pixelSize: 11
                    color: "#cbd5f5"
                }

                Controls.TextField {
                    id: clientIdInput
                    Layout.fillWidth: true
                    visible: !root.authStatus.hasCredentials
                    placeholderText: "Google OAuth Client ID"
                    font.pixelSize: 11
                }

                Controls.TextField {
                    id: clientSecretInput
                    Layout.fillWidth: true
                    visible: !root.authStatus.hasCredentials
                    placeholderText: "Google OAuth Client Secret"
                    echoMode: TextInput.Password
                    font.pixelSize: 11
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    Controls.Button {
                        visible: !root.authStatus.hasCredentials
                        text: "Save & Connect Google"
                        enabled: clientIdInput.text.trim().length > 0 && clientSecretInput.text.trim().length > 0
                        onClicked: {
                            root.saveCredentialsRequested(clientIdInput.text.trim(), clientSecretInput.text.trim())
                        }
                    }

                    Controls.Button {
                        visible: root.authStatus.hasCredentials
                        text: root.authStatus.inProgress ? "Waiting for browser..." : "Connect Google Account"
                        enabled: !root.authStatus.inProgress
                        onClicked: root.connectGoogleRequested()
                    }
                }

                Controls.Label {
                    Layout.fillWidth: true
                    visible: Boolean(root.authStatus.lastError)
                    wrapMode: Text.WordWrap
                    text: root.authStatus.lastError || ""
                    font.pixelSize: 10
                    color: "#ff6b81"
                }
            }
        }

        // Navigation bar
        RowLayout {
            Layout.fillWidth: true
            Controls.ToolButton {
                text: "◀"
                implicitWidth: 28
                implicitHeight: 26
                onClicked: root.viewMode === "month" ? root.shiftMonth(-1) : root.shiftSelectedDay(-1)
            }
            Controls.Label {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: root.viewMode === "month"
                    ? (root.monthNames[root.viewMonth - 1] + " " + root.viewYear)
                    : root.formatPrettyDate(root.selectedDate)
                font.pixelSize: 13
                font.weight: Font.Bold
                color: "#f0f4ff"
            }
            Controls.ToolButton {
                text: "▶"
                implicitWidth: 28
                implicitHeight: 26
                onClicked: root.viewMode === "month" ? root.shiftMonth(1) : root.shiftSelectedDay(1)
            }
        }

        // MONTH VIEW GRID
        ColumnLayout {
            Layout.fillWidth: true
            visible: root.viewMode === "month"
            spacing: 4

            GridLayout {
                Layout.fillWidth: true
                columns: 7
                rowSpacing: 2
                columnSpacing: 2

                Repeater {
                    model: root.dayHeaders
                    delegate: Controls.Label {
                        required property string modelData
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData
                        font.pixelSize: 10
                        font.weight: Font.DemiBold
                        color: "#7f8aa8"
                    }
                }

                Repeater {
                    model: root.gridDays
                    delegate: Rectangle {
                        required property var modelData
                        property var dayEvents: (root.calendarData && root.calendarData.eventsByDate && root.calendarData.eventsByDate[modelData.iso])
                            ? root.calendarData.eventsByDate[modelData.iso]
                            : []
                        property bool isSelected: modelData.iso === root.selectedDate

                        Layout.fillWidth: true
                        implicitHeight: 34
                        radius: 7
                        color: isSelected ? "#263354" : (modelData.isToday ? "#192638" : "transparent")
                        border.width: modelData.isToday ? 1.5 : (isSelected ? 1 : 0)
                        border.color: modelData.isToday ? "#00d4ff" : "#5670b0"

                        ColumnLayout {
                            anchors.centerIn: parent
                            spacing: 2

                            Controls.Label {
                                Layout.alignment: Qt.AlignHCenter
                                text: String(modelData.day)
                                font.pixelSize: 11
                                font.weight: (modelData.isToday || isSelected) ? Font.Bold : Font.Normal
                                color: !modelData.inMonth ? "#4a526d" : (modelData.isToday ? "#00d4ff" : "#e6ecff")
                            }

                            Row {
                                Layout.alignment: Qt.AlignHCenter
                                spacing: 2
                                visible: dayEvents.length > 0
                                Repeater {
                                    model: Math.min(3, dayEvents.length)
                                    delegate: Rectangle {
                                        required property int index
                                        width: 4
                                        height: 4
                                        radius: 2
                                        color: dayEvents[index].color || "#00f5a0"
                                    }
                                }
                            }
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.selectedDate = modelData.iso
                            onDoubleClicked: {
                                root.selectedDate = modelData.iso
                                root.viewMode = "day"
                            }
                        }
                    }
                }
            }
        }

        // Divider + Selected Day Agenda (shown in both Month and Day mode!)
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 1
            color: "#2c324a"
        }

        RowLayout {
            Layout.fillWidth: true
            Controls.Label {
                text: root.viewMode === "month"
                    ? root.formatPrettyDate(root.selectedDate)
                    : ("Schedule (" + root.selectedEvents.length + ")")
                font.pixelSize: 11
                font.weight: Font.DemiBold
                color: "#c77dff"
            }
            Item { Layout.fillWidth: true }
            Controls.ToolButton {
                visible: root.authStatus.connected
                text: root.showAddForm ? "Cancel" : "+ Event"
                font.pixelSize: 10
                implicitHeight: 22
                onClicked: root.showAddForm = !root.showAddForm
            }
        }

        // Quick-Add Event inline form
        Rectangle {
            Layout.fillWidth: true
            visible: root.showAddForm && root.authStatus.connected
            radius: 8
            color: "#131622"
            border.color: "#2c324a"
            border.width: 1
            implicitHeight: addEvCol.implicitHeight + 14

            ColumnLayout {
                id: addEvCol
                anchors.fill: parent
                anchors.margins: 7
                spacing: 6

                Controls.TextField {
                    id: evTitleInput
                    Layout.fillWidth: true
                    placeholderText: "Event title..."
                    font.pixelSize: 11
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Controls.CheckBox {
                        id: evAllDayCheck
                        text: "All day"
                        font.pixelSize: 10
                    }
                    Controls.TextField {
                        id: evTimeInput
                        visible: !evAllDayCheck.checked
                        implicitWidth: 72
                        text: "09:00"
                        placeholderText: "HH:MM"
                        font.pixelSize: 11
                    }
                    Item { Layout.fillWidth: true }
                    Controls.Button {
                        text: "Add"
                        enabled: evTitleInput.text.trim().length > 0
                        onClicked: {
                            root.createEventRequested(
                                evTitleInput.text.trim(),
                                root.selectedDate,
                                evTimeInput.text.trim(),
                                evAllDayCheck.checked
                            )
                            evTitleInput.text = ""
                            root.showAddForm = false
                        }
                    }
                }
            }
        }

        // Events list for selected date
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4

            Controls.Label {
                visible: root.selectedEvents.length === 0
                text: root.authStatus.connected ? "No events scheduled for this day." : "Connect Google to view events."
                font.pixelSize: 11
                color: "#7f8aa8"
                Layout.topMargin: 2
                Layout.bottomMargin: 2
            }

            Repeater {
                model: root.selectedEvents
                delegate: Rectangle {
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: evRow.implicitHeight + 12
                    radius: 8
                    color: "#131622"
                    border.color: "#232940"
                    border.width: 1

                    RowLayout {
                        id: evRow
                        anchors.fill: parent
                        anchors.margins: 6
                        spacing: 8

                        Rectangle {
                            Layout.preferredWidth: 4
                            Layout.fillHeight: true
                            Layout.minimumHeight: 22
                            radius: 2
                            color: modelData.color || "#00d4ff"
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            Controls.Label {
                                Layout.fillWidth: true
                                text: modelData.title
                                font.pixelSize: 11
                                font.weight: Font.Medium
                                color: "#eef2ff"
                                elide: Text.ElideRight
                            }
                            Controls.Label {
                                Layout.fillWidth: true
                                text: (modelData.allDay ? "All day" : (modelData.startTime + (modelData.endTime ? " – " + modelData.endTime : "")))
                                    + (modelData.location ? ("  •  " + modelData.location) : "")
                                font.pixelSize: 10
                                color: "#8c97b8"
                                elide: Text.ElideRight
                            }
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: modelData.link ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: {
                            if (modelData.link) Qt.openUrlExternally(modelData.link)
                        }
                    }
                }
            }
        }
    }
}
