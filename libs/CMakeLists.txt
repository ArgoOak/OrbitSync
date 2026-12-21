add_subdirectory(core)

option(ORBITSYNC_DIAGNOSTICS "Build desktop diagnostics without requiring Qt" OFF)
if(ORBITSYNC_DESKTOP OR ORBITSYNC_DIAGNOSTICS)
    add_subdirectory(diagnostics)
endif()
