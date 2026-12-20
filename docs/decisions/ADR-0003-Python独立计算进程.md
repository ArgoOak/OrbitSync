# ADR-0003 Python独立计算进程

已接受 · DB-001 · 2026-12-18

## 背景与备选

CLI 和桌面都要可运行算法。考虑过进程内嵌解释器。

## 决策

Python Worker 独立运行并按需复用。

## 影响与验证

握手、取消、退出和结果补读需要明确定义。验证入口为 V08～V11。实际结果见[验证台账](../testing/validation/技术验证结果.md)与[里程碑](../planning/ROADMAP.md)。若未满足验收条件，保留本记录，另行评估替代方案。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
