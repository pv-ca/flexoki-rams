/*
    SPDX-FileCopyrightText: 2017 Kai Uwe Broulik <kde@privat.broulik.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

import org.kde.plasma.plasmoid
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg

Item {
    id: audioStreamIconBox

    width: Math.round(Math.min(Math.min(iconBox.width, iconBox.height) * 0.4, Kirigami.Units.iconSizes.smallMedium))
    height: width
    anchors {
        top: frame.top
        right: frame.right
        rightMargin: frame.margins.right
        topMargin: Math.round(frame.margins.top * indicatorScale)
    }

    readonly property real indicatorScale: 1.2

    // iconBox is z: 1 (100 when highlighted) in Task.qml; at the default z of 0 the app icon painted over this badge.
    z: iconBox.z + 1

    // Magnified with the icon, from the same point. Standing still, it ended up near the middle of the magnified icon,
    // where a click meant for the app muted it.
    transform: Scale {
        origin.x: iconBox.x + iconBox.width / 2 - audioStreamIconBox.x
        origin.y: iconBox.y + iconBox.height - audioStreamIconBox.y
        xScale: task.zoomFactor
        yScale: task.zoomFactor
    }

    // The whole plate answers the mouse, not only the speaker on it.
    containmentMask: QtObject {
        function contains(point: point): bool {
            return Math.hypot(point.x - audioStreamIconBox.width / 2, point.y - audioStreamIconBox.height / 2) <= plate.width / 2;
        }
    }

    activeFocusOnTab: true

    // Using States rather than a simple Behavior we can apply different transitions,
    // which allows us to delay showing the icon but hide it instantly still.
    states: [
        State {
            name: "playing"
            when: task.playingAudio && !task.muted
            PropertyChanges {
                audioStreamIconBox.opacity: 1
                audioStreamIcon.source: "audio-volume-high-symbolic" + (Application.layoutDirection === Qt.RightToLeft ? "-rtl" : "")
            }
        },
        State {
            name: "muted"
            when: task.muted
            PropertyChanges {
                audioStreamIconBox.opacity: 1
                audioStreamIcon.source: "audio-volume-muted-symbolic" + (Application.layoutDirection === Qt.RightToLeft ? "-rtl" : "")
            }
        }
    ]

    transitions: [
        Transition {
             from: ""
             to: "playing"
             SequentialAnimation {
                 // Delay showing the play indicator so we don't flash it for brief sounds.
                 PauseAnimation {
                     duration: !task.delayAudioStreamIndicator ? 0 : 2000
                 }
                 NumberAnimation {
                     property: "opacity"
                     duration: Kirigami.Units.longDuration
                 }
             }
        },
        Transition {
             from: ""
             to: "muted"
             SequentialAnimation {
                 NumberAnimation {
                     property: "opacity"
                     duration: Kirigami.Units.longDuration
                 }
             }
        },
        Transition {
             to: ""
             NumberAnimation {
                 property: "opacity"
                 duration: Kirigami.Units.longDuration
             }
        }
    ]

    opacity: 0
    visible: opacity > 0

    Keys.onReturnPressed: event => toggleMuted()
    Keys.onEnterPressed: event => Keys.returnPressed(event);
    Keys.onSpacePressed: event => Keys.returnPressed(event);

    Accessible.checkable: true
    Accessible.checked: task.muted
    Accessible.name: task.muted ? i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@action:button", "Unmute") : i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@action:button", "Mute")
    Accessible.description: task.muted ? i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@info:tooltip %1 is the window title", "Unmute %1", model.display) : i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@info:tooltip %1 is the window title", "Mute %1", model.display)
    Accessible.role: Accessible.Button

    HoverHandler {
        id: hoverHandler
        enabled: Plasmoid.configuration.interactiveMute
    }

    TapHandler {
        id: tapHandler
        gesturePolicy: TapHandler.ReleaseWithinBounds // Exclusive grab
        enabled: Plasmoid.configuration.interactiveMute
        onTapped: (eventPoint, button) => toggleMuted()
    }

    // A symbolic icon is drawn in the text color, which disappears on a white app tile (Edge, Chrome). The shell plate
    // behind it keeps the speaker readable on any icon, like a badge.
    Rectangle {
        id: plate
        anchors.centerIn: audioStreamIcon
        width: audioStreamIcon.width + 6
        height: width
        radius: width / 2
        color: Qt.alpha(Kirigami.Theme.backgroundColor, 0.92)
        border.width: 1
        border.color: Qt.alpha(Kirigami.Theme.textColor, ShellMaterial.borderOpacity)
    }

    PlasmaExtras.Highlight {
        anchors.fill: audioStreamIcon
        hovered: hoverHandler.hovered || parent.activeFocus
        pressed: tapHandler.pressed
    }

    Item {
        id: audioStreamIcon

        property alias source: speaker.source

        // Need audio indicator twice, to keep iconBox in the center.
        readonly property real requiredSpace: Math.min(iconBox.width, iconBox.height)
            + Math.min(Math.min(iconBox.width, iconBox.height), Kirigami.Units.iconSizes.smallMedium) * 2

        Kirigami.Icon {
            id: speaker

            // Rasterized at the peak size while magnified and scaled back down, like the app icon in Task.qml: the
            // transform above would stretch the rest-size texture.
            width: task.zoomFactor > 1.001 ? Math.round(parent.width * (1 + tasksRoot.effectiveMagnification)) : parent.width
            height: width
            scale: width > 0 ? parent.width / width : 1
            anchors.centerIn: parent
            source: "audio-volume-high-symbolic" + (Application.layoutDirection === Qt.RightToLeft ? "-rtl" : "")
            selected: tapHandler.pressed
        }

        height: Math.round(Math.min(parent.height * audioStreamIconBox.indicatorScale, Kirigami.Units.iconSizes.smallMedium))
        width: height

        anchors {
            verticalCenter: parent.verticalCenter
            horizontalCenter: parent.horizontalCenter
        }

        states: [
            State {
                name: "verticalIconsOnly"
                when: tasks.vertical && frame.width < audioStreamIcon.requiredSpace

                PropertyChanges {
                    audioStreamIconBox.anchors.rightMargin: Math.round(frame.margins.right * indicatorScale)
                }
            },

            State {
                name: "horizontal"
                when: frame.width > audioStreamIcon.requiredSpace

                AnchorChanges {
                    target: audioStreamIconBox

                    anchors.top: undefined
                    anchors.verticalCenter: frame.verticalCenter
                }

                PropertyChanges {
                    audioStreamIconBox.width: Kirigami.Units.iconSizes.roundedIconSize(Math.min(Math.min(iconBox.width, iconBox.height), Kirigami.Units.iconSizes.smallMedium))
                    audioStreamIcon.height: audioStreamIcon.parent.height
                    audioStreamIcon.width: audioStreamIcon.parent.width
                }
            },

            State {
                name: "vertical"
                when: frame.height > audioStreamIcon.requiredSpace

                AnchorChanges {
                    target: audioStreamIconBox

                    anchors.right: undefined
                    anchors.horizontalCenter: frame.horizontalCenter
                }

                PropertyChanges {
                    audioStreamIconBox.anchors.topMargin: frame.margins.top
                    audioStreamIconBox.width: Kirigami.Units.iconSizes.roundedIconSize(Math.min(Math.min(iconBox.width, iconBox.height), Kirigami.Units.iconSizes.smallMedium))
                    audioStreamIcon.height: audioStreamIcon.parent.height
                    audioStreamIcon.width: audioStreamIcon.parent.width
                }
            }
        ]
    }
}
