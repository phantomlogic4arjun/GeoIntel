


import asyncio
import json
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from geointel.agents.agent import (
    discover_capabilities,
    select_capabilities,
)
from geointel.agents.map import generate_geospatial_map
from geointel.agents.normalizer import (
    filter_events_by_regions,
    normalize_earthquakes,
    normalize_natural_events,
    parse_natural_event_results,
)
from geointel.gateway.executor import execute_plan

# --------------------------------------------------
# Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="GeoIntel",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

US_REGIONS = [
    {
        "south": 24.3,
        "north": 49.4,
        "west": -125.0,
        "east": -66.9,
    },
    {
        "south": 51.0,
        "north": 72.0,
        "west": -180.0,
        "east": -129.0,
    },
    {
        "south": 18.8,
        "north": 22.3,
        "west": -160.3,
        "east": -154.7,
    },
]


# --------------------------------------------------
# Minimal styling
# --------------------------------------------------

st.markdown(
    """
    <style>
    .block-container {
        max-width: 1250px;
        padding-top: 2rem;
        padding-bottom: 4rem;
    }

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    .main-title {
        font-size: 2rem;
        font-weight: 700;
        letter-spacing: -1px;
        margin-bottom: 0;
    }

    .subtitle {
        color: #888;
        font-size: 0.95rem;
        margin-top: 0.2rem;
        margin-bottom: 1.8rem;
    }

    div[data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.06);
        padding: 12px 16px;
        border-radius: 10px;
    }

    div[data-testid="stMetricLabel"] {
        font-size: 0.8rem;
    }

    div[data-testid="stMetricValue"] {
        font-size: 1.7rem;
    }

    div[data-testid="stForm"] {
        border: none;
        padding: 0;
    }

    div[data-testid="stTextArea"] textarea {
        border-radius: 10px;
    }

    .stButton button,
    .stFormSubmitButton button {
        border-radius: 8px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# Geographic scope
# --------------------------------------------------

def requests_us_scope(user_request):
    """Detect an explicit United States request."""

    pattern = (
        r"\b(?:"
        r"u\.?\s*s\.?\s*a?\.?"
        r"|united states(?: of america)?"
        r")\b"
    )

    return bool(
        re.search(pattern, user_request, re.IGNORECASE)
    )


# --------------------------------------------------
# Data helpers
# --------------------------------------------------

def parse_usgs_results(result):
    """Extract earthquake records from MCP text content."""

    if getattr(result, "isError", False):
        raise RuntimeError("USGS MCP returned an execution error.")

    earthquakes = []

    for item in result.content:
        if not hasattr(item, "text"):
            continue

        try:
            data = json.loads(item.text)
        except json.JSONDecodeError:
            continue

        if isinstance(data, list):
            earthquakes.extend(
                record for record in data
                if isinstance(record, dict)
            )

        elif isinstance(data, dict):
            if isinstance(data.get("earthquakes"), list):
                earthquakes.extend(data["earthquakes"])
            else:
                earthquakes.append(data)

    return earthquakes


def observation_key(event):
    """Build a key for removing duplicate observations."""

    return (
        event.get("source"),
        event.get("event_id"),
        str(event.get("date")),
        event.get("latitude"),
        event.get("longitude"),
    )


def unique_observations(events):
    """Remove duplicate observations while preserving order."""

    unique = {}

    for event in events:
        unique.setdefault(observation_key(event), event)

    return list(unique.values())


def count_unique_events(events):
    """Count distinct source/event combinations."""

    identifiers = {
        (event.get("source"), event.get("event_id"))
        for event in events
        if event.get("event_id")
    }

    return len(identifiers)


def format_date(value):
    """Format timestamps from USGS or NASA."""

    if value is None:
        return "Unknown"

    try:
        if isinstance(value, (int, float)):
            dt = datetime.fromtimestamp(
                value / 1000,
                tz=UTC,
            )
        else:
            dt = datetime.fromisoformat(str(value))

            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)

        return dt.strftime("%Y-%m-%d %H:%M UTC")

    except (ValueError, TypeError, OSError):
        return str(value)


def prepare_evidence(events):
    """Prepare normalized observations for the evidence table."""

    rows = []

    for event in events:
        rows.append({
            "Source": event.get("source"),
            "Event": event.get("title"),
            "Type": event.get("event_type"),
            "Date": format_date(event.get("date")),
            "Latitude": event.get("latitude"),
            "Longitude": event.get("longitude"),
            "Magnitude / Value": event.get("magnitude"),
            "Unit": event.get("magnitude_unit"),
            "Depth (km)": event.get("depth_km"),
            "Event ID": event.get("event_id"),
        })

    return pd.DataFrame(rows)


# --------------------------------------------------
# Investigation pipeline
# --------------------------------------------------

def run_investigation(user_request, status):
    """
    Discover capabilities, plan execution, execute MCP tools,
    normalize results, filter geography, and generate a map.
    """

    status.write("Discovering available capabilities...")

    candidate_tools = discover_capabilities(user_request)

    if not candidate_tools:
        raise RuntimeError(
            "No MCP capabilities were discovered."
        )

    status.write("Planning investigation...")

    decision = select_capabilities(
        user_request,
        candidate_tools,
    )

    if not decision or not decision.get("tools"):
        raise RuntimeError(
            "The planner did not select any tools."
        )

    status.write("Collecting data from selected sources...")

    results = asyncio.run(execute_plan(decision))

    normalized_events = []
    successful_tools = 0
    failed_tools = 0
    tool_activity = []

    for item in results:
        tool_id = item.get("tool_id", "Unknown")
        tool_status = item.get("status")

        if tool_status != "success":
            failed_tools += 1

            tool_activity.append({
                "tool": tool_id,
                "status": "Error",
                "details": item.get("error", "Unknown error"),
            })

            continue

        try:
            result = item["result"]

            if tool_id.startswith("seismic:"):
                earthquakes = parse_usgs_results(result)

                normalized_events.extend(
                    normalize_earthquakes(earthquakes)
                )

            elif tool_id.startswith("natural_events:"):
                natural_events = parse_natural_event_results(
                    result
                )

                normalized_events.extend(
                    normalize_natural_events(natural_events)
                )

            successful_tools += 1

            tool_activity.append({
                "tool": tool_id,
                "status": "Success",
                "details": "Results processed successfully.",
            })

        except Exception as error:  # noqa: BLE001
            failed_tools += 1

            tool_activity.append({
                "tool": tool_id,
                "status": "Processing error",
                "details": str(error),
            })

    normalized_events = unique_observations(
        normalized_events
    )

    observations_before_filter = len(normalized_events)

    geographic_filter = {
        "applied": False,
        "region": "Worldwide",
        "before": observations_before_filter,
        "after": observations_before_filter,
        "removed": 0,
        "method": "No geographic filter applied.",
    }

    if requests_us_scope(user_request):
        status.write("Applying United States geographic filter...")

        normalized_events = filter_events_by_regions(
            normalized_events,
            US_REGIONS,
        )

        observations_after_filter = len(normalized_events)

        geographic_filter = {
            "applied": True,
            "region": "United States",
            "before": observations_before_filter,
            "after": observations_after_filter,
            "removed": (
                observations_before_filter
                - observations_after_filter
            ),
            "method": (
                "Approximate bounding boxes covering the "
                "contiguous United States, Alaska, and Hawaii."
            ),
        }

    status.write("Preparing investigation map...")

    map_html = None

    if normalized_events:
        with tempfile.TemporaryDirectory() as temp_dir:
            map_path = Path(temp_dir) / "geointel_map.html"

            generate_geospatial_map(
                normalized_events,
                output_file=str(map_path),
            )

            if map_path.exists():
                map_html = map_path.read_text(
                    encoding="utf-8"
                )

    status.update(
        label="Investigation complete",
        state="complete",
        expanded=False,
    )

    return {
        "request": user_request,
        "decision": decision,
        "results": results,
        "events": normalized_events,
        "map_html": map_html,
        "successful_tools": successful_tools,
        "failed_tools": failed_tools,
        "tool_activity": tool_activity,
        "geographic_filter": geographic_filter,
    }


# --------------------------------------------------
# Header
# --------------------------------------------------

header_col, action_col = st.columns(
    [5, 1],
    vertical_alignment="center",
)

with header_col:
    st.markdown(
        '<div class="main-title">🌍 GeoIntel</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="subtitle">'
        'Find the signal in the world around us.'
        '</div>',
        unsafe_allow_html=True,
    )

with action_col:
    if st.button(
        "Clear",
        use_container_width=True,
    ):
        st.session_state.pop("investigation", None)
        st.rerun()


# --------------------------------------------------
# Investigation input
# --------------------------------------------------

with st.form("investigation_form"):

    user_request = st.text_area(
        "What would you like to investigate?",
        placeholder=(
            "Example: Analyze recent natural hazards "
            "in the United States."
        ),
        height=100,
        label_visibility="collapsed",
    )

    submitted = st.form_submit_button(
        "Run investigation",
        type="primary",
        use_container_width=True,
    )


if submitted:
    if not user_request.strip():
        st.warning("Enter an investigation request.")
    else:
        st.session_state.pop("investigation", None)

        try:
            with st.status(
                "Investigating...",
                expanded=True,
            ) as status:
                investigation = run_investigation(
                    user_request.strip(),
                    status,
                )

            st.session_state["investigation"] = investigation

        except Exception as error:  # noqa: BLE001
            st.error(f"Investigation failed: {error}")


# --------------------------------------------------
# Results
# --------------------------------------------------

investigation = st.session_state.get("investigation")

if investigation:
    events = investigation["events"]
    geographic_filter = investigation["geographic_filter"]

    st.divider()

    # Request summary
    st.caption("INVESTIGATION")

    st.markdown(f"**{investigation['request']}**")

    if geographic_filter["applied"]:
        st.caption(
            f"Geographic scope: {geographic_filter['region']} "
            " · Approximate boundary filtering"
        )
    else:
        st.caption("Geographic scope: Source-returned coverage")

    # Metrics
    usgs_events = [
        event for event in events
        if event.get("source") == "USGS"
    ]

    nasa_events = [
        event for event in events
        if event.get("source") == "NASA"
    ]

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Unique events",
        count_unique_events(events),
    )

    metric2.metric(
        "USGS",
        len(usgs_events),
    )

    metric3.metric(
        "NASA",
        len(nasa_events),
    )

    st.divider()

    # Map
    st.subheader("Map")

    if investigation["map_html"]:
        components.html(
            investigation["map_html"],
            height=650,
            scrolling=False,
        )
    else:
        st.info(
            "No mappable observations were returned."
        )

    # Evidence
    st.divider()

    evidence_col, download_col = st.columns(
        [3, 1],
        vertical_alignment="center",
    )

    with evidence_col:
        st.subheader("Evidence")
        st.caption(
            f"{len(events)} normalized observations"
        )

    if events:
        evidence = prepare_evidence(events)

        with download_col:
            st.download_button(
                "Download CSV",
                data=evidence.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="geointel_evidence.csv",
                mime="text/csv",
                use_container_width=True,
            )

        st.dataframe(
            evidence,
            use_container_width=True,
            hide_index=True,
        )

        with st.expander("Download raw JSON"):
            json_data = json.dumps(
                events,
                indent=2,
                default=str,
            )

            st.download_button(
                "Download JSON",
                data=json_data,
                file_name="geointel_observations.json",
                mime="application/json",
            )

    else:
        st.info(
            "No observations matched this investigation."
        )

    # Advanced details
    st.divider()

    with st.expander("Investigation details"):
        st.markdown("**Geographic processing**")
        st.json(geographic_filter)

        st.markdown("**Execution summary**")
        st.write({
            "Successful tools": investigation["successful_tools"],
            "Failed tools": investigation["failed_tools"],
            "Observations": len(events),
        })

        st.markdown("**AI execution plan**")
        st.json(investigation["decision"])

        st.markdown("**MCP activity**")

        for activity in investigation["tool_activity"]:
            if activity["status"] == "Success":
                st.write(
                    f"✓ {activity['tool']} — {activity['details']}"
                )
            else:
                st.write(
                    f"✕ {activity['tool']} — {activity['details']}"
                )

        with st.expander("Raw execution results"):
            for result in investigation["results"]:
                st.write({
                    "tool_id": result.get("tool_id"),
                    "status": result.get("status"),
                    "error": result.get("error"),
                })


# --------------------------------------------------
# Empty state
# --------------------------------------------------

else:
    st.divider()

    st.markdown("### Start with a question.")

    st.caption(
        "Investigate earthquakes, wildfires, storms, "
        "volcanoes, and other natural events."
    )
