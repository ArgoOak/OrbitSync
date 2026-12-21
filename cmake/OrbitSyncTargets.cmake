include_guard(GLOBAL)
include(GenerateExportHeader)

function(_orbitsync_configure_target target)
    set_target_properties(${target} PROPERTIES
        CXX_STANDARD 23
        CXX_STANDARD_REQUIRED ON
        CXX_EXTENSIONS OFF)
    target_compile_options(${target} PRIVATE
        "$<$<COMPILE_LANGUAGE:CXX>:/W4;/permissive-;/Zc:__cplusplus;/utf-8>")

    get_target_property(kind ${target} TYPE)
    if(kind STREQUAL "EXECUTABLE" OR kind STREQUAL "SHARED_LIBRARY")
        target_sources(${target} PRIVATE "${orbit_generated}/Version.rc")
    endif()
endfunction()

function(orbitsync_add_library module kind)
    if(NOT kind MATCHES "^(STATIC|SHARED)$")
        message(FATAL_ERROR "OrbitSync library ${module} must be STATIC or SHARED.")
    endif()
    set(target "OrbitSync${module}")
    add_library(${target} ${kind} ${ARGN})
    add_library(OrbitSync::${module} ALIAS ${target})
    _orbitsync_configure_target(${target})
    target_compile_features(${target} PUBLIC cxx_std_23)
    target_include_directories(${target} PUBLIC
        "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")

    if(kind STREQUAL "SHARED")
        set_target_properties(${target} PROPERTIES WINDOWS_EXPORT_ALL_SYMBOLS OFF)
        set(exports "${CMAKE_CURRENT_BINARY_DIR}/${target}-include")
        string(TOUPPER "${module}" upper)
        generate_export_header(${target}
            EXPORT_MACRO_NAME "ORBITSYNC_${upper}_API"
            EXPORT_FILE_NAME "${exports}/OrbitSync/${module}/Export.hpp")
        target_include_directories(${target} PUBLIC "$<BUILD_INTERFACE:${exports}>")
        target_compile_definitions(${target} PRIVATE "$<$<COMPILE_LANGUAGE:RC>:ORBITSYNC_VERSION_DLL>")
    endif()
endfunction()

function(orbitsync_add_desktop_executable target)
    if(NOT ORBITSYNC_DESKTOP OR NOT TARGET Qt6::Gui)
        message(FATAL_ERROR "Desktop target ${target} requires a configured OrbitSync desktop preset.")
    endif()
    qt6_add_executable(${target} WIN32 ${ARGN})
    _orbitsync_configure_target(${target})
    target_link_libraries(${target} PRIVATE Qt6::Gui)
    set_target_properties(${target} PROPERTIES AUTOMOC ON)
endfunction()

function(orbitsync_add_test name target)
    if(NOT BUILD_TESTING)
        return()
    endif()
    cmake_parse_arguments(PARSE_ARGV 2 test "DESKTOP" "TIMEOUT" "SOURCES;LIBRARIES;ARGS")
    if(NOT test_SOURCES OR test_UNPARSED_ARGUMENTS OR test_KEYWORDS_MISSING_VALUES)
        message(FATAL_ERROR "Invalid test ${name}: expected [DESKTOP] [TIMEOUT seconds] SOURCES ... [LIBRARIES ...] [ARGS ...]")
    endif()
    if(DEFINED test_TIMEOUT AND NOT test_TIMEOUT MATCHES "^[1-9][0-9]*$")
        message(FATAL_ERROR "Invalid TIMEOUT for ${name}: expected a positive number of seconds.")
    endif()
    if(test_DESKTOP)
        orbitsync_add_desktop_executable(${target} ${test_SOURCES})
    else()
        add_executable(${target} ${test_SOURCES})
        _orbitsync_configure_target(${target})
    endif()
    if(test_LIBRARIES)
        target_link_libraries(${target} PRIVATE ${test_LIBRARIES})
    endif()
    add_test(NAME "${name}" COMMAND ${target} ${test_ARGS})
    if(DEFINED test_TIMEOUT)
        set_tests_properties("${name}" PROPERTIES TIMEOUT "${test_TIMEOUT}")
    endif()
    if(test_DESKTOP)
        set_property(TEST "${name}" PROPERTY ENVIRONMENT
            "QT_FORCE_STDERR_LOGGING=1"
            "QT_PLUGIN_PATH=${ORBITSYNC_QT_ROOT}/plugins"
            "QML_IMPORT_PATH=${ORBITSYNC_QT_ROOT}/qml")
        set_property(TEST "${name}" PROPERTY ENVIRONMENT_MODIFICATION
            "PATH=path_list_prepend:${ORBITSYNC_QT_ROOT}/bin"
            "QT_QPA_PLATFORM_PLUGIN_PATH=unset:"
            "QML2_IMPORT_PATH=unset:")
    endif()
endfunction()
