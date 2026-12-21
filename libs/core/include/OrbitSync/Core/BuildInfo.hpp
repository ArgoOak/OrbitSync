#pragma once

#include <OrbitSync/Core/Error.hpp>

#include <cstdint>
#include <optional>
#include <string_view>

namespace OrbitSync::Core
{
struct BuildInfo
{
    long cppStandard;
    int compilerVersion;
    bool debugRuntime;
};

struct Version
{
    std::uint16_t major;
    std::uint16_t minor;
    std::uint16_t patch;
};

// Accept a canonical major.minor.patch field, without a tag prefix or whitespace.
[[nodiscard]] Result<Version> parseVersion(std::optional<std::string_view> input);
[[nodiscard]] std::string_view version() noexcept;
[[nodiscard]] BuildInfo buildInfo() noexcept;
}
