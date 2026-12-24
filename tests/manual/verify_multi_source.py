
import asyncio
import json

from geointel.agents.agent import (
    discover_capabilities,
    select_capabilities,
)
from geointel.gateway.executor import execute_plan
from geointel.agents.report import parse_earthquake_results
from geointel.agents.normalizer import (
    parse_natural_event_results,
    normalize_earthquakes,
    normalize_natural_events,
)
from geointel.agents.map import generate_geospatial_map


REQUEST = """
Analyze recent natural hazards in the Pacific region.

Include earthquakes, storms, and wildfires.
"""


async def main():

    # 1. Discover available capabilities.
    print("\nUSER REQUEST")
    print("=" * 60)
    print(REQUEST)

    tools = discover_capabilities(REQUEST)

    if not tools:
        print("No relevant tools discovered.")
        return

    # 2. Ask Ollama to construct a multi-tool plan.
    decision = select_capabilities(REQUEST, tools)

    if not decision or not decision.get("tools"):
        print("The agent could not construct an execution plan.")
        return

    print("\nAUTONOMOUS EXECUTION PLAN")
    print("=" * 60)
    print(json.dumps(decision, indent=2))

    # 3. Execute all selected tools through the gateway.
    results = await execute_plan(decision)

    # 4. Normalize successful results.
    all_events = []
    source_counts = {}

    for item in results:

        if item["status"] != "success":
            continue

        tool_id = item["tool_id"]
        result = item["result"]

        if tool_id.startswith("seismic:"):
            earthquakes = parse_earthquake_results(result)
            events = normalize_earthquakes(earthquakes)

        elif tool_id.startswith("natural_events:"):
            natural_events = parse_natural_event_results(result)
            events = normalize_natural_events(natural_events)

        else:
            continue

        all_events.extend(events)

        source = events[0]["source"] if events else tool_id
        source_counts[source] = (
            source_counts.get(source, 0) + len(events)
        )

    # 5. Display unified results.
    print("\nAUTONOMOUS GEOSPATIAL ANALYSIS")
    print("=" * 60)

    print("Tools selected:", len(decision["tools"]))
    print("Tools executed:", len(results))
    print("Successful:", sum(
        item["status"] == "success" for item in results
    ))
    print("Failed:", sum(
        item["status"] == "error" for item in results
    ))

    print("\nObservations by source:")

    for source, count in source_counts.items():
        print(f"{source}: {count}")

    print("\nTotal normalized observations:", len(all_events))

    for event in all_events:
        print(
            f"{event['source']:5} | "
            f"{event['event_type']:20} | "
            f"{event['title']}"
        )

    # 6. Generate the unified map.
    if all_events:
        generate_geospatial_map(all_events)
        print("\nMap generated successfully.")
    else:
        print("\nNo observations available for mapping.")


if __name__ == "__main__":
    asyncio.run(main())
