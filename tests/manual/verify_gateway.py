import asyncio
from geointel.gateway.executor import execute_request


async def main():
    request = {
        "tool_name": "natural_events:get_recent_events",
        "arguments": {"limit": 3},
    }

    try:
        result = await execute_request(request)

        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)

    except (ValueError, RuntimeError) as error:
        print(f"Gateway rejected request: {error}")


if __name__ == "__main__":
    asyncio.run(main())