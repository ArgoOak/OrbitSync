#pragma once

#include <string_view>

namespace OrbitSync::Core
{
struct BuildInfo
{
    long cppStandard;
    int compilerVersion;
    bool debugRuntime;
};

[[nodiscard]] std::string_view version() noexcept;
[[nodiscard]] BuildInfo buildInfo() noexcept;
}
