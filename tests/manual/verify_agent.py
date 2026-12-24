
import asyncio

from geointel.agents.agent import discover_capabilities, select_capability
from geointel.agents.report import (
    parse_earthquake_results,
    generate_earthquake_report,
)
from geointel.gateway.executor import execute_request
from geointel.agents.map import generate_earthquake_map


async def main():
    request = "Find recent earthquakes above magnitude 4.5."

    print(f"User request: {request}")

    # Step 1: Discover available tools.
    tools = discover_capabilities(request)

    # Step 2: Select the appropriate tool.
    decision = select_capability(request, tools)

    if not decision or not decision.get("selected_tool"):
        print("\nNo suitable tool found.")
        return

    # Step 3: Execute through the gateway.
    gateway_request = {
        "tool_name": decision["selected_tool"],
        "arguments": decision.get("arguments", {}),
    }

    print("\nSending request to MCP gateway...")

    try:
        result = await execute_request(gateway_request)

        # Step 4: Parse the MCP response.
        earthquakes = parse_earthquake_results(result)

        # Step 5: Generate the intelligence report.
        report = generate_earthquake_report(earthquakes)

        print("\n")
        print(report)
        generate_earthquake_map(earthquakes)

    except (ValueError, RuntimeError) as error:
        print(f"\nExecution failed: {error}")


if __name__ == "__main__":
    asyncio.run(main())


