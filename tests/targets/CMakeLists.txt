orbitsync_add_library(TargetProbe SHARED Probe.cpp)
target_link_libraries(OrbitSyncTargetProbe PRIVATE OrbitSync::Core)

orbitsync_add_test(targets.shared_consumer OrbitSyncTargetConsumer
    SOURCES Consumer.cpp
    LIBRARIES OrbitSync::TargetProbe)
