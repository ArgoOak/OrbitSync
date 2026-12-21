find_package(GTest CONFIG REQUIRED)

orbitsync_add_test(core.gtest OrbitSyncCoreGoogleTests
    TIMEOUT 30
    SOURCES VersionTest.cpp
    LIBRARIES OrbitSync::Core GTest::gtest_main
    ARGS --gtest_fail_if_no_test_selected)
set_tests_properties(core.gtest PROPERTIES WORKING_DIRECTORY "${PROJECT_SOURCE_DIR}")
