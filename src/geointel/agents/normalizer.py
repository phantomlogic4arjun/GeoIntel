import json


def parse_natural_event_results(result):
    """
    Extract NASA event records from the MCP gateway response.
    """

    if getattr(result, "isError", False):
        raise RuntimeError("NASA MCP returned an execution error.")

    events = []

    for item in result.content:
        if not hasattr(item, "text"):
            continue

        data = json.loads(item.text)
        events.extend(data.get("events", []))

    return events


def normalize_earthquakes(earthquakes):
    """
    Convert USGS earthquake records into common geospatial events.
    """

    normalized = []

    for event in earthquakes:
        normalized.append({
            "source": "USGS",
            "event_id": str(event.get("id", "")),
            "event_type": "Earthquake",
            "title": event.get("place", "Unknown location"),
            "latitude": event.get("latitude"),
            "longitude": event.get("longitude"),
            "date": event.get("time"),
            "magnitude": event.get("magnitude"),
            "magnitude_unit": None,
            "depth_km": event.get("depth_km"),
        })

    return normalized


def normalize_natural_events(events):
    """
    Convert NASA EONET events into common geospatial events.
    """

    normalized = []

    for event in events:
        categories = event.get("categories", [])

        event_type = (
            ", ".join(categories)
            if categories
            else "Natural Event"
        )

        for observation in event.get("geometry", []):
            latitude = observation.get("latitude")
            longitude = observation.get("longitude")

            # Ignore observations without valid coordinates.
            if latitude is None or longitude is None:
                continue

            normalized.append({
                "source": "NASA",
                "event_id": event.get("event_id"),
                "event_type": event_type,
                "title": event.get("title", "Unknown event"),
                "latitude": latitude,
                "longitude": longitude,
                "date": observation.get("date"),
                "magnitude": observation.get("magnitude_value"),
                "magnitude_unit": observation.get("magnitude_unit"),
                "depth_km": None,
            })

    return normalized


def filter_events_by_regions(events, regions):
    """
    Keep observations whose coordinates fall inside
    at least one of the supplied geographic regions.

    Each region is a dictionary containing:
        south, north, west, east

    Multiple regions allow filtering across the
    International Date Line.
    """

    filtered = []

    for event in events:
        latitude = event.get("latitude")
        longitude = event.get("longitude")

        if latitude is None or longitude is None:
            continue

        for region in regions:
            inside_latitude = (
                region["south"] <= latitude <= region["north"]
            )

            # Supports regions crossing the International Date Line.
            if region["west"] <= region["east"]:
                inside_longitude = (
                    region["west"] <= longitude <= region["east"]
                )
            else:
                inside_longitude = (
                    longitude >= region["west"]
                    or longitude <= region["east"]
                )

            if inside_latitude and inside_longitude:
                filtered.append(event)
                break

    return filtered
