#include <OrbitSync/Diagnostics/DesktopLog.hpp>

#include <atomic>
#include <iostream>
#include <latch>
#include <string>
#include <thread>

namespace
{
using namespace OrbitSync::Diagnostics;
using OrbitSync::Core::ErrorCode;

bool detectsWriteFailure(const std::filesystem::path& directory)
{
    auto opened = DesktopLog::open({directory, 512, 2});
    if (!opened)
    {
        return false;
    }
    // A directory in the next rotation slot prevents the worker from renaming the file.
    std::filesystem::create_directories(directory / L"desktop.1.jsonl" / L"occupied");
    for (int i = 0; i < 5; ++i)
    {
        if (!(**opened).write(Event::RunFinished, "run-10"))
        {
            break;
        }
    }
    const auto closed = (**opened).close();
    return !closed && closed.error().code == ErrorCode::LogWriteFailed;
}

bool exercise(const std::filesystem::path& directory)
{
    const LogOptions options{directory, 4096, 10};
    auto opened = DesktopLog::open(options);
    if (!opened)
    {
        return false;
    }
    auto& log = **opened;
    const auto duplicate = DesktopLog::open(options);
    if (duplicate || duplicate.error().code != ErrorCode::LogUnavailable)
    {
        return false;
    }
    std::atomic_bool success{true};
    std::latch ready{2};
    const auto producer = [&](int start)
    {
        ready.arrive_and_wait();
        for (int i = start; i < start + 48; ++i)
        {
            if (!log.write(Event::RunStarted, "run-" + std::to_string(i)))
            {
                success = false;
            }
        }
    };
    {
        const std::jthread first(producer, 1);
        const std::jthread second(producer, 49);
    }
    if (!success || !log.write(Event::Heartbeat) || !log.write(Event::RunCancelled, "demo-1")
        || !log.write({ErrorCode::InvalidFormat, "version", "12345678-1234-5678-9abc-0123456789ab"})
        || !log.write({ErrorCode::MissingInput, "token=PRIVATE", "run-1\"\nPRIVATE"})
        || !log.write(Event::RunFinished, R"(synthetic\PRIVATE\project)")
        || !log.write(Event::Stopped, "run-97") || !log.close() || !log.close())
    {
        return false;
    }
    const auto late = log.write(Event::Started);
    return !late && late.error().code == ErrorCode::LogUnavailable;
}
}

int wmain(int argc, wchar_t* argv[])
try
{
    if (argc != 2)
    {
        return 2;
    }
    const std::filesystem::path root(argv[1]);
    if (!exercise(root / L"events"))
    {
        std::cerr << "Event or shutdown check failed\n";
        return 1;
    }
    if (!detectsWriteFailure(root / L"failed"))
    {
        std::cerr << "Rotation failure was not reported at shutdown\n";
        return 1;
    }
    const auto invalid = DesktopLog::open({root, 0, 1});
    const auto blocked = DesktopLog::open({root / L"blocked"});
    if (invalid || invalid.error().code != ErrorCode::InvalidFormat || blocked
        || blocked.error().code != ErrorCode::LogUnavailable)
    {
        return 1;
    }
    const auto alias = DesktopLog::open({root / L"alias"});
    auto cleanup = DesktopLog::open({root / L"cleanup"});
    if (alias || alias.error().code != ErrorCode::LogUnavailable || !cleanup
        || !(**cleanup).close())
    {
        return 1;
    }
    auto limited = DesktopLog::open({root / L"limited", 512, 2});
    if (!limited)
    {
        return 1;
    }
    for (int i = 0; i < 32; ++i)
    {
        if (!(**limited).write(Event::RunStarted, "run-" + std::to_string(i)))
        {
            return 1;
        }
    }
    // The parent process verifies the final record after destructor-only shutdown.
    return (**limited).write(Event::Stopped, "run-32") ? 0 : 1;
}
catch (...)
{
    return 2;
}
