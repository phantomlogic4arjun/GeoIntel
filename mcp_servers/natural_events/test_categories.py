
import httpx
from pprint import pprint

url = "https://eonet.gsfc.nasa.gov/api/v3/categories"

response = httpx.get(url, timeout=20)
response.raise_for_status()

data = response.json()

print("NASA EONET Categories:\n")

for category in data.get("categories", []):
    print(f"ID: {category.get('id')}")
    print(f"Title: {category.get('title')}")
    print(f"Description: {category.get('description')}")
    print("-" * 50)
