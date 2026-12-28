/*
    SPDX-FileCopyrightText: 2012-2016 Eike Hein <hein@kde.org>

    SPDX-License-Identifier: GPL-2.0-or-later
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import org.kde.ksvg as KSvg

import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents3
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.mpris as Mpris
import org.kde.kirigami as Kirigami

import org.kde.plasma.workspace.trianglemousefilter

import org.kde.taskmanager as TaskManager
import "backend" as TaskManagerApplet // built from ../../native by install.sh
import org.kde.plasma.workspace.dbus as DBus

import "code/LayoutMetrics.js" as LayoutMetrics
import "code/TaskTools.js" as TaskTools

PlasmoidItem {
    id: tasks

    // For making a bottom to top layout since qml flow can't do that.
    // We just hang the task manager upside down to achieve that.
    // This mirrors the tasks as well, so we un-rotate them to fix that (see Task.qml).
    rotation: Plasmoid.configuration.reverseMode && Plasmoid.formFactor === PlasmaCore.Types.Vertical ? 180 : 0

    readonly property bool shouldShrinkToZero: tasksModel.count === 0
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property bool iconsOnly: true

    // Single read point, so the live preview can return after the first release (DESIGN.md Q7).
    function appearanceValue(key) {
        return Plasmoid.configuration[key];
    }

    // Magic number constants for spacing and layout
    readonly property int requestedIconSize: Math.max(32, Math.min(96, Number(tasks.appearanceValue("iconSize"))))
    readonly property real availableDockWidth: Math.max(160, (Plasmoid.containment.screenGeometry.width > 0
        ? Plasmoid.containment.screenGeometry.width : Screen.width) - 48)
    readonly property int displayIconSize: Math.min(requestedIconSize, Math.max(16,
        Math.floor((availableDockWidth - 40) / Math.max(1, taskRepeater.count) - cellPadding)))
    readonly property int cellPadding: 16 + Math.min(3, Math.max(0, Number(tasks.appearanceValue("iconSpacing")))) * 4
    readonly property real cellWidth: displayIconSize + cellPadding
    readonly property int restHeight: Math.max(displayIconSize + 24,
        Math.max(56, Math.min(160, Number(tasks.appearanceValue("dockHeight")))))
    // Integral bound for a Gaussian sampled at fixed cell centers, plus one sample.
    // Reserve once per configuration/count change; never resize the window per frame.
    readonly property real expansionBound: Math.min(taskRepeater.count * cellWidth,
        cellWidth + Math.sqrt(2 * Math.PI) * displayIconSize * 1.8)
    readonly property real effectiveMagnification: reducedMotion ? 0 : Math.max(0,
        Math.min(Number(tasks.appearanceValue("magnification")) / 100,
            (availableDockWidth - taskRepeater.count * cellWidth - 40) / Math.max(1, expansionBound)))
    readonly property real reservedExpansion: Math.ceil(expansionBound * effectiveMagnification)
    readonly property int windowHeight: Math.ceil(Math.max(restHeight,
        displayIconSize * (1 + effectiveMagnification) + 32))
    readonly property bool reducedMotion: Kirigami.Units.longDuration <= 1

    property Task toolTipOpenedByClick
    property Task toolTipAreaItem

    readonly property Component contextMenuComponent: Qt.createComponent("ContextMenu.qml")
    readonly property Component pulseAudioComponent: Qt.createComponent("PulseAudio.qml")

    property alias taskList: taskList

    preferredRepresentation: fullRepresentation

  // --- Transparency logic ---
  // NOTE: This is a workaround for Plasma not exposing a proper API for applets
  // to control panel transparency. The ideal solution would be an upstream Plasma
  // API that allows applets to request transparency changes.
  //
  // This code walks the containment hierarchy looking for the panel containment
  // and forcibly sets backgroundHints to disable the panel background behind
  // this applet. This affects the entire panel, not just this applet.
  //
  // Potential issues:
  // - Modifies items this applet doesn't own
  // - Could affect other applets on the same panel
  // - Depends on Plasma internals that may change
  property Item containmentItem: null
  property int previousBackgroundHint: -1
  property var previousClips: []
  readonly property int depth: 14
  property bool isBackgroundDisabled: true

  function lookForContainer(object, tries) {
      if (tries === 0 || object === null) return;
      // Check for a containment by looking for Plasmoid.backgroundHints property
      if (object.Plasmoid && object.Plasmoid.backgroundHints !== undefined && object !== tasks) {
          tasks.containmentItem = object;
          tasks.previousBackgroundHint = object.Plasmoid.backgroundHints;
      } else {
          lookForContainer(object.parent, tries - 1);
      }
  }

  function applyBackgroundHint() {
      if (tasks.containmentItem === null) lookForContainer(tasks.parent, depth);
      if (tasks.containmentItem === null) return;

      tasks.containmentItem.Plasmoid.backgroundHints = isBackgroundDisabled ? PlasmaCore.Types.NoBackground : tasks.previousBackgroundHint;
      tasks.Plasmoid.backgroundHints = PlasmaCore.Types.NoBackground;

      ensurePanelFitsZoom();
  }

   // NOTE: This function modifies the panel window and ancestor items,
   // which are not owned by this applet. This is a fragile workaround
   // that could break with Plasma updates or affect other applets.
   //
   // The ideal solution would be:
   // 1. Plasma API for applets to request panel sizing
   // 2. Proper containment hierarchy handling
   // 3. Applet-specific clipping control
   //
   // Limited to 5 levels to avoid walking the entire tree and breaking
   // unrelated components.
   function ensurePanelFitsZoom() {
       // Disable clipping on ancestor QML items (limited to 5 levels)
       let item = tasks.parent;
       let depth = 0;
       while (item && depth < 5) {
           if (item.clip !== undefined) {
               if (!previousClips.some(entry => entry.item === item)) previousClips.push({ item: item, clip: item.clip });
               item.clip = false;
          }
          item = item.parent;
          depth++;
      }
  }

    Layout.fillWidth: vertical ? true : Plasmoid.configuration.fill
    Layout.fillHeight: !vertical ? true : Plasmoid.configuration.fill
    Layout.minimumWidth: {
        if (shouldShrinkToZero) {
            return Kirigami.Units.gridUnit; // For edit mode
        }
        return vertical ? 0 : taskList.width;
    }
    Layout.minimumHeight: {
        if (shouldShrinkToZero) {
            return Kirigami.Units.gridUnit; // For edit mode
        }
        if (!vertical) {
            // Request enough height for zoomed icons + reflection
            return windowHeight;
        }
        return LayoutMetrics.preferredMinHeight();
    }

    Layout.preferredWidth: {
        if (shouldShrinkToZero) {
            return 0.01;
        }
        if (vertical) {
            return Kirigami.Units.gridUnit * 10;
        }
        return taskList.Layout.maximumWidth
    }
    Layout.preferredHeight: {
        if (shouldShrinkToZero) {
            return 0.01;
        }
        if (vertical) {
            return taskList.Layout.maximumHeight
        }
        // Request enough height for zoomed icons + reflection
        return windowHeight;
    }

    // Restore configured pin positions after asynchronous window grouping.
    function alignPinnedOrder() {
        if (Number(Plasmoid.configuration.sortingStrategy) !== 1 || tasks.dragSource) return true;
        if (taskRepeater.count < tasksModel.launcherList.length) return false;
        let target = 0;
        for (let rank = 0; rank < tasksModel.launcherList.length; ++rank) {
            let actual = -1;
            for (let row = 0; row < taskRepeater.count; ++row) {
                const item = taskRepeater.itemAt(row);
                if (item && tasksModel.launcherPosition(item.model.LauncherUrlWithoutIcon) === rank) {
                    actual = row; break;
                }
            }
            if (actual < 0) continue;
            if (actual !== target) {
                tasksModel.move(actual, target);
                return false;
            }
            ++target;
        }
        return true;
    }
    Timer {
        id: pinOrderTimer
        interval: 100
        repeat: true
        running: true
        property int attempts: 0
        onTriggered: {
            if (++attempts > 20 || tasks.alignPinnedOrder()) stop();
        }
    }

    Rectangle {
        id: glassPlate
        objectName: "pvcaGlassPlate"
        // The plate is the same surface as the preview popups and menus (the Plasma Style frames): the window color at
        // ShellMaterial.barOpacity. The 1 px border separates it from the wallpaper.
        Kirigami.Theme.colorSet: Kirigami.Theme.Window
        Kirigami.Theme.inherit: false
        color: Qt.alpha(Kirigami.Theme.backgroundColor, ShellMaterial.barOpacity)
        radius: ShellMaterial.barRadius
        border.width: 1
        border.color: Qt.alpha(Kirigami.Theme.textColor, ShellMaterial.borderOpacity)
        antialiasing: true
        height: tasks.restHeight
        width: dockContainer.taskCount * (tasks.cellWidth) + 40 + dockContainer.visualExpansion
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        z: -1
    }

    // Replaces the lost PanelSizing module: the panel window (PanelView) exposes a writable
    // `thickness`, so the dock height stays independent of the icon size. Changes only when the
    // configuration or task count changes, never per frame. Blur (RoundedBlur) is off by default (Q2).
    Binding {
        target: tasks.Window.window
        property: "thickness"
        value: tasks.windowHeight
        // On a vertical panel thickness is the width, which windowHeight does not describe.
        when: tasks.sizingPanel && !tasks.vertical && tasks.Window.window !== null && tasks.Window.window.thickness !== undefined
        // Turning `when` off (on removal) restores the panel's own thickness.
        restoreMode: Binding.RestoreValue
    }
    property bool sizingPanel: true

    // Plasma cuts the panel's click area from the size before a resize, so icons that came several at once took no clicks.
    // Its own signal makes it measure again.
    Connections {
        target: tasks.Window.window
        function onWidthChanged() {
            Qt.callLater(() => tasks.Window.window?.contentItem.children[0]?.panelMaskChanged?.());
        }
        function onHeightChanged() {
            onWidthChanged();
        }
    }

    property Item dragSource

    signal requestLayout

    onDragSourceChanged: {
        if (dragSource === null) {
            tasksModel.syncLaunchers();
        }
    }

    function windowsHovered(winIds: var, hovered: bool): DBus.DBusPendingReply {
        if (!Plasmoid.configuration.highlightWindows) {
            return;
        }
        return DBus.SessionBus.asyncCall({service: "org.kde.KWin.HighlightWindow", path: "/org/kde/KWin/HighlightWindow", iface: "org.kde.KWin.HighlightWindow", member: "highlightWindows", arguments: [hovered ? winIds : []], signature: "(as)"});
    }

    function cancelHighlightWindows(): DBus.DBusPendingReply {
        return DBus.SessionBus.asyncCall({service: "org.kde.KWin.HighlightWindow", path: "/org/kde/KWin/HighlightWindow", iface: "org.kde.KWin.HighlightWindow", member: "highlightWindows", arguments: [[]], signature: "(as)"});
    }

    function activateWindowView(winIds: var): DBus.DBusPendingReply {
        if (!effectWatcher.registered) {
            return;
        }
        cancelHighlightWindows();
        return DBus.SessionBus.asyncCall({service: "org.kde.KWin.Effect.WindowView1", path: "/org/kde/KWin/Effect/WindowView1", iface: "org.kde.KWin.Effect.WindowView1", member: "activate", arguments: [winIds.map(s => String(s))], signature: "(as)"});
    }

    function publishIconGeometries(): void {
        if (TaskTools.taskManagerInstanceCount >= 2) {
            return;
        }
        for (let i = 0; i < taskRepeater.count; ++i) {
            const task = taskRepeater.itemAt(i);

            if (!task || task.model.IsLauncher || task.model.IsStartup) {
                continue;
            }
            tasksModel.requestPublishDelegateGeometry(tasksModel.makeModelIndex(task.index),
                backend.globalRect(task), task);
        }
    }

    readonly property TaskManager.TasksModel tasksModel: TaskManager.TasksModel {
        id: tasksModel

        readonly property int logicalLauncherCount: {
            if (Plasmoid.configuration.separateLaunchers) {
                return launcherCount;
            }

            let startupsWithLaunchers = 0;

            for (let i = 0; i < taskRepeater.count; ++i) {
                const item = taskRepeater.itemAt(i) as Task;

                // During destruction required properties such as item.model can go null for a while,
                // so in paths that can trigger on those moments, they need to be guarded
                if (item?.model?.IsStartup && item.model.HasLauncher) {
                    ++startupsWithLaunchers;
                }
            }

            return launcherCount + startupsWithLaunchers;
        }

        virtualDesktop: virtualDesktopInfo.currentDesktop
        screenGeometry: Plasmoid.containment.screenGeometry
        activity: activityInfo.currentActivity

        filterByVirtualDesktop: Plasmoid.configuration.showOnlyCurrentDesktop
        filterByScreen: Plasmoid.configuration.showOnlyCurrentScreen
        filterByActivity: Plasmoid.configuration.showOnlyCurrentActivity
        filterNotMinimized: Plasmoid.configuration.showOnlyMinimized

        hideActivatedLaunchers: tasks.iconsOnly || Plasmoid.configuration.hideLauncherOnStart
        sortMode: sortModeEnumValue(Plasmoid.configuration.sortingStrategy)
        launchInPlace: tasks.iconsOnly && Number(Plasmoid.configuration.sortingStrategy) === 1
        separateLaunchers: {
            if (!tasks.iconsOnly && !Plasmoid.configuration.separateLaunchers
                && Number(Plasmoid.configuration.sortingStrategy) === 1) {
                return false;
            }

            return true;
        }

        groupMode: groupModeEnumValue(Plasmoid.configuration.groupingStrategy)
        groupInline: !Plasmoid.configuration.groupPopups && !tasks.iconsOnly
        groupingWindowTasksThreshold: (Plasmoid.configuration.onlyGroupWhenFull && !tasks.iconsOnly
            ? LayoutMetrics.optimumCapacity(tasks.width, tasks.height) + 1 : -1)

        onLauncherListChanged: {
            Plasmoid.configuration.launchers = launcherList;
        }

        onGroupingAppIdBlacklistChanged: {
            Plasmoid.configuration.groupingAppIdBlacklist = groupingAppIdBlacklist;
        }

        onGroupingLauncherUrlBlacklistChanged: {
            Plasmoid.configuration.groupingLauncherUrlBlacklist = groupingLauncherUrlBlacklist;
        }

        function sortModeEnumValue(index: int): int {
            switch (index) {
            case 0:
                return TaskManager.TasksModel.SortDisabled;
            case 1:
                return TaskManager.TasksModel.SortManual;
            case 2:
                return TaskManager.TasksModel.SortAlpha;
            case 3:
                return TaskManager.TasksModel.SortVirtualDesktop;
            case 4:
                return TaskManager.TasksModel.SortActivity;
            // 5 is SortLastActivated, skipped
            case 6:
                return TaskManager.TasksModel.SortWindowPositionHorizontal;
            default:
                return TaskManager.TasksModel.SortDisabled;
            }
        }

        function groupModeEnumValue(index: int): int {
            switch (index) {
            case 0:
                return TaskManager.TasksModel.GroupDisabled;
            case 1:
                return TaskManager.TasksModel.GroupApplications;
            default:
                return TaskManager.TasksModel.GroupDisabled;
            }
        }

        Component.onCompleted: {
            launcherList = Plasmoid.configuration.launchers;
            groupingAppIdBlacklist = Plasmoid.configuration.groupingAppIdBlacklist;
            groupingLauncherUrlBlacklist = Plasmoid.configuration.groupingLauncherUrlBlacklist;

            // Only hook up view only after the above churn is done.
            taskRepeater.model = tasksModel;
        }
    }

    readonly property TaskManagerApplet.Backend backend: TaskManagerApplet.Backend {
        id: backend

        // With more than one dock, these choose the one that answers Meta+number.
        hasActiveTask: tasksModel.activeTask.valid
        showsOnlyCurrentScreen: Plasmoid.configuration.showOnlyCurrentScreen

        onAddLauncher: url => {
            tasks.addLauncher(url);
        }

        // Meta+number: the backend registers the shortcuts and emits this; nothing else listens.
        onActivateTaskAtIndexRequested: index => {
            tasks.activateTaskAtIndex(index);
        }
    }

    DBus.DBusServiceWatcher {
        id: effectWatcher
        busType: DBus.BusType.Session
        watchedService: "org.kde.KWin.Effect.WindowView1"
    }

    readonly property Component taskInitComponent: Component {
        Timer {
            interval: 200
            running: true

            onTriggered: {
                const task = parent as Task;
                if (task) {
                    tasks.tasksModel.requestPublishDelegateGeometry(task.modelIndex(), tasks.backend.globalRect(task), task);
                }
                destroy();
            }
        }
    }

    Connections {
        target: Plasmoid

        function onLocationChanged(): void {
            if (TaskTools.taskManagerInstanceCount >= 2) {
                return;
            }
            // This is on a timer because the panel may not have
            // settled into position yet when the location prop-
            // erty updates.
            iconGeometryTimer.start();
        }
    }

    Connections {
        target: Plasmoid.containment

        function onScreenGeometryChanged(): void {
            iconGeometryTimer.start();
        }
    }

    Mpris.Mpris2Model {
        id: mpris2Source
    }

    Item {
        anchors.fill: parent

        TaskManager.VirtualDesktopInfo {
            id: virtualDesktopInfo
        }

        TaskManager.ActivityInfo {
            id: activityInfo
            readonly property string nullUuid: "00000000-0000-0000-0000-000000000000"
        }

        Loader {
            id: pulseAudio
            sourceComponent: tasks.pulseAudioComponent
            active: tasks.pulseAudioComponent.status === Component.Ready
        }

        Timer {
            id: iconGeometryTimer

            interval: 500
            repeat: false

            onTriggered: {
                tasks.publishIconGeometries();
            }
        }

        Binding {
            target: Plasmoid
            property: "status"
            value: (Plasmoid.userConfiguring || (tasksModel.anyTaskDemandsAttention && Plasmoid.configuration.unhideOnAttention)
                ? PlasmaCore.Types.NeedsAttentionStatus : PlasmaCore.Types.PassiveStatus)
            restoreMode: Binding.RestoreBinding
        }

        Connections {
            target: Plasmoid.configuration

            function onLaunchersChanged(): void {
                tasksModel.launcherList = Plasmoid.configuration.launchers
                pinOrderTimer.attempts = 0; pinOrderTimer.restart();
            }
            function onGroupingAppIdBlacklistChanged(): void {
                tasksModel.groupingAppIdBlacklist = Plasmoid.configuration.groupingAppIdBlacklist;
            }
            function onGroupingLauncherUrlBlacklistChanged(): void {
                tasksModel.groupingLauncherUrlBlacklist = Plasmoid.configuration.groupingLauncherUrlBlacklist;
            }
        }

        Component {
            id: busyIndicator
            PlasmaComponents3.BusyIndicator {}
        }

        // Save drag data
        Item {
            id: dragHelper

            Drag.dragType: Drag.Automatic
            Drag.supportedActions: Qt.CopyAction | Qt.MoveAction | Qt.LinkAction
            Drag.onDragFinished: dropAction => {
                tasks.dragSource = null;
            }
        }

        MouseHandler {
            id: mouseHandler

            anchors.fill: parent

            target: dockContainer

            onUrlsDropped: urls => {
                // If all dropped URLs point to application desktop files, we'll add a launcher for each of them.
                const createLaunchers = urls.every(item => tasks.backend.isApplication(item));

                if (createLaunchers) {
                    urls.forEach(item => addLauncher(item));
                    return;
                }

                if (!hoveredItem) {
                    return;
                }

                // Otherwise we'll just start a new instance of the application with the URLs as argument,
                // as you probably don't expect some of your files to open in the app and others to spawn launchers.
                tasksModel.requestOpenUrls((hoveredItem as Task).modelIndex(), urls);
            }
        }

        ToolTipDelegate {
            id: openWindowToolTipDelegate
            visible: false
        }

        ToolTipDelegate {
            id: pinnedAppToolTipDelegate
            visible: false
        }

        TriangleMouseFilter {
            id: tmf
            filterTimeOut: 300
            active: false
            blockFirstEnter: false

            edge: {
                switch (Plasmoid.location) {
                case PlasmaCore.Types.BottomEdge:
                    return Qt.TopEdge;
                case PlasmaCore.Types.TopEdge:
                    return Qt.BottomEdge;
                case PlasmaCore.Types.LeftEdge:
                    return Qt.RightEdge;
                case PlasmaCore.Types.RightEdge:
                    return Qt.LeftEdge;
                default:
                    return Qt.TopEdge;
                }
            }

            LayoutMirroring.enabled: tasks.shouldBeMirrored(Plasmoid.configuration.reverseMode, Application.layoutDirection, tasks.vertical)
            // Centered like glassPlate, so icons sit on the plate even when the dock fills the panel.
            anchors {
                left: tasks.vertical ? parent.left : undefined
                horizontalCenter: tasks.vertical ? undefined : parent.horizontalCenter
                top: parent.top
            }

            height: taskList.height
            width: taskList.width

            TaskList {
                id: taskList

                // Extra width to prevent side clipping when edge icons zoom.
                // The zoom translate shifts the entire group outward by up to
                // half the total visual expansion, so we need enough overflow
                // on each side to accommodate that.
                readonly property real zoomOverflow: tasks.reservedExpansion
                width: taskRepeater.count * (tasks.cellWidth) + 40 + zoomOverflow
                height: tasks.height

                // Total width of all icons for centering (constant — width no longer varies with zoom)
                readonly property real iconsTotalWidth: taskRepeater.count * (tasks.cellWidth)

                // Offset needed to center the icon block
                readonly property real centerOffset: (width - iconsTotalWidth) / 2

                // Cumulative X offsets — stable since task widths are constant.
                // Only recomputed when task count or config changes.
                property var taskOffsets: {
                    let baseWidth = tasks.cellWidth;
                    let offsets = new Array(taskRepeater.count + 1);
                    offsets[0] = centerOffset;
                    for (let i = 0; i < taskRepeater.count; ++i) {
                        offsets[i + 1] = offsets[i] + baseWidth;
                    }
                    return offsets;
                }

                Layout.maximumWidth: width

                flow: {
                    if (tasks.vertical) {
                        return Plasmoid.configuration.forceStripes ? Grid.LeftToRight : Grid.TopToBottom
                    }
                    return Plasmoid.configuration.forceStripes ? Grid.TopToBottom : Grid.LeftToRight
                }

                onAnimatingChanged: {
                    if (!animating) {
                        tasks.publishIconGeometries();
                    }
                }

                Item {
                    id: dockContainer
                    width: taskList.width
                    height: taskList.height

                    property int delegatesRevision: 0
                    property real visualExpansion: 0
                    property real smoothMouseX: -1
                    property bool insideDock: false
                    property alias animating: taskList.animating
                    property int taskCount: taskRepeater.count
                    property alias taskRepeater: taskRepeater

                    // What the magnification depends on. A change starts the clock, which stops once every icon has
                    // arrived, so a dock at rest costs nothing.
                    readonly property var zoomInputs: [smoothMouseX, insideDock, delegatesRevision, taskRepeater.count, taskList.centerOffset,
                        tasks.effectiveMagnification, tasks.displayIconSize, tasks.cellWidth, tasks.dragSource]
                    onZoomInputsChanged: zoomClock.start()
                    FrameAnimation {
                        id: zoomClock
                        onTriggered: dockContainer.stepZoom(elapsedTime * 1000, frameTime * 1000)
                    }

                    // Size and position of every icon, in one pass per frame. With an animation and a binding per icon,
                    // each icon that moved made all the others be computed again.
                    function stepZoom(now: real, frame: real): void {
                        const n = taskRepeater.count;
                        const duration = Math.max(1, Math.min(200, Kirigami.Units.longDuration));
                        const sigma = tasks.displayIconSize * 1.8;
                        const items = [];
                        let expansion = 0;
                        let moving = false;
                        for (let i = 0; i < n; ++i) {
                            const item = taskRepeater.itemAt(i);
                            if (!item) continue;
                            const distance = Math.abs(smoothMouseX - (taskList.centerOffset + (i + .5) * tasks.cellWidth));
                            const target = insideDock && smoothMouseX >= 0 && !item.taskDragActive && distance <= sigma * 3
                                ? 1 + tasks.effectiveMagnification * Math.exp(-distance * distance / (2 * sigma * sigma)) : 1;
                            const motion = item.zoomMotion;
                            if (motion.to !== target) {
                                motion.from = item.zoomFactor;
                                motion.to = target;
                                motion.since = now - frame;
                            }
                            const left = Math.max(0, 1 - (now - motion.since) / duration);
                            if (left > 0 && motion.from !== target) {
                                item.zoomFactor = target - (target - motion.from) * left * left * left; // OutCubic
                                moving = true;
                            } else {
                                motion.from = target;
                                item.zoomFactor = target;
                            }
                            items.push(item);
                            expansion += (item.zoomFactor - 1) * tasks.cellWidth;
                        }
                        // The row grows from its center, and each icon from its own.
                        let shift = -expansion / 2;
                        for (const item of items) {
                            const own = (item.zoomFactor - 1) * tasks.cellWidth;
                            item.zoomShift = shift + own / 2;
                            shift += own;
                        }
                        visualExpansion = expansion;
                        if (!moving) zoomClock.stop();
                    }

                    HoverHandler {
                        id: dockHoverHandler

                        function updatePointer() {
                            const x = point.position.x;
                            dockContainer.smoothMouseX = x;
                            const left = taskList.centerOffset - 20 - dockContainer.visualExpansion / 2;
                            const right = taskList.centerOffset + taskList.iconsTotalWidth + 20 + dockContainer.visualExpansion / 2;
                            dockContainer.insideDock = x >= left && x <= right;
                        }
                        onPointChanged: updatePointer()
                        onHoveredChanged: {
                            if (hovered) {
                                exitTimer.stop();
                                updatePointer();
                            } else {
                                exitTimer.restart();
                            }
                        }
                    }

                    Timer {
                        id: exitTimer
                        interval: 40
                        repeat: false
                        onTriggered: {
                            if (!dockHoverHandler.hovered) {
                                dockContainer.insideDock = false;
                                dockContainer.smoothMouseX = -1;
                            }
                        }
                    }

                    Repeater {
                        id: taskRepeater
                        onItemAdded: (index, item) => Qt.callLater(() => dockContainer.delegatesRevision++)
                        onItemRemoved: (index, item) => Qt.callLater(() => dockContainer.delegatesRevision++)
                        model: tasksModel

                        delegate: Task {
                            id: taskItem
                            tasksRoot: tasks
                            dockRef: dockContainer

                            x: taskList.taskOffsets[index] ?? taskList.centerOffset
                            onIndexChanged: zoomClock.start()

                            // Animate non-dragged tasks sliding into their new position during reorder
                            Behavior on x {
                                enabled: !taskItem.taskDragActive && tasks.dragSource !== null
                                NumberAnimation {
                                    duration: 250
                                    easing.type: Easing.OutCubic
                                }
                            }

                            // Constant width — zoom is purely visual via iconBox.scale
                            // and zoomShift (GPU transforms, no relayout)
                            width: tasks.cellWidth
                        }
                    }
                }
            }
        }
    }

    readonly property bool supportsLaunchers: true

    function hasLauncher(url: url): bool {
        return tasksModel.launcherPosition(url) !== -1;
    }

    function addLauncher(url: url): void {
        if (Plasmoid.immutability !== PlasmaCore.Types.SystemImmutable) {
            tasksModel.requestAddLauncher(url);
        }
    }

    function removeLauncher(url: url): void {
        if (Plasmoid.immutability !== PlasmaCore.Types.SystemImmutable) {
            tasksModel.requestRemoveLauncher(url);
        }
    }

    // This is called by plasmashell in response to a Meta+number shortcut.
    function activateTaskAtIndex(index: int): void {
        const task = taskRepeater.itemAt(index) as Task;
        if (task) {
            TaskTools.activateTask(task.modelIndex(), task.model, null, task, Plasmoid, this, effectWatcher.registered);
        }
    }

    function createContextMenu(rootTask, modelIndex, args = {}) {
        const initialArgs = Object.assign(args, {
            visualParent: rootTask,
            modelIndex,
            tasksModel,
            mpris2Source,
            backend,
            virtualDesktopInfo,
            activityInfo,
        });
        return contextMenuComponent.createObject(rootTask, initialArgs);
    }

    function shouldBeMirrored(reverseMode, layoutDirection, vertical): bool {
        // LayoutMirroring is only horizontal
        if (vertical) {
            return layoutDirection === Qt.RightToLeft;
        }

        if (layoutDirection === Qt.LeftToRight) {
            return reverseMode;
        }
        return !reverseMode;
    }

    Component.onCompleted: {
        TaskTools.taskManagerInstanceCount += 1;
        requestLayout.connect(iconGeometryTimer.restart);
        Qt.callLater(applyBackgroundHint);
    }

    Component.onDestruction: {
        if (tasks.containmentItem && previousBackgroundHint >= 0) tasks.containmentItem.Plasmoid.backgroundHints = previousBackgroundHint;
        for (const entry of previousClips) if (entry.item) entry.item.clip = entry.clip;
        TaskTools.taskManagerInstanceCount -= 1;
        sizingPanel = false; // restores the panel thickness
    }

    onParentChanged: Qt.callLater(applyBackgroundHint)
}
