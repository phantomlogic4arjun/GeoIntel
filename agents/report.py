
import json
from datetime import datetime, timezone


def parse_earthquake_results(result):
    """
    Convert MCP text responses into structured earthquake records.
    """

    if getattr(result, "isError", False):
        raise RuntimeError("The MCP tool returned an execution error.")

    earthquakes = []

    for item in result.content:
        if not hasattr(item, "text"):
            continue

        for line in item.text.splitlines():
            line = line.strip()

            if not line:
                continue

            record = json.loads(line)

            if isinstance(record, dict) and "magnitude" in record:
                earthquakes.append(record)

    return earthquakes


def format_timestamp(timestamp_ms):
    """
    Convert a Unix timestamp in milliseconds into readable UTC.
    """

    timestamp = datetime.fromtimestamp(
        timestamp_ms / 1000,
        tz=timezone.utc,
    )

    return timestamp.strftime("%Y-%m-%d %H:%M UTC")


def generate_earthquake_report(earthquakes):
    """
    Generate a human-readable summary of earthquake records.
    """

    if not earthquakes:
        return "No earthquakes found."

    strongest = max(earthquakes, key=lambda item: item["magnitude"])

    average_magnitude = sum(
        item["magnitude"] for item in earthquakes
    ) / len(earthquakes)

    lines = [
        "=" * 60,
        "GEOSPATIAL INTELLIGENCE REPORT",
        "RECENT EARTHQUAKES",
        "=" * 60,
        "",
        f"Total earthquakes: {len(earthquakes)}",
        f"Average magnitude: {average_magnitude:.2f}",
        "",
        "STRONGEST EARTHQUAKE",
        "-" * 40,
        f"Location: {strongest['place']}",
        f"Magnitude: {strongest['magnitude']}",
        f"Depth: {strongest['depth_km']} km",
        f"Time: {format_timestamp(strongest['time'])}",
        "",
        "EARTHQUAKE DETAILS",
        "-" * 40,
    ]

    for earthquake in sorted(
        earthquakes,
        key=lambda item: item["magnitude"],
        reverse=True,
    ):
        lines.extend([
            f"Location: {earthquake['place']}",
            f"Magnitude: {earthquake['magnitude']}",
            f"Depth: {earthquake['depth_km']} km",
            f"Time: {format_timestamp(earthquake['time'])}",
            f"Coordinates: {earthquake['latitude']}, "
            f"{earthquake['longitude']}",
            "",
        ])

    lines.append("=" * 60)

    return "\n".join(lines)
