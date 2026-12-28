// SPDX-FileCopyrightText: 2026 Paulo V.
// SPDX-License-Identifier: LGPL-2.1-or-later
// An option beside the Global Theme's flush bar. "Add Panel" only adds: remove the old top bar by hand.
function island(alignment) {
    var panel = new Panel
    panel.location = "top"
    panel.floating = true
    panel.lengthMode = "fit"
    panel.alignment = alignment
    panel.height = 2 * Math.ceil(gridUnit * 1.9 / 2) // 36 px at the default font: the floating look needs the room
    panel.opacity = "translucent"
    return panel
}

var left = island("left")
var launcher = left.addWidget("org.kde.plasma.kickoff")
launcher.currentConfigGroup = ["General"]
launcher.writeConfig("icon", "start-here-flexoki-rams-symbolic")
if (knownWidgetTypes.indexOf("org.pvca.flexokiappname") !== -1) left.addWidget("org.pvca.flexokiappname")
left.addWidget("org.kde.plasma.appmenu")

var right = island("right")
var tray = right.addWidget("org.kde.plasma.systemtray")
tray.currentConfigGroup = ["General"]
tray.writeConfig("iconSpacing", 6)
var clock = right.addWidget("org.kde.plasma.digitalclock")
clock.currentConfigGroup = ["Appearance"]
clock.writeConfig("showDate", "true")
clock.writeConfig("dateDisplayFormat", "BesideTime")
clock.writeConfig("dateFormat", "custom")
clock.writeConfig("customDateFormat", "ddd d MMM")
clock.writeConfig("autoFontAndSize", "false") // else the text grows with the panel, past the menu's
var font = ConfigFile("kdeglobals", "General").readEntry("font") // "Noto Sans,10,..."; nothing at the default
clock.writeConfig("fontSize", String(parseInt(String(font).split(",")[1], 10) || 10))
clock.writeConfig("fontWeight", "400")
