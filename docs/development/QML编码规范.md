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

## 只读检查

在仓库根目录设置 `ORBITSYNC_QT_ROOT` 指向所选 Qt MSVC 套件。有维护中的 QML 文件后运行以下命令。

```powershell
python tools/ci/lint.py --local --qt-root "$env:ORBITSYNC_QT_ROOT"
if ($LASTEXITCODE) { throw "QML checks failed" }
```

[检查入口](../../tools/ci/lint.py)逐文件比较 qmlformat 标准输出与源码，兼容 LF 和 CRLF，不执行原地排版。格式一致后，qmllint 使用套件的 `qml` 目录，警告上限为 0。未找到 QML 文件时返回非零。当前仅用合成样例验证工具，正式模块落地时还需核对本地导入目录、生成的类型描述和实际交互。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
