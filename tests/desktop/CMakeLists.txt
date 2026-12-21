orbitsync_add_test(desktop.dependencies OrbitSyncDesktopDependencies DESKTOP
    TIMEOUT 30
    SOURCES DependencyTest.cpp
    LIBRARIES Qt6::Qml Qt6::Quick Qt6::QuickControls2 Qt6::Network Qt6::Sql Qt6::Svg Qt6::OpenGL
    ARGS "${ORBITSYNC_QT_ROOT}")
set_property(TEST desktop.dependencies APPEND PROPERTY ENVIRONMENT "QT_QPA_PLATFORM=offscreen")
