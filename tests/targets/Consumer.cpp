#include <OrbitSync/TargetProbe/Probe.hpp>

#if __has_include(<OrbitSync/Core/BuildInfo.hpp>) || __has_include(<Version.hpp>)
#error "A private dependency leaked into the DLL consumer"
#endif

static_assert(__cplusplus >= 202302L);

int main()
{
    return orbitsync_probe_standard() == __cplusplus ? 0 : 1;
}
