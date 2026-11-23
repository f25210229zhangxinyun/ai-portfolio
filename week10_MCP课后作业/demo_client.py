import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command="python", args=["hsk_mcp_server.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 第一步：发现工具
            tools = await session.list_tools()
            print("可用工具列表：", [t.name for t in tools.tools])

            # 第二步：调用 hsk_level
            res = await session.call_tool("hsk_level", {"word": "把"})
            print("hsk_level('把') 返回：", res.content[0].text)

            # 再调用 list_by_level
            res2 = await session.call_tool("list_by_level", {"level": "1"})
            print("list_by_level('1') 返回：", res2.content[0].text)

            # 调用新增工具 count_by_level
            res3 = await session.call_tool("count_by_level", {"level": "1"})
            print("count_by_level('1') 返回：", res3.content[0].text)


asyncio.run(main())
