#include <OrbitSync/Core/Error.hpp>

namespace OrbitSync::Core
{
ErrorInfo describe(ErrorCode code) noexcept
{
    switch (code)
    {
    case ErrorCode::Unknown:
        break;
    case ErrorCode::MissingInput:
        return {"CORE-1001", "CORE", "ERROR", false};
    case ErrorCode::InvalidFormat:
        return {"CORE-1002", "CORE", "ERROR", false};
    case ErrorCode::LogUnavailable:
        return {"CORE-1101", "CORE", "ERROR", false};
    case ErrorCode::LogWriteFailed:
        return {"CORE-1102", "CORE", "ERROR", false};
    }
    return {"CORE-0000", "CORE", "ERROR", false};
}
}
