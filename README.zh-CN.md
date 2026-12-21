# OrbitSync

[English](README.md) · [文档地图](docs/README.md) · [当前进度](docs/planning/STATUS.md) · [参与开发](CONTRIBUTING.md)

**异构卫星星座双层分布式任务规划与仿真系统**　M01 工程基础设施阶段。任务分支使用 `<类型>/<任务>`，外部贡献通过 Fork 向 `develop` 提交 PR。

一颗卫星能拍到目标，数据却可能赶不上地面站的可用时段。OrbitSync 计划把观测分配和下传调度放到同一个工作台中，允许用户从任务的最终结果回看每一轮出价、站点拥堵及改派原因。

![规划分析界面概念稿](docs/assets/ui/mockups/planning.png)

上图为界面概念稿，数值只用于说明交互。更多页面见[页面与面板](docs/design/ui/页面与面板设计.md)。

- 研究算法独立运行。Python 引擎负责分配、协调、验算和批量实验。
- C++23 与 Qt Quick 负责 Windows 桌面，自研 QML 停靠组件和 OpenGL 视口。
- 保留场景、种子与求解器配置，支持在离线环境回放已归档结果。

按[快速开始](docs/development/快速开始.md)构建 C++23 核心库，或单独使用 Python 3.14 和 uv 安装计算引擎包。以下命令在工程根目录的 PowerShell 中执行。

请使用项目专用的 `.venv`。同步会安装默认开发组并移除未选中的包。仅运行引擎或开展研究时，参见[依赖分组](docs/development/构建与依赖管理.md#python-包和依赖)。

```powershell
uv sync --locked
.\.venv\Scripts\orbitsync-engine.exe info --json
```

当前 CLI 与 API 可查询引擎和解释器版本。调度算法、桌面程序、示例工程及安装包将随里程碑交付。许可证见 [GPL-3.0-only](LICENSE)。
