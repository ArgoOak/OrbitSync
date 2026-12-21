#include <OrbitSync/Diagnostics/DesktopLog.hpp>

#include <spdlog/async_logger.h>
#include <spdlog/details/thread_pool.h>
#include <spdlog/pattern_formatter.h>
#include <spdlog/sinks/rotating_file_sink.h>

#include <Windows.h>

#include <atomic>
#include <chrono>
#include <format>
#include <mutex>
#include <string>
#include <utility>

namespace OrbitSync::Diagnostics
{
namespace
{
namespace fs = std::filesystem;
using Sink = spdlog::sinks::rotating_file_sink_mt;
constexpr std::size_t MAX_FILES = 10;
constexpr std::size_t QUEUE_SIZE = 8192;

struct CloseHandleDeleter
{
    void operator()(HANDLE handle) const noexcept
    {
        CloseHandle(handle);
    }
};

bool isRunId(std::string_view id) noexcept
{
    // Accept only generated UUIDs or the numbered IDs used by local runs and examples.
    if (id.starts_with("run-") || id.starts_with("demo-"))
    {
        id.remove_prefix(id.starts_with("run-") ? 4 : 5);
        return !id.empty() && id.size() <= 20 && id.find_first_not_of("0123456789") == id.npos;
    }
    if (id.size() != 36)
    {
        return false;
    }
    for (std::size_t i = 0; i < id.size(); ++i)
    {
        const char c = id[i];
        const bool dash = i == 8 || i == 13 || i == 18 || i == 23;
        const bool hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
        if (dash ? c != '-' : !hex)
        {
            return false;
        }
    }
    return true;
}

std::string safeRunId(std::string_view id)
{
    return isRunId(id) ? std::format("\"{}\"", id) : "null";
}

std::string_view eventName(Event event) noexcept
{
    switch (event)
    {
    case Event::Started:
        return "desktop.started";
    case Event::Stopped:
        return "desktop.stopped";
    case Event::RunStarted:
        return "run.started";
    case Event::RunFinished:
        return "run.finished";
    case Event::RunCancelled:
        return "run.cancelled";
    case Event::Heartbeat:
        return "desktop.heartbeat";
    }
    return {};
}

using Handle = std::unique_ptr<void, CloseHandleDeleter>;

std::uint64_t ticks(FILETIME time) noexcept
{
    return (static_cast<std::uint64_t>(time.dwHighDateTime) << 32) | time.dwLowDateTime;
}

bool prepareFiles(const fs::path& base, std::size_t count)
{
    // Inspect and, if expired, delete the same file without following reparse points.
    using FileTicks = std::chrono::duration<std::uint64_t, std::ratio<1, 10000000>>;
    FILETIME now{};
    GetSystemTimeAsFileTime(&now);
    const auto cutoff = ticks(now) - FileTicks(std::chrono::days{30}).count();
    for (std::size_t index = 0; index < MAX_FILES; ++index)
    {
        const auto file = Sink::calc_filename(base.native(), index);
        const auto raw = CreateFileW(file.c_str(), FILE_READ_ATTRIBUTES | DELETE, 0, nullptr,
                                     OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
        if (raw == INVALID_HANDLE_VALUE)
        {
            if (GetLastError() == ERROR_FILE_NOT_FOUND)
            {
                continue;
            }
            return false;
        }
        const Handle handle(raw);
        BY_HANDLE_FILE_INFORMATION info{};
        if (!GetFileInformationByHandle(handle.get(), &info) || info.nNumberOfLinks != 1
            || (info.dwFileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY))
                   != 0)
        {
            return false;
        }
        if (index >= count || ticks(info.ftLastWriteTime) < cutoff)
        {
            FILE_DISPOSITION_INFO remove{TRUE};
            if (!SetFileInformationByHandle(handle.get(), FileDispositionInfo, &remove,
                                            sizeof(remove)))
            {
                return false;
            }
        }
    }
    return true;
}
}

struct DesktopLog::State
{
    std::mutex mutex;
    std::atomic_bool failed{false};
    Handle lock;
    std::shared_ptr<spdlog::details::thread_pool> pool;
    std::shared_ptr<spdlog::async_logger> logger;

    Core::Result<void> enqueue(spdlog::level::level_enum level, const std::string& payload)
    {
        const std::scoped_lock guard(mutex);
        if (!logger)
        {
            return std::unexpected(Core::Error{Core::ErrorCode::LogUnavailable, "log"});
        }
        if (!failed)
        {
            logger->log(level, "{}", payload);
        }
        if (failed)
        {
            return std::unexpected(Core::Error{Core::ErrorCode::LogWriteFailed, "log"});
        }
        return {};
    }

    bool shutdown()
    {
        const std::scoped_lock guard(mutex);
        if (logger)
        {
            // The private single-worker pool drains the FIFO before its destructor joins.
            try
            {
                logger->flush();
            }
            catch (...)
            {
                failed = true;
            }
            pool.reset();
            logger.reset();
            lock.reset();
        }
        return !failed;
    }
};

DesktopLog::DesktopLog(std::unique_ptr<State> state) : m_state(std::move(state)) {}

DesktopLog::~DesktopLog()
{
    m_state->shutdown();
}

Core::Result<std::unique_ptr<DesktopLog>> DesktopLog::open(const LogOptions& options)
{
    if (!options.directory.is_absolute() || options.bytesPerFile < 512 || options.fileCount < 2
        || options.fileCount > MAX_FILES)
    {
        return std::unexpected(Core::Error{Core::ErrorCode::InvalidFormat, "log_options"});
    }

    try
    {
        fs::create_directories(options.directory);
        auto state = std::make_unique<State>();
        const auto handle =
            CreateFileW((options.directory / L"desktop.lock").c_str(), GENERIC_WRITE, 0, nullptr,
                        OPEN_ALWAYS, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
        if (handle == INVALID_HANDLE_VALUE)
        {
            return std::unexpected(Core::Error{Core::ErrorCode::LogUnavailable, "log"});
        }
        state->lock.reset(handle);
        const auto base = options.directory / L"desktop.jsonl";
        if (!prepareFiles(base, options.fileCount))
        {
            return std::unexpected(Core::Error{Core::ErrorCode::LogUnavailable, "log"});
        }
        auto sink =
            std::make_shared<Sink>(base.native(), options.bytesPerFile, options.fileCount - 1);
        state->pool = std::make_shared<spdlog::details::thread_pool>(QUEUE_SIZE, 1);
        state->logger = std::make_shared<spdlog::async_logger>(
            "desktop", sink, state->pool, spdlog::async_overflow_policy::block);
        state->logger->set_error_handler([owner = state.get()](const std::string&)
                                         { owner->failed = true; });
        state->logger->set_formatter(std::make_unique<spdlog::pattern_formatter>(
            R"({"timestamp":"%Y-%m-%dT%H:%M:%S.%eZ","process":%P,"thread":%t,%v})",
            spdlog::pattern_time_type::utc, "\n"));
#ifdef _DEBUG
        state->logger->set_level(spdlog::level::debug);
#else
        state->logger->set_level(spdlog::level::info);
#endif
        state->logger->flush_on(spdlog::level::err);
        return std::unique_ptr<DesktopLog>(new DesktopLog(std::move(state)));
    }
    catch (const fs::filesystem_error&)
    {
        return std::unexpected(Core::Error{Core::ErrorCode::LogUnavailable, "log"});
    }
    catch (const spdlog::spdlog_ex&)
    {
        return std::unexpected(Core::Error{Core::ErrorCode::LogUnavailable, "log"});
    }
}

Core::Result<void> DesktopLog::write(Event event, std::string_view runId)
{
    const auto name = eventName(event);
    if (name.empty())
    {
        return std::unexpected(Core::Error{Core::ErrorCode::InvalidFormat, "event"});
    }
    const bool debug = event == Event::Heartbeat;
    return m_state->enqueue(debug ? spdlog::level::debug : spdlog::level::info,
                            std::format(R"("level":"{}","module":"APP","event":"{}","run_id":{})",
                                        debug ? "DEBUG" : "INFO", name, safeRunId(runId)));
}

Core::Result<void> DesktopLog::write(const Core::Error& error)
{
    const auto info = Core::describe(error.code);
    const auto id = error.runId ? safeRunId(*error.runId) : "null";
    const auto params = error.field == "version" ? R"({"field":"version"})" : "{}";
    return m_state->enqueue(spdlog::level::err,
                            std::format(R"("level":"{}","module":"{}","event":"error","run_id":{},)"
                                        R"("code":"{}","retryable":{},"params":{})",
                                        info.severity, info.module, id, info.id, info.retryable,
                                        params));
}

Core::Result<void> DesktopLog::close()
{
    if (!m_state->shutdown())
    {
        return std::unexpected(Core::Error{Core::ErrorCode::LogWriteFailed, "log"});
    }
    return {};
}
}
