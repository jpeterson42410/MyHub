import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

Rectangle {
    id: root
    property var authStatus: ({ connected: false })
    property var tasksData: ({ connected: false, lists: [] })
    property int selectedListIndex: 0

    signal addTaskRequested(string listId, string title)
    signal toggleTaskRequested(string listId, string taskId, bool completed)
    signal deleteTaskRequested(string listId, string taskId)

    radius: 14
    color: "#1b1e2b"
    border.color: "#2c324a"
    border.width: 1
    implicitHeight: col.implicitHeight + 24

    readonly property var activeList: {
        if (!tasksData || !tasksData.lists || tasksData.lists.length === 0) return null
        var idx = Math.min(selectedListIndex, tasksData.lists.length - 1)
        return tasksData.lists[idx]
    }

    ColumnLayout {
        id: col
        anchors.fill: parent
        anchors.margins: 12
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            Controls.Label {
                text: "✅  Google Tasks"
                font.pixelSize: 13
                font.weight: Font.DemiBold
                color: "#00f5a0"
            }
            Item { Layout.fillWidth: true }
            Controls.Label {
                visible: root.activeList !== null
                text: root.activeList ? (root.activeList.tasks.filter(t => !t.completed).length + " open") : ""
                font.pixelSize: 10
                color: "#8892b0"
            }
        }

        // Task list switcher pills (if > 1 list)
        Flow {
            Layout.fillWidth: true
            spacing: 4
            visible: root.tasksData && root.tasksData.lists && root.tasksData.lists.length > 1

            Repeater {
                model: root.tasksData ? root.tasksData.lists : []
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    implicitWidth: pillLbl.implicitWidth + 14
                    implicitHeight: 22
                    radius: 11
                    color: index === root.selectedListIndex ? "#00f5a0" : "#131622"
                    border.color: index === root.selectedListIndex ? "#00f5a0" : "#2c324a"
                    border.width: 1

                    Controls.Label {
                        id: pillLbl
                        anchors.centerIn: parent
                        text: modelData.title
                        font.pixelSize: 10
                        font.weight: Font.DemiBold
                        color: index === root.selectedListIndex ? "#0b0e18" : "#aeb8d6"
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.selectedListIndex = index
                    }
                }
            }
        }

        // Add task input
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            visible: root.authStatus.connected && root.activeList !== null

            Controls.TextField {
                id: newTaskField
                Layout.fillWidth: true
                placeholderText: "Add a task..."
                font.pixelSize: 11
                onAccepted: {
                    if (text.trim().length > 0 && root.activeList) {
                        root.addTaskRequested(root.activeList.id, text.trim())
                        text = ""
                    }
                }
            }

            Controls.Button {
                text: "+"
                implicitWidth: 32
                enabled: newTaskField.text.trim().length > 0 && root.activeList !== null
                onClicked: {
                    root.addTaskRequested(root.activeList.id, newTaskField.text.trim())
                    newTaskField.text = ""
                }
            }
        }

        // Status / empty text
        Controls.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            visible: !root.authStatus.connected || Boolean(root.tasksData && root.tasksData.error) || (root.activeList && root.activeList.tasks.length === 0)
            text: !root.authStatus.connected
                ? "Connect Google in the Calendar card above to sync your Tasks."
                : (root.tasksData && root.tasksData.error)
                    ? root.tasksData.error
                    : "All caught up! Add a task above."
            font.pixelSize: 11
            color: (root.tasksData && root.tasksData.error) ? "#ff6b81" : "#7f8aa8"
        }

        // Task items
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4
            visible: root.activeList !== null && root.activeList.tasks.length > 0

            Repeater {
                model: root.activeList ? root.activeList.tasks.slice(0, 50) : []
                delegate: Rectangle {
                    required property var modelData
                    readonly property int taskDepth: modelData.depth || 0
                    readonly property bool isSubtask: taskDepth > 0

                    Layout.fillWidth: true
                    Layout.leftMargin: Math.min(taskDepth, 3) * 18
                    implicitHeight: taskRow.implicitHeight + (isSubtask ? 6 : 10)
                    radius: isSubtask ? 6 : 8
                    color: isSubtask ? "#0f121d" : "#131622"
                    border.color: isSubtask ? "#1f263d" : "#232940"
                    border.width: 1

                    RowLayout {
                        id: taskRow
                        anchors.fill: parent
                        anchors.margins: isSubtask ? 4 : 5
                        spacing: 6

                        Controls.Label {
                            visible: isSubtask
                            text: "↳"
                            font.pixelSize: 11
                            color: "#00f5a0"
                            opacity: 0.7
                        }

                        Controls.CheckBox {
                            checked: modelData.completed
                            onToggled: root.toggleTaskRequested(modelData.listId, modelData.id, checked)
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            Controls.Label {
                                Layout.fillWidth: true
                                text: modelData.title
                                font.pixelSize: isSubtask ? 10 : 11
                                font.strikeout: modelData.completed
                                color: modelData.completed ? "#6d7794" : (isSubtask ? "#cfd8f6" : "#eef2ff")
                                wrapMode: Text.WordWrap
                            }
                            Controls.Label {
                                visible: Boolean(modelData.due)
                                text: "Due " + modelData.due
                                font.pixelSize: 9
                                color: "#ffbe0b"
                            }
                        }

                        Controls.ToolButton {
                            text: "✕"
                            font.pixelSize: 10
                            implicitWidth: 24
                            implicitHeight: 24
                            opacity: 0.6
                            onClicked: root.deleteTaskRequested(modelData.listId, modelData.id)
                        }
                    }
                }
            }
        }
    }
}
