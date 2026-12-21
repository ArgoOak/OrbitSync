add_library(OrbitSyncCore STATIC src/BuildInfo.cpp)
# Track the generated header even when Ninja cannot parse localized /showIncludes output.
set_source_files_properties(src/BuildInfo.cpp PROPERTIES OBJECT_DEPENDS "${orbit_generated}/Version.hpp")
add_library(OrbitSync::Core ALIAS OrbitSyncCore)
target_compile_features(OrbitSyncCore PUBLIC cxx_std_23)
target_include_directories(OrbitSyncCore PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")
target_include_directories(OrbitSyncCore PRIVATE "${orbit_generated}")
target_compile_options(OrbitSyncCore PRIVATE /W4 /permissive- /Zc:__cplusplus /utf-8)

if(BUILD_TESTING)
    add_executable(OrbitSyncCoreTests tests/BuildInfoTest.cpp "${orbit_generated}/Version.rc")
    target_link_libraries(OrbitSyncCoreTests PRIVATE OrbitSync::Core)
    target_compile_options(OrbitSyncCoreTests PRIVATE
        "$<$<COMPILE_LANGUAGE:CXX>:/W4;/permissive-;/Zc:__cplusplus;/utf-8>")
    add_test(NAME core.build_info COMMAND OrbitSyncCoreTests "${PROJECT_VERSION}")
endif()
