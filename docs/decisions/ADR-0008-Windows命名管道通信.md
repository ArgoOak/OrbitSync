# ADR-0008 Windows命名管道通信

已接受 · DB-001 · 2026-12-18

## 背景与备选

本地控制和实时进度需要轻量双向通信。考虑过标准流、TCP、gRPC。

## 决策

Qt 服务端、Python 客户端、长度前缀 JSON。

## 影响与验证

握手、访问范围、分帧与重连需要测试。验证入口为 V10。实际结果见[验证台账](../testing/validation/技术验证结果.md)与[里程碑](../planning/ROADMAP.md)。若未满足验收条件，保留本记录，另行评估替代方案。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
