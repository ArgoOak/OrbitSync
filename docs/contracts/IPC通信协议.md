# IPC通信协议

Qt 端创建受限 QLocalServer，QProcess 启动 Python 客户端。握手交换协议主版本、会话、能力和引擎版本，匹配后才接受请求。V10 要验证 Python 对端与 Qt 使用同一字节流约定。

建议 v1 采用 4 字节无符号大端长度，随后是对应字节数的 UTF-8 JSON。控制帧上限初值 1 MiB，验证后锁定。缓冲不足等待补齐，连续帧循环解析，超限先拒绝再分配。日志走独立通道。

```json
{"version":1,"type":"request","id":"r1","method":"planning.start","params":{"run_id":"demo-1","seed":2026}}
```

```json
{"version":1,"type":"event","event":"archive.updated","run_id":"demo-1","sequence":9,"data":{"committed_event_id":120}}
```

[v1 消息 Schema](../../contracts/schemas/v1/message.schema.json)限定五种互斥结构，见[正反例](../../contracts/examples/v1/message.json)。启动请求包含运行标识和种子，取消请求仅传运行标识。响应只能携带接单结果或运行相关错误之一。归档通知包含事件序号和已提交游标。握手、心跳和其他消息尚未纳入此版 Schema。

请求与响应按 id 配对，错误含稳定 code、可重试标记及结构化参数。事件按会话、run_id 与 sequence 去重。心跳用于探活，不能替代作业终态。响应 accepted 仅说明接单。重连查询运行记录后再决定是否重试，尤其防止重复外部调用。

V10 覆盖半包、粘包、非 ASCII、超限、重复启动、取消竞态和不兼容版本。大数组走数据文件，管道仅传索引与摘要。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
