
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def normalize(value):
    """Normalize text for consistent preference matching."""
    if value is None:
        return ""

    return re.sub(r"\s+", " ", str(value).lower()).strip()


def recommend_restaurants(
    restaurants,
    preferred_city=None,
    preferred_cuisine=None,
    preferred_budget=None,
    top_n=5
):
    """
    Hybrid content-based restaurant recommendation.

    Combines TF-IDF cosine similarity with direct preference matching.
    """

    if not restaurants or top_n <= 0:
        return []

    city = normalize(preferred_city)
    cuisine = normalize(preferred_cuisine)
    budget = normalize(preferred_budget)

    profiles = []

    for restaurant in restaurants:
        name = normalize(restaurant.get("name"))
        restaurant_city = normalize(restaurant.get("city"))
        restaurant_cuisine = normalize(restaurant.get("cuisine"))
        price = normalize(restaurant.get("price_range"))
        description = normalize(restaurant.get("description"))

        profile = " ".join([
            name,
            restaurant_city,
            restaurant_cuisine,
            restaurant_cuisine,
            price,
            description
        ])

        profiles.append(profile)

    user_profile = " ".join([
        city,
        cuisine,
        cuisine,
        budget
    ]).strip()

    try:
        vectorizer = TfidfVectorizer(stop_words="english")

        vectors = vectorizer.fit_transform(
            profiles + [user_profile]
        )

        similarities = cosine_similarity(
            vectors[-1],
            vectors[:-1]
        ).flatten()

    except ValueError:
        similarities = [0.0] * len(restaurants)

    preferences = [
        (city, "city", 0.25),
        (cuisine, "cuisine", 0.25),
        (budget, "price_range", 0.25)
    ]

    active_preferences = [
        (value, field, weight)
        for value, field, weight in preferences
        if value
    ]

    recommendations = []

    for index, restaurant in enumerate(restaurants):
        match_score = 0
        total_weight = 0

        for value, field, weight in active_preferences:
            restaurant_value = normalize(restaurant.get(field))

            if value == restaurant_value:
                match_score += weight
            elif value in restaurant_value or restaurant_value in value:
                match_score += weight * 0.5

            total_weight += weight

        preference_score = (
            match_score / total_weight
            if total_weight else 0
        )

        similarity_score = float(similarities[index])

        if active_preferences:
            final_score = (
                similarity_score * 0.5 +
                preference_score * 0.5
            )
        else:
            final_score = similarity_score

        result = restaurant.copy()
        result["recommendation_score"] = round(
            final_score * 100, 2
        )

        recommendations.append(result)

    recommendations.sort(
        key=lambda item: item["recommendation_score"],
        reverse=True
    )

    return recommendations[:top_n]
