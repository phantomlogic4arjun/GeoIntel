import asyncio
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from registry.database import (
    get_tool_by_name,
    record_server_error,
)
from jsonschema import validate, ValidationError


PROJECT_ROOT = Path(__file__).resolve().parent.parent

async def _execute_registered_tool(
    tool: dict,
    arguments: dict,
):
    # Identify the server directory
    server_directory = (
        PROJECT_ROOT / "mcp_servers" / tool["server_id"]
    )

    if not server_directory.is_dir():
        raise FileNotFoundError(
            f"Server directory not found: {server_directory}"
        )

    # Prepare the MCP server connection
    server_params = StdioServerParameters(
        command="uv",
        args=["run", "mcp", "run", "server.py"],
        env=None,
        cwd=str(server_directory),
    )

    # Connect and invoke the requested tool
    async with stdio_client(server_params) as (
        read_stream,
        write_stream,
    ):
        async with ClientSession(
            read_stream, write_stream
        ) as session:
            await session.initialize()

            result = await session.call_tool(
                tool["name"],
                arguments=arguments,
            )

            return result

async def execute_tool(
    tool_name: str,
    arguments: dict | None = None,
):
    # Find the tool in the registry
    tool = get_tool_by_name(tool_name)

    if tool is None:
        raise ValueError(f"Tool not found: {tool_name}")

    # Check the server transport
    if tool["transport"] != "stdio":
        raise ValueError(
            f"Unsupported transport: {tool['transport']}"
        )

    return await _execute_registered_tool(
        tool,
        arguments or {},
    )


async def execute_request(request: dict):
    tool_name = request.get("tool_name")
    arguments = request.get("arguments", {})

    if not tool_name:
        raise ValueError("Missing tool_name")

    if not isinstance(arguments, dict):
        raise ValueError("Arguments must be a dictionary")

    # Find the tool in the registry
    tool = get_tool_by_name(tool_name)

    if tool is None:
        raise ValueError(f"Tool not found: {tool_name}")

    # Check whether the server is online
    if tool["server_status"] != "online":
        raise RuntimeError(
            f"Server is not online: {tool['server_name']}"
        )
    
    # Validate arguments against the discovered schema
    schema = tool["input_schema"].copy()

    # Reject arguments that aren't declared by the MCP tool
    schema["additionalProperties"] = False

    try:
        validate(
            instance=arguments,
            schema=schema,
        )
    except ValidationError as error:
        raise ValueError(
            f"Invalid arguments for {tool_name}: {error.message}"
        ) from error

    # Execute the tool
    try:
        return await _execute_registered_tool(
            tool,
            arguments,
        )
    except Exception as error:
        record_server_error(
            tool["server_id"],
            str(error),
        )
        raise


if __name__ == "__main__":
    result = asyncio.run(
        execute_tool(
            "get_recent_earthquakes",
            {
                "min_magnitude": 4.5,
                "limit": 5,
            },
        )
    )

    for item in result.content:
        if hasattr(item, "text"):
            print(item.text)