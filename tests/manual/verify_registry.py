from geointel.registry.database import search_tools


search_terms = [
    "earthquake",
    "event",
    "category",
]


for keyword in search_terms:
    print(f"\nSearching registry for: {keyword}")
    print("-" * 50)

    results = search_tools(keyword)

    for tool in results:
        print(f"Server: {tool['server_name']}")
        print(f"Tool: {tool['name']}")
        print(f"Description: {tool['description']}")
        print(f"Status: {tool['server_status']}")
        print()