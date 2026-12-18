
import streamlit as st

from database import get_all_restaurants
from utils.recommendation import recommend_restaurants

st.set_page_config(
    page_title="AI Recommendations | DineSphere",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 AI Restaurant Recommendations")

st.write(
    "Find restaurants based on your city, cuisine, and budget preferences."
)

st.divider()

# User preferences
st.subheader("Your Preferences")

col1, col2 = st.columns(2)

with col1:
    city = st.text_input(
        "Preferred City",
        placeholder="e.g. Islamabad"
    )

    cuisine = st.selectbox(
        "Preferred Cuisine",
        [
            "Any Cuisine",
            "Pakistani",
            "Italian",
            "Chinese",
            "Turkish",
            "Spanish",
            "Fast Food"
        ]
    )

with col2:
    budget = st.selectbox(
        "Your Budget",
        [
            "Any Budget",
            "Low",
            "Medium",
            "High"
        ]
    )

if st.button("Get AI Recommendations", type="primary"):

    if not city.strip():
        st.warning("Please enter your preferred city.")

    else:
        restaurants = get_all_restaurants()

        if not restaurants:
            st.info(
                "No restaurant records are available yet. "
                "Add restaurant records before generating recommendations."
            )

        else:
            restaurant_data = []

            for item in restaurants:
                restaurant_data.append({
                    "name": item[1],
                    "city": item[2],
                    "cuisine": item[3],
                    "price_range": item[6],
                    "description": item[9]
                })

            recommendations = recommend_restaurants(
                restaurant_data,
                preferred_city=city,
                preferred_cuisine=(
                    None if cuisine == "Any Cuisine" else cuisine
                ),
                preferred_budget=(
                    None if budget == "Any Budget" else budget
                ),
                top_n=5
            )

            st.subheader("Recommended Restaurants")

            if recommendations:
                for restaurant in recommendations:

                    with st.container(border=True):
                        st.subheader(restaurant["name"])

                        st.write("City:", restaurant["city"])
                        st.write("Cuisine:", restaurant["cuisine"])
                        st.write("Budget:", restaurant["price_range"])

                        st.write(
                            "AI Similarity Score:",
                            f'{restaurant["recommendation_score"]}%'
                        )
            else:
                st.info("No recommendations available.")
