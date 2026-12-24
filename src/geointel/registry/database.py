import json
import sqlite3
from geointel.paths import PROJECT_ROOT

from geointel.registry.models import MCPServer, MCPTool


DATABASE_PATH = PROJECT_ROOT / "data" / "registry.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS servers (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                transport TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'unknown',
                last_seen TEXT,
                last_discovered TEXT,
                last_error TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(servers)"
            ).fetchall()
        }

        if "last_discovered" not in existing_columns:
            connection.execute(
                "ALTER TABLE servers ADD COLUMN last_discovered TEXT"
            )

        if "last_error" not in existing_columns:
            connection.execute(
                "ALTER TABLE servers ADD COLUMN last_error TEXT"
            )

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tools (
                id TEXT PRIMARY KEY,
                server_id TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                input_schema TEXT NOT NULL,
                discovered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (server_id)
                    REFERENCES servers(id)
                    ON DELETE CASCADE
            )
        """)


def register_server(server: MCPServer):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO servers (id, name, endpoint, transport, status)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                endpoint = excluded.endpoint,
                transport = excluded.transport
        """, (
            server.id,
            server.name,
            server.endpoint,
            server.transport,
            server.status,
        ))


def save_discovered_tools(server_id: str, tools: list[MCPTool]):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM tools WHERE server_id = ?",
            (server_id,),
        )

        for tool in tools:
            connection.execute("""
                INSERT INTO tools (
                    id, server_id, name, description, input_schema
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                tool.id,
                tool.server_id,
                tool.name,
                tool.description,
                json.dumps(tool.input_schema),
            ))

def get_registered_servers():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM servers"
        ).fetchall()

    return [dict(row) for row in rows]


def update_server_status(server_id: str, status: str):
    with get_connection() as connection:
        connection.execute("""
            UPDATE servers
            SET status = ?
            WHERE id = ?
        """, (status, server_id))


def update_server_last_seen(server_id: str):
    with get_connection() as connection:
        connection.execute("""
            UPDATE servers
            SET last_seen = CURRENT_TIMESTAMP,
                last_discovered = CURRENT_TIMESTAMP,
                last_error = NULL
            WHERE id = ?
        """, (server_id,))


def record_server_error(server_id: str, error: str):
    with get_connection() as connection:
        connection.execute("""
            UPDATE servers
            SET status = 'error',
                last_error = ?
            WHERE id = ?
        """, (error, server_id))


def get_registered_tools():
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT * FROM tools
            ORDER BY server_id, name
        """).fetchall()

    tools = []

    for row in rows:
        tool = dict(row)
        tool["input_schema"] = json.loads(tool["input_schema"])
        tools.append(tool)

    return tools


def search_tools(keyword: str):
    search_term = f"%{keyword}%"

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                tools.id,
                tools.server_id,
                tools.name,
                tools.description,
                tools.input_schema,
                servers.name AS server_name,
                servers.status AS server_status
            FROM tools
            JOIN servers
                ON tools.server_id = servers.id
            WHERE
                tools.name LIKE ?
                OR tools.description LIKE ?
            ORDER BY tools.name
        """, (search_term, search_term)).fetchall()

    results = []

    for row in rows:
        tool = dict(row)
        tool["input_schema"] = json.loads(tool["input_schema"])
        results.append(tool)

    return results


def get_tool_by_name(tool_identifier: str):

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                tools.*,
                servers.name AS server_name,
                servers.endpoint,
                servers.transport,
                servers.status AS server_status
            FROM tools
            JOIN servers
                ON tools.server_id = servers.id
            WHERE tools.name = ?
               OR tools.id = ?
        """, (tool_identifier, tool_identifier)).fetchall()

    if not rows:
        return None

    if len(rows) > 1:
        raise ValueError(
            f"Ambiguous tool name: {tool_identifier}. "
            "Use the fully qualified tool ID (server_id:tool_name)."
        )

    tool = dict(rows[0])
    tool["input_schema"] = json.loads(tool["input_schema"])

    return tool