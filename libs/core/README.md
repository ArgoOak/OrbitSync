# OrbitSync Core

`OrbitSync::Core` 是不依赖 Qt 的静态库。消费者通过 `target_link_libraries` 引用该目标，使用 `<OrbitSync/Core/BuildInfo.hpp>` 读取库的编译信息。不要引用实现目录。

`buildInfo()` 按值返回编译时的语言标准、MSVC 编译器完整版本号和调试运行库标记，不持有外部资源。调试运行库标记来自 `_DEBUG`，与是否生成调试符号分开判断。

## 版本信息

`OrbitSync::Core::version()` 返回静态库编译时的三段版本号。返回值是指向静态字符串的 `std::string_view`，调用方无需分配或释放内存。公开头文件可独立使用，消费者无需复制生成目录。

[VERSION](../../VERSION) 是唯一的基础版本来源。每段为 0～65535 的十进制数，除 0 外不加前导零。修改后重新构建即可。CMake 在每个预设的 `generated/` 下生成私有版本头 `Version.hpp`、Windows 可执行文件资源 `Version.rc` 和清单 `version.json`。Windows 文件版本补第四段 0。预发布后缀和提交号只在交付时记录，见[发布流程](../../docs/deployment/持续集成与发布流程.md)。

## 可恢复错误

[BuildInfo.hpp](include/OrbitSync/Core/BuildInfo.hpp) 中的 `parseVersion` 解析已经提取的三段版本字段。输入仅在调用期间借用，成功时返回三个无符号 16 位分量。传入 `std::nullopt` 表示字段缺失，空串、空白、符号、前导零、尾随字符和越界分量均视为格式错误。读取文本文件时由调用方先去除文件末尾换行。

```cpp
#include <OrbitSync/Core/BuildInfo.hpp>

[[nodiscard]] OrbitSync::Core::Result<void> checkVersion(std::optional<std::string_view> text)
{
    auto parsed = OrbitSync::Core::parseVersion(text);
    if (!parsed)
    {
        return std::unexpected(parsed.error());
    }
    return {};
}
```

[Error.hpp](include/OrbitSync/Core/Error.hpp) 定义 `Result<T>` 为 `std::expected<T, Error>`。检查失败时，在处理边界调用 `OrbitSync::Core::describe(result.error().code)`，按[错误码表](../../docs/development/异常与日志规范.md#core-可恢复错误)判断下一步。返回的元数据视图引用静态字符串。错误对象持有自己的上下文，允许调用方补充运行标识。构造字符串可能分配内存，解析函数不承诺 `noexcept`。不要将这些 C++ 对象直接作为 DLL 导出或 IPC 载荷。

## 验证

按[快速开始](../../docs/development/快速开始.md)构建，运行 `ctest --preset windows-msvc-debug -V -R "^core[.]"` 检查链接和运行结果。若信息不一致，先比对对应构建目录里的 compile_commands.json 和运行库选项。
