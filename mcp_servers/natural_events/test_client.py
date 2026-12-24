
import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command="uv",
        args=["run", "mcp", "run", "server.py"],
        env=None,
    )

    async with stdio_client(server_params) as (
        read_stream,
        write_stream,
    ):
        async with ClientSession(
            read_stream,
            write_stream,
        ) as session:

            await session.initialize()

            # Discover available tools
            tools = await session.list_tools()

            print("\nAvailable MCP tools:\n")

            for tool in tools.tools:
                print(f"- {tool.name}")
                print(f"  Description: {tool.description}")

            # Call our first tool
            print("\nCalling get_recent_events...\n")

            result = await session.call_tool(
                "get_recent_events",
                arguments={
                    "limit": 5,
                },
            )

            for content in result.content:
                if content.type == "text":
                    print(content.text)

            print("\nCalling get_event_categories...\n")

            result = await session.call_tool(
                "get_event_categories",
                arguments={},
            )

            for content in result.content:
                if content.type == "text":
                    print(content.text)


if __name__ == "__main__":
    asyncio.run(main())
