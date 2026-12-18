
import streamlit as st
import folium
from streamlit_folium import st_folium

from database import get_all_restaurants
from utils.api_services import search_openstreetmap_restaurants


st.set_page_config(
    page_title="Explore Map | DineSphere",
    page_icon="🗺️",
    layout="wide"
)

# Preserve search results between Streamlit reruns
if "map_restaurants" not in st.session_state:
    st.session_state.map_restaurants = []

if "map_searched" not in st.session_state:
    st.session_state.map_searched = False


st.title("🗺️ Explore Restaurant Map")

st.write("Discover restaurant locations across Pakistan.")

st.divider()

# Search section
with st.form("restaurant_map_search"):

    city = st.text_input(
        "Enter city",
        placeholder="Islamabad, Lahore, Karachi"
    )

    search_button = st.form_submit_button(
        "Find Restaurants on Map",
        type="primary"
    )

if search_button:

    if not city.strip():
        st.warning("Please enter a city.")

    else:
        with st.spinner("Searching restaurant locations..."):

            results = search_openstreetmap_restaurants(
                city.strip()
            )

        st.session_state.map_restaurants = results
        st.session_state.map_searched = True

        st.session_state.map_city = city.strip()


# Display live search results
if st.session_state.map_searched:

    restaurants = st.session_state.map_restaurants

    if restaurants:

        st.success(
            f"Found {len(restaurants)} matching map records."
        )

        first = restaurants[0]

        restaurant_map = folium.Map(
            location=[
                first["latitude"],
                first["longitude"]
            ],
            zoom_start=12
        )

        for restaurant in restaurants:

            folium.Marker(
                location=[
                    restaurant["latitude"],
                    restaurant["longitude"]
                ],
                popup=restaurant["name"],
                tooltip=restaurant["name"],
                icon=folium.Icon(color="red")
            ).add_to(restaurant_map)

        st_folium(
            restaurant_map,
            width=None,
            height=550,
            key="live_restaurant_map",
            use_container_width=True
        )

        st.subheader("Restaurant Results")

        for restaurant in restaurants:

            with st.container(border=True):

                st.write("**Name:**", restaurant["name"])
                st.write("**Address:**", restaurant["address"])
                st.caption("Source: OpenStreetMap")

    else:
        st.warning(
            "No matching restaurant records found. "
            "Try another city."
        )


# Saved restaurant locations
st.divider()

st.subheader("Saved Restaurant Locations")

saved_restaurants = get_all_restaurants()

valid_locations = [
    item for item in saved_restaurants
    if item[7] is not None and item[8] is not None
]

if valid_locations:

    saved_map = folium.Map(
        location=[
            valid_locations[0][7],
            valid_locations[0][8]
        ],
        zoom_start=10
    )

    for item in valid_locations:

        folium.Marker(
            location=[item[7], item[8]],
            popup=item[1],
            tooltip=item[1]
        ).add_to(saved_map)

    st_folium(
        saved_map,
        width=None,
        height=450,
        key="saved_restaurant_map",
        use_container_width=True
    )

else:
    st.info(
        "No saved restaurant coordinates available yet. "
        "Live search results are displayed separately above."
    )
