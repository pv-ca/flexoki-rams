// Flexoki-Rams login screen for SDDM (Qt 6).
// Plain QtQuick only: no blur, shaders, video or extra modules, so it starts and types fast.
import QtQml
import QtQuick
import QtQuick.Window
import SddmComponents 2.0

Rectangle {
    id: root
    width: 1600
    height: 1000
    color: "#100F0F"

    readonly property color textColor: "#CECDC3"
    readonly property color mutedColor: "#878580"
    readonly property color fieldColor: "#1C1B1A"
    readonly property color borderColor: "#343331"
    readonly property color accentColor: "#4385BE"
    readonly property color errorColor: "#D14D41"

    property int userIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0

    property string error: ""
    readonly property bool typedUser: userModel.count === 0  // hidden or network users: type the name

    TextConstants { id: texts }

    function cycleUser(step) {
        if (userModel.count > 0)
            root.userIndex = (root.userIndex + step + userModel.count) % userModel.count
    }

    // Read names out of the SDDM models (a hidden ListView would create no delegates).
    Instantiator { id: users; model: userModel
        delegate: QtObject { required property string name; required property string realName
            readonly property string login: name; readonly property string label: realName || name } }
    Instantiator { id: sessions; model: sessionModel
        delegate: QtObject { required property string name; readonly property string label: name } }
    // users.count makes these re-read once the objects exist; objectAt() alone does not notify
    readonly property var currentUser: users.count, users.objectAt(root.userIndex)
    readonly property var currentSession: sessions.count, sessions.objectAt(root.sessionIndex)

    Image {
        anchors.fill: parent
        visible: !!config.background
        source: config.background || ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        sourceSize: Qt.size(Screen.width, Screen.height)
    }

    // A click anywhere gives the keyboard back to the login fields.
    MouseArea {
        anchors.fill: parent
        onClicked: (root.typedUser && !userName.text ? userName : password).forceActiveFocus()
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            password.text = ""
            root.error = texts.loginFailed
            password.forceActiveFocus()
        }
    }

    function login() {
        root.error = ""
        const name = root.typedUser ? userName.text : (root.currentUser ? root.currentUser.login : "")
        if (name)
            sddm.login(name, password.text, root.sessionIndex)
    }

    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height * 0.28
        spacing: 0

        Text {
            id: clock
            anchors.horizontalCenter: parent.horizontalCenter
            color: root.textColor
            font.pixelSize: 96
            font.weight: Font.Light
            font.letterSpacing: -3
            text: Qt.formatTime(new Date(), "HH:mm")
        }
        Text {
            id: date
            anchors.horizontalCenter: parent.horizontalCenter
            color: root.mutedColor
            font.pixelSize: 17
            text: Qt.locale().toString(new Date(), "dddd, d MMMM")
        }

        Item { width: 1; height: 64 }

        TextInput {
            id: userName
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.typedUser
            width: 280
            horizontalAlignment: TextInput.AlignHCenter
            color: root.textColor
            font.pixelSize: 17
            font.weight: Font.DemiBold
            KeyNavigation.tab: password
            Keys.onReturnPressed: password.forceActiveFocus()
            Text {
                anchors.centerIn: parent
                visible: !userName.text
                color: "#6F6E69"
                font: userName.font
                text: texts.userName
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: !root.typedUser
            color: root.textColor
            font.pixelSize: 17
            font.weight: Font.DemiBold
            text: root.currentUser ? root.currentUser.label : ""
            // more than one user: click or Up/Down to change
            MouseArea {
                anchors.fill: parent
                enabled: userModel.count > 1
                cursorShape: Qt.PointingHandCursor
                onClicked: root.cycleUser(1)
            }
        }

        Item { width: 1; height: 14 }

        Rectangle {
            id: field
            anchors.horizontalCenter: parent.horizontalCenter
            width: 280
            height: 40
            radius: 8
            color: root.fieldColor
            border.width: 1
            border.color: password.activeFocus ? root.accentColor : root.borderColor

            TextInput {
                id: password
                anchors.fill: parent
                anchors.leftMargin: 14
                anchors.rightMargin: 40
                verticalAlignment: TextInput.AlignVCenter
                color: root.textColor
                font.pixelSize: 15
                echoMode: TextInput.Password
                passwordCharacter: "•"
                clip: true
                focus: true
                Keys.onReturnPressed: root.login()
                Keys.onEnterPressed: root.login()
                Keys.onUpPressed: root.cycleUser(-1)
                Keys.onDownPressed: root.cycleUser(1)
                onTextChanged: root.error = ""

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    visible: !password.text
                    color: "#6F6E69"
                    font.pixelSize: 15
                    text: texts.password
                }
            }

            Image {
                anchors.right: parent.right
                anchors.rightMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                width: 20; height: 20
                sourceSize: Qt.size(40, 40)
                source: "icones/go-next.svg"
                opacity: password.text ? 1 : 0.35
                MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: root.login() }
            }
        }

        Item { width: 1; height: 14 }

        Text {
            id: message
            anchors.horizontalCenter: parent.horizontalCenter
            height: 20
            color: root.errorColor
            font.pixelSize: 14
            text: root.error || (keyboard.capsLock ? texts.capslockWarning : "")
        }
    }

    // Session: one quiet line, click to change.
    Text {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 32
        color: sessionArea.containsMouse ? root.textColor : root.mutedColor
        font.pixelSize: 14
        text: root.currentSession ? root.currentSession.label : ""
        MouseArea {
            id: sessionArea
            anchors.fill: parent
            anchors.margins: -8
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: if (sessionModel.count > 0) root.sessionIndex = (root.sessionIndex + 1) % sessionModel.count
        }
    }

    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 32
        spacing: 24

        Repeater {
            model: [
                { icon: "system-suspend", enabled: sddm.canSuspend, action: function () { sddm.suspend() } },
                { icon: "system-reboot", enabled: sddm.canReboot, action: function () { sddm.reboot() } },
                { icon: "system-shutdown", enabled: sddm.canPowerOff, action: function () { sddm.powerOff() } }
            ]
            delegate: Image {
                required property var modelData
                visible: modelData.enabled
                width: 22; height: 22
                sourceSize: Qt.size(44, 44)
                source: "icones/" + modelData.icon + ".svg"
                opacity: area.containsMouse ? 1 : 0.55
                MouseArea { id: area; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true; onClicked: modelData.action() }
            }
        }
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: {
            const now = new Date()
            clock.text = Qt.formatTime(now, "HH:mm")
            date.text = Qt.locale().toString(now, "dddd, d MMMM")
        }
    }

    Component.onCompleted: (root.typedUser ? userName : password).forceActiveFocus()
}
