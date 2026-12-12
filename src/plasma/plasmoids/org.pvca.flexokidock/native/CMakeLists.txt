# SPDX-FileCopyrightText: 2026 Paulo V.
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Task manager backend for the dock, built as a QML module that lives inside the
# plasmoid package (contents/ui/backend), so the dock loads without Plasma's stock
# task manager and without changing QT_PLUGIN_PATH or QML_IMPORT_PATH.
# The C++ files are unmodified copies from plasma-desktop 6.8.2
# (applets/taskmanager and kcms/recentFiles); update them together with Plasma.
#
# Build: cmake -B build -S native && cmake --build build   (install.sh does this)

cmake_minimum_required(VERSION 3.22)
project(flexokidock_backend LANGUAGES CXX)

set(QT_MIN_VERSION 6.8)
set(KF_MIN_VERSION 6.10)
find_package(ECM ${KF_MIN_VERSION} REQUIRED NO_MODULE)
list(APPEND CMAKE_MODULE_PATH ${ECM_MODULE_PATH})
include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)
include(ECMQtDeclareLoggingCategory)

find_package(Qt6 ${QT_MIN_VERSION} REQUIRED COMPONENTS Core DBus Gui Qml Quick Widgets)
find_package(KF6 ${KF_MIN_VERSION} REQUIRED COMPONENTS
    Config GlobalAccel I18n KIO Notifications Service WindowSystem XmlGui)
find_package(PlasmaActivities REQUIRED)
find_package(PlasmaActivitiesStats REQUIRED)
find_package(KSysGuard REQUIRED)
find_package(LibNotificationManager REQUIRED)

qt_policy(SET QTP0001 NEW)
qt_add_qml_module(flexokidockbackend
    URI org.pvca.flexokidock.backend
    PLUGIN_TARGET flexokidockbackend
    OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/org/pvca/flexokidock/backend
    SOURCES
        backend.cpp backend.h
        smartlauncherbackend.cpp smartlauncherbackend.h
        smartlauncheritem.cpp smartlauncheritem.h
)

# QML looks for lib<plugin>.so; KDE's settings drop the prefix for modules.
set_target_properties(flexokidockbackend PROPERTIES PREFIX "lib")

kconfig_add_kcfg_files(flexokidockbackend kactivitymanagerd_plugins_settings.kcfgc)

ecm_qt_declare_logging_category(flexokidockbackend
    HEADER log_settings.h
    IDENTIFIER TASKMANAGER_DEBUG
    CATEGORY_NAME org.pvca.flexokidock)

target_compile_definitions(flexokidockbackend PRIVATE
    TRANSLATION_DOMAIN=\"plasma_applet_org.kde.plasma.taskmanager\")

target_link_libraries(flexokidockbackend PRIVATE
    Qt::Core Qt::DBus Qt::Gui Qt::Qml Qt::Quick Qt::Widgets
    Plasma::Activities
    Plasma::ActivitiesStats
    KF6::ConfigCore
    KF6::ConfigGui
    KF6::GlobalAccel
    KF6::I18n
    KF6::KIOCore
    KF6::KIOGui
    KF6::KIOFileWidgets
    KF6::Notifications
    KF6::Service
    KF6::WindowSystem
    KF6::XmlGui
    KSysGuard::ProcessCore
    PW::LibNotificationManager)
