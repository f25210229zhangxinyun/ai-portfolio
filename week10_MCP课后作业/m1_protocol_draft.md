# 课后作业3：M1 协议草稿

> 背景：M1 是本次课程设计的一套轻量客户端—服务端消息协议，用于 Agent（客户端）与工具服务端之间的请求—响应通信（对应本次 MCP 实验中的工具发现与调用）。本草稿给出事件类型、状态机、权威与幂等、断线语义四部分设计。

## 一、事件类型（Event Types）

协议在一条连接上传输以下四类事件，每条事件都带 `seq`（序列号）、`type`、`payload`、`ts`（时间戳）。

| 事件 | 方向 | 作用 | 关键字段 |
| --- | --- | --- | --- |
| `HELLO` | 客户端 → 服务端 | 建连握手，声明协议版本与能力 | `version`, `client_capabilities` |
| `LIST_TOOLS` | 客户端 → 服务端 | 请求工具列表（发现） | 无 |
| `TOOL_CALL` | 客户端 → 服务端 | 调用某个工具，传工具名与参数 | `tool_name`, `arguments`, `call_id` |
| `RESULT` | 服务端 → 客户端 | 工具执行结果 | `call_id`, `status`, `data`, `error` |
| `PING` / `PONG` | 双向 | 心跳保活 | 无 |
| `CLOSE` | 双向 | 主动关闭连接，带原因 | `reason` |

补充说明：
- `LIST_TOOLS` 的响应复用 `RESULT`，`data` 为工具名/描述/参数 schema 列表。
- `TOOL_CALL` 必须携带 `call_id`，响应 `RESULT` 用同一个 `call_id` 回连，保证请求—响应配对。
- `status` 取 `ok` / `error` / `timeout`。

## 二、状态机（State Machine）

客户端侧连接状态：

```
        HELLO
 [新建] ──────► [已握手]
                    │  LIST_TOOLS / TOOL_CALL
                    ▼
                 [处理中] ──RESULT(ok/error)──► [已握手]
                    │
                    ├── PING ──► [已握手]（PONG 返回）
                    │
                    └── CLOSE / 断开 ──► [已关闭]
```

状态定义：
- **新建（NEW）**：TCP/通道刚建立，尚未握手。
- **已握手（HANDSHAKED）**：收到服务端对 `HELLO` 的确认，可以发 `LIST_TOOLS` / `TOOL_CALL`。
- **处理中（BUSY）**：已发出 `TOOL_CALL`，等待对应 `RESULT`，此期间不重复发送同一 `call_id`。
- **已关闭（CLOSED）**：收到 `CLOSE` 或连接断开，释放资源。

迁移规则：
- 只有 `HANDSHAKED` 状态能发起工具调用。
- `BUSY` 状态收到 `RESULT` 后回到 `HANDSHAKED`。
- 任意状态收到 `CLOSE` 或心跳超时都进入 `CLOSED`。

## 三、权威与幂等（Authority & Idempotency）

- **权威方（Authority）**：
  - 工具的真实执行结果以**服务端**为准。客户端本地只做参数拼装与展示，不自行推算工具结果。
  - 工具清单（有哪些工具、参数 schema）由服务端发布，客户端通过 `LIST_TOOLS` 获取，不硬编码。
- **幂等性（Idempotency）**：
  - `LIST_TOOLS`、`hsk_level`、`list_by_level`、`count_by_level` 都是**只读查询**，重复调用结果相同，天然幂等，可以安全重试。
  - 每次 `TOOL_CALL` 携带唯一 `call_id`；服务端对同一 `call_id` 的重复请求直接返回上次结果，不重复执行。
  - 写操作类工具（本次没有）若以后加入，必须由客户端生成 `request_id`，服务端据此去重，保证同一请求执行一次。

## 四、断线语义（Disconnection Semantics）

- **心跳探测**：客户端每间隔一段时间发 `PING`，服务端回 `PONG`；连续多次未收到 `PONG` 判定断线。
- **断线处理**：
  1. 连接断开后客户端进入 `CLOSED`，标记未完成的 `TOOL_CALL` 为失败，不假装成功。
  2. 重连后重新发 `HELLO` 握手，重新 `LIST_TOOLS`，再按需重发只读调用。
  3. 只读查询可直接重试；带副作用的调用须凭 `request_id` 去重，避免重复执行。
- **结果一致性**：断线期间服务端已完成的调用，客户端重连后可凭 `call_id` 查询/重取结果；服务端暂存最近若干结果，超过窗口则要求客户端重新发起。
- **半开连接**：收到 `CLOSE` 后先排空在途 `RESULT` 再关闭通道，避免客户端丢失最后一条结果。

> （注：部分内容由豆包 AI 生成）