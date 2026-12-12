# Flexoki-Rams window decoration and application style: a modified Breeze 6.8.2.
# Qt6 only; installs side by side with Breeze under its own plugin names.
cmake_minimum_required(VERSION 3.16)
project(flexoki-rams-breeze)
set(PROJECT_VERSION "6.8.2")

set(KF6_MIN_VERSION "6.30.0")
set(QT_MIN_VERSION "6.11.0")
set(KDE_COMPILERSETTINGS_LEVEL "5.82")

find_package(ECM ${KF6_MIN_VERSION} REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH} ${CMAKE_SOURCE_DIR}/cmake)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(QT_NO_CREATE_VERSIONLESS_TARGETS ON)
set(QT_NO_CREATE_VERSIONLESS_FUNCTIONS ON)
set(QT_MAJOR_VERSION 6)

include(FeatureSummary)
include(GenerateExportHeader)
include(ECMQtDeclareLoggingCategory)
include(KDEInstallDirs6)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 ${QT_MIN_VERSION} REQUIRED CONFIG COMPONENTS Widgets Core Svg DBus Quick)
set(HAVE_QTDBUS ${Qt6DBus_FOUND})
find_package(KF6 ${KF6_MIN_VERSION} REQUIRED COMPONENTS
    CoreAddons ColorScheme Config GuiAddons I18n IconThemes WindowSystem KCMUtils)
find_package(KF6FrameworkIntegration ${KF6_MIN_VERSION} CONFIG REQUIRED)
find_package(KDecoration3 REQUIRED)

set(BREEZE_HAVE_KSTYLE ${KF6FrameworkIntegration_FOUND})
set(BREEZE_HAVE_QTQUICK ${Qt6Quick_FOUND})

add_subdirectory(libbreezecommon libbreezecommon6)
add_subdirectory(kstyle kstyle6)
add_subdirectory(kdecoration)

feature_summary(WHAT ALL FATAL_ON_MISSING_REQUIRED_PACKAGES)
