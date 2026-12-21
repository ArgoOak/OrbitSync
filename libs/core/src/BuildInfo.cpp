#include <OrbitSync/Core/BuildInfo.hpp>

#include "Version.hpp"

#include <charconv>
#include <expected>
#include <system_error>

static_assert(__cplusplus >= 202302L && _MSVC_LANG >= 202302L, "C++23 is required");
static_assert(__cpp_lib_expected >= 202202L, "std::expected is required");
static_assert(sizeof(void*) == 8);

namespace OrbitSync::Core
{
namespace
{
bool parseComponent(std::string_view text, std::uint16_t& value) noexcept
{
    if (text.empty() || (text.size() > 1 && text.front() == '0'))
    {
        return false;
    }
    const auto* begin = text.data();
    const auto* end = begin + text.size();
    const auto [next, error] = std::from_chars(begin, end, value);
    return error == std::errc{} && next == end;
}
}

Result<Version> parseVersion(std::optional<std::string_view> input)
{
    if (!input)
    {
        return std::unexpected(Error{ErrorCode::MissingInput, "version"});
    }

    const auto text = *input;
    const auto first = text.find('.');
    const auto second = first == text.npos ? text.npos : text.find('.', first + 1);
    Version result{};
    if (second == text.npos || !parseComponent(text.substr(0, first), result.major)
        || !parseComponent(text.substr(first + 1, second - first - 1), result.minor)
        || !parseComponent(text.substr(second + 1), result.patch))
    {
        return std::unexpected(Error{ErrorCode::InvalidFormat, "version"});
    }
    return result;
}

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
