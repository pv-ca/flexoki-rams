// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC
import "preview-native" as Preview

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

    property bool previewReady: false
    Preview.ConfigurationPreview { id: preview; applet: Plasmoid }
    function publishPreview() {
        if (!previewReady) return;
        preview.update({iconSize: iconSize.value, dockHeight: dockHeight.value,
                        magnification: zoom.value, iconSpacing: cfg_iconSpacing});
    }
    function queuePreview() {
        if (previewReady) Qt.callLater(publishPreview);
    }
    onCfg_iconSizeChanged: queuePreview()
    onCfg_dockHeightChanged: queuePreview()
    onCfg_magnificationChanged: queuePreview()
    onCfg_iconSpacingChanged: queuePreview()
    Component.onCompleted: { previewReady = true; Qt.callLater(publishPreview); }
    Component.onDestruction: { previewReady = false; preview.clear(); }

    Kirigami.FormLayout {
        RowLayout {
            Kirigami.FormData.label: "Altura da barra:"
            PC.Slider {
                id: dockHeight
                Layout.fillWidth: true
                from: Math.max(56, iconSize.value + 24); to: 160; stepSize: 2
                value: Plasmoid.configuration.dockHeight
                Accessible.name: "Altura da barra"
            }
            QQC2.Label { text: Math.round(dockHeight.value) + " px"; Layout.preferredWidth: 64 }
        }
        RowLayout {
            Kirigami.FormData.label: "Tamanho dos ícones:"
            PC.Slider {
                id: iconSize
                Layout.fillWidth: true
                from: 32; to: 96; stepSize: 2
                value: Plasmoid.configuration.iconSize
                Accessible.name: "Tamanho dos ícones em repouso"
            }
            QQC2.Label { text: Math.round(iconSize.value) + " px"; Layout.preferredWidth: 64 }
        }
        RowLayout {
            Kirigami.FormData.label: "Ampliação ao passar o mouse:"
            PC.Slider {
                id: zoom
                Layout.fillWidth: true
                from: 0; to: 100; stepSize: 1
                value: Plasmoid.configuration.magnification
                Accessible.name: "Ampliação ao passar o mouse, zero desativa"
            }
            QQC2.Label { text: zoom.value === 0 ? "Desligada" : Math.round(zoom.value) + "%"; Layout.preferredWidth: 72 }
        }
        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: "A barra permanece visível durante a configuração e mostra os ajustes em tempo real. Aplicar ou OK salva; Cancelar desfaz a prévia. Em telas menores, tamanho e ampliação se ajustam para evitar cortes."
        }
        QQC2.Button {
            text: "Restaurar tamanho padrão"
            onClicked: { iconSize.value = 48; dockHeight.value = 76; zoom.value = 50; root.cfg_iconSpacing = 0; }
        }
        Item { Kirigami.FormData.isSection: true }
        QQC2.ComboBox {
            Kirigami.FormData.label: "Espaço entre os ícones:"
            model: ["Compacto", "Normal", "Amplo"]
            currentIndex: root.cfg_iconSpacing === 3 ? 2 : root.cfg_iconSpacing === 1 ? 1 : 0
            onActivated: index => root.cfg_iconSpacing = [0, 1, 3][index]
        }
        PC.Switch { id: previews; text: "Mostrar prévias das janelas" }
        PC.Switch { id: highlights; text: "Destacar a janela ao passar pela prévia"; enabled: previews.checked }
        PC.Switch { id: audio; text: "Mostrar indicador de áudio"; enabled: root.plasmaPaAvailable }
        PC.Switch { id: mute; text: "Silenciar ao clicar no indicador"; enabled: audio.checked && root.plasmaPaAvailable }
        PC.Switch { id: media; text: "Mostrar controles de mídia nas prévias"; enabled: root.plasmaPaAvailable }
    }
}
