# ADR-0010 Python运行环境分发

已接受 · DB-001 · 2026-12-18

## 背景与备选

目标设备可能没有开发环境。考虑过系统 Python、PyInstaller。

## 决策

随软件部署受控私有运行时。

## 影响与验证

原生扩展与时间数据必须随包验证。验证入口为 V09、V12。实际结果见[验证台账](../testing/validation/技术验证结果.md)与[里程碑](../planning/ROADMAP.md)。若未满足验收条件，保留本记录，另行评估替代方案。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
