cmake_minimum_required(VERSION 4.0)
include("${CMAKE_CURRENT_LIST_DIR}/../../cmake/DesktopDependencies.cmake")

# This guard must also run on Core-only CI workers without an installed Qt SDK.
set(ORBITSYNC_QT_ROOT "${CMAKE_CURRENT_LIST_DIR}/kit")
set(Qt6Gui_DIR "${ORBITSYNC_QT_ROOT}/lib/cmake/Qt6Gui")
orbitsync_check_qt_hints()
if(TRY_FOREIGN_KIT)
    set(Qt6Core_DIR "${CMAKE_CURRENT_LIST_DIR}/kit-other/lib/cmake/Qt6Core")
    orbitsync_check_qt_hints()
    return()
endif()

execute_process(COMMAND "${CMAKE_COMMAND}" -DTRY_FOREIGN_KIT=ON -P "${CMAKE_CURRENT_LIST_FILE}"
    RESULT_VARIABLE result ERROR_VARIABLE diagnostic)
if(result EQUAL 0 OR NOT diagnostic MATCHES "Qt6Core_DIR resolves outside ORBITSYNC_QT_ROOT")
    message(FATAL_ERROR "Unexpected mixed-kit result: ${result} ${diagnostic}")
endif()
