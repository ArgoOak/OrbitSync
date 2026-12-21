#include <OrbitSync/Core/BuildInfo.hpp>
#include <OrbitSync/TargetProbe/Probe.hpp>

extern "C" long orbitsync_probe_standard() noexcept
{
    return OrbitSync::Core::buildInfo().cppStandard;
}
