
import httpx

from mcp.server import MCPServer


BASE_URL = "https://eonet.gsfc.nasa.gov/api/v3"

mcp = MCPServer("NASA Natural Events MCP")


def fetch_events(params: dict):
    response = httpx.get(
        f"{BASE_URL}/events",
        params=params,
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


@mcp.tool()
def get_recent_events(
    limit: int = 10,
    category: str | None = None,
) -> dict:
    """
    Retrieve recent open natural events from NASA EONET.

    Optionally filter events by category, such as Wildfires,
    Severe Storms, Volcanoes, or Floods.
    """

    params = {
        "status": "open",
        "limit": limit,
    }

    if category:
        params["category"] = category

    data = fetch_events(params)

    events = []

    for event in data.get("events", []):
        geometry = []

        for observation in event.get("geometry", []):
            coordinates = observation.get("coordinates", [])

            geometry.append({
                "date": observation.get("date"),
                "type": observation.get("type"),
                "longitude": coordinates[0] if len(coordinates) >= 2 else None,
                "latitude": coordinates[1] if len(coordinates) >= 2 else None,
                "magnitude_value": observation.get("magnitudeValue"),
                "magnitude_unit": observation.get("magnitudeUnit"),
            })

        events.append({
            "event_id": event.get("id"),
            "title": event.get("title"),
            "categories": [
                item.get("title")
                for item in event.get("categories", [])
            ],
            "geometry": geometry,
        })

    return {
        "count": len(events),
        "events": events,
    }


@mcp.tool()
def get_event_categories() -> dict:
    """
    Retrieve available natural event categories from NASA EONET.

    Returns category IDs, titles, and descriptions.
    """

    response = httpx.get(
        f"{BASE_URL}/categories",
        timeout=30,
    )

    response.raise_for_status()

    data = response.json()

    categories = []

    for category in data.get("categories", []):
        categories.append({
            "id": category.get("id"),
            "title": category.get("title"),
            "description": category.get("description"),
        })

    return {
        "count": len(categories),
        "categories": categories,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
