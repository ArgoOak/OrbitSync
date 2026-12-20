# QML编码规范

组件文件 PascalCase，属性 camelCase。按 imports、id、公开属性、内部状态、信号、布局、子组件、处理器、动画排列。通过 required property 声明依赖，避免深层访问父对象。

```qml
Button {
    required property var planningViewModel
    text: qsTr("开始规划")
    enabled: planningViewModel.canStart
    onClicked: planningViewModel.start()
}
```

菜单与按钮调用同一命令。将模型更新、IPC 和大数组计算交给 C++ 或引擎。使用设计系统语义色、字体和间距。翻译切换时检查 C++ 属性更新与 QML 重译。运行 qmlformat、qmllint 和关键交互测试，检查键盘、长文本和 200% DPI。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
