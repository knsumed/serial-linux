// Serial Linux login screen. Plain QtQuick on purpose: it needs nothing
// beyond what sddm itself depends on.
import QtQuick
import SddmComponents 2.0

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: config.panel

    property int sessionIndex: sessionModel.lastIndex
    property string message: ""

    TextConstants { id: textConstants }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.message = textConstants.loginFailed
            password.text = ""
            password.forceActiveFocus()
        }
        function onLoginSucceeded() { root.message = "" }
    }

    function login() {
        root.message = ""
        sddm.login(username.text, password.text, root.sessionIndex)
    }

    Image {
        anchors.fill: parent
        source: config.background
        fillMode: Image.PreserveAspectCrop
        smooth: false
    }

    Rectangle {
        id: panel
        width: 360
        height: column.height + 56
        anchors.right: parent.right
        anchors.rightMargin: parent.width * 0.06
        anchors.verticalCenter: parent.verticalCenter
        color: config.panel
        opacity: 0.94
        border.color: config.accent
        border.width: 1

        Column {
            id: column
            width: parent.width - 56
            anchors.centerIn: parent
            spacing: 14

            Text {
                text: "Serial Linux"
                color: config.text
                font.pixelSize: 26
                font.bold: true
            }
            Text {
                text: "present day, present time"
                color: config.accent
                font.pixelSize: 13
            }
            Item { width: 1; height: 6 }

            Rectangle {
                width: parent.width; height: 38
                color: config.field
                border.color: username.activeFocus ? config.accent : "transparent"
                TextInput {
                    id: username
                    anchors.fill: parent
                    anchors.margins: 9
                    text: userModel.lastUser
                    color: config.text
                    font.pixelSize: 15
                    clip: true
                    KeyNavigation.tab: password
                    onAccepted: password.forceActiveFocus()
                    Text {
                        text: textConstants.userName
                        color: config.accent
                        opacity: 0.6
                        font.pixelSize: 15
                        visible: username.text === ""
                    }
                }
            }
            Rectangle {
                width: parent.width; height: 38
                color: config.field
                border.color: password.activeFocus ? config.accent : "transparent"
                TextInput {
                    id: password
                    anchors.fill: parent
                    anchors.margins: 9
                    color: config.text
                    font.pixelSize: 15
                    echoMode: TextInput.Password
                    clip: true
                    KeyNavigation.tab: loginButton
                    KeyNavigation.backtab: username
                    onAccepted: root.login()
                    Text {
                        text: textConstants.password
                        color: config.accent
                        opacity: 0.6
                        font.pixelSize: 15
                        visible: password.text === ""
                    }
                }
            }

            Rectangle {
                id: loginButton
                width: parent.width; height: 38
                color: loginArea.containsMouse || activeFocus ? config.text : config.accent
                Text {
                    anchors.centerIn: parent
                    text: textConstants.login
                    color: config.panel
                    font.pixelSize: 15
                    font.bold: true
                }
                Keys.onReturnPressed: root.login()
                Keys.onSpacePressed: root.login()
                KeyNavigation.backtab: password
                MouseArea {
                    id: loginArea
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: root.login()
                }
            }

            Text {
                width: parent.width
                text: root.message
                color: config.error
                font.pixelSize: 13
                wrapMode: Text.WordWrap
                visible: text !== ""
            }

            // session picker: click to cycle through the installed sessions
            Text {
                width: parent.width
                color: config.accent
                font.pixelSize: 13
                elide: Text.ElideRight
                text: textConstants.session + ": " + sessionName.text + (sessionModel.rowCount() > 1 ? "  ›" : "")
                MouseArea {
                    anchors.fill: parent
                    onClicked: root.sessionIndex = (root.sessionIndex + 1) % sessionModel.rowCount()
                }
            }
            Row {
                spacing: 18
                Text {
                    text: textConstants.reboot
                    color: config.accent; font.pixelSize: 13
                    visible: sddm.canReboot
                    MouseArea { anchors.fill: parent; onClicked: sddm.reboot() }
                }
                Text {
                    text: textConstants.shutdown
                    color: config.accent; font.pixelSize: 13
                    visible: sddm.canPowerOff
                    MouseArea { anchors.fill: parent; onClicked: sddm.powerOff() }
                }
            }
        }
    }

    // resolves the name of the selected session from the model
    Repeater {
        model: sessionModel
        Item {
            visible: false
            property string label: name
            property bool current: index === root.sessionIndex
            onCurrentChanged: if (current) sessionName.text = label
            Component.onCompleted: if (current) sessionName.text = label
        }
    }
    Text { id: sessionName; visible: false }

    Component.onCompleted: {
        if (username.text === "") username.forceActiveFocus()
        else password.forceActiveFocus()
    }
}
