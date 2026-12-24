
import json
import ollama

from registry.database import search_tools


MODEL = "qwen3:8b"


def discover_capabilities(user_request: str):
    """
    Convert a natural-language request into a registry search,
    then return matching available tools.
    """

    response = ollama.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You help an agent discover capabilities in an MCP tool registry. "
                    "Extract the single most important search keyword from the user's "
                    "request. Return only that keyword, with no explanation."
                ),
            },
            {
                "role": "user",
                "content": user_request,
            },
        ],
    )

    keyword = response.message.content.strip().strip('"')

    print(f"\nRegistry search keyword: {keyword}")

    tools = search_tools(keyword)

    if not tools:
        print("No matching tools found.")
        return []

    # Only offer tools whose servers are online.
    tools = [tool for tool in tools if tool["server_status"] == "online"]

    if not tools:
        print("No matching tools are currently online.")
        return []

    print(f"\nFound {len(tools)} candidate tools:\n")

    for tool in tools:
        print(f"Tool ID: {tool['id']}")
        print(f"Server: {tool['server_name']}")
        print(f"Description: {tool['description'].strip()}")
        print(f"Input schema: {tool['input_schema']}")
        print(f"Server status: {tool['server_status']}")
        print("-" * 60)

    return tools


def select_capability(user_request: str, tools: list[dict]):
    """
    Ask the LLM to select the most suitable registered tool
    and generate arguments matching its input schema.
    """

    if not tools:
        return None

    candidates = []

    for tool in tools:
        candidates.append(
            {
                "id": tool["id"],
                "name": tool["name"],
                "description": tool["description"],
                "input_schema": tool["input_schema"],
            }
        )

    response = ollama.chat(
        model=MODEL,
        format="json",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an intelligent MCP tool selector. "
                    "Choose the single most suitable tool for the user's request. "
                    "Use only the tools provided. "
                    "Generate arguments that match the selected tool's input schema. "
                    "Do not invent required values. "
                    "If the request cannot be fulfilled by the available tools, "
                    "return selected_tool as null. "
                    "Return JSON with exactly these fields: "
                    "selected_tool, arguments, reasoning. "
                    "selected_tool must contain the complete tool ID."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"User request:\n{user_request}\n\n"
                    f"Available tools:\n{json.dumps(candidates, indent=2)}"
                ),
            },
        ],
    )

    decision = json.loads(response.message.content)

    print("\nLLM tool selection:")
    print(json.dumps(decision, indent=2))

    return decision
