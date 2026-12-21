cmake_minimum_required(VERSION 4.0)

if(CMAKE_SOURCE_DIR STREQUAL CMAKE_BINARY_DIR)
    message(FATAL_ERROR "Use a separate build tree (for example, cmake --preset windows-msvc-debug).")
endif()

set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/VERSION")
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/VERSION" orbit_version)
string(STRIP "${orbit_version}" orbit_version)
if(NOT orbit_version MATCHES "^(0|[1-9][0-9]*)[.](0|[1-9][0-9]*)[.](0|[1-9][0-9]*)$"
   OR CMAKE_MATCH_1 GREATER 65535 OR CMAKE_MATCH_2 GREATER 65535 OR CMAKE_MATCH_3 GREATER 65535)
    message(FATAL_ERROR "VERSION must contain major.minor.patch (0..65535, no leading zeros).")
endif()

option(ORBITSYNC_DESKTOP "Resolve the desktop Qt kit and vcpkg manifest" OFF)
option(BUILD_TESTING "Build the testing tree" ON)
option(ORBITSYNC_GTEST "Enable GoogleTest without requiring Qt" OFF)
if(BUILD_TESTING AND (ORBITSYNC_DESKTOP OR ORBITSYNC_GTEST))
    list(APPEND VCPKG_MANIFEST_FEATURES tests)
endif()
if(ORBITSYNC_DESKTOP)
    include(cmake/DesktopDependencies.cmake)
    orbitsync_prepare_desktop()
endif()

project(OrbitSync VERSION "${orbit_version}" LANGUAGES CXX RC)

if(NOT WIN32 OR NOT CMAKE_CXX_COMPILER_ID STREQUAL "MSVC"
   OR NOT CMAKE_CXX_COMPILER_ARCHITECTURE_ID STREQUAL "x64")
    message(FATAL_ERROR "OrbitSync requires the Windows x64 MSVC developer environment.")
endif()

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

set(orbit_generated "${PROJECT_BINARY_DIR}/generated")
configure_file(cmake/Version.hpp.in "${orbit_generated}/Version.hpp" @ONLY NEWLINE_STYLE LF)
configure_file(cmake/Version.rc.in "${orbit_generated}/Version.rc" @ONLY NEWLINE_STYLE LF)
configure_file(cmake/version.json.in "${orbit_generated}/version.json" @ONLY NEWLINE_STYLE LF)

include(CTest)
include(cmake/OrbitSyncTargets.cmake)

if(ORBITSYNC_DESKTOP)
    orbitsync_check_desktop_manifest()
    # Qt finalizes executables after their creation function has returned.
    # The shared kit loads QML plugins at runtime. Do not import unrelated private plugins.
    set(QT_SKIP_AUTO_QML_PLUGIN_INCLUSION ON)
    set(Qt6_DIR "${ORBITSYNC_QT_ROOT}/lib/cmake/Qt6")
    find_package(Qt6 6.12.1 EXACT CONFIG REQUIRED NO_DEFAULT_PATH
        COMPONENTS Core Gui Qml Quick QuickControls2 Network Sql Svg OpenGL)
    if(BUILD_TESTING)
        find_package(Qt6Test 6.12.1 EXACT CONFIG REQUIRED NO_DEFAULT_PATH
            PATHS "${ORBITSYNC_QT_ROOT}/lib/cmake/Qt6Test")
    endif()
    orbitsync_check_qt_targets()
endif()

add_subdirectory(libs)

option(ORBITSYNC_CONTRACTS "Enable JSON Schema contract tests with jsoncons" OFF)
if(BUILD_TESTING)
    if(ORBITSYNC_DESKTOP OR ORBITSYNC_CONTRACTS)
        add_subdirectory(contracts/tests)
    endif()
    if(ORBITSYNC_DESKTOP OR ORBITSYNC_GTEST)
        add_subdirectory(tests/core)
    endif()
    add_subdirectory(tests/targets)
    add_test(NAME cmake.reject_mixed_qt
        COMMAND "${CMAKE_COMMAND}" -P "${PROJECT_SOURCE_DIR}/tests/desktop/RejectMixedQt.cmake")
    if(ORBITSYNC_DESKTOP)
        add_subdirectory(tests/desktop)
    endif()
endif()
