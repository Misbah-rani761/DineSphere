
from flask import Flask, render_template, request, jsonify
from utils.live_places import search_osm_places
from utils.recommendation import recommend_restaurants

from utils.search_algorithms import (
    build_road_graph,
    find_nearest_node,
    calculate_route
)

import sqlite3
import re
import unicodedata
import networkx as nx


app = Flask(__name__)


def normalize_text(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = value.encode("ascii", "ignore").decode("ascii")
    value = value.casefold()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def normalize_name(name):
    return normalize_text(name).replace(" ", "")


def search_database(city):
    conn = sqlite3.connect("dinesphere.db")
    conn.row_factory = sqlite3.Row

    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, city, cuisine, address,
                   rating, price_range, latitude, longitude,
                   description
            FROM restaurants
            WHERE LOWER(city) = LOWER(?)
        """, (city,))

        results = [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()

    for restaurant in results:
        restaurant["source"] = "DineSphere Database"
        restaurant["category"] = "Restaurant"
        restaurant["phone"] = ""
        restaurant["website"] = ""
        restaurant["opening_hours"] = ""
        restaurant["speciality"] = ""

    return results


def calculate_search_score(restaurant, query):
    query = normalize_text(query)

    if not query:
        return 0

    stop_words = {"the", "a", "an", "and", "of", "in", "at"}
    query_tokens = set(query.split()) - stop_words

    if not query_tokens:
        return 0

    name = normalize_text(restaurant.get("name"))
    cuisine = normalize_text(restaurant.get("cuisine"))
    category = normalize_text(restaurant.get("category"))
    address = normalize_text(restaurant.get("address"))

    name_tokens = set(name.split())
    cuisine_tokens = set(cuisine.split())
    category_tokens = set(category.split())
    address_tokens = set(address.split())

    if name == query:
        return 150

    if query_tokens.issubset(name_tokens):
        return 120

    name_matches = query_tokens.intersection(name_tokens)

    if name_matches:
        ratio = len(name_matches) / len(query_tokens)
        if ratio >= 0.75:
            return 80

    broad_terms = {
        "pakistani", "italian", "chinese", "mexican",
        "spanish", "indian", "japanese", "thai",
        "turkish", "continental", "arabic",
        "pizza", "cafe", "coffee", "bakery",
        "restaurant", "restaurants", "fast food",
        "burger", "burgers", "bbq", "barbecue",
        "dessert", "desserts", "seafood"
    }

    if query in broad_terms:
        if query in cuisine:
            return 90

        if query_tokens.intersection(cuisine_tokens):
            return 65

        if query_tokens.intersection(category_tokens):
            return 50

    if query_tokens.issubset(address_tokens):
        return 35

    return 0


def get_combined_results(query, city):
    database_results = search_database(city)

    try:
        live_df = search_osm_places(query, city)
        live_results = live_df.to_dict(orient="records")
    except Exception as error:
        print("Live search unavailable:", error)
        live_results = []

    combined = []
    seen = set()

    for restaurant in database_results + live_results:
        key = normalize_name(restaurant.get("name"))

        if not key or key in seen:
            continue

        score = calculate_search_score(restaurant, query)

        if query and score == 0:
            continue

        seen.add(key)
        restaurant["_search_score"] = score
        combined.append(restaurant)

    combined.sort(
        key=lambda restaurant: (
            restaurant["_search_score"],
            normalize_text(restaurant.get("name"))
        ),
        reverse=True
    )

    for restaurant in combined:
        restaurant.pop("_search_score", None)

    return combined


# HOME
@app.route("/")
def home():
    return render_template("index.html")


# AI ASSISTANT PAGE
@app.route("/assistant")
def assistant():
    return render_template("assistant.html")


# EXPLORE MAP PAGE
@app.route("/explore-map")
def explore_map():
    return render_template("explore_map.html")


# RESTAURANT DISCOVERY
@app.route("/discover")
def discover():
    city = request.args.get("city", "Islamabad").strip()
    query = request.args.get("q", "").strip()

    restaurants = get_combined_results(query, city)

    return render_template(
        "results.html",
        restaurants=restaurants,
        city=city,
        query=query
    )


# RECOMMENDATIONS
@app.route("/recommendations")
def recommendations():
    city = request.args.get("city", "").strip()
    cuisine = request.args.get("cuisine", "").strip()
    budget = request.args.get("budget", "").strip()

    if not city or not cuisine:
        return render_template("recommendations.html")

    restaurants = get_combined_results(cuisine, city)

    recommended_restaurants = recommend_restaurants(
        restaurants=restaurants,
        preferred_city=city,
        preferred_cuisine=cuisine,
        preferred_budget=budget or None,
        top_n=5
    )

    return render_template(
        "results.html",
        restaurants=recommended_restaurants,
        city=city,
        query=f"AI Picks - {cuisine}"
    )


# AI ASSISTANT API
@app.route("/api/assistant", methods=["POST"])
def api_assistant():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    text = normalize_text(message)

    if not message:
        return jsonify({
            "reply": "Please tell me what food or restaurant you are looking for."
        })

    cities = ["Islamabad", "Rawalpindi", "Lahore", "Karachi"]

    city = next(
        (item for item in cities if normalize_text(item) in text),
        "Islamabad"
    )

    cuisines = [
        "Pakistani", "Italian", "Chinese", "Mexican",
        "Spanish", "Indian", "Japanese", "Thai",
        "Turkish", "Continental", "Arabic"
    ]

    cuisine = next(
        (item for item in cuisines if normalize_text(item) in text),
        ""
    )

    preferences = [
        "spicy", "sweet", "fast food", "pizza",
        "burger", "bbq", "seafood", "dessert",
        "coffee", "cafe"
    ]

    preference = next(
        (item for item in preferences if item in text),
        ""
    )

    search_term = cuisine or preference

    try:
        restaurants = get_combined_results(search_term, city)

        if cuisine:
            restaurants = [
                r for r in restaurants
                if cuisine.lower() in normalize_text(r.get("cuisine"))
                or cuisine.lower() in normalize_text(r.get("name"))
            ]

        if preference == "spicy":
            restaurants = [
                r for r in restaurants
                if "spicy" in normalize_text(
                    str(r.get("speciality", "")) + " " +
                    str(r.get("description", ""))
                )
            ]

        elif preference in [
            "sweet", "fast food", "pizza", "burger",
            "bbq", "seafood", "dessert", "coffee", "cafe"
        ]:
            restaurants = [
                r for r in restaurants
                if preference in normalize_text(
                    str(r.get("name", "")) + " " +
                    str(r.get("cuisine", "")) + " " +
                    str(r.get("category", "")) + " " +
                    str(r.get("speciality", ""))
                )
            ]

        restaurants.sort(
            key=lambda r: float(r.get("rating") or 0),
            reverse=True
        )

        if not restaurants:
            reply = (
                f"I couldn't find matching restaurants in {city} "
                "in the available data. Try another city or cuisine."
            )

            return jsonify({
                "reply": reply,
                "restaurants": []
            })

        top_restaurants = restaurants[:5]

        lines = [f"Here are some matching options in {city}:"]

        for index, restaurant in enumerate(top_restaurants, 1):
            lines.append(
                f"{index}. {restaurant.get('name', 'Unnamed restaurant')}\n"
                f"   Cuisine: {restaurant.get('cuisine') or 'Not specified'}\n"
                f"   Address: {restaurant.get('address') or 'Not available'}"
            )

        lines.append(
            "These suggestions are based on restaurant information currently available in DineSphere."
        )

        return jsonify({
            "reply": "\n\n".join(lines),
            "restaurants": top_restaurants
        })

    except Exception as error:
        print("Assistant error:", error)

        return jsonify({
            "reply": "Sorry, I couldn't process that request. Please try again."
        }), 500


# EXPLORE MAP API
@app.route("/api/map-restaurants")
def api_map_restaurants():

    city = request.args.get("city", "Islamabad").strip()
    query = normalize_text(request.args.get("q", "").strip())

    try:
        restaurants = get_combined_results("", city)

        mapped_restaurants = []

        for restaurant in restaurants:

            try:
                lat = float(restaurant.get("latitude"))
                lon = float(restaurant.get("longitude"))
            except (TypeError, ValueError):
                continue

            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                continue

            searchable = normalize_text(
                str(restaurant.get("name", "")) + " " +
                str(restaurant.get("cuisine", "")) + " " +
                str(restaurant.get("category", "")) + " " +
                str(restaurant.get("address", ""))
            )

            if query and query not in searchable:
                continue

            mapped_restaurants.append({
                "name": restaurant.get("name", "Unnamed restaurant"),
                "city": restaurant.get("city", city),
                "cuisine": restaurant.get("cuisine", "Not specified"),
                "category": restaurant.get("category", "Restaurant"),
                "address": restaurant.get("address", "Not available"),
                "latitude": lat,
                "longitude": lon,
                "phone": restaurant.get("phone", ""),
                "website": restaurant.get("website", ""),
                "opening_hours": restaurant.get("opening_hours", ""),
                "source": restaurant.get("source", "")
            })

        return jsonify({
            "city": city,
            "restaurants": mapped_restaurants,
            "total": len(mapped_restaurants)
        })

    except Exception as error:
        print("Map API error:", error)

        return jsonify({
            "city": city,
            "restaurants": [],
            "total": 0,
            "error": "Unable to load restaurant locations."
        }), 500


# EXISTING RESTAURANT API
@app.route("/api/restaurants")
def api_restaurants():
    city = request.args.get("city", "").strip()
    query = request.args.get("q", "").strip()

    conn = sqlite3.connect("dinesphere.db")
    conn.row_factory = sqlite3.Row

    try:
        cursor = conn.cursor()

        sql = """
            SELECT id, name, city, cuisine, address,
                   latitude, longitude
            FROM restaurants
            WHERE latitude IS NOT NULL
              AND longitude IS NOT NULL
        """

        params = []

        if city:
            sql += " AND LOWER(city) = LOWER(?)"
            params.append(city)

        if query:
            sql += """
                AND (
                    LOWER(name) LIKE LOWER(?)
                    OR LOWER(cuisine) LIKE LOWER(?)
                    OR LOWER(address) LIKE LOWER(?)
                )
            """

            pattern = f"%{query}%"
            params.extend([pattern, pattern, pattern])

        cursor.execute(sql, params)
        restaurants = [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()

    return jsonify({
        "restaurants": restaurants,
        "total": len(restaurants)
    })


# AI ROUTE FINDER API
@app.route("/api/find-route", methods=["POST"])
def api_find_route():

    data = request.get_json(silent=True) or {}

    try:
        city = str(data.get("city", "Islamabad")).strip()
        algorithm = str(data.get("algorithm", "astar")).lower()

        start_lat = float(data["start_lat"])
        start_lon = float(data["start_lon"])

        end_lat = float(data["end_lat"])
        end_lon = float(data["end_lon"])

        if not city:
            raise ValueError("City is required.")

        if algorithm not in ["bfs", "dfs", "astar"]:
            raise ValueError("Select BFS, DFS or A*.")

        coordinates = [
            (start_lat, start_lon),
            (end_lat, end_lon)
        ]

        for lat, lon in coordinates:
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError("Invalid coordinates.")

        # Download the city's road network.
        graph = build_road_graph(city)

        # Match user coordinates to nearest road nodes.
        start_node = find_nearest_node(
            graph, start_lat, start_lon
        )

        end_node = find_nearest_node(
            graph, end_lat, end_lon
        )

        # Run the selected search algorithm.
        result = calculate_route(
            graph,
            start_node,
            end_node,
            algorithm
        )

        if not result:
            return jsonify({
                "success": False,
                "message": "No route found between these locations."
            }), 404

        return jsonify({
            "success": True,
            "city": city,
            "route": result
        })

    except (KeyError, TypeError, ValueError) as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except (nx.NetworkXException, nx.NodeNotFound) as error:

        return jsonify({
            "success": False,
            "message": "No valid road route could be calculated."
        }), 404

    except Exception as error:

        print("Route Finder Error:", error)

        return jsonify({
            "success": False,
            "message": "Route calculation failed. Please try again."
        }), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
