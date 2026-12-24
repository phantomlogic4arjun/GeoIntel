from dataclasses import dataclass
from typing import Any


@dataclass
class MCPServer:
    id: str
    name: str
    endpoint: str
    transport: str
    status: str = "unknown"


@dataclass
class MCPTool:
    id: str
    server_id: str
    name: str
    description: str
    input_schema: dict[str, Any]