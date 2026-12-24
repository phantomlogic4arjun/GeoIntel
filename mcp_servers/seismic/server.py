
from datetime import datetime, timedelta, timezone

import httpx
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("USGS Earthquake Explorer")

USGS_API_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"


def parse_event(feature: dict) -> dict:
    """Convert a USGS GeoJSON feature into a readable earthquake record."""

    properties = feature["properties"]
    coordinates = feature["geometry"]["coordinates"]

    return {
        "id": feature["id"],
        "place": properties["place"],
        "magnitude": properties["mag"],
        "magnitude_type": properties["magType"],
        "time": properties["time"],
        "longitude": coordinates[0],
        "latitude": coordinates[1],
        "depth_km": coordinates[2],
        "url": properties["url"],
    }


async def fetch_usgs_data(params: dict) -> dict:
    """Make a request to the USGS API."""

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(USGS_API_URL, params=params)
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def get_recent_earthquakes(
    min_magnitude: float = 2.5,
    limit: int = 10,
) -> list[dict]:
    """
    Retrieve recent earthquakes from the USGS during the past seven days.

    Args:
        min_magnitude: Minimum earthquake magnitude.
        limit: Maximum number of earthquakes to return.
    """

    if not 0 <= min_magnitude <= 10:
        raise ValueError("Magnitude must be between 0 and 10.")

    if not 1 <= limit <= 200:
        raise ValueError("Limit must be between 1 and 200.")

    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)

    params = {
        "format": "geojson",
        "starttime": seven_days_ago.isoformat(),
        "minmagnitude": min_magnitude,
        "orderby": "time",
        "limit": limit,
    }

    data = await fetch_usgs_data(params)

    return [parse_event(feature) for feature in data["features"]]


@mcp.tool()
async def search_earthquakes(
    start_time: str,
    end_time: str,
    min_latitude: float,
    max_latitude: float,
    min_longitude: float,
    max_longitude: float,
    min_magnitude: float = 2.5,
    limit: int = 20,
) -> list[dict]:
    """
    Search earthquakes by date range, geographic bounding box, and magnitude.

    Times should use ISO 8601 format, for example 2026-12-01T00:00:00.

    Latitude ranges from -90 to 90.
    Longitude ranges from -180 to 180.

    Args:
        start_time: Beginning of the search period.
        end_time: End of the search period.
        min_latitude: Southern boundary.
        max_latitude: Northern boundary.
        min_longitude: Western boundary.
        max_longitude: Eastern boundary.
        min_magnitude: Minimum earthquake magnitude.
        limit: Maximum number of results.
    """

    try:
        start = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Dates must use valid ISO 8601 format.") from exc

    if start >= end:
        raise ValueError("start_time must be earlier than end_time.")

    if not -90 <= min_latitude < max_latitude <= 90:
        raise ValueError("Invalid latitude boundaries.")

    if not -180 <= min_longitude < max_longitude <= 180:
        raise ValueError("Invalid longitude boundaries.")

    if not 0 <= min_magnitude <= 10:
        raise ValueError("Magnitude must be between 0 and 10.")

    if not 1 <= limit <= 200:
        raise ValueError("Limit must be between 1 and 200.")

    params = {
        "format": "geojson",
        "starttime": start_time,
        "endtime": end_time,
        "minlatitude": min_latitude,
        "maxlatitude": max_latitude,
        "minlongitude": min_longitude,
        "maxlongitude": max_longitude,
        "minmagnitude": min_magnitude,
        "orderby": "time",
        "limit": limit,
    }

    data = await fetch_usgs_data(params)

    return [parse_event(feature) for feature in data["features"]]


@mcp.tool()
async def get_earthquake_details(event_id: str) -> dict:
    """
    Retrieve detailed information about a specific USGS earthquake.

    Args:
        event_id: USGS earthquake event ID, for example us7000u87h.
    """

    event_id = event_id.strip()

    if not event_id:
        return {"error": "Event ID cannot be empty."}

    params = {
        "format": "geojson",
        "eventid": event_id,
    }

    data = await fetch_usgs_data(params)

    # A single-event lookup returns a Feature directly,
    # not a FeatureCollection containing features.
    if data.get("type") != "Feature":
        return {"error": f"No earthquake found with ID: {event_id}"}

    return {
        "earthquake": parse_event(data),
        "additional_details": data["properties"],
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
