#!/bin/sh
# Print the versions the compiled decoration and style were built against: Plasma, Qt and KDecoration.
# install.sh stores the output next to the build; the login check compares it with the output now.
# shortcut: Fedora's rpm names, on another distribution rpm prints nothing and only Plasma is compared.
QT_QPA_PLATFORM=offscreen plasmashell --version
rpm -q --qf '%{NAME} %{VERSION}\n' qt6-qtbase kdecoration 2>/dev/null | grep -v 'not installed'
exit 0
