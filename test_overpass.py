
import requests
import time

# Lahore bounding box
SOUTH = 31.45
WEST = 74.25
NORTH = 31.60
EAST = 74.42

# Alternative Overpass API servers
OVERPASS_SERVERS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

# Small query to reduce server load
QUERY = f"""
[out:json][timeout:20];
(
  node["amenity"~"restaurant|cafe|fast_food"]
    ({SOUTH},{WEST},{NORTH},{EAST});
  way["amenity"~"restaurant|cafe|fast_food"]
    ({SOUTH},{WEST},{NORTH},{EAST});
);
out center tags 30;
"""

def get_restaurants():

    headers = {
        "User-Agent": "DineSphere/1.0 (Restaurant Discovery Project)",
        "Accept": "application/json"
    }

    for server in OVERPASS_SERVERS:

        print("\nTrying server:", server)

        try:
            response = requests.post(
                server,
                data={"data": QUERY},
                headers=headers,
                timeout=(10, 30)
            )

            print("HTTP Status:", response.status_code)

            response.raise_for_status()

            # Validate JSON response
            data = response.json()

            restaurants = data.get("elements", [])

            if not restaurants:
                print("No restaurants returned by this server.")
                continue

            print("\nSUCCESS! Restaurants found:", len(restaurants))
            print("-" * 65)

            for item in restaurants[:30]:

                tags = item.get("tags", {})
                center = item.get("center", {})

                latitude = item.get("lat", center.get("lat"))
                longitude = item.get("lon", center.get("lon"))

                name = tags.get("name", "Unnamed")
                cuisine = tags.get("cuisine", "Not specified")

                print(
                    name,
                    "| Cuisine:", cuisine,
                    "| Latitude:", latitude,
                    "| Longitude:", longitude
                )

            return restaurants

        except requests.exceptions.Timeout:
            print("Server timed out. Trying next server...")

        except requests.exceptions.RequestException as error:
            print("Request failed:", error)

        except ValueError:
            print("Server returned invalid JSON. Trying next server...")

        except Exception as error:
            print("Unexpected error:", error)

        time.sleep(2)

    print("\nAll servers failed. No live data received.")
    return []


if __name__ == "__main__":

    results = get_restaurants()

    print("\n" + "=" * 65)
    print("FINAL RESULT")
    print("Total restaurants:", len(results))
    print("=" * 65)
