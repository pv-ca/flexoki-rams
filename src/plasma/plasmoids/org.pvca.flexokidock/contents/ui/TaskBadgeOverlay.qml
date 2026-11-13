/*
    SPDX-FileCopyrightText: 2016 Kai Uwe Broulik <kde@privat.broulik.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid

// Overlay the badge directly. A mask around it would expose a hard dark ring.
Item {
    id: root

    readonly property bool shiftBadgeDown: (Plasmoid.pluginName === "org.pvca.flexokidock") && task.audioStreamIcon !== null

    Badge {
        anchors.right: parent.right
        y: 1 + (root.shiftBadgeDown ? (icon.height / 2) : 0)

        Behavior on y {
            NumberAnimation { duration: Kirigami.Units.longDuration }
        }

        height: Math.round(Math.max(Kirigami.Units.iconSizes.small,
                                    Math.min(Kirigami.Units.iconSizes.smallMedium, icon.paintedHeight * 0.30)))
        visible: task.smartLauncherItem.countVisible
        number: task.smartLauncherItem.count
    }
}
