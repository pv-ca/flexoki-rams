// Flexoki-Rams default layout: a thin top bar for system controls and a floating
// bottom dock for apps. Used only when the user asks to reset the layout.
var top = new Panel
top.location = "top"
top.floating = false // a flush bar, like a menu bar
top.height = 2 * Math.ceil(gridUnit * 1.6 / 2) // 30 px at the default font: room around the marks
top.opacity = "translucent"
var margin = top.addWidget("org.kde.plasma.panelspacer") // the launcher must not sit on the screen's edge
margin.currentConfigGroup = ["General"]
margin.writeConfig("expanding", "false")
margin.writeConfig("length", "8")
var launcher = top.addWidget("org.kde.plasma.kickoff")
launcher.currentConfigGroup = ["General"]
launcher.writeConfig("icon", "start-here-flexoki-rams-symbolic") // other icon themes fall back to their start-here
if (knownWidgetTypes.indexOf("org.pvca.flexokiappname") !== -1) top.addWidget("org.pvca.flexokiappname")
top.addWidget("org.kde.plasma.appmenu")
top.addWidget("org.kde.plasma.panelspacer")
var tray = top.addWidget("org.kde.plasma.systemtray")
tray.currentConfigGroup = ["General"] // the tray is a containment: this lands in its own settings
tray.writeConfig("iconSpacing", 6)
// Like macOS: weekday, day and month beside the time, no year ("sex 20 nov 09:00").
var clock = top.addWidget("org.kde.plasma.digitalclock")
clock.currentConfigGroup = ["Appearance"]
clock.writeConfig("showDate", "true")
clock.writeConfig("dateDisplayFormat", "BesideTime")
clock.writeConfig("dateFormat", "custom")
clock.writeConfig("customDateFormat", "ddd d MMM")
clock.writeConfig("autoFontAndSize", "false") // else the text grows with the panel, past the menu's
var font = ConfigFile("kdeglobals", "General").readEntry("font") // "Noto Sans,10,..."; nothing at the default
clock.writeConfig("fontSize", String(parseInt(String(font).split(",")[1], 10) || 10))
clock.writeConfig("fontWeight", "400")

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
