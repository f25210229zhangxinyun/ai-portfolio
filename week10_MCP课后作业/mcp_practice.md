# 实验3 MCP 实践记录

## 一、配置记录

### 环境
- 语言：Python 3
- 运行方式：项目虚拟环境（.venv）

### 安装命令
```bash
python -m pip install "mcp[cli]" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 客户端 JSON 配置（MCP 桌面客户端）
```json
{
  "mcpServers": {
    "hsk-tools": {
      "command": "python",
      "args": ["hsk_mcp_server.py"]
    }
  }
}
```

### 文件目录
```
week10_MCP/
├── hsk_mcp_server.py      # MCP 服务端（hsk_level、list_by_level、count_by_level 三个工具）
├── demo_client.py        # 最小客户端：发现工具 + 调用工具
├── mcp_practice.md       # 本实践记录
├── m1_protocol_draft.md  # 课后作业3：M1 协议草稿
└── data/
    └── 生词表.csv         # HSK 生词数据
```

## 二、调用证据

### 1. 工具列表输出（list_tools）
```
可用工具列表：['hsk_level', 'list_by_level', 'count_by_level']
```

### 2. 调用 hsk_level(word="把")
```
hsk_level('把') 返回：把 -> 3 级
```

### 3. 调用 list_by_level(level="1")
```
list_by_level('1') 返回：我、你、他、好、是、不、人、水、书、家、看、听、走、吃、喝、说、买、什么
```

### 4. 课后作业2：调用新增工具 count_by_level(level="1")
```
count_by_level('1') 返回：HSK1级词汇总数：18
```
（另：HSK2 级 14 个、HSK3 级 8 个，均由同一工具统计得出。）

> 截图说明：将「工具列表打印」与「工具调用返回结果」的终端截图保存到本次作业，随文件一并提交。

## 三、Function Calling / MCP / 普通 API 调用 三者辨析

1. **Function Calling（模型侧机制）**：大模型自己识别用户意图，决定点名调用哪个工具，并给出工具名和参数；对应 W9 的 tool_agent.py。一句话：模型说"我要查 HSK 等级"。

2. **MCP（工具侧协议）**：一套标准化的通信协议，规定工具如何被客户端发现、如何被调用；对应 W10 的 hsk_mcp_server.py。一句话：查等级的工具长什么样、在哪、怎么连。

3. **普通 API 调用（程序侧直连）**：由代码直接发请求调用接口，没有模型参与决策；对应 W4 的 api_bot.py。一句话：代码直接问服务要答案。

## 四、运行步骤

1. 终端 A（服务端）：
```bash
python hsk_mcp_server.py
```
终端卡住等待连接即为启动成功。

2. 终端 B（客户端）：
```bash
python demo_client.py
```
即可看到工具列表与调用返回结果。
