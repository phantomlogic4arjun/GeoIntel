from geointel.registry.database import (
    initialize_database,
    register_server,
)
from geointel.registry.models import MCPServer


initialize_database()


seismic_server = MCPServer(
    id="seismic",
    name="USGS Earthquake MCP",
    endpoint="uv run mcp run server.py",
    transport="stdio",
)

natural_events_server = MCPServer(
    id="natural_events",
    name="NASA Natural Events MCP",
    endpoint="uv run mcp run server.py",
    transport="stdio",
)


register_server(seismic_server)
register_server(natural_events_server)


print("MCP servers registered successfully.")