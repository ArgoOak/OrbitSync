orbitsync_add_library(Core STATIC src/BuildInfo.cpp src/Error.cpp)
# Track the generated header even when Ninja cannot parse localized /showIncludes output.
set_source_files_properties(src/BuildInfo.cpp PROPERTIES OBJECT_DEPENDS "${orbit_generated}/Version.hpp")
target_include_directories(OrbitSyncCore PRIVATE "${orbit_generated}")

orbitsync_add_test(core.build_info OrbitSyncCoreTests
    SOURCES tests/BuildInfoTest.cpp
    LIBRARIES OrbitSync::Core
    ARGS "${PROJECT_VERSION}")

orbitsync_add_test(core.errors OrbitSyncErrorTests
    SOURCES tests/ErrorTest.cpp
    LIBRARIES OrbitSync::Core)
