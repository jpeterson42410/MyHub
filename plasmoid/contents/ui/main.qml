import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.plasma.plasmoid
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    property var weatherData: null
    property var moonData: null
    property var fortuneData: null
    property var newsData: ({ sources: [], articles: [] })
    property var authStatus: ({ hasCredentials: false, connected: false, inProgress: false, lastError: null })
    property var calendarData: ({ connected: false, eventsByDate: ({}) })
    property var tasksData: ({ connected: false, lists: [] })
    property bool newsLoading: false
    property bool backendOffline: false
    property bool showSettings: false
    property var settingsData: ({ weather: ({ name: "" }), feeds: [] })

    Api { id: api }

    function loadSettings() {
        api.getJson("/api/settings", function(data) { root.settingsData = data })
    }

    function loadWeather(force) {
        api.getJson("/api/weather" + (force ? "?refresh=1" : ""), function(data) {
            root.backendOffline = false
            root.weatherData = data
        }, function() { root.backendOffline = true })
    }

    function loadMoon() {
        api.getJson("/api/moon", function(data) { root.moonData = data })
    }

    function loadFortune(reroll) {
        api.getJson("/api/fortune" + (reroll ? "?reroll=1" : ""), function(data) { root.fortuneData = data })
    }

    function loadNews(force) {
        root.newsLoading = true
        api.getJson("/api/news" + (force ? "?refresh=1" : ""), function(data) {
            root.newsData = data
            root.newsLoading = false
        }, function() { root.newsLoading = false })
    }

    function loadAuthAndGoogle(year, month, force) {
        api.getJson("/api/auth/status", function(st) {
            root.backendOffline = false
            root.authStatus = st
            if (st.connected) {
                loadCalendar(year, month, force)
                loadTasks(force)
            }
        }, function() { root.backendOffline = true })
    }

    function loadCalendar(year, month, force) {
        var q = "?year=" + year + "&month=" + month + (force ? "&refresh=1" : "")
        api.getJson("/api/calendar" + q, function(data) { root.calendarData = data })
    }

    function loadTasks(force) {
        api.getJson("/api/tasks" + (force ? "?refresh=1" : ""), function(data) { root.tasksData = data })
    }

    function refreshAll(force) {
        var now = new Date()
        loadWeather(force)
        loadMoon()
        if (!root.fortuneData) loadFortune(false)
        loadNews(force)
        loadSettings()
        loadAuthAndGoogle(now.getFullYear(), now.getMonth() + 1, force)
    }

    Component.onCompleted: refreshAll(false)

    // Periodic refresh every 15 minutes
    Timer {
        interval: 15 * 60 * 1000
        running: true
        repeat: true
        onTriggered: root.refreshAll(false)
    }

    // Poll while OAuth browser sign-in is in progress
    Timer {
        id: authPollTimer
        interval: 2000
        running: root.authStatus.inProgress
        repeat: true
        onTriggered: {
            var now = new Date()
            root.loadAuthAndGoogle(now.getFullYear(), now.getMonth() + 1, true)
        }
    }

    onExpandedChanged: {
        if (root.expanded) refreshAll(false)
    }

    // Compact icon on the top panel: weather icon + temp + moon emoji
    compactRepresentation: Item {
        Layout.minimumWidth: compactRow.implicitWidth + 12
        Layout.preferredWidth: compactRow.implicitWidth + 12
        Layout.fillHeight: true

        RowLayout {
            id: compactRow
            anchors.centerIn: parent
            spacing: 5

            Controls.Label {
                text: root.weatherData ? root.weatherData.icon : "⛅"
                font.pixelSize: 15
            }
            Controls.Label {
                text: root.weatherData ? (root.weatherData.temp + "°") : "Hub"
                font.pixelSize: 12
                font.weight: Font.DemiBold
                color: Kirigami.Theme.textColor
            }
            Controls.Label {
                text: root.moonData ? root.moonData.emoji : "🌙"
                font.pixelSize: 13
            }
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: root.expanded = !root.expanded
        }
    }

    // Wide KWELEVEN-style all-in-one dashboard popup
    fullRepresentation: Rectangle {
        Layout.preferredWidth: 980
        Layout.preferredHeight: 680
        Layout.minimumWidth: 820
        Layout.minimumHeight: 540
        color: "#111420"
        radius: 14

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 10

            // Top bar
            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Controls.Label {
                    text: "✦  MyHub Plasma"
                    font.pixelSize: 15
                    font.weight: Font.Bold
                    color: "#00d4ff"
                }

                Rectangle {
                    implicitWidth: statusLbl.implicitWidth + 14
                    implicitHeight: 20
                    radius: 10
                    color: root.backendOffline ? "#3a1b24" : (root.authStatus.connected ? "#133029" : "#2b2538")
                    Controls.Label {
                        id: statusLbl
                        anchors.centerIn: parent
                        text: root.backendOffline
                            ? "Backend offline"
                            : (root.authStatus.connected ? "● Google Connected" : "○ Google Not Connected")
                        font.pixelSize: 10
                        font.weight: Font.DemiBold
                        color: root.backendOffline ? "#ff6b81" : (root.authStatus.connected ? "#00f5a0" : "#c77dff")
                    }
                }

                Item { Layout.fillWidth: true }

                Controls.ToolButton {
                    text: root.showSettings ? "← Hub" : "⚙ Settings"
                    font.pixelSize: 11
                    onClicked: {
                        root.showSettings = !root.showSettings
                        if (root.showSettings) root.loadSettings()
                    }
                }

                Controls.ToolButton {
                    text: "↻ Refresh All"
                    font.pixelSize: 11
                    onClicked: root.refreshAll(true)
                }
            }

            // Settings view (when toggled)
            SettingsPanel {
                id: settingsPanel
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: root.showSettings
                settingsData: root.settingsData
                authStatus: root.authStatus
                onBackRequested: root.showSettings = false
                onAddFeedRequested: (title, url, color) => {
                    settingsPanel.busyAddingFeed = true
                    settingsPanel.feedFeedback = ""
                    api.postJson("/api/settings/feeds", { title: title, url: url, color: color }, function(resp) {
                        settingsPanel.busyAddingFeed = false
                        if (resp.ok) {
                            settingsPanel.feedFeedbackError = false
                            settingsPanel.feedFeedback = "Added " + resp.feed.title + " (" + resp.itemCount + " articles)"
                            root.loadSettings()
                            root.loadNews(true)
                        } else {
                            settingsPanel.feedFeedbackError = true
                            settingsPanel.feedFeedback = resp.error || "Failed to add feed"
                        }
                    }, function(err) {
                        settingsPanel.busyAddingFeed = false
                        settingsPanel.feedFeedbackError = true
                        settingsPanel.feedFeedback = "Error: " + err
                    })
                }
                onDeleteFeedRequested: (feedId) => {
                    api.postJson("/api/settings/feeds/delete", { id: feedId }, function(resp) {
                        if (resp.ok) {
                            settingsPanel.feedFeedbackError = false
                            settingsPanel.feedFeedback = "Removed feed."
                            root.loadSettings()
                            root.loadNews(true)
                        }
                    })
                }
                onUpdateWeatherRequested: (query) => {
                    settingsPanel.weatherFeedback = "Looking up city..."
                    settingsPanel.weatherFeedbackError = false
                    api.postJson("/api/settings/weather", { query: query }, function(resp) {
                        if (resp.ok) {
                            settingsPanel.weatherFeedbackError = false
                            settingsPanel.weatherFeedback = "Updated to " + resp.weather.name
                            root.loadSettings()
                            root.loadWeather(true)
                        } else {
                            settingsPanel.weatherFeedbackError = true
                            settingsPanel.weatherFeedback = resp.error || "City not found"
                        }
                    })
                }
                onDisconnectGoogleRequested: {
                    api.postJson("/api/auth/disconnect", {}, function() {
                        var now = new Date()
                        root.calendarData = { connected: false, eventsByDate: {} }
                        root.tasksData = { connected: false, lists: [] }
                        root.loadAuthAndGoogle(now.getFullYear(), now.getMonth() + 1, true)
                    })
                }
            }

            // Two-column dashboard body
            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: !root.showSettings
                spacing: 12

                // Left column: Weather+Moon, Fortune, Calendar (Month+Day), Tasks
                Controls.ScrollView {
                    Layout.preferredWidth: 420
                    Layout.fillHeight: true
                    contentWidth: availableWidth
                    clip: true

                    ColumnLayout {
                        width: parent.width - 10
                        spacing: 10

                        WeatherMoonCard {
                            Layout.fillWidth: true
                            weather: root.weatherData
                            moon: root.moonData
                            onRefreshRequested: {
                                root.loadWeather(true)
                                root.loadMoon()
                            }
                        }

                        FortuneCard {
                            Layout.fillWidth: true
                            fortune: root.fortuneData
                            onRerollRequested: root.loadFortune(true)
                        }

                        CalendarCard {
                            id: calCard
                            Layout.fillWidth: true
                            authStatus: root.authStatus
                            calendarData: root.calendarData
                            onMonthChanged: (y, m) => root.loadCalendar(y, m, false)
                            onSaveCredentialsRequested: (cid, csec) => {
                                api.postJson("/api/auth/credentials", { clientId: cid, clientSecret: csec }, function() {
                                    api.postJson("/api/auth/start", {}, function() {
                                        root.loadAuthAndGoogle(calCard.viewYear, calCard.viewMonth, true)
                                    })
                                })
                            }
                            onConnectGoogleRequested: {
                                api.postJson("/api/auth/start", {}, function() {
                                    root.loadAuthAndGoogle(calCard.viewYear, calCard.viewMonth, true)
                                })
                            }
                            onCreateEventRequested: (title, dateStr, startTime, allDay) => {
                                api.postJson("/api/calendar/event", {
                                    title: title,
                                    date: dateStr,
                                    startTime: startTime,
                                    allDay: allDay
                                }, function() {
                                    root.loadCalendar(calCard.viewYear, calCard.viewMonth, true)
                                })
                            }
                        }

                        TasksCard {
                            Layout.fillWidth: true
                            authStatus: root.authStatus
                            tasksData: root.tasksData
                            onAddTaskRequested: (listId, title) => {
                                api.postJson("/api/tasks", { listId: listId, title: title }, function() {
                                    root.loadTasks(true)
                                })
                            }
                            onToggleTaskRequested: (listId, taskId, completed) => {
                                api.postJson("/api/tasks/toggle", { listId: listId, taskId: taskId, completed: completed }, function() {
                                    root.loadTasks(true)
                                })
                            }
                            onDeleteTaskRequested: (listId, taskId) => {
                                api.postJson("/api/tasks/delete", { listId: listId, taskId: taskId }, function() {
                                    root.loadTasks(true)
                                })
                            }
                        }
                    }
                }

                // Right column: 2-column Shuffled News grid
                Controls.ScrollView {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    contentWidth: availableWidth
                    clip: true

                    NewsPanel {
                        width: parent.width - 10
                        newsData: root.newsData
                        loading: root.newsLoading
                        onRefreshRequested: root.loadNews(true)
                    }
                }
            }
        }
    }
}
