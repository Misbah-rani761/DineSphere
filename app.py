
import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium

from utils.live_places import search_osm_places

st.set_page_config(
    page_title="DineSphere | Restaurant Discovery",
    page_icon="🍃",
    layout="wide"
)

# ---------------- DESIGN ----------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700&display=swap');

.stApp {
    background: #F8F7F0;
    color: #183F2D;
    font-family: 'DM Sans', sans-serif;
}
.block-container {
    max-width: 1250px;
    padding-top: 1.5rem;
}
[data-testid="stHeader"] {
    background: transparent;
}
#MainMenu, footer {
    visibility: hidden;
}
.logo {
    font-size: 29px;
    font-weight: 800;
    color: #183F2D;
}
.hero {
    background: #183F2D;
    color: white;
    padding: 38px;
    border-radius: 22px;
    margin: 20px 0;
}
.hero h1 {
    color: white;
    font-family: 'Playfair Display', serif;
    font-size: 46px;
}
.hero p {
    color: #E2E9DF;
    font-size: 16px;
}
.section-title {
    font-family: 'Playfair Display', serif;
    font-size: 31px;
    color: #183F2D;
}
.small-label {
    color: #B28A4D;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2px;
}
div.stButton > button {
    background: #183F2D;
    color: white;
    border-radius: 25px;
    border: none;
    font-weight: 700;
    min-height: 42px;
}
div.stButton > button:hover {
    background: #C49A58;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ---------------- SESSION STATE ----------------
if "results" not in st.session_state:
    st.session_state.results = pd.DataFrame()

if "searched" not in st.session_state:
    st.session_state.searched = False

if "search_city" not in st.session_state:
    st.session_state.search_city = "Islamabad"

if "search_term" not in st.session_state:
    st.session_state.search_term = ""

# ---------------- HEADER ----------------
st.markdown(
    '<div class="logo">🍃 DineSphere<span style="color:#C49A58">.</span></div>',
    unsafe_allow_html=True
)

st.caption("DISCOVER · EXPLORE · SAVOUR")
st.markdown("---")

# ---------------- HERO ----------------
st.markdown("""
<div class="hero">
    <div style="color:#D5B579;font-weight:700;letter-spacing:3px;">
        YOUR FOOD DISCOVERY COMPANION
    </div>
    <h1>Find your next favourite flavour.</h1>
    <p>
        Discover restaurants, explore cuisines and find places
        across Pakistan with an interactive map.
    </p>
</div>
""", unsafe_allow_html=True)

# ---------------- SEARCH ----------------
st.markdown('<div class="small-label">RESTAURANT DISCOVERY</div>',
            unsafe_allow_html=True)
st.markdown('<div class="section-title">Where would you like to eat?</div>',
            unsafe_allow_html=True)

col1, col2 = st.columns([1, 2])

with col1:
    city = st.selectbox(
        "Choose your city",
        ["Islamabad", "Rawalpindi", "Lahore", "Karachi",
         "Peshawar", "Quetta", "Multan", "Faisalabad"]
    )

with col2:
    restaurant_name = st.text_input(
        "Search restaurant or food place",
        placeholder="e.g. Monal, Tandoori, Pakistani restaurant..."
    )

col_search, col_all = st.columns([1, 1])

with col_search:
    search_clicked = st.button(
        "🔎 Search Restaurants",
        use_container_width=True
    )

with col_all:
    all_clicked = st.button(
        "Explore All Restaurants",
        use_container_width=True
    )

if search_clicked or all_clicked:
    st.session_state.search_city = city
    st.session_state.search_term = "" if all_clicked else restaurant_name
    st.session_state.searched = True

    with st.spinner(f"Searching restaurants in {city}..."):
        st.session_state.results = search_osm_places(
            st.session_state.search_term,
            city
        )

# ---------------- RESULTS ----------------
if st.session_state.searched:

    results = st.session_state.results
    result_city = st.session_state.search_city

    st.markdown("---")
    st.markdown(
        f'<div class="section-title">Restaurants in {result_city}</div>',
        unsafe_allow_html=True
    )

    if results.empty:
        st.warning(
            "No mapped restaurants were returned. Try another name "
            "or search all restaurants in this city."
        )
    else:
        st.success(f"{len(results)} mapped places found.")

        # MAP
        st.subheader("📍 Restaurant Locations")

        centres = {
            "Islamabad": [33.6844, 73.0479],
            "Rawalpindi": [33.5651, 73.0169],
            "Lahore": [31.5204, 74.3587],
            "Karachi": [24.8607, 67.0011],
            "Peshawar": [34.0151, 71.5249],
            "Quetta": [30.1798, 66.9750],
            "Multan": [30.1575, 71.5249],
            "Faisalabad": [31.4504, 73.1350]
        }

        restaurant_map = folium.Map(
            location=centres[result_city],
            zoom_start=12,
            tiles="OpenStreetMap"
        )

        for _, place in results.iterrows():
            popup_html = f"""
            <div style="width:220px">
                <b>{place['name']}</b><br>
                Cuisine: {place['cuisine']}<br>
                Source: OpenStreetMap
            </div>
            """

            folium.Marker(
                location=[
                    place["latitude"],
                    place["longitude"]
                ],
                tooltip=str(place["name"]),
                popup=folium.Popup(popup_html, max_width=280),
                icon=folium.Icon(
                    color="green",
                    icon="cutlery",
                    prefix="fa"
                )
            ).add_to(restaurant_map)

        st_folium(
            restaurant_map,
            height=530,
            use_container_width=True,
            key="restaurant_search_map"
        )

        # RESTAURANT CARDS
        st.markdown("---")
        st.markdown(
            '<div class="section-title">Matching Restaurants</div>',
            unsafe_allow_html=True
        )

        for _, place in results.iterrows():
            with st.container(border=True):
                left, right = st.columns([4, 1])

                with left:
                    st.subheader(str(place["name"]))
                    st.caption(f"🍽️ Cuisine: {place['cuisine']}")
                    st.write(f"📍 {place['address']}")
                    st.caption(
                        f"Data source: {place['source']} · "
                        f"OSM ID: {place['osm_id']}"
                    )

                    if place["phone"] != "Not available":
                        st.write(f"☎️ {place['phone']}")

                    if place["website"] != "Not available":
                        st.markdown(
                            f"[Restaurant website]({place['website']})"
                        )

                with right:
                    if st.button(
                        "View on Map",
                        key=f"view_{place['osm_id']}"
                    ):
                        st.session_state.selected_place = place["osm_id"]
                        st.info(
                            "Find this restaurant's marker on the map above."
                        )

        st.caption(
            "Locations are sourced from OpenStreetMap. "
            "Restaurant details may be incomplete or outdated."
        )

# ---------------- FOOTER ----------------
st.markdown("---")
st.markdown(
    "<center>🍃 <b>DineSphere</b> · Discover. Explore. Savour.</center>",
    unsafe_allow_html=True
)
