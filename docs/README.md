# OrbitSync 文档地图

**DB-001 · 2026-12-18 · 已批准的设计基线**

[当前进度](planning/STATUS.md) · [里程碑](planning/ROADMAP.md) · [任务](planning/TASKS.md) · [验证台账](testing/validation/技术验证结果.md) · [架构决策](decisions/README.md)

| 读者 | 建议顺序 |
|---|---|
| 首次了解 | [概述](overview/项目概述.md) → [页面概念稿](design/ui/页面与面板设计.md) → [场景用例](requirements/用户场景与用例.md) |
| 开发 | [快速开始](development/快速开始.md) → [架构](architecture/系统总体架构.md) → [贡献指南](../CONTRIBUTING.md) |
| 算法 | [建模](algorithms/数学建模任务说明.md) → [双层框架](algorithms/双层协同算法设计框架.md) → [独立验算](testing/算法正确性验证.md) |
| 验收 | [需求矩阵](requirements/需求追踪矩阵.md) → [验证条件](testing/validation/技术验证计划.md) → [许可核验](testing/validation/许可适配检查.md) |

设计已确定、技术待验证、数学待研究、代码已实现及测试已验收是独立状态。只有真实记录可支持后两项。

## 概述

- [技术栈总览](overview/技术栈总览.md)
- [术语与缩写](overview/术语与缩写.md)
- [项目概述](overview/项目概述.md)

## 需求

- [功能需求](requirements/功能需求.md)
- [用户场景与用例](requirements/用户场景与用例.md)
- [系统需求规格说明书](requirements/系统需求规格说明书.md)
- [需求追踪矩阵](requirements/需求追踪矩阵.md)
- [非功能需求](requirements/非功能需求.md)

## 架构

- [可视化渲染架构](architecture/可视化渲染架构.md)
- [多进程与线程架构](architecture/多进程与线程架构.md)
- [安全与隐私架构](architecture/安全与隐私架构.md)
- [插件架构](architecture/插件架构.md)
- [数据架构](architecture/数据架构.md)
- [模块划分与依赖关系](architecture/模块划分与依赖关系.md)
- [界面架构](architecture/界面架构.md)
- [系统总体架构](architecture/系统总体架构.md)
- [计算引擎架构](architecture/计算引擎架构.md)

## 模块设计

- [应用生命周期与命令系统](design/application/应用生命周期与命令系统.md)
- [计算引擎运行管理](design/engine/计算引擎运行管理.md)
- [双时间轴与历史回放](design/playback/双时间轴与历史回放.md)
- [工程管理与恢复设计](design/project/工程管理与恢复设计.md)
- [DesignSystem设计](design/ui/DesignSystem设计.md)
- [Docking系统设计](design/ui/Docking系统设计.md)
- [界面总体设计](design/ui/界面总体设计.md)
- [页面与面板设计](design/ui/页面与面板设计.md)
- [OpenGL渲染设计](design/visualization/OpenGL渲染设计.md)

## 算法

- [双层协同算法设计框架](algorithms/双层协同算法设计框架.md)
- [对比算法与消融实验](algorithms/对比算法与消融实验.md)
- [数学建模任务说明](algorithms/数学建模任务说明.md)
- [算法体系总览](algorithms/算法体系总览.md)
- [统一符号与变量定义](algorithms/统一符号与变量定义.md) · [两星一站输入](../examples/two_satellites.json) · [Python 索引](../python/src/orbitsync_engine/domain/indices.py) · [核对测试](../python/tests/test_indices.py)
- [评价指标定义](algorithms/评价指标定义.md)

## 数据契约

- [IPC通信协议](contracts/IPC通信协议.md)
- [单位与坐标系规范](contracts/单位与坐标系规范.md)
- [工程文件协议](contracts/工程文件协议.md)
- [数据契约总览](contracts/数据契约总览.md)
- [v1 字段表](contracts/v1字段表.md)
- [数据库与运行归档](contracts/数据库与运行归档.md)
- [版本兼容策略](contracts/版本兼容策略.md)

## 开发规范

- [AI辅助开发规范](development/AI辅助开发规范.md)
- [C++23编码规范](development/C++23编码规范.md)
- [Git工作流](development/Git工作流.md)
- [Python编码规范](development/Python编码规范.md)
- [QML编码规范](development/QML编码规范.md)
- [内存与并发规范](development/内存与并发规范.md)
- [工程目录说明](development/工程目录说明.md)
- [开发环境配置](development/开发环境配置.md)
- [异常与日志规范](development/异常与日志规范.md)
- [快速开始](development/快速开始.md)
- [构建与依赖管理](development/构建与依赖管理.md)

## 测试验证

- [技术验证结果](testing/validation/技术验证结果.md)
- [技术验证计划](testing/validation/技术验证计划.md)
- [许可适配检查](testing/validation/许可适配检查.md)
- [性能基准测试](testing/性能基准测试.md)
- [测试总体策略](testing/测试总体策略.md)
- [算法正确性验证](testing/算法正确性验证.md)

## 部署

- [Python运行环境分发](deployment/Python运行环境分发.md)
- [持续集成与发布流程](deployment/持续集成与发布流程.md)
- [更新系统设计](deployment/更新系统设计.md)
- [第三方许可清单](deployment/第三方许可清单.md)
- [部署与安装设计](deployment/部署与安装设计.md)

## 计划

- [尚未排期的增强项](planning/BACKLOG.md)
- [开发计划入口](planning/README.md)
- [风险登记](planning/RISKS.md)
- [ROADMAP](planning/ROADMAP.md)
- [当前进度](planning/STATUS.md)
- [TASKS](planning/TASKS.md)

## 决策

- [架构决策记录](decisions/README.md)

## 模板

- [ADR模板](templates/ADR模板.md)
- [任务模板](templates/任务模板.md)
- [技术验证模板](templates/技术验证模板.md)
- [测试报告模板](templates/测试报告模板.md)
- [设计模板](templates/设计模板.md)
- [需求模板](templates/需求模板.md)
