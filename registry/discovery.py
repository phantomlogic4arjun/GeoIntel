
import asyncio
import uuid

from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from registry.models import MCPTool
from registry.database import (
    get_registered_servers,
    save_discovered_tools,
)

from registry.database import (
    get_registered_servers,
    save_discovered_tools,
    update_server_status,
    update_server_last_seen,
    record_server_error,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent


async def discover_server_tools(server):
    if server["transport"] != "stdio":
        raise ValueError(
            f"Unsupported transport: {server['transport']}"
        )

    server_directory = (
        PROJECT_ROOT / "mcp_servers" / server["id"]
    )

    server_params = StdioServerParameters(
        command="uv",
        args=["run", "mcp", "run", "server.py"],
        env=None,
        cwd=str(server_directory),
    )

    discovered_tools = []

    async with stdio_client(server_params) as (
        read_stream,
        write_stream,
    ):
        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            result = await session.list_tools()

            for tool in result.tools:
                discovered_tools.append(
                    MCPTool(
                        id=f"{server['id']}:{tool.name}",
                        server_id=server["id"],
                        name=tool.name,
                        description=tool.description or "",
                        input_schema=tool.input_schema,
                    )
                )

    return discovered_tools


async def discover_all_servers():
    servers = get_registered_servers()

    for server in servers:
        print(f"\nDiscovering tools: {server['name']}")

        try:
            tools = await discover_server_tools(server)

            save_discovered_tools(server["id"], tools)

            update_server_status(server["id"], "online")
            update_server_last_seen(server["id"])

            print(f"Discovered {len(tools)} tools:")

            for tool in tools:
                print(f"- {tool.name}")

            print("Server status: online")

        except Exception as error:
            record_server_error(server["id"], str(error))

            print(f"Discovery failed: {error}")
            print("Server status: error")

if __name__ == "__main__":
    asyncio.run(discover_all_servers())
