/*
    SPDX-FileCopyrightText: 2012-2013 Eike Hein <hein@kde.org>
    SPDX-FileCopyrightText: 2024 Nate Graham <nate@kde.org>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

import org.kde.plasma.core as PlasmaCore
import org.kde.ksvg as KSvg
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.components as PlasmaComponents3
import org.kde.kirigami as Kirigami
import "backend" as TaskManagerApplet
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

import "code/LayoutMetrics.js" as LayoutMetrics
import "code/TaskTools.js" as TaskTools

PlasmaCore.ToolTipArea {
    id: task

    activeFocusOnTab: true

    // To achieve a bottom-to-top layout on vertical panels, the task manager
    // is rotated by 180 degrees(see main.qml). This makes the tasks rotated,
    // so un-rotate them here to fix that.
    rotation: Plasmoid.configuration.reverseMode && Plasmoid.formFactor === PlasmaCore.Types.Vertical ? 180 : 0

    // Internal drag reordering is handled by taskDragHandler + _dragLocalX below.
    // Qt's Drag attached type is NOT used for internal moves (Drag.Internal would
    // physically relocate the item, breaking the x-offset binding and zoom).

    implicitHeight: inPopup
                    ? LayoutMetrics.preferredHeightInPopup()
                    : (tasksRoot.vertical
                        ? LayoutMetrics.preferredMinHeight()
                        : Math.max(tasksRoot.height / Plasmoid.configuration.maxStripes,
                             LayoutMetrics.preferredMinHeight()))
    implicitWidth: tasksRoot.vertical
        ? Math.max(LayoutMetrics.preferredMinWidth(), Math.min(LayoutMetrics.preferredMaxWidth(), tasksRoot.width / Plasmoid.configuration.maxStripes))
        : 0

    Layout.fillWidth: true
    Layout.fillHeight: !inPopup
    Layout.maximumWidth: tasksRoot.vertical
        ? -1
        : ((model.IsLauncher && !tasksRoot.iconsOnly) ? tasksRoot.height / taskList.rows : LayoutMetrics.preferredMaxWidth())
    Layout.maximumHeight: tasksRoot.vertical ? LayoutMetrics.preferredMaxHeight() : -1

    required property var model
    required property int index
    required property /*main.qml*/ Item tasksRoot

    readonly property int pid: model.AppPid
    readonly property string appName: model.AppName
    readonly property string appId: model.AppId.replace(/\.desktop/, '')
    readonly property bool isIcon: tasksRoot.iconsOnly || model.IsLauncher
    property bool toolTipOpen: false
    property bool inPopup: false
    property bool isWindow: model.IsWindow
    property int childCount: model.ChildCount
    property int previousChildCount: 0
    property alias labelText: label.text
    property QtObject contextMenu: null
    readonly property bool smartLauncherEnabled: !inPopup
    property QtObject smartLauncherItem: null

    readonly property bool taskDragActive: taskDragHandler.active
    property Item audioStreamIcon: null
    property var audioStreams: []
    property bool delayAudioStreamIndicator: false
    property bool completed: false
    readonly property bool audioIndicatorsEnabled: Plasmoid.configuration.indicateAudioStreams
    readonly property bool tooltipControlsEnabled: Plasmoid.configuration.tooltipControls
    readonly property bool hasAudioStream: audioStreams.length > 0
    readonly property bool playingAudio: hasAudioStream && audioStreams.some(item => !item.corked)
    readonly property bool muted: hasAudioStream && audioStreams.every(item => item.muted)

    readonly property bool highlighted: (inPopup && activeFocus) || (!inPopup && containsMouse)
        || (task.contextMenu && task.contextMenu.status === PlasmaExtras.Menu.Open)
        || (!!tasksRoot.groupDialog && tasksRoot.groupDialog.visualParent === task)

    active: !inPopup && !tasksRoot.groupDialog && task.contextMenu?.status !== PlasmaExtras.Menu.Open
    interactive: model.IsWindow || mainItem.playerData
    location: Plasmoid.location
    mainItem: !Plasmoid.configuration.showToolTips || !model.IsWindow ? pinnedAppToolTipDelegate : openWindowToolTipDelegate

    width: tasksRoot.displayIconSize
    height: tasksRoot.height

    // Disable clipping so zoom and reflection can extend outside bounds
    clip: false

    // Clicks and hover reach the whole room the icon has on screen, magnified too, so no point between two icons is dead.
    containmentMask: QtObject {
        function contains(point: point): bool {
            const reach = task.inPopup ? task.width / 2 : tasksRoot.cellWidth * task.zoomFactor / 2 + 1; // rounding would leave the border to neither
            return Math.abs(point.x - task.width / 2) <= reach && point.y >= 0 && point.y <= task.height;
        }
    }

    property bool isHovered: false

    property Item dockRef: null

    // Magic number constants for task layout and zoom
    readonly property int _taskWidthPadding: tasksRoot.cellPadding
    readonly property int _iconBottomOffset: -5

    // Lift the dragged task above its siblings and translate it with the cursor.
    // Uses scene coordinates so the visual position stays stable across model
    // reorders and zoom-driven offset changes.
    z: taskDragHandler.active ? 1000 : 0
    property real _dragStartSceneX: 0
    property real _dragStartTaskX: 0

    transform: Translate {
        x: taskDragHandler.active
            ? taskDragHandler.centroid.scenePosition.x - task._dragStartSceneX + task._dragStartTaskX - task.x
            : task.zoomShift
    }

    // macOS-style zoom effect using a Gaussian curve. Visual only: zoomFactor scales iconBox, zoomShift makes room for the
    // neighbors, and the task's width stays constant. dockContainer.stepZoom() in main.qml sets both, once per frame;
    // a task in a group popup keeps these values.
    property real zoomFactor: 1
    property real zoomShift: 0
    readonly property var zoomMotion: ({ from: 1, to: 1, since: 0 })

    Accessible.name: model.display
    Accessible.description: {
        if (!model.display) {
            return "";
        }

        if (model.IsLauncher) {
            return i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@info:usagetip %1 application name", "Launch %1", model.display)
        }

        let smartLauncherDescription = "";
        if (iconBox.active) {
            smartLauncherDescription += i18ndcp("plasma_applet_org.kde.plasma.taskmanager", "@info:tooltip", "There is %1 new message.", "There are %1 new messages.", task.smartLauncherItem.count);
        }

        if (model.IsGroupParent) {
            switch (Plasmoid.configuration.groupedTaskVisualization) {
            case 0:
                break; // Use the default description
            case 1: {
                return `${i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@info:usagetip %1 task name", "Show Task tooltip for %1", model.display)}; ${smartLauncherDescription}`;
            }
            case 2: {
                if (effectWatcher.registered) {
                    return `${i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@info:usagetip %1 task name", "Show windows side by side for %1", model.display)}; ${smartLauncherDescription}`;
                }
                // fallthrough
            }
            default:
                return `${i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@info:usagetip %1 task name", "Open textual list of windows for %1", model.display)}; ${smartLauncherDescription}`;
            }
        }

        return `${i18ndc("plasma_applet_org.kde.plasma.taskmanager", "@info:usagetip %1 task name", "Activate %1", model.display)}; ${smartLauncherDescription}`;
    }
    Accessible.role: Accessible.Button
    Accessible.onPressAction: leftTapHandler.leftClick()

    onToolTipVisibleChanged: toolTipVisible => {
        task.toolTipOpen = toolTipVisible;
        if (!toolTipVisible) {
            tasksRoot.toolTipOpenedByClick = null;
        } else {
            tasksRoot.toolTipAreaItem = task;
        }
    }

    onContainsMouseChanged: {
        if (containsMouse) {
            task.forceActiveFocus(Qt.MouseFocusReason);
            task.updateMainItemBindings();
        } else {
            tasksRoot.toolTipOpenedByClick = null;
        }
    }

    onHighlightedChanged: {
        // ensure it doesn't get stuck with a window highlighted
        tasksRoot.cancelHighlightWindows();
    }

    onPidChanged: updateAudioStreams({delay: false})
    onAppNameChanged: updateAudioStreams({delay: false})

    onIsWindowChanged: {
        if (model.IsWindow) {
            taskInitComponent.createObject(task);
            updateAudioStreams({delay: false});
        }
    }

    onChildCountChanged: {
        if (TaskTools.taskManagerInstanceCount < 2 && childCount > previousChildCount) {
            tasksRoot.tasksModel.requestPublishDelegateGeometry(modelIndex(), tasksRoot.backend.globalRect(task), task);
        }

        previousChildCount = childCount;
    }

    onIndexChanged: {
        hideToolTip();

        if (!inPopup && !tasksRoot.vertical
                && !Plasmoid.configuration.separateLaunchers) {
            tasksRoot.requestLayout();
        }
    }

    // Declared here because the backend module is a local directory import, not a URI.
    Component {
        id: smartLauncherComponent
        TaskManagerApplet.SmartLauncherItem {}
    }

    onSmartLauncherEnabledChanged: {
        if (smartLauncherEnabled && !smartLauncherItem) {
            const smartLauncher = smartLauncherComponent.createObject(task);

            smartLauncher.launcherUrl = Qt.binding(() => model.LauncherUrlWithoutIcon);

            smartLauncherItem = smartLauncher;
        }
    }

    onHasAudioStreamChanged: {
        const audioStreamIconActive = hasAudioStream && audioIndicatorsEnabled;
        if (!audioStreamIconActive) {
            if (audioStreamIcon !== null) {
                audioStreamIcon.destroy();
                audioStreamIcon = null;
            }
            return;
        }
        // Create item on demand instead of using Loader to reduce memory consumption,
        // because only a few applications have audio streams.
        const component = Qt.createComponent("AudioStream.qml");
        audioStreamIcon = component.createObject(task);
        component.destroy();
    }
    onAudioIndicatorsEnabledChanged: task.hasAudioStreamChanged()

    Keys.onMenuPressed: event => contextMenuTimer.start()
    Keys.onReturnPressed: event => TaskTools.activateTask(modelIndex(), model, event.modifiers, task, Plasmoid, tasksRoot, effectWatcher.registered)
    Keys.onEnterPressed: event => Keys.returnPressed(event);
    Keys.onSpacePressed: event => Keys.returnPressed(event);
    Keys.onUpPressed: event => Keys.leftPressed(event)
    Keys.onDownPressed: event => Keys.rightPressed(event)
    Keys.onLeftPressed: event => {
        if (!inPopup && (event.modifiers & Qt.ControlModifier) && (event.modifiers & Qt.ShiftModifier)) {
            tasksRoot.tasksModel.move(task.index, task.index - 1);
        } else {
            event.accepted = false;
        }
    }
    Keys.onRightPressed: event => {
        if (!inPopup && (event.modifiers & Qt.ControlModifier) && (event.modifiers & Qt.ShiftModifier)) {
            tasksRoot.tasksModel.move(task.index, task.index + 1);
        } else {
            event.accepted = false;
        }
    }

    function modelIndex(): var { // returns QModelIndex
        return inPopup
            ? tasksRoot.tasksModel.makeModelIndex(groupDialog.visualParent.index, index)
            : tasksRoot.tasksModel.makeModelIndex(index);
    }

    function showContextMenu(args: var): void {
        task.hideImmediately();
        contextMenu = tasksRoot.createContextMenu(task, modelIndex(), args) as ContextMenu;
        contextMenu.show();
    }

    function updateAudioStreams(args: var): void {
        if (args) {
            // When the task just appeared (e.g. virtual desktop switch), show the audio indicator
            // right away. Only when audio streams change during the lifetime of this task, delay
            // showing that to avoid distraction.
            delayAudioStreamIndicator = !!args.delay;
        }

        var pa = pulseAudio.item;
        if (!pa || !task.isWindow) {
            task.audioStreams = [];
            return;
        }

        // Check appid first for app using portal
        // https://docs.pipewire.org/page_portal.html
        var streams = pa.streamsForAppId(task.appId);
        if (!streams.length) {
            streams = pa.streamsForPid(model.AppPid);
            if (streams.length) {
                pa.registerPidMatch(model.AppName);
            } else {
                // We only want to fall back to appName matching if we never managed to map
                // a PID to an audio stream window. Otherwise if you have two instances of
                // an application, one playing and the other not, it will look up appName
                // for the non-playing instance and erroneously show an indicator on both.
                if (!pa.hasPidMatch(model.AppName)) {
                    streams = pa.streamsForAppName(model.AppName);
                }
            }
        }

        task.audioStreams = streams;
    }

    function toggleMuted(): void {
        if (muted) {
            task.audioStreams.forEach(item => item.unmute());
        } else {
            task.audioStreams.forEach(item => item.mute());
        }
    }

    // Will also be called in activateTaskAtIndex(index)
    function updateMainItemBindings(): void {
        if ((mainItem.parentTask === this && mainItem.rootIndex.row === index)
            || (tasksRoot.toolTipOpenedByClick === null && !active)
            || (tasksRoot.toolTipOpenedByClick !== null && tasksRoot.toolTipOpenedByClick !== this)) {
            return;
        }

        mainItem.blockingUpdates = (mainItem.isGroup !== model.IsGroupParent); // BUG 464597 Force unload the previous component

        mainItem.parentTask = this;
        mainItem.rootIndex = tasksRoot.tasksModel.makeModelIndex(index, -1);

        mainItem.appName = Qt.binding(() => model.AppName);
        mainItem.pidParent = Qt.binding(() => model.AppPid);
        mainItem.windows = Qt.binding(() => model.WinIdList);
        mainItem.isGroup = Qt.binding(() => model.IsGroupParent);
        mainItem.icon = Qt.binding(() => model.decoration);
        mainItem.launcherUrl = Qt.binding(() => model.LauncherUrlWithoutIcon);
        mainItem.isLauncher = Qt.binding(() => model.IsLauncher);
        mainItem.isMinimized = Qt.binding(() => model.IsMinimized);
        mainItem.display = Qt.binding(() => model.display);
        mainItem.genericName = Qt.binding(() => model.GenericName);
        mainItem.virtualDesktops = Qt.binding(() => model.VirtualDesktops);
        mainItem.isOnAllVirtualDesktops = Qt.binding(() => model.IsOnAllVirtualDesktops);
        mainItem.activities = Qt.binding(() => model.Activities);

        mainItem.smartLauncherCountVisible = Qt.binding(() => smartLauncherItem?.countVisible ?? false);
        mainItem.smartLauncherCount = Qt.binding(() => mainItem.smartLauncherCountVisible ? (smartLauncherItem?.count ?? 0) : 0);

        mainItem.blockingUpdates = false;
        tasksRoot.toolTipAreaItem = this;
    }

    Connections {
        target: pulseAudio.item
        ignoreUnknownSignals: true // Plasma-PA might not be available
        function onStreamsChanged(): void {
            task.updateAudioStreams({delay: true})
        }
    }

    DragHandler {
        id: taskDragHandler
        target: null // Don't physically move the item
        grabPermissions: PointerHandler.TakeOverForbidden
        onActiveChanged: {
            if (active) {
                task._dragStartSceneX = centroid.scenePosition.x;
                task._dragStartTaskX = task.x;
                tasksRoot.dragSource = task;
            } else {
                tasksRoot.dragSource = null;
            }
        }
    }

    // Track drag position in dockContainer coordinates for reordering
    property bool _moveCooldown: false
    readonly property real _dragLocalX: {
        if (!taskDragHandler.active) return -1;
        let scenePos = taskDragHandler.centroid.scenePosition;
        let local = dockRef.mapFromItem(null, scenePos.x, scenePos.y);
        return local.x;
    }
    on_DragLocalXChanged: {
        if (_dragLocalX < 0 || _moveCooldown) return;
        if (tasksRoot.tasksModel?.sortMode !== TaskManager.TasksModel.SortManual) return;

        // Find the target task by layout position, skipping the dragged task.
        // childAt() can't be used here because it returns the dragged task
        // (z:1000 + Translate makes its visual bounds follow the cursor).
        let target = null;
        let repeater = dockRef.taskRepeater;
        for (let i = 0; i < repeater.count; ++i) {
            let item = repeater.itemAt(i);
            if (!item || item === task) continue;
            if (_dragLocalX >= item.x && _dragLocalX < item.x + item.width) {
                target = item;
                break;
            }
        }

        if (target && target.index !== undefined && target.index !== index) {
            tasksRoot.tasksModel.move(index, target.index);
            _moveCooldown = true;
            _moveCooldownTimer.restart();
        }
    }
    Timer {
        id: _moveCooldownTimer
        interval: 200
        onTriggered: task._moveCooldown = false
    }

    TapHandler {
        id: menuTapHandler
        acceptedButtons: Qt.LeftButton
        acceptedDevices: PointerDevice.TouchScreen | PointerDevice.Stylus
        gesturePolicy: TapHandler.ReleaseWithinBounds
        onLongPressed: {
            // When we're a launcher, there's no window controls, so we can show all
            // places without the menu getting super huge.
            if (task.model.IsLauncher) {
                task.showContextMenu({showAllPlaces: true})
            } else {
                task.showContextMenu();
            }
        }
    }

    TapHandler {
        acceptedButtons: Qt.RightButton
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad | PointerDevice.Stylus
        gesturePolicy: TapHandler.WithinBounds // keeps the press from the panel, which would open its own menu
        // On release: a menu opened on press takes the release with it, and the next right click does nothing.
        onTapped: contextMenuTimer.start()
    }

    Timer {
        id: contextMenuTimer
        interval: 0
        onTriggered: menuTapHandler.longPressed()
    }

    TapHandler {
        id: leftTapHandler
        acceptedButtons: Qt.LeftButton
        onTapped: (eventPoint, button) => leftClick()

        function leftClick(): void {
            if (task.active) {
                task.hideToolTip();
            }
            TaskTools.activateTask(modelIndex(), model, point.modifiers, task, Plasmoid, tasksRoot, effectWatcher.registered);
        }
    }

    TapHandler {
        acceptedButtons: Qt.MiddleButton | Qt.BackButton | Qt.ForwardButton
        onTapped: (eventPoint, button) => {
            if (button === Qt.MiddleButton) {
                if (Plasmoid.configuration.middleClickAction === TaskManagerApplet.Backend.NewInstance) {
                    tasksRoot.tasksModel.requestNewInstance(modelIndex());
                } else if (Plasmoid.configuration.middleClickAction === TaskManagerApplet.Backend.Close) {
                    tasksRoot.tasksModel.requestClose(modelIndex());
                } else if (Plasmoid.configuration.middleClickAction === TaskManagerApplet.Backend.ToggleMinimized) {
                    tasksRoot.tasksModel.requestToggleMinimized(modelIndex());
                } else if (Plasmoid.configuration.middleClickAction === TaskManagerApplet.Backend.ToggleGrouping) {
                    tasksRoot.tasksModel.requestToggleGrouping(modelIndex());
                } else if (Plasmoid.configuration.middleClickAction === TaskManagerApplet.Backend.BringToCurrentDesktop) {
                    tasksRoot.tasksModel.requestVirtualDesktops(modelIndex(), [tasksRoot.tasksModel.virtualDesktop]);
                }
            } else if (button === Qt.BackButton || button === Qt.ForwardButton) {
                const playerData = mpris2Source.playerForLauncherUrl(task.model.LauncherUrlWithoutIcon, task.model.AppPid);
                if (playerData) {
                    if (button === Qt.BackButton) {
                        playerData.Previous();
                    } else {
                        playerData.Next();
                    }
                } else {
                    eventPoint.accepted = false;
                }
            }

            task.tasksRoot.cancelHighlightWindows();
        }
    }

    KSvg.FrameSvgItem {
        id: frame

        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 4
        height: tasksRoot.restHeight - 8
        imagePath: "widgets/tasks"

        property bool isHovered: task.highlighted && Plasmoid.configuration.taskHoverEffect
        property string basePrefix: "normal"
        prefix: isHovered ? TaskTools.taskPrefixHovered(basePrefix, Plasmoid.location) : TaskTools.taskPrefix(basePrefix, Plasmoid.location)
        // Only the margins and the prefix are used. The highlight is drawn below: Breeze's task frames have square
        // corners and an accent stripe on top, which clash with the rounded dock.
        visible: false
    }

    Rectangle {
        // Concentric with the dock: its 24 px corners minus a 12 px inset leave 12 px here (DESIGN.md, Q11).
        anchors.fill: frame
        radius: 12
        color: {
            const base = frame.basePrefix === "attention" ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.textColor;
            // The active window is shown by its dot below the icon, not by a tile: only attention and hover draw one.
            const strength = frame.basePrefix === "attention" ? 0.28 : frame.isHovered ? 0.1 : 0;
            return Qt.alpha(base, strength);
        }
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
    }

    // Running-app mark, centered in the 14 px below the icon: a dash in the accent for the active window, a dot in the
    // text color for the others, dimmer when minimized, and one more dot for a group. A pinned launcher shows nothing.
    Row {
        objectName: "pvcaRunningDot"
        visible: (task.model.IsWindow || task.model.IsGroupParent) && !task.inPopup
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 4
        spacing: 3

        Rectangle {
            width: task.model.IsActive ? 14 : 4
            height: 4
            radius: 2
            color: task.model.IsActive ? Kirigami.Theme.highlightColor
                : Qt.alpha(Kirigami.Theme.textColor, task.model.IsMinimized ? 0.3 : 0.6)
            Behavior on width { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
        Rectangle {
            visible: task.model.IsGroupParent
            width: 4
            height: 4
            radius: 2
            color: Qt.alpha(Kirigami.Theme.textColor, 0.6)
        }
    }

    Rectangle { // keyboard focus; the pointer has the magnification
        anchors.fill: frame
        visible: task.activeFocus && !task.containsMouse // hovering takes the focus too
        radius: 12
        color: "transparent"
        border.width: 2
        border.color: Kirigami.Theme.highlightColor
    }

    Loader {
        id: iconBox
        objectName: "pvcaDockIconBox"

        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenterOffset: _iconBottomOffset
        anchors.bottomMargin: 14 // room for the running dot (4 px, 4 px from the plate's edge)

        width: tasksRoot.displayIconSize
        height: tasksRoot.displayIconSize

        scale: zoomFactor
        transformOrigin: Item.Bottom

        z: highlighted ? 100 : 1

        asynchronous: true
        active: task.smartLauncherItem && task.smartLauncherItem.countVisible
        source: "TaskBadgeOverlay.qml"

        Kirigami.Icon {
            id: icon
            width: tasksRoot.displayIconSize
            height: tasksRoot.displayIconSize

            smooth: true
            antialiasing: true
            source: model.decoration
            fallback: "application-default-icon"

            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
        }

        Loader { // over the icon's lower edge, and magnified with it
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.margins: 4
            anchors.bottomMargin: 2 // over the tile's edge, with no sliver of icon below
            asynchronous: true
            active: task.smartLauncherItem && task.smartLauncherItem.progressVisible
            source: "TaskProgressOverlay.qml"
        }

        Loader {
            anchors.centerIn: parent
            width: tasksRoot.displayIconSize
            height: tasksRoot.displayIconSize
            active: model.IsStartup
            sourceComponent: busyIndicator
        }
    }
    PlasmaComponents3.Label {
        id: label

        visible: (task.inPopup || !task.tasksRoot.iconsOnly && !task.model.IsLauncher
            && (parent.width - iconBox.height - Kirigami.Units.smallSpacing) >= LayoutMetrics.spaceRequiredToShowText())

        anchors {
            fill: parent
            leftMargin: frame.margins.left + iconBox.width + LayoutMetrics.labelMargin
            topMargin: frame.margins.top
            rightMargin: frame.margins.right + (task.audioStreamIcon !== null && task.audioStreamIcon.visible ? (task.audioStreamIcon.width + LayoutMetrics.labelMargin) : 0)
            bottomMargin: frame.margins.bottom
        }

        wrapMode: (maximumLineCount === 1) ? Text.NoWrap : Text.Wrap
        elide: Text.ElideRight
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
        maximumLineCount: Plasmoid.configuration.maxTextLines || undefined

        // The accessible item of this element is only used for debugging
        // purposes, and it will never gain focus (thus it won't interfere
        // with screenreaders).
        Accessible.ignored: !visible
        Accessible.name: parent.Accessible.name + "-labelhint"

        // use State to avoid unnecessary re-evaluation when the label is invisible
        states: State {
            name: "labelVisible"
            when: label.visible

            PropertyChanges {
                label.text: task.model.display
            }
        }
    }

    states: [
        State {
            name: "launcher"
            when: task.model.IsLauncher

            PropertyChanges {
                frame.basePrefix: ""
            }
        },
        State {
            name: "attention"
            when: task.model.IsDemandingAttention || (task.smartLauncherItem && task.smartLauncherItem.urgent)

            PropertyChanges {
                frame.basePrefix: "attention"
            }
        },
        State {
            name: "minimized"
            when: task.model.IsMinimized

            PropertyChanges {
                frame.basePrefix: "minimized"
            }
        },
        State {
            name: "active"
            when: task.model.IsActive

            PropertyChanges {
                frame.basePrefix: "focus"
            }
        }
    ]

    Component.onCompleted: {
        if (!inPopup && model.IsWindow) {
            updateAudioStreams({delay: false});
        }

        if (!inPopup && !model.IsWindow) {
            taskInitComponent.createObject(task);
        }
        completed = true;
    }
}
