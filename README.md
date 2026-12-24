# GeoIntel

**A hands-on project for learning and implementing the Model Context Protocol (MCP).**

GeoIntel explores how to build independent MCP servers, expose application functionality as tools, discover available capabilities, and integrate multiple MCP servers into a Python application.

Geospatial intelligence is the practical domain used to experiment with MCP. The project integrates earthquake data from the USGS and natural event data from NASA EONET.

## Project Objectives

- Build independent MCP servers and expose functionality as MCP tools.
- Understand MCP tool definitions, descriptions, and input schemas.
- Explore MCP client initialization, tool discovery, and invocation.
- Connect multiple MCP servers through a common execution layer.
- Implement a registry for managing servers and their capabilities.
- Explore capability discovery and AI-assisted tool selection.
- Handle tool execution, validation, responses, and errors.
- Integrate MCP capabilities into a practical Python application.

## Architecture

GeoIntel separates independently executable MCP server implementations from the application responsible for discovering and executing their tools.

```text
                         User
                          |
                          v
                     Streamlit UI
                          |
                          v
                Capability Discovery
                          |
                    SQLite Registry
                          |
                          v
                AI-assisted Selection
                          |
                          v
                    MCP Gateway
                          |
                 +--------+--------+
                 |                 |
                 v                 v
          Seismic MCP         NASA Events MCP
             Server               Server
                 |                 |
                 v                 v
              USGS API          NASA EONET
                 |                 |
                 +--------+--------+
                          |
                          v
                  Result Processing
                          |
                          v
               Normalization and Mapping
                          |
                          v
                  Results Presentation
```

### Architectural Components

#### 1. MCP Servers

GeoIntel currently has two independent MCP servers.

**Seismic MCP Server**

Provides access to earthquake information through tools for:

- Retrieving recent earthquakes.
- Searching earthquakes using geographic and temporal parameters.
- Retrieving details for individual earthquake events.

**NASA Natural Events MCP Server**

Provides access to NASA's Earth Observatory Natural Event Tracker (EONET) through tools for:

- Retrieving available natural event categories.
- Retrieving recent natural events with optional filtering.

Both servers use **STDIO transport** and run as local subprocesses on the development machine. They are launched by the MCP client when required, rather than being deployed as remotely hosted HTTP services.

The current implementation follows the session-based MCP client lifecycle, including initialization, tool discovery, and invocation. It is therefore not a stateless MCP implementation.

Each server maintains its own tool definitions and input requirements and can be developed, tested, and maintained independently.

#### 2. Capability Registry

The registry maintains information about available MCP servers and their tools.

Implemented using SQLite, it provides a central location for discovering registered capabilities.

The registry separates capability metadata from the implementation of individual MCP servers.

#### 3. Capability Discovery and Selection

The capability discovery component identifies tools relevant to a user request.

The AI-assisted selection component uses Ollama with Qwen3 to evaluate candidate tools and generate arguments for tool execution.

This separates the identification of available capabilities from the decision about which capabilities should be invoked.

#### 4. MCP Gateway

The gateway provides a common execution interface for MCP tools.

Its responsibilities include:

- Resolving tool identifiers.
- Validating tool arguments against registered schemas.
- Checking server availability.
- Executing the requested MCP tool.
- Returning execution results and handling errors.

This allows the application to work with multiple MCP servers through a shared interface.

#### 5. Data Processing

Results from different sources are converted into a common event representation.

The processing layer supports normalization, filtering, and preparation of event records for visualization.

#### 6. User Interface and Visualization

The Streamlit application provides the interface for submitting investigation requests and viewing results.

Folium is used to generate interactive geospatial maps. The application also presents event summaries, evidence tables, execution details, and data exports.

## Repository Structure

```text
GeoIntel/
│
├── mcp_servers/
│   ├── seismic/
│   │   ├── server.py
│   │   ├── src/
│   │   ├── tests/
│   │   ├── pyproject.toml
│   │   └── README.md
│   │
│   └── natural_events/
│       ├── server.py
│       ├── test_api.py
│       ├── test_categories.py
│       ├── test_client.py
│       └── pyproject.toml
│
├── src/
│   └── geointel/
│       ├── agents/
│       │   ├── agent.py
│       │   ├── map.py
│       │   ├── normalizer.py
│       │   └── report.py
│       │
│       ├── gateway/
│       │   └── executor.py
│       │
│       ├── registry/
│       │   ├── database.py
│       │   ├── discovery.py
│       │   └── models.py
│       │
│       ├── ui/
│       │   └── app.py
│       │
│       └── paths.py
│
├── data/
│   └── registry.db
│
├── tests/
│   └── manual/
│
├── pyproject.toml
├── uv.lock
└── README.md
```

### Directory Responsibilities

| Directory | Responsibility |
|---|---|
| `mcp_servers/` | Independent MCP server implementations |
| `src/geointel/agents/` | Capability discovery, selection, normalization, mapping, and reporting |
| `src/geointel/gateway/` | MCP tool execution and orchestration |
| `src/geointel/registry/` | Server and tool metadata, database access, and discovery |
| `src/geointel/ui/` | Streamlit application |
| `data/` | Local registry database |
| `tests/` | Manual verification scripts |

The MCP servers are maintained separately from the main Python application package. Each server has its own implementation and dependencies, allowing it to be executed independently.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application and server development |
| MCP SDK | Standardized tool exposure and invocation |
| STDIO | Local MCP client-server communication |
| SQLite | MCP capability registry |
| Ollama | Local model execution |
| Qwen3 | AI-assisted capability selection |
| Streamlit | Application interface |
| Folium | Interactive geospatial maps |
| USGS | Earthquake data |
| NASA EONET | Natural event data |
| uv | Python environment and dependency management |
| Ruff | Code quality and linting |

## Application Execution

Install the main project dependencies:

```bash
uv sync
```

Ensure Ollama is installed and the Qwen3 model is available:

```bash
ollama pull qwen3:8b
```

Start the application:

```bash
uv run streamlit run src/geointel/ui/app.py
```

The MCP servers are launched as local subprocesses through the MCP client when their capabilities are required.

## End-to-End Workflow

1. A user submits an investigation request through the Streamlit interface.
2. The capability discovery component identifies relevant registered MCP tools.
3. The AI-assisted selection component evaluates candidate capabilities and prepares tool arguments.
4. The gateway validates and executes the selected tools.
5. The corresponding MCP servers retrieve information from their external data sources.
6. Results are normalized into a common event representation.
7. The application processes the returned information and generates geospatial visualizations.
8. The interface presents the results and supporting execution information.

## Current Capabilities

- Two independent MCP servers.
- Five registered MCP tools.
- STDIO-based MCP communication.
- Session-based MCP client initialization and execution.
- Local SQLite capability registry.
- MCP tool discovery and execution through a common gateway.
- AI-assisted capability selection using a locally hosted model.
- USGS earthquake and NASA natural event data integration.
- Common event normalization.
- Geographic filtering and interactive mapping.
- Streamlit-based investigation interface.

## Current Limitations

- MCP servers currently use local STDIO transport rather than remote HTTP transport.
- The current implementation uses a session-based MCP client lifecycle and is not stateless.
- Capability discovery and selection depend partly on model-generated search terms and decisions.
- Geographic region filtering currently uses approximate bounding boxes.
- Data availability and freshness depend on external sources.
- Server lifecycle management, discovery reliability, and multi-server execution can be improved.

## Future Development

- Develop additional MCP servers and capabilities.
- Improve server registration and capability discovery.
- Explore remote MCP communication using Streamable HTTP.
- Explore stateless MCP architectures and their implications.
- Improve execution reliability and error handling.
- Evaluate different approaches to AI-assisted tool selection.
- Expand automated testing of MCP server and client interactions.
- Explore additional data sources and geospatial processing capabilities.

---

**GeoIntel is an exploration of building MCP servers, understanding MCP clients, and integrating independently developed capabilities into a larger Python application.**