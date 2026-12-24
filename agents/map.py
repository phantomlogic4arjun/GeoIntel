
import folium
from folium.plugins import Fullscreen


def generate_earthquake_map(earthquakes, output_file="earthquake_map.html"):
    """
    Generate an interactive map of earthquake locations.

    Marker size and color represent earthquake magnitude.
    """

    if not earthquakes:
        print("No earthquake data available for mapping.")
        return None

    # Calculate geographic center of all events.
    center_latitude = sum(
        event["latitude"] for event in earthquakes
    ) / len(earthquakes)

    center_longitude = sum(
        event["longitude"] for event in earthquakes
    ) / len(earthquakes)

    earthquake_map = folium.Map(
        location=[center_latitude, center_longitude],
        zoom_start=2,
        tiles="OpenStreetMap",
    )

    Fullscreen(
        position="topright",
        title="Expand map",
        title_cancel="Exit fullscreen",
    ).add_to(earthquake_map)

    for event in earthquakes:
        magnitude = event["magnitude"]

        # Simple magnitude-based marker colors.
        if magnitude >= 6:
            color = "red"
        elif magnitude >= 5:
            color = "orange"
        elif magnitude >= 4:
            color = "blue"
        else:
            color = "green"

        popup_html = f"""
        <b>{event['place']}</b><br>
        Magnitude: {magnitude}<br>
        Depth: {event['depth_km']} km<br>
        Time: {event['time']}<br>
        Coordinates: {event['latitude']}, {event['longitude']}
        """

        folium.CircleMarker(
            location=[
                event["latitude"],
                event["longitude"],
            ],
            radius=max(5, magnitude * 2),
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.7,
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"Magnitude {magnitude}: {event['place']}",
        ).add_to(earthquake_map)

    # Automatically fit all earthquake markers.
    coordinates = [
        [event["latitude"], event["longitude"]]
        for event in earthquakes
    ]

    earthquake_map.fit_bounds(coordinates)

    # Add a legend.
    legend_html = """
    <div style="
        position: fixed;
        bottom: 30px;
        left: 30px;
        z-index: 9999;
        background: white;
        padding: 12px;
        border: 1px solid grey;
        border-radius: 6px;
        font-size: 13px;
    ">
        <b>Earthquake Magnitude</b><br>
        <span style="color:red;">●</span> 6.0+<br>
        <span style="color:orange;">●</span> 5.0–5.9<br>
        <span style="color:blue;">●</span> 4.0–4.9<br>
        <span style="color:green;">●</span> Below 4.0
    </div>
    """

    earthquake_map.get_root().html.add_child(
        folium.Element(legend_html)
    )

    earthquake_map.save(output_file)

    print(f"\nEarthquake map saved to: {output_file}")

    return output_file
