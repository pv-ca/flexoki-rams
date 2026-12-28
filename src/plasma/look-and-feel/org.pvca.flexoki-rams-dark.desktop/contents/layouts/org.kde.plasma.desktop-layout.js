// Flexoki-Rams default layout: a thin top bar for system controls and a floating
// bottom dock for apps. Used only when the user asks to reset the layout.
var top = new Panel
top.location = "top"
top.floating = false // a flush bar, like a menu bar
top.height = 2 * Math.ceil(gridUnit * 1.3 / 2) // 24 px at the default font, the height of macOS's menu bar
top.addWidget("org.kde.plasma.kickoff")
top.addWidget("org.kde.plasma.appmenu")
top.addWidget("org.kde.plasma.panelspacer")
top.addWidget("org.kde.plasma.systemtray")
// Like macOS: weekday, day and month beside the time, no year ("sex 20 nov 09:00").
var clock = top.addWidget("org.kde.plasma.digitalclock")
clock.currentConfigGroup = ["Appearance"]
clock.writeConfig("showDate", "true")
clock.writeConfig("dateDisplayFormat", "BesideTime")
clock.writeConfig("dateFormat", "custom")
clock.writeConfig("customDateFormat", "ddd d MMM")

// Without the dock (build dependencies missing) fall back to Breeze's icon task manager.
var hasDock = knownWidgetTypes.indexOf("org.pvca.flexokidock") !== -1
var bottom = new Panel
bottom.location = "bottom"
bottom.floating = true
bottom.lengthMode = "fit"
bottom.hiding = "dodgewindows" // a maximized window gets the whole screen, not a gap the height of a magnified icon
bottom.alignment = "center"
bottom.height = 2 * Math.ceil(gridUnit * 2.5 / 2) // the dock sets its own thickness
bottom.addWidget(hasDock ? "org.pvca.flexokidock" : "org.kde.plasma.icontasks")

var desktopsArray = desktopsForActivity(currentActivity())
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image"
}
