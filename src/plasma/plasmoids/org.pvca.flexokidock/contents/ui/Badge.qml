/*
    SPDX-FileCopyrightText: 2018 Kai Uwe Broulik <kde@privat.broulik.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Effects

import org.kde.plasma.components as PlasmaComponents3
import org.kde.kirigami as Kirigami

// Flexoki–Rams ivory badge: opaque warm surface and proportional tabular digits.
Item {
    id: badgeRect

    property alias text: label.text
    property alias textColor: label.color
    property int number: 0

    implicitWidth: Math.max(height, Math.ceil(capsuleMetrics.advanceWidth + Kirigami.Units.smallSpacing * 2)) // Add some padding around.
    implicitHeight: Kirigami.Units.iconSizes.small + Kirigami.Units.smallSpacing

    readonly property real radius: height / 2

    readonly property color badgeSurface: "#F2F0E5"
    readonly property color badgeForeground: "#100F0F"

    // Only the capsule is the shadow source; text stays in the scene graph.
    MultiEffect {
        anchors.fill: surface
        source: surface
        shadowEnabled: true
        shadowColor: "#100F0F" // Flexoki black
        shadowOpacity: 0.30
        shadowBlur: 0.80
        blurMax: 8
        shadowVerticalOffset: 2
        shadowHorizontalOffset: 0
    }

    Rectangle {
        id: surface
        anchors.fill: parent
        radius: badgeRect.radius
        color: badgeRect.badgeSurface
        antialiasing: true
    }

    TextMetrics {
        id: capsuleMetrics
        text: label.text
        font.family: label.font.family
        font.weight: label.font.weight
        font.features: { "tnum": 1 }
        font.pixelSize: Math.round(badgeRect.height * 0.60)
    }

    // Number
    PlasmaComponents3.Label {
        id: label
        anchors.centerIn: parent
        width: badgeRect.width - Kirigami.Units.smallSpacing * 2
        height: badgeRect.height
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        color: badgeRect.badgeForeground
        font.family: "SF Pro Text"
        font.features: { "tnum": 1 }
        font.pixelSize: Math.round(badgeRect.height * 0.66)
        font.weight: Font.DemiBold
        wrapMode: Text.NoWrap
        text: {
            if (badgeRect.number < 0) {
                return i18nc("Invalid number of new messages, overlay, keep short", "—");
            } else if (badgeRect.number > 99) {
                return i18nc("Over 99 new messages, overlay, keep short", "99+");
            } else {
                return badgeRect.number.toLocaleString(Qt.locale(), 'f', 0);
            }
        }
        renderType: Text.QtRendering
        renderTypeQuality: Text.VeryHighRenderTypeQuality
        font.hintingPreference: Font.PreferNoHinting
        textFormat: Text.PlainText
    }
}
