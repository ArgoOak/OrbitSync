find_package(jsoncons CONFIG REQUIRED)
find_package(Python3 3.14 EXACT REQUIRED COMPONENTS Interpreter)

add_executable(OrbitSyncContractProbe Validate.cpp)
_orbitsync_configure_target(OrbitSyncContractProbe)
target_compile_options(OrbitSyncContractProbe PRIVATE /bigobj)
target_link_libraries(OrbitSyncContractProbe PRIVATE jsoncons::jsoncons)

add_test(NAME contracts.v1
    COMMAND Python3::Interpreter -I "${CMAKE_CURRENT_SOURCE_DIR}/verify.py"
            --cpp "$<TARGET_FILE:OrbitSyncContractProbe>")
set_tests_properties(contracts.v1 PROPERTIES TIMEOUT 60)
