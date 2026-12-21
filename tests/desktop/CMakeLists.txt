orbitsync_add_test(desktop.dependencies OrbitSyncDesktopDependencies DESKTOP
    TIMEOUT 30
    SOURCES DependencyTest.cpp
    LIBRARIES Qt6::Qml Qt6::Quick Qt6::QuickControls2 Qt6::Network Qt6::Sql Qt6::Svg Qt6::OpenGL
    ARGS "${ORBITSYNC_QT_ROOT}")
set_property(TEST desktop.dependencies APPEND PROPERTY ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

orbitsync_add_test(desktop.qttest OrbitSyncQtTests DESKTOP
    TIMEOUT 30
    SOURCES ApplicationVersionTest.cpp
    LIBRARIES OrbitSync::Core Qt6::Test)
# Keep Qt Test diagnostics on the CTest console, including on Windows.
set_target_properties(OrbitSyncQtTests PROPERTIES WIN32_EXECUTABLE OFF)
set_tests_properties(desktop.qttest PROPERTIES WORKING_DIRECTORY "${PROJECT_SOURCE_DIR}")
