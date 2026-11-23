import csv
from pathlib import Path

# 版本自适应导入：兼容 mcp 1.x (FastMCP) 与 mcp 2.x
try:
    from mcp.server.fastmcp import FastMCP  # mcp 1.x
except ImportError:
    try:
        from mcp.server import MCPServer as FastMCP  # mcp 2.x
    except ImportError:
        raise SystemExit("未找到 MCP 服务端库，请先安装：pip install \"mcp[cli]\"")

# 读取生词表
csv_path = Path(__file__).parent / "data" / "生词表.csv"
rows = []
with open(csv_path, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append(r)

mcp = FastMCP("hsk-tools")


@mcp.tool()
def hsk_level(word: str) -> str:
    """查询某个词属于 HSK 几级。"""
    for row in rows:
        if row["词汇"].strip() == str(word).strip():
            return f"{word} -> {row['HSK等级']} 级"
    return f"未找到 {word}"


@mcp.tool()
def list_by_level(level: str) -> str:
    """列出某一 HSK 等级的全部词汇。"""
    out = [row["词汇"] for row in rows if row["HSK等级"] == str(level).strip()]
    if out:
        return "、".join(out)
    else:
        return "该等级暂无词汇"


@mcp.tool()
def count_by_level(level: str) -> str:
    """统计输入 HSK 等级一共有多少个词汇。"""
    out = [row["词汇"] for row in rows if row["HSK等级"] == str(level).strip()]
    return f"HSK{level}级词汇总数：{len(out)}"


if __name__ == "__main__":
    mcp.run()
