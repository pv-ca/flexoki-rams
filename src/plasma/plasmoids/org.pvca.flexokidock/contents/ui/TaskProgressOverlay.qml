/*
    SPDX-FileCopyrightText: 2016 Kai Uwe Broulik <kde@privat.broulik.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Templates as T

import org.kde.kirigami as Kirigami

// A thin bar with a track of its own, so it reads over any icon.
T.ProgressBar {
    id: control

    implicitHeight: 6
    hoverEnabled: false
    padding: 1

    from: 0
    to: 100
    value: task.smartLauncherItem.progress

    background: Rectangle {
        radius: height / 2
        color: Kirigami.Theme.backgroundColor
    }

    contentItem: Item {
        LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
        LayoutMirroring.childrenInherit: true

        Rectangle {
            anchors.left: parent.left
            width: Math.max(height, parent.width * control.position)
            height: parent.height
            radius: height / 2
            color: Kirigami.Theme.highlightColor
        }
    }
}
