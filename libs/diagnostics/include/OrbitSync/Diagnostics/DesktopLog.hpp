#pragma once

#include <OrbitSync/Core/Error.hpp>

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <memory>
#include <string_view>

namespace OrbitSync::Diagnostics
{
enum class Event : std::uint8_t
{
    Started,
    Stopped,
    RunStarted,
    RunFinished,
    RunCancelled,
    Heartbeat
};

struct LogOptions
{
    std::filesystem::path directory;
    std::size_t bytesPerFile = std::size_t{20} * 1024 * 1024;
    std::size_t fileCount = 10; // Includes the active file.
};

class DesktopLog final
{
  public:
    [[nodiscard]] static Core::Result<std::unique_ptr<DesktopLog>> open(const LogOptions& options);
    ~DesktopLog();
    DesktopLog(const DesktopLog&) = delete;
    DesktopLog& operator=(const DesktopLog&) = delete;

    // Multiple producers may enqueue events. Only approved fields reach the queue.
    [[nodiscard]] Core::Result<void> write(Event event, std::string_view runId = {});
    [[nodiscard]] Core::Result<void> write(const Core::Error& error);

    // Stop accepting events, drain pending writes and report any background failure.
    [[nodiscard]] Core::Result<void> close();

  private:
    struct State;
    explicit DesktopLog(std::unique_ptr<State> state);
    std::unique_ptr<State> m_state;
};
}
