
import httpx
import json
from pprint import pprint


BASE_URL = "https://eonet.gsfc.nasa.gov/api/v3"

response = httpx.get(
    f"{BASE_URL}/events",
    params={
        "status": "open",
        "limit": 5,
    },
    timeout=20,
)

response.raise_for_status()

data = response.json()

print("API title:", data.get("title"))
print("Total events returned:", len(data.get("events", [])))

for event in data.get("events", []):
    print("\n------------------------------")
    print("ID:", event.get("id"))
    print("Title:", event.get("title"))
    print("Closed:", event.get("closed"))

    categories = [
        category.get("title")
        for category in event.get("categories", [])
    ]
    print("Categories:", categories)

    print("Geometry records:", len(event.get("geometry", [])))


cyclone = data["events"][0]

print("\n\nFULL CYCLONE GEOMETRY:")
pprint(cyclone["geometry"])
