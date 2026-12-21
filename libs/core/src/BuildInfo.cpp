#include <OrbitSync/Core/BuildInfo.hpp>

#include "Version.hpp"

#include <expected>

static_assert(__cplusplus >= 202302L && _MSVC_LANG >= 202302L, "C++23 is required");
static_assert(__cpp_lib_expected >= 202202L, "std::expected is required");
static_assert(sizeof(void*) == 8);

namespace OrbitSync::Core
{
std::string_view version() noexcept
{
    return PROJECT_VERSION_STRING;
}

BuildInfo buildInfo() noexcept
{
#ifdef _DEBUG
    constexpr bool DEBUG_RUNTIME = true;
#else
    constexpr bool DEBUG_RUNTIME = false;
#endif
    return {__cplusplus, _MSC_FULL_VER, DEBUG_RUNTIME};
}
}
