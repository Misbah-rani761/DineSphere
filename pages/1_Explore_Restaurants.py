
import streamlit as st
import folium
from streamlit_folium import st_folium

from utils.restaurant_catalog import get_hybrid_restaurants
from database import create_tables


st.set_page_config(
    page_title="Explore Restaurants | DineSphere",
    page_icon="🍽️",
    layout="wide"
)

create_tables()

st.title("🍽️ Explore Restaurants")
st.write(
    "Discover restaurants across Pakistan using curated "
    "restaurant data and live OpenStreetMap results."
)

st.divider()

cities = [
    "Islamabad",
    "Rawalpindi",
    "Lahore",
    "Karachi",
    "Peshawar",
    "Quetta",
    "Multan",
    "Faisalabad",
    "Sialkot",
    "Gujranwala",
    "Hyderabad",
    "Abbottabad"
]

cuisines = [
    "All Cuisines",
    "Pakistani",
    "Italian",
    "Chinese",
    "Turkish",
    "Spanish",
    "Fast Food"
]

with st.form("restaurant_search_form"):
    col1, col2 = st.columns(2)

    with col1:
        selected_city = st.selectbox(
            "Select City",
            cities
        )

    with col2:
        selected_cuisine = st.selectbox(
            "Select Cuisine",
            cuisines
        )

    search_button = st.form_submit_button(
        "🔍 Find Restaurants",
        use_container_width=True
    )

if search_button:
    with st.spinner(
        f"Finding restaurants in {selected_city}..."
    ):
        results = get_hybrid_restaurants(
            city=selected_city,
            cuisine=selected_cuisine,
            limit=10,
            include_live=True
        )

    st.session_state["restaurant_results"] = results
    st.session_state["searched_city"] = selected_city
    st.session_state["searched_cuisine"] = selected_cuisine

if "restaurant_results" in st.session_state:

    results = st.session_state["restaurant_results"]
    city = st.session_state["searched_city"]
    cuisine = st.session_state["searched_cuisine"]

    st.divider()

    st.subheader(
        f"Restaurants in {city}"
    )

    st.caption(
        f"Cuisine filter: {cuisine} | "
        f"Showing up to 10 results"
    )

    if results:

        st.success(
            f"{len(results)} restaurants found."
        )

        map_results = [
            restaurant for restaurant in results
            if restaurant.get("latitude") is not None
            and restaurant.get("longitude") is not None
        ]

        if map_results:
            st.subheader("📍 Restaurant Map")

            first_restaurant = map_results[0]

            restaurant_map = folium.Map(
                location=[
                    first_restaurant["latitude"],
                    first_restaurant["longitude"]
                ],
                zoom_start=12
            )

            for restaurant in map_results:
                popup_text = (
                    f"<b>{restaurant.get('name', 'Restaurant')}</b><br>"
                    f"City: {restaurant.get('city', city)}<br>"
                    f"Cuisine: {restaurant.get('cuisine', 'Not specified')}"
                )

                folium.Marker(
                    location=[
                        restaurant["latitude"],
                        restaurant["longitude"]
                    ],
                    popup=folium.Popup(
                        popup_text,
                        max_width=250
                    ),
                    tooltip=restaurant.get(
                        "name", "Restaurant"
                    ),
                    icon=folium.Icon(
                        color="red",
                        icon="cutlery",
                        prefix="fa"
                    )
                ).add_to(restaurant_map)

            st_folium(
                restaurant_map,
                width=None,
                height=500,
                key="restaurant_search_map"
            )

            st.caption(
                f"{len(map_results)} restaurants have mapped coordinates. "
                "Other results are listed below."
            )

        else:
            st.info(
                "Restaurant records were found, but coordinates "
                "are not available yet for displaying map markers."
            )

        st.subheader("🍴 Restaurant Results")

        for index, restaurant in enumerate(results, start=1):

            with st.container(border=True):

                st.markdown(
                    f"### {index}. {restaurant.get('name', 'Unnamed Restaurant')}"
                )

                col1, col2 = st.columns(2)

                with col1:
                    st.write(
                        f"**City:** {restaurant.get('city', city)}"
                    )
                    st.write(
                        f"**Cuisine:** "
                        f"{restaurant.get('cuisine', 'Not specified')}"
                    )
                    st.write(
                        f"**Address:** "
                        f"{restaurant.get('address') or 'Not available'}"
                    )

                with col2:
                    rating = restaurant.get("rating")

                    st.write(
                        f"**Rating:** "
                        f"{rating}/5" if rating is not None
                        else "**Rating:** Not available"
                    )

                    st.write(
                        f"**Data Source:** "
                        f"{restaurant.get('source', 'Unknown')}"
                    )

                    st.write(
                        f"**Relevance Score:** "
                        f"{restaurant.get('relevance_score', 0)}/100"
                    )

                if restaurant.get("verification_status"):
                    st.caption(
                        "Verification: "
                        + restaurant["verification_status"]
                    )

    else:
        st.warning(
            "No matching restaurants were found. "
            "Try another city or cuisine."
        )

else:
    st.info(
        "Select a city and cuisine, then click Find Restaurants."
    )
