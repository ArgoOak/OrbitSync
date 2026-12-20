# OrbitSync

[简体中文](README.zh-CN.md) · [Design index](docs/README.md) · [Roadmap](docs/planning/ROADMAP.md) · [Contributing](CONTRIBUTING.md)

**M01 · Engineering infrastructure** — Use `<type>/<task>` for task branches. External contributors submit pull requests from forks to `develop`.

OrbitSync is a planned Windows workbench for distributed observation scheduling and downlink coordination in heterogeneous satellite constellations. Its central question is whether a high-value observation can be delivered while it still matters.

![Simulation workspace design with orbit view and timeline](docs/assets/ui/mockups/simulation.png)

*Concept art for the planned workspace. Values are illustrative.*

The design pairs a C++23 and Qt Quick desktop with a standalone Python engine. CBBA allocates observation tasks. ADMM coordinates downlink slots. A feedback loop revises bids under congestion. Each run will retain the evidence needed to explain a reassignment.

## What you can do today

Explore the [architecture](docs/architecture/系统总体架构.md) and [validation plan](docs/testing/validation/技术验证计划.md). Follow the [build instructions](docs/development/快速开始.md) to compile the C++23 core library and run its consumer test on Windows. The desktop application, Python engine and installer are planned.

Original project code is licensed under [GPL-3.0-only](LICENSE). See [NOTICE](NOTICE) for scope.
