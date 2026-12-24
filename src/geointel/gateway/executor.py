import asyncio
from geointel.paths import PROJECT_ROOT

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from geointel.registry.database import (
    get_tool_by_name,
    record_server_error,
)
from jsonschema import validate, ValidationError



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


async def execute_plan(decision: dict):
    """
    Execute all tools in an LLM-generated execution plan.

    Each tool executes independently. A failure in one tool
    does not prevent the remaining tools from executing.
    """
    if not isinstance(decision, dict):
        raise ValueError("Execution plan must be a dictionary")

    planned_tools = decision.get("tools")

    if not isinstance(planned_tools, list):
        raise ValueError("Execution plan must contain a tools list")

    results = []

    for index, planned_tool in enumerate(planned_tools, start=1):
        if not isinstance(planned_tool, dict):
            results.append({
                "index": index,
                "status": "error",
                "error": "Invalid tool entry",
            })
            continue

        tool_id = planned_tool.get("tool_id")
        arguments = planned_tool.get("arguments", {})

        print(
            f"\nExecuting tool {index}/{len(planned_tools)}: "
            f"{tool_id}",
            flush=True,
        )

        try:
            if not isinstance(tool_id, str) or not tool_id:
                raise ValueError("Missing tool_id")

            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments must be a dictionary")

            result = await execute_request({
                "tool_name": tool_id,
                "arguments": arguments,
            })

            results.append({
                "index": index,
                "tool_id": tool_id,
                "arguments": arguments,
                "status": "success",
                "result": result,
            })

            print(f"Tool completed: {tool_id}", flush=True)

        except Exception as error:
            results.append({
                "index": index,
                "tool_id": tool_id,
                "arguments": arguments,
                "status": "error",
                "error": str(error),
            })

            print(
                f"Tool failed: {tool_id} — {error}",
                flush=True,
            )

    successful = sum(
        item["status"] == "success" for item in results
    )

    failed = len(results) - successful

    print("\nEXECUTION SUMMARY")
    print("=" * 50)
    print("Total tools:", len(results))
    print("Successful:", successful)
    print("Failed:", failed)

    return results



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