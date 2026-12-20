# Python运行环境分发

开发通过 uv 管理。正式部署优先使用 [Windows embeddable distribution](https://docs.python.org/3.14/using/windows.html) 与构建阶段预装的锁定 wheel。runtime/python 存解释器和依赖，engine 存独立算法包。仅添加受控导入路径，不读取用户 site-packages，不要求最终用户执行 pip。

检查解释器位数、原生扩展依赖、BLAS 库、轨道时间数据和模型资源。记录版本、哈希和许可。C++ 使用绝对解释器路径与参数列表调用模块，工作目录可变。可选原生启动器须能回传退出码。

V09 在清除用户 Python 环境变量影响的干净机离线测试同一小规模算例，比较受控开发环境与分发包的数值。失败时记录缺失库和加载路径，再评估 PyInstaller。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
