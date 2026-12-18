
document.addEventListener("DOMContentLoaded", function () {

    const citySelect = document.getElementById("citySearch");
    const searchInput = document.getElementById("restaurantSearch");
    const searchButton = document.getElementById("searchButton");

    // RESTAURANT SEARCH
    function searchRestaurants(query = "") {

        const city = citySelect
            ? citySelect.value
            : "Islamabad";

        const url = new URL("/discover", window.location.origin);

        url.searchParams.set("city", city);
        url.searchParams.set("q", query.trim());

        window.location.href = url.toString();
    }

    if (searchButton) {
        searchButton.addEventListener("click", function () {
            searchRestaurants(
                searchInput ? searchInput.value : ""
            );
        });
    }

    if (searchInput) {
        searchInput.addEventListener("keydown", function (event) {
            if (event.key === "Enter") {
                searchRestaurants(searchInput.value);
            }
        });
    }

    // QUICK SEARCH AND CUISINE BUTTONS
    document.querySelectorAll(
        ".quick-search, .cuisine-item"
    ).forEach(button => {

        button.addEventListener("click", function () {

            const query =
                this.dataset.query || this.textContent.trim();

            searchRestaurants(query);

        });

    });

    // EXPLORE MAP
    const mapButton = document.getElementById("mapButton");

    if (mapButton) {
        mapButton.addEventListener("click", function () {

            const city = citySelect
                ? citySelect.value
                : "Islamabad";

            window.location.href =
                "/explore-map?city=" + encodeURIComponent(city);

        });
    }

    // AI FOOD ASSISTANT
    const aiButton = document.getElementById("aiButton");

    if (aiButton) {
        aiButton.addEventListener("click", function () {
            window.location.href = "/assistant";
        });
    }

    // NAVIGATION LINKS
    document.querySelectorAll(".nav-links a").forEach(link => {

        if (link.textContent.trim() === "Explore Map") {
            link.href = "/explore-map";
        }

        if (link.textContent.trim() === "AI Picks") {
            link.href = "/assistant";
        }

    });

    // FIND RESTAURANTS BUTTON
    const findButton = document.querySelector(".nav-button");

    if (findButton) {
        findButton.href = "#discover";
    }

});
