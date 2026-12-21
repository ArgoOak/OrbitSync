#pragma once

#include <cstdint>
#include <expected>
#include <optional>
#include <string>
#include <string_view>

namespace OrbitSync::Core
{
enum class ErrorCode : std::uint16_t
{
    Unknown = 0,
    MissingInput = 1001,
    InvalidFormat = 1002,
    LogUnavailable = 1101,
    LogWriteFailed = 1102
};

struct ErrorInfo
{
    std::string_view id;
    std::string_view module;
    std::string_view severity;
    bool retryable;
};

// Views refer to static storage. Only the full identifier is stable across modules.
[[nodiscard]] ErrorInfo describe(ErrorCode code) noexcept;

struct Error
{
    ErrorCode code = ErrorCode::Unknown;
    // Use a schema field name, never the rejected value or a file path.
    std::string field;
    std::optional<std::string> runId = std::nullopt;
};

template <typename T> using Result = std::expected<T, Error>;
}
