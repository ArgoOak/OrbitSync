#pragma once

namespace OrbitSync::Core
{
struct BuildInfo
{
    long cppStandard;
    int compilerVersion;
    bool debugRuntime;
};

[[nodiscard]] BuildInfo buildInfo() noexcept;
}
