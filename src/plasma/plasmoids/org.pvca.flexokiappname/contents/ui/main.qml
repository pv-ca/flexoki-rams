/*
    SPDX-FileCopyrightText: 2026 Paulo V.
    SPDX-License-Identifier: LGPL-2.1-or-later
*/
// The active application's name in the top bar, as on macOS. Empty on the bare desktop, like the global menu.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    preferredRepresentation: fullRepresentation

    TaskManager.TasksModel {
        id: tasks
        groupMode: TaskManager.TasksModel.GroupDisabled
    }

    fullRepresentation: PlasmaComponents.Label {
        Layout.minimumWidth: implicitWidth
        Layout.maximumWidth: implicitWidth
        leftPadding: text ? Kirigami.Units.smallSpacing : 0
        rightPadding: leftPadding
        verticalAlignment: Text.AlignVCenter
        font.weight: Font.DemiBold
        textFormat: Text.PlainText
        text: tasks.activeTask.valid ? (tasks.data(tasks.activeTask, TaskManager.AbstractTasksModel.AppName) || "") : ""
    }
}
