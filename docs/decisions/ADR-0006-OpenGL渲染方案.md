# ADR-0006 OpenGL渲染方案

已接受 · DB-001 · 2026-12-18

## 背景与备选

三维场景要参与界面裁剪和输入。考虑过FBO 与 QRhi 备选。

## 决策

优先显式 OpenGL 与 QSGRenderNode。

## 影响与验证

驱动与窗口生命周期需要真机测试。验证入口为 V05～V07。实际结果见[验证台账](../testing/validation/技术验证结果.md)与[里程碑](../planning/ROADMAP.md)。若未满足验收条件，保留本记录，另行评估替代方案。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
