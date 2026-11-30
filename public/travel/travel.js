
/* =========================================
   TRAVEL & GALLERY PAGE
   Search, Category Filter and Gallery
========================================= */

document.addEventListener("DOMContentLoaded", async () => {

    /*
       Add your real travel memories here later.

       Required properties:

       id
       title
       location
       description
       image
       category
       date
       url
    */

    let travelMemories;
    try {
        const response = await fetch('/api/content/travel');
        if (!response.ok) throw new Error('Content unavailable');
        travelMemories = await response.json();
    } catch (error) {
        const empty = document.getElementById('travelEmpty');
        if (empty) { empty.hidden = false; empty.querySelector('h3').textContent = 'Content temporarily unavailable'; }
        return;
    }

    const travelGrid = document.getElementById("travelGrid");
    const travelEmpty = document.getElementById("travelEmpty");
    const travelSearch = document.getElementById("travelSearch");
    const travelFilters = document.getElementById("travelFilters");
    const travelCount = document.getElementById("travelCount");

    if (
        !travelGrid ||
        !travelEmpty ||
        !travelSearch ||
        !travelFilters ||
        !travelCount
    ) {
        return;
    }

    let activeCategory = "all";


    // =====================================
    // RENDER TRAVEL MEMORIES
    // =====================================

    function renderTravelMemories() {

        const searchTerm = travelSearch.value
            .trim()
            .toLowerCase();

        const filteredMemories = travelMemories.filter(memory => {

            const matchesCategory =
                activeCategory === "all" ||
                memory.category === activeCategory;

            const searchableText = [
                memory.title,
                memory.location,
                memory.description
            ].join(" ").toLowerCase();

            const matchesSearch =
                searchableText.includes(searchTerm);

            return matchesCategory && matchesSearch;

        });


        // Clear Previous Cards

        travelGrid.replaceChildren();

        travelCount.textContent =
            `${filteredMemories.length} Memories`;


        // Empty State

        travelEmpty.hidden = filteredMemories.length > 0;

        if (filteredMemories.length === 0) {

            const isSearching = searchTerm.length > 0;

            travelEmpty.querySelector("h3").textContent =
                isSearching
                    ? "No Memories Found"
                    : "No Travel Memories Yet";

            travelEmpty.querySelector("p").textContent =
                isSearching
                    ? "Try another search term or category."
                    : "My travel stories and photographs will be shared here soon. Stay tuned!";

            return;

        }


        // Create Cards

        filteredMemories.forEach(memory => {

            const article = document.createElement("article");
            article.className = "travel-card";


            // Image Link

            const imageLink = document.createElement("a");

            imageLink.className = "travel-card-image-link";
            imageLink.href = memory.url;
            imageLink.setAttribute(
                "aria-label",
                `View ${memory.title}`
            );


            // Image

            const image = document.createElement("img");

            image.className = "travel-card-image";
            image.src = memory.image;
            image.alt = memory.title;
            image.loading = "lazy";


            // Card Body

            const body = document.createElement("div");
            body.className = "travel-card-body";


            // Location

            const location = document.createElement("span");

            location.className = "travel-card-location";

            const locationIcon = document.createElement("i");

            locationIcon.className = "fa-solid fa-location-dot";
            locationIcon.setAttribute("aria-hidden", "true");

            location.append(
                locationIcon,
                document.createTextNode(` ${memory.location}`)
            );


            // Title

            const title = document.createElement("h3");

            title.textContent = memory.title;


            // Description

            const description = document.createElement("p");

            description.className = "travel-card-description";
            description.textContent = memory.description;


            // Date

            const date = document.createElement("span");

            date.className = "travel-card-date";
            date.textContent = memory.date;


            // Details Link

            const link = document.createElement("a");

            link.className = "travel-card-link";
            link.href = memory.url;
            link.textContent = "Explore Memory ";


            const arrow = document.createElement("i");

            arrow.className = "fa-solid fa-arrow-right";
            arrow.setAttribute("aria-hidden", "true");

            link.appendChild(arrow);


            // Assemble Card

            imageLink.appendChild(image);

            body.append(
                location,
                title,
                description,
                date,
                link
            );

            article.append(
                imageLink,
                body
            );

            travelGrid.appendChild(article);

        });

    }


    // =====================================
    // SEARCH
    // =====================================

    travelSearch.addEventListener(
        "input",
        renderTravelMemories
    );


    // =====================================
    // CATEGORY FILTER
    // =====================================

    travelFilters.querySelectorAll("button").forEach(button => {

        button.addEventListener("click", () => {

            activeCategory = button.dataset.category;

            travelFilters.querySelectorAll("button").forEach(item => {

                const isActive = item === button;

                item.classList.toggle("active", isActive);

                item.setAttribute(
                    "aria-pressed",
                    String(isActive)
                );

            });

            renderTravelMemories();

        });

    });


    // =====================================
    // INITIAL RENDER
    // =====================================

    renderTravelMemories();

});
