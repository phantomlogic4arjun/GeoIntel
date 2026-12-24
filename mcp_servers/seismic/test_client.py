
import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def print_result(title, result):
    print(f"\n{'=' * 20} {title} {'=' * 20}")

    for item in result.content:
        if hasattr(item, "text"):
            print(item.text)


async def main():
    server_params = StdioServerParameters(
        command="uv",
        args=["run", "mcp", "run", "server.py"],
        env=None,
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # 1. Discover available tools
            tools = await session.list_tools()

            print("\nAvailable MCP tools:")
            for tool in tools.tools:
                print(f"- {tool.name}")

            # 2. Test recent earthquakes
            recent = await session.call_tool(
                "get_recent_earthquakes",
                {
                    "min_magnitude": 4.0,
                    "limit": 5,
                },
            )
            await print_result("RECENT EARTHQUAKES", recent)

            # 3. Test geographic search around Vanuatu
            search = await session.call_tool(
                "search_earthquakes",
                {
                    "start_time": "2026-12-16T00:00:00Z",
                    "end_time": "2026-12-24T00:00:00Z",
                    "min_latitude": -25,
                    "max_latitude": -10,
                    "min_longitude": 160,
                    "max_longitude": 180,
                    "min_magnitude": 4.0,
                    "limit": 10,
                },
            )
            await print_result("GEOGRAPHIC SEARCH", search)

            # 4. Test details lookup using an event ID
            details = await session.call_tool(
                "get_earthquake_details",
                {
                    "event_id": "us7000u87h",
                },
            )
            await print_result("EARTHQUAKE DETAILS", details)


if __name__ == "__main__":
    asyncio.run(main())
