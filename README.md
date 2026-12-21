# OrbitSync

[简体中文](README.zh-CN.md) · [Design index](docs/README.md) · [Roadmap](docs/planning/ROADMAP.md) · [Contributing](CONTRIBUTING.md)

**M01 · Engineering infrastructure** — Use `<type>/<task>` for task branches. External contributors submit pull requests from forks to `develop`.

OrbitSync is a planned Windows workbench for distributed observation scheduling and downlink coordination in heterogeneous satellite constellations. Its central question is whether a high-value observation can be delivered while it still matters.

![Simulation workspace design with orbit view and timeline](docs/assets/ui/mockups/simulation.png)

*Concept art for the planned workspace. Values are illustrative.*

The design pairs a C++23 and Qt Quick desktop with a standalone Python engine. CBBA allocates observation tasks. ADMM coordinates downlink slots. A feedback loop revises bids under congestion. Each run will retain the evidence needed to explain a reassignment.

## What you can do today

Explore the [architecture](docs/architecture/系统总体架构.md) and [validation plan](docs/testing/validation/技术验证计划.md). Follow the [build instructions](docs/development/快速开始.md) to test the C++23 core library on Windows or install the standalone Python package with Python 3.14 and uv.

Use a dedicated `.venv`. Sync installs the default development group and removes unselected packages. See [dependency groups](docs/development/构建与依赖管理.md#python-包和依赖) for runtime-only and research environments.

```powershell
uv sync --locked
.\.venv\Scripts\orbitsync-engine.exe info --json
```

The package reports engine and Python versions through the CLI and API. Scheduling algorithms, the desktop application and the installer are planned.

Original project code is licensed under [GPL-3.0-only](LICENSE). See [NOTICE](NOTICE) for scope.
