
import math
import re
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

from utils.api_services import search_openstreetmap_restaurants


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CATALOG_FILE = PROJECT_ROOT / "Data" / "featured_restaurants.csv"


def normalize_text(value):
    if value is None:
        return ""
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def to_float(value):
    try:
        if value is None or str(value).strip() == "":
            return None
        return float(value)
    except (ValueError, TypeError):
        return None


def to_int(value):
    try:
        if value is None or str(value).strip() == "":
            return 0
        return int(float(value))
    except (ValueError, TypeError):
        return 0


def load_featured_restaurants():
    if not CATALOG_FILE.exists():
        print("Featured restaurant CSV file not found.")
        return []

    try:
        dataframe = pd.read_csv(
            CATALOG_FILE,
            dtype=str,
            keep_default_na=False
        )

        cleaned = []

        for item in dataframe.to_dict(orient="records"):
            if not item.get("name"):
                continue

            item["source"] = "Curated Catalog"
            item["catalog_status"] = "Provisional"
            item["verification_status"] = "Needs verification"

            item["latitude"] = to_float(item.get("latitude"))
            item["longitude"] = to_float(item.get("longitude"))
            item["rating"] = to_float(item.get("rating"))
            item["review_count"] = to_int(item.get("review_count"))

            item["featured"] = normalize_text(
                item.get("featured")
            ) in ["1", "true", "yes"]

            cleaned.append(item)

        return cleaned

    except (OSError, ValueError, pd.errors.ParserError) as error:
        print("Catalog loading error:", error)
        return []


def cuisine_matches(restaurant_cuisine, selected_cuisine):
    selected = normalize_text(selected_cuisine)
    available = normalize_text(restaurant_cuisine)

    if not selected or selected == "all cuisines":
        return True

    if not available or available == "not specified":
        return False

    aliases = {
        "pakistani": ["pakistani", "desi"],
        "italian": ["italian", "pizza", "pasta"],
        "chinese": ["chinese", "cantonese", "sichuan"],
        "turkish": ["turkish", "doner"],
        "spanish": ["spanish", "tapas", "paella"],
        "fast food": [
            "burger", "sandwich", "fast food", "fried chicken"
        ]
    }

    terms = aliases.get(selected, [selected])

    return any(term in available for term in terms)


def valid_coordinates(restaurant):
    lat = restaurant.get("latitude")
    lon = restaurant.get("longitude")

    if lat is None or lon is None:
        return False

    return -90 <= lat <= 90 and -180 <= lon <= 180


def distance_km(first, second):
    lat1 = first.get("latitude")
    lon1 = first.get("longitude")
    lat2 = second.get("latitude")
    lon2 = second.get("longitude")

    if None in (lat1, lon1, lat2, lon2):
        return None

    radius = 6371

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    delta_lat = lat2 - lat1
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))


def find_osm_match(curated, live_results):
    curated_name = normalize_text(curated.get("name"))
    best_match = None
    best_score = 0

    for live in live_results:
        if not valid_coordinates(live):
            continue

        live_name = normalize_text(live.get("name"))

        if not curated_name or not live_name:
            continue

        score = SequenceMatcher(
            None, curated_name, live_name
        ).ratio()

        if score > best_score:
            best_score = score
            best_match = live

    # Only accept a very close name match.
    if best_score >= 0.88:
        return best_match

    return None


def enrich_curated_coordinates(curated, live_results):
    enriched = []

    for restaurant in curated:
        item = restaurant.copy()

        if not valid_coordinates(item):
            match = find_osm_match(item, live_results)

            if match:
                item["latitude"] = match["latitude"]
                item["longitude"] = match["longitude"]

                if not item.get("address"):
                    item["address"] = match.get("address", "")

                item["location_source"] = "OpenStreetMap"
                item["map_match"] = "Matched by restaurant name"

        enriched.append(item)

    return enriched


def same_restaurant(first, second):
    first_name = normalize_text(first.get("name"))
    second_name = normalize_text(second.get("name"))

    if not first_name or not second_name:
        return False

    if first_name != second_name:
        return False

    if normalize_text(first.get("city")) != normalize_text(
        second.get("city")
    ):
        return False

    if valid_coordinates(first) and valid_coordinates(second):
        distance = distance_km(first, second)
        return distance is not None and distance < 0.5

    return True


def merge_restaurants(curated, live):
    combined = []

    for restaurant in curated + live:
        duplicate_index = None

        for index, existing in enumerate(combined):
            if same_restaurant(existing, restaurant):
                duplicate_index = index
                break

        if duplicate_index is None:
            combined.append(restaurant.copy())
        else:
            existing = combined[duplicate_index]

            for key, value in restaurant.items():
                if existing.get(key) in [None, ""] and value not in [
                    None, ""
                ]:
                    existing[key] = value

    return combined


def calculate_relevance_score(restaurant, city, cuisine):
    score = 0

    if normalize_text(restaurant.get("city")) == normalize_text(city):
        score += 30

    if cuisine_matches(restaurant.get("cuisine"), cuisine):
        score += 30

    if restaurant.get("featured"):
        score += 25

    if valid_coordinates(restaurant):
        score += 10

    rating = restaurant.get("rating")

    if rating is not None:
        score += min(max(rating, 0), 5)

    return round(score, 2)


def get_hybrid_restaurants(
    city,
    cuisine=None,
    limit=10,
    include_live=True
):
    if not city or not city.strip():
        return []

    city = city.strip()

    curated_all = load_featured_restaurants()

    curated = [
        item for item in curated_all
        if normalize_text(item.get("city")) == normalize_text(city)
        and cuisine_matches(item.get("cuisine"), cuisine)
    ]

    live = []

    if include_live:
        try:
            live_results = search_openstreetmap_restaurants(
                city,
                cuisine=None,
                limit=100
            )

            # Add the searched city to live records if not supplied.
            for item in live_results:
                item.setdefault("city", city)

            # Match curated records with real OSM coordinates.
            curated = enrich_curated_coordinates(
                curated,
                live_results
            )

            live = [
                item for item in live_results
                if cuisine_matches(item.get("cuisine"), cuisine)
            ]

        except Exception as error:
            print("Live restaurant search error:", error)

    combined = merge_restaurants(curated, live)

    for restaurant in combined:
        restaurant["relevance_score"] = calculate_relevance_score(
            restaurant,
            city,
            cuisine
        )

    combined.sort(
        key=lambda item: (
            item.get("relevance_score", 0),
            item.get("rating") or 0,
            item.get("review_count") or 0
        ),
        reverse=True
    )

    return combined[:max(1, min(int(limit), 10))]
