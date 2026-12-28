// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC

KCMUtils.SimpleKCM {
    id: root
    readonly property bool plasmaPaAvailable: Qt.createComponent("PulseAudio.qml").status === Component.Ready
    property alias cfg_dockHeight: dockHeight.value
    property alias cfg_iconSize: iconSize.value
    property alias cfg_magnification: zoom.value
    property alias cfg_showToolTips: previews.checked
    property alias cfg_highlightWindows: highlights.checked
    property alias cfg_indicateAudioStreams: audio.checked
    property alias cfg_interactiveMute: mute.checked
    property alias cfg_tooltipControls: media.checked
    property int cfg_iconSpacing: 0
    // Live preview (ConfigurationPreview) waits until after the first release (DESIGN.md Q7).

    Kirigami.FormLayout {
        RowLayout {
            Kirigami.FormData.label: i18nc("@label:slider", "Dock height:")
            PC.Slider {
                id: dockHeight
                Layout.fillWidth: true
                from: Math.max(56, iconSize.value + 24); to: 160; stepSize: 2
                value: Plasmoid.configuration.dockHeight
                Accessible.name: i18nc("@label:slider", "Dock height:")
            }
            QQC2.Label { text: i18nc("@label size in pixels", "%1 px", Math.round(dockHeight.value)); Layout.preferredWidth: 64 }
        }
        RowLayout {
            Kirigami.FormData.label: i18nc("@label:slider", "Icon size:")
            PC.Slider {
                id: iconSize
                Layout.fillWidth: true
                from: 32; to: 96; stepSize: 2
                value: Plasmoid.configuration.iconSize
                Accessible.name: i18nc("@label:slider", "Icon size:")
            }
            QQC2.Label { text: i18nc("@label size in pixels", "%1 px", Math.round(iconSize.value)); Layout.preferredWidth: 64 }
        }
        RowLayout {
            Kirigami.FormData.label: i18nc("@label:slider", "Magnification under the pointer:")
            PC.Slider {
                id: zoom
                Layout.fillWidth: true
                from: 0; to: 100; stepSize: 1
                value: Plasmoid.configuration.magnification
                Accessible.name: i18nc("@label:slider", "Magnification under the pointer:")
            }
            QQC2.Label { text: zoom.value === 0 ? i18nc("@label magnification", "Off") : i18nc("@label magnification", "%1%", Math.round(zoom.value)); Layout.preferredWidth: 72 }
        }
        QQC2.Label {
            Layout.fillWidth: true
            Layout.preferredWidth: Kirigami.Units.gridUnit * 18 // or the form grows to fit it in one line, past the window
            wrapMode: Text.Wrap
            text: i18nc("@info", "Changes take effect with Apply or OK. On small screens the size and the magnification shrink so that no icon is cut.")
        }
        QQC2.Button {
            text: i18nc("@action:button", "Restore Default Size")
            onClicked: { iconSize.value = 48; dockHeight.value = 72; zoom.value = 50; root.cfg_iconSpacing = 0; }
        }
        Item { Kirigami.FormData.isSection: true }
        QQC2.ComboBox {
            Kirigami.FormData.label: i18nc("@label:listbox", "Space between icons:")
            model: [i18nc("@item:inlistbox space", "Compact"), i18nc("@item:inlistbox space", "Normal"), i18nc("@item:inlistbox space", "Wide")]
            currentIndex: root.cfg_iconSpacing === 3 ? 2 : root.cfg_iconSpacing === 1 ? 1 : 0
            onActivated: index => root.cfg_iconSpacing = [0, 1, 3][index]
        }
        PC.Switch { id: previews; text: i18nc("@option:check", "Show window previews") }
        PC.Switch { id: highlights; text: i18nc("@option:check", "Highlight the window under its preview"); enabled: previews.checked }
        PC.Switch { id: audio; text: i18nc("@option:check", "Show audio indicator"); enabled: root.plasmaPaAvailable }
        PC.Switch { id: mute; text: i18nc("@option:check", "Mute by clicking the indicator"); enabled: audio.checked && root.plasmaPaAvailable }
        PC.Switch { id: media; text: i18nc("@option:check", "Show media controls in the previews"); enabled: root.plasmaPaAvailable }
    }
}
