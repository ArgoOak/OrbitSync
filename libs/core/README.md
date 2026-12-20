# OrbitSync Core

`OrbitSync::Core` 是不依赖 Qt 的静态库。消费者通过 `target_link_libraries` 引用该目标，使用 `<OrbitSync/Core/BuildInfo.hpp>` 读取库的编译信息。不要引用实现目录。

`buildInfo()` 按值返回编译时的语言标准、MSVC 编译器完整版本号和调试运行库标记，不持有外部资源。调试运行库标记来自 `_DEBUG`，与是否生成调试符号分开判断。

按[快速开始](../../docs/development/快速开始.md)构建，运行 `ctest --preset windows-msvc-debug -V -R core.build_info` 检查链接和运行结果。若信息不一致，先比对对应构建目录里的 compile_commands.json 和运行库选项。
