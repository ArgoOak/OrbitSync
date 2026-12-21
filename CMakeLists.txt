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
add_subdirectory(libs)

if(BUILD_TESTING)
    add_test(NAME cmake.reject_mixed_qt
        COMMAND "${CMAKE_COMMAND}" -P "${PROJECT_SOURCE_DIR}/tests/desktop/RejectMixedQt.cmake")
endif()

if(ORBITSYNC_DESKTOP)
    orbitsync_find_desktop_dependencies()
    if(BUILD_TESTING)
        add_subdirectory(tests/desktop)
    endif()
endif()
