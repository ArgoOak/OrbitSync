add_executable(OrbitSyncDesktopDependencies DependencyTest.cpp)
target_compile_options(OrbitSyncDesktopDependencies PRIVATE /W4 /permissive- /Zc:__cplusplus /utf-8)
target_link_libraries(OrbitSyncDesktopDependencies PRIVATE
    Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::QuickControls2
    Qt6::Network Qt6::Sql Qt6::Svg Qt6::OpenGL)

add_test(NAME desktop.dependencies COMMAND OrbitSyncDesktopDependencies "${ORBITSYNC_QT_ROOT}")
set_tests_properties(desktop.dependencies PROPERTIES TIMEOUT 30)
set_property(TEST desktop.dependencies PROPERTY ENVIRONMENT
    "QT_QPA_PLATFORM=offscreen"
    "QT_FORCE_STDERR_LOGGING=1"
    "QT_PLUGIN_PATH=${ORBITSYNC_QT_ROOT}/plugins"
    "QML_IMPORT_PATH=${ORBITSYNC_QT_ROOT}/qml")
set_property(TEST desktop.dependencies PROPERTY ENVIRONMENT_MODIFICATION
    "PATH=path_list_prepend:${ORBITSYNC_QT_ROOT}/bin"
    "QT_QPA_PLATFORM_PLUGIN_PATH=unset:"
    "QML2_IMPORT_PATH=unset:")
