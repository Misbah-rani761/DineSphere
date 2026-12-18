
import requests
import pandas as pd
import re


def clean_english_text(value):
    if not value:
        return ""

    value = str(value).strip()

    if not re.search(r"[A-Za-z]", value):
        return ""

    return value


def search_osm_places(search_term="", city="Islamabad"):

    url = "https://nominatim.openstreetmap.org/search"

    search_term = (search_term or "").strip()
    normalized_term = search_term.lower()

    category_terms = {
        "cafe": "cafes",
        "coffee": "cafes",
        "coffee shop": "cafes",
        "fast food": "fast food",
        "pizza": "pizza",
        "bakery": "bakeries",
        "restaurant": "restaurants",
        "restaurants": "restaurants"
    }

    if normalized_term in category_terms:
        query = f"{category_terms[normalized_term]} in {city}, Pakistan"
    elif search_term:
        query = f"{search_term} in {city}, Pakistan"
    else:
        query = f"restaurants and cafes in {city}, Pakistan"

    params = {
        "q": query,
        "format": "jsonv2",
        "addressdetails": 1,
        "extratags": 1,
        "namedetails": 1,
        "limit": 50,
        "countrycodes": "pk"
    }

    headers = {
        "User-Agent": "DineSphere-Student-Project/1.0"
    }

    columns = [
        "name", "city", "cuisine", "category",
        "address", "latitude", "longitude",
        "phone", "website", "opening_hours",
        "speciality", "description",
        "osm_id", "osm_type", "source"
    ]

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=25
        )

        response.raise_for_status()
        data = response.json()

        restaurants = []
        seen = set()

        allowed_types = {
            "restaurant", "cafe", "fast_food",
            "food_court", "ice_cream", "pub",
            "bar", "biergarten"
        }

        for place in data:

            place_type = place.get("type", "").lower()

            if place_type not in allowed_types:
                continue

            tags = place.get("extratags") or {}
            name_details = place.get("namedetails") or {}

            # Prefer the actual place name from the OSM result.
            name = (
                clean_english_text(place.get("name"))
                or clean_english_text(name_details.get("name:en"))
                or clean_english_text(name_details.get("name"))
            )

            if not name:
                continue

            latitude = float(place["lat"])
            longitude = float(place["lon"])

            osm_id = place.get("osm_id")
            osm_type = place.get("osm_type", "")

            # OSM IDs are tracked together with their element type.
            unique_key = (
                f"{osm_type}_{osm_id}"
                if osm_id
                else f"{name.lower()}_{latitude}_{longitude}"
            )

            if unique_key in seen:
                continue

            seen.add(unique_key)

            address = place.get("display_name", "")

            address_parts = [
                clean_english_text(part)
                for part in address.split(",")
            ]

            address = ", ".join(
                part for part in address_parts if part
            )

            if not address:
                address = f"{city}, Pakistan"

            cuisine = clean_english_text(
                tags.get("cuisine")
            ) or "Not specified"

            description = clean_english_text(
                tags.get("description")
            )

            speciality = (
                clean_english_text(tags.get("speciality"))
                or clean_english_text(tags.get("food"))
                or cuisine
            )

            restaurants.append({
                "name": name,
                "city": city,
                "cuisine": cuisine,
                "category": place_type.replace("_", " ").title(),
                "address": address,
                "latitude": latitude,
                "longitude": longitude,
                "phone": (
                    tags.get("phone")
                    or tags.get("contact:phone")
                    or ""
                ),
                "website": (
                    tags.get("website")
                    or tags.get("contact:website")
                    or ""
                ),
                "opening_hours": tags.get("opening_hours", ""),
                "speciality": speciality,
                "description": description,
                "osm_id": osm_id,
                "osm_type": osm_type,
                "source": "OpenStreetMap"
            })

        return pd.DataFrame(restaurants, columns=columns)

    except (requests.RequestException, ValueError, KeyError) as error:
        print("Restaurant search error:", error)
        return pd.DataFrame(columns=columns)
