find_package(spdlog 1.17 CONFIG REQUIRED)

orbitsync_add_library(Diagnostics STATIC src/DesktopLog.cpp)
target_link_libraries(OrbitSyncDiagnostics PUBLIC OrbitSync::Core PRIVATE spdlog::spdlog_header_only)
# Keep the wide filename configuration private to the single spdlog translation unit.
target_compile_definitions(OrbitSyncDiagnostics PRIVATE SPDLOG_WCHAR_FILENAMES NOMINMAX WIN32_LEAN_AND_MEAN)

if(BUILD_TESTING)
    find_package(Python3 3.14 EXACT REQUIRED COMPONENTS Interpreter)
    add_executable(OrbitSyncLogProbe tests/LogProbe.cpp)
    _orbitsync_configure_target(OrbitSyncLogProbe)
    target_link_libraries(OrbitSyncLogProbe PRIVATE OrbitSync::Diagnostics)
    add_test(NAME diagnostics.desktop_log
        COMMAND Python3::Interpreter -I "${CMAKE_CURRENT_SOURCE_DIR}/tests/verify_log.py"
                "$<TARGET_FILE:OrbitSyncLogProbe>" "$<CONFIG>")
    set_tests_properties(diagnostics.desktop_log PROPERTIES TIMEOUT 90)
endif()
