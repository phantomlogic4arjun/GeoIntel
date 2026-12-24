

import folium
from folium.plugins import Fullscreen



def generate_earthquake_map(earthquakes, output_file="earthquake_map.html"):
    """
    Generate an interactive map of earthquake locations.

    Marker size and color represent earthquake magnitude.
    """

    if not earthquakes:
        print("No earthquakes available to map.")
        return

    center_lat = sum(
        earthquake["latitude"] for earthquake in earthquakes
    ) / len(earthquakes)

    center_lon = sum(
        earthquake["longitude"] for earthquake in earthquakes
    ) / len(earthquakes)

    earthquake_map = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=3,
        tiles="OpenStreetMap",
    )

    Fullscreen().add_to(earthquake_map)

    coordinates = []

    for earthquake in earthquakes:
        magnitude = earthquake.get("magnitude", 0) or 0

        if magnitude >= 6:
            color = "red"
        elif magnitude >= 4:
            color = "orange"
        else:
            color = "green"

        latitude = earthquake.get("latitude")
        longitude = earthquake.get("longitude")

        if latitude is None or longitude is None:
            continue

        location = [latitude, longitude]
        coordinates.append(location)

        popup_text = (
            f"<b>Location:</b> {earthquake.get('place', 'Unknown')}<br>"
            f"<b>Magnitude:</b> {magnitude}<br>"
            f"<b>Depth:</b> {earthquake.get('depth_km', 'Unknown')} km"
        )

        folium.CircleMarker(
            location=location,
            radius=max(4, magnitude * 2),
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.7,
            popup=folium.Popup(popup_text, max_width=300),
        ).add_to(earthquake_map)

    if coordinates:
        earthquake_map.fit_bounds(coordinates)

    earthquake_map.save(output_file)

    print(f"Earthquake map saved to: {output_file}")


def add_direction_arrows(coordinates, layer):
    """
    Add directional arrow markers along a track.

    Uses ordinary Folium markers instead of modifying
    the PolyLine with PolyLineTextPath.
    """

    if len(coordinates) < 2:
        return

    # Use approximately three arrows, depending on track length.
    arrow_count = min(3, len(coordinates) - 1)

    for i in range(arrow_count):
        index = round(
            (i + 1) * (len(coordinates) - 1) / (arrow_count + 1)
        )

        current = coordinates[index]
        previous = coordinates[index - 1]

        # Calculate direction in geographic coordinates.
        delta_lat = current[0] - previous[0]
        delta_lon = current[1] - previous[1]

        # Approximate compass direction.
        import math

        angle = math.degrees(
            math.atan2(delta_lon, delta_lat)
        )

        # Unicode arrow marker rotated to follow the track.
        arrow_html = f"""
        <div style="
            color: darkorange;
            font-size: 22px;
            font-weight: bold;
            transform: rotate({angle}deg);
            text-shadow: 1px 1px 2px white;
            text-align: center;
            width: 24px;
        ">➤</div>
        """

        folium.Marker(
            location=current,
            icon=folium.DivIcon(
                html=arrow_html,
                icon_size=(24, 24),
                icon_anchor=(12, 12),
            ),
            interactive=False,
        ).add_to(layer)



def generate_geospatial_map(
    events,
    output_file="geospatial_intelligence_map.html",
):
    """
    Generate a unified geospatial map containing:

    - USGS earthquake observations
    - NASA natural event observations
    - NASA event tracks and direction arrows
    - Latest observed positions for moving events
    - Independent map layers for each data source
    """

    if not events:
        print("No geospatial events available to map.")
        return

    valid_events = [
        event
        for event in events
        if event.get("latitude") is not None
        and event.get("longitude") is not None
    ]

    if not valid_events:
        print("No events with valid coordinates available to map.")
        return

    center_lat = sum(
        event["latitude"] for event in valid_events
    ) / len(valid_events)

    center_lon = sum(
        event["longitude"] for event in valid_events
    ) / len(valid_events)

    geospatial_map = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=3,
        tiles="OpenStreetMap",
    )

    Fullscreen().add_to(geospatial_map)

    # Separate layers let users toggle each data source.
    usgs_layer = folium.FeatureGroup(
        name="USGS Earthquakes",
        show=True,
    )

    nasa_layer = folium.FeatureGroup(
        name="NASA Natural Events",
        show=True,
    )

    all_coordinates = []

    # --------------------------------------------------
    # 1. Plot observations from both sources.
    # --------------------------------------------------

    for event in valid_events:
        latitude = event["latitude"]
        longitude = event["longitude"]

        location = [latitude, longitude]
        all_coordinates.append(location)

        source = event.get("source", "Unknown")
        event_type = event.get("event_type", "Unknown")
        title = event.get("title", "Unknown event")
        date = event.get("date", "Unknown")
        magnitude = event.get("magnitude")
        magnitude_unit = event.get("magnitude_unit")
        depth_km = event.get("depth_km")

        if source == "USGS":
            magnitude_value = magnitude or 0

            if magnitude_value >= 6:
                color = "red"
            elif magnitude_value >= 4:
                color = "orange"
            else:
                color = "green"

            popup_text = (
                f"<b>Source:</b> USGS<br>"
                f"<b>Event:</b> {title}<br>"
                f"<b>Magnitude:</b> {magnitude}<br>"
                f"<b>Depth:</b> {depth_km} km<br>"
                f"<b>Date:</b> {date}"
            )

            folium.CircleMarker(
                location=location,
                radius=max(4, magnitude_value * 2),
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.75,
                popup=folium.Popup(popup_text, max_width=350),
            ).add_to(usgs_layer)

        elif source == "NASA":
            event_type_lower = event_type.lower()

            if "storm" in event_type_lower or "cyclone" in title.lower():
                color = "darkorange"
            elif "wildfire" in event_type_lower:
                color = "green"
            else:
                color = "purple"

            value_text = (
                f"{magnitude} {magnitude_unit}"
                if magnitude is not None
                else "Not available"
            )

            popup_text = (
                f"<b>Source:</b> NASA EONET<br>"
                f"<b>Event:</b> {title}<br>"
                f"<b>Category:</b> {event_type}<br>"
                f"<b>Date:</b> {date}<br>"
                f"<b>Reported value:</b> {value_text}"
            )

            folium.CircleMarker(
                location=location,
                radius=6,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.8,
                popup=folium.Popup(popup_text, max_width=350),
            ).add_to(nasa_layer)

    # --------------------------------------------------
    # 2. Build NASA event tracks.
    # --------------------------------------------------

    nasa_events = {}

    for event in valid_events:
        if event.get("source") != "NASA":
            continue

        event_id = event.get("event_id")

        if not event_id:
            continue

        nasa_events.setdefault(event_id, []).append(event)

    for event_id, observations in nasa_events.items():

        # Sort observations chronologically.
        observations.sort(
            key=lambda observation: str(
                observation.get("date", "")
            )
        )

        coordinates = [
            [observation["latitude"], observation["longitude"]]
            for observation in observations
        ]

        if len(coordinates) < 2:
            continue

        title = observations[0].get(
            "title",
            "NASA Natural Event",
        )

        # Draw the visible track.
        # Keep this object so the direction arrows attach to
        # the exact same PolyLine.
        track = folium.PolyLine(
            coordinates,
            color="darkorange",
            weight=5,
            opacity=0.9,
            tooltip=f"Track: {title}",
        ).add_to(nasa_layer)

        add_direction_arrows(coordinates, nasa_layer)

        # Add direction arrows to the same track.


        # Mark the latest observation.
        latest = observations[-1]

        latest_location = [
            latest["latitude"],
            latest["longitude"],
        ]

        latest_date = latest.get("date", "Unknown")
        latest_value = latest.get("magnitude")
        latest_unit = latest.get("magnitude_unit")

        value_text = (
            f"{latest_value} {latest_unit}"
            if latest_value is not None
            else "Not available"
        )

        latest_popup = (
            f"<b>Latest observation</b><br>"
            f"<b>Event:</b> {title}<br>"
            f"<b>Date:</b> {latest_date}<br>"
            f"<b>Reported value:</b> {value_text}"
        )

        folium.Marker(
            location=latest_location,
            icon=folium.Icon(
                color="red",
                icon="flag",
            ),
            popup=folium.Popup(
                latest_popup,
                max_width=350,
            ),
            tooltip=f"Latest position: {title}",
        ).add_to(nasa_layer)

    # --------------------------------------------------
    # 3. Add layers and controls.
    # --------------------------------------------------

    usgs_layer.add_to(geospatial_map)
    nasa_layer.add_to(geospatial_map)

    folium.LayerControl(
        collapsed=False,
    ).add_to(geospatial_map)

    # Zoom to include all plotted observations.
    if all_coordinates:
        geospatial_map.fit_bounds(all_coordinates)

    # --------------------------------------------------
    # 4. Save the map.
    # --------------------------------------------------

    geospatial_map.save(output_file)

    print(
        f"Geospatial intelligence map saved to: {output_file}"
    )
