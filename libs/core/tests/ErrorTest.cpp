#include <OrbitSync/Core/Error.hpp>

#include <OrbitSync/Core/BuildInfo.hpp>

#include <iostream>
#include <string_view>
#include <type_traits>

namespace
{
using namespace OrbitSync::Core;
using namespace std::string_view_literals;

static_assert(std::is_same_v<Result<void>, std::expected<void, Error>>);

bool checkFailure(const Result<Version>& result, ErrorCode code, std::string_view id)
{
    if (result || result.error().code != code || result.error().field != "version"
        || result.error().runId.has_value())
    {
        return false;
    }
    const auto info = describe(result.error().code);
    return info.id == id && info.module == "CORE" && info.severity == "ERROR" && !info.retryable;
}

bool checkPropagation()
{
    Result<void> status;
    if (!status)
    {
        return false;
    }
    {
        auto parsed = parseVersion("invalid"sv);
        if (parsed)
        {
            return false;
        }
        std::string runId = "demo-run-12345678901234567890";
        parsed.error().runId = runId;
        status = std::unexpected(parsed.error());
        runId.clear();
    }
    return !status && status.error().code == ErrorCode::InvalidFormat
           && status.error().runId == "demo-run-12345678901234567890"
           && status.error().field == "version";
}
}

int main()
try
{
    if (!checkFailure(parseVersion(std::nullopt), ErrorCode::MissingInput, "CORE-1001"))
    {
        std::cerr << "Absent version must report CORE-1001\n";
        return 1;
    }
    constexpr std::string_view INVALID[] = {
        "",           " ",         "1",         "1.2",      ".1.2",   "1..2",
        "1.2.",       "1.2.3.4",   "1.2.3.",    "01.2.3",   "1.02.3", "1.2.03",
        "-1.2.3",     "1.+2.3",    " 1.2.3",    "1.2.3\n",  "v1.2.3", "1.2.3-beta",
        "1.2.3\0x"sv, "65536.0.0", "0.65536.0", "0.0.65536"};
    for (const auto text : INVALID)
    {
        if (!checkFailure(parseVersion(text), ErrorCode::InvalidFormat, "CORE-1002"))
        {
            std::cerr << "Expected CORE-1002 for test input: " << text << '\n';
            return 1;
        }
    }
    const auto valid = parseVersion("0.42.65535"sv);
    if (!valid || valid->major != 0 || valid->minor != 42 || valid->patch != 65535
        || !parseVersion(version()))
    {
        std::cerr << "Failed to parse a canonical version\n";
        return 1;
    }
    const auto unknown = describe(Error{}.code);
    const auto unrecognized = describe(static_cast<ErrorCode>(65535));
    if (unknown.id != "CORE-0000" || unknown.retryable || unrecognized.id != unknown.id
        || !checkPropagation())
    {
        std::cerr << "Invalid fallback or lost error context\n";
        return 1;
    }
    return 0;
}
catch (...)
{
    return 2;
}
