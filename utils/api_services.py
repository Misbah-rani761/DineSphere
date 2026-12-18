
import time
import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

# Put the server that worked in your test first.
OVERPASS_SERVERS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter"
]

HEADERS = {
    "User-Agent": "DineSphere/1.0 (Educational Project)",
    "Accept": "application/json"
}

_last_geocoding_request = 0


def get_city_boundary(city):
    global _last_geocoding_request

    city = str(city or "").strip()

    if not city:
        return None

    try:
        elapsed = time.time() - _last_geocoding_request

        if elapsed < 1:
            time.sleep(1 - elapsed)

        response = requests.get(
            NOMINATIM_URL,
            params={
                "q": f"{city}, Pakistan",
                "format": "jsonv2",
                "limit": 10,
                "countrycodes": "pk",
                "addressdetails": 1
            },
            headers=HEADERS,
            timeout=20
        )

        _last_geocoding_request = time.time()
        response.raise_for_status()

        places = response.json()

        if not places:
            print("City not found:", city)
            return None

        city_lower = city.lower()
        selected = None

        for place in places:
            address = place.get("address", {})

            names = [
                place.get("name", ""),
                address.get("city", ""),
                address.get("town", ""),
                address.get("municipality", ""),
                address.get("village", "")
            ]

            if any(
                name and name.lower() == city_lower
                for name in names
            ):
                selected = place
                break

        if selected is None:
            selected = places[0]

        bbox = selected.get("boundingbox")

        if not bbox or len(bbox) != 4:
            return None

        south, north, west, east = map(float, bbox)

        latitude = float(selected["lat"])
        longitude = float(selected["lon"])

        return (
            south, west, north, east,
            latitude, longitude
        )

    except requests.RequestException as error:
        print("City search error:", error)
        return None

    except (ValueError, KeyError, TypeError) as error:
        print("City processing error:", error)
        return None


def normalize_cuisine(value):
    aliases = {
        "pakistani": ["pakistani", "desi"],
        "italian": ["italian", "pizza", "pasta"],
        "chinese": ["chinese"],
        "turkish": ["turkish", "kebab"],
        "spanish": ["spanish", "tapas", "paella"],
        "fast food": [
            "burger", "pizza", "sandwich",
            "chicken", "fast_food"
        ]
    }

    value = str(value or "").lower().strip()

    return aliases.get(value, [value])


def search_openstreetmap_restaurants(
    city,
    cuisine=None,
    limit=100
):
    city = str(city or "").strip()

    if not city:
        return []

    city_data = get_city_boundary(city)

    if not city_data:
        print("Could not find city:", city)
        return []

    south, west, north, east, latitude, longitude = city_data

    # Use a smaller search box around the city centre.
    # This avoids sending a very large city-boundary query.
    south = max(south, latitude - 0.10)
    north = min(north, latitude + 0.10)
    west = max(west, longitude - 0.12)
    east = min(east, longitude + 0.12)

    max_elements = max(30, min(int(limit), 100))

    query = f"""
    [out:json][timeout:20];
    (
      node["amenity"~"^(restaurant|cafe|fast_food)$"]
      ({south},{west},{north},{east});

      way["amenity"~"^(restaurant|cafe|fast_food)$"]
      ({south},{west},{north},{east});
    );
    out center tags {max_elements};
    """

    for server in OVERPASS_SERVERS:

        print("\nTrying Overpass server:", server)

        try:
            response = requests.post(
                server,
                data={"data": query},
                headers=HEADERS,
                timeout=(10, 35)
            )

            response.raise_for_status()

            data = response.json()
            elements = data.get("elements", [])

            restaurants = []
            seen = set()

            for item in elements:

                tags = item.get("tags", {})
                name = tags.get("name")

                if not name:
                    continue

                # Get actual coordinates.
                if "lat" in item and "lon" in item:
                    lat = float(item["lat"])
                    lon = float(item["lon"])

                elif "center" in item:
                    lat = float(item["center"]["lat"])
                    lon = float(item["center"]["lon"])

                else:
                    continue

                osm_id = (item.get("type"), item.get("id"))

                if osm_id in seen:
                    continue

                seen.add(osm_id)

                osm_cuisine = tags.get(
                    "cuisine",
                    "Not specified"
                )

                # Apply cuisine filtering only when OSM
                # actually provides cuisine information.
                if cuisine and cuisine.lower() != "all cuisines":

                    terms = normalize_cuisine(cuisine)

                    if osm_cuisine == "Not specified":
                        continue

                    if not any(
                        term in osm_cuisine.lower()
                        for term in terms
                    ):
                        continue

                address_parts = [
                    tags.get("addr:housenumber"),
                    tags.get("addr:street"),
                    tags.get("addr:suburb"),
                    tags.get("addr:city")
                ]

                address = ", ".join(
                    part for part in address_parts if part
                )

                restaurants.append({
                    "name": name,
                    "city": city,
                    "address": address or f"{city}, Pakistan",
                    "latitude": lat,
                    "longitude": lon,
                    "cuisine": osm_cuisine,
                    "amenity": tags.get(
                        "amenity", "restaurant"
                    ),
                    "rating": None,
                    "phone": tags.get("phone"),
                    "website": tags.get("website"),
                    "opening_hours": tags.get("opening_hours"),
                    "source": "OpenStreetMap",
                    "osm_id": item.get("id"),
                    "osm_type": item.get("type")
                })

            restaurants.sort(
                key=lambda item: item["name"].lower()
            )

            print("Successful Overpass server:", server)
            print("Restaurants found:", len(restaurants))

            return restaurants[:int(limit)]

        except requests.exceptions.Timeout:
            print("Server timed out. Trying next server...")
            continue

        except requests.exceptions.RequestException as error:
            print("Server request failed:", error)
            continue

        except (ValueError, KeyError, TypeError) as error:
            print("Server data error:", error)
            continue

    print("\nAll Overpass servers failed.")
    return []
