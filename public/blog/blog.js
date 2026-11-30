
/* =========================================
   BLOG PAGE - JAVASCRIPT
========================================= */

document.addEventListener("DOMContentLoaded", async () => {

    /*
       Add real blog articles to this array later.

       Each article needs:
       id, title, description, image,
       category, date and url.
    */

    let blogPosts;
    try {
        const response = await fetch('/api/content/blog');
        if (!response.ok) throw new Error('Content unavailable');
        blogPosts = await response.json();
    } catch (error) {
        const empty = document.getElementById('blogEmpty');
        if (empty) { empty.hidden = false; empty.querySelector('h3').textContent = 'Content temporarily unavailable'; }
        return;
    }

    const blogGrid = document.getElementById("blogGrid");
    const blogEmpty = document.getElementById("blogEmpty");
    const blogSearch = document.getElementById("blogSearch");
    const blogCategories = document.getElementById("blogCategories");
    const blogCount = document.getElementById("blogCount");

    if (
        !blogGrid ||
        !blogEmpty ||
        !blogSearch ||
        !blogCategories ||
        !blogCount
    ) {
        return;
    }

    let activeCategory = "all";

    function renderBlogs() {

        const searchTerm = blogSearch.value
            .trim()
            .toLowerCase();

        const filteredPosts = blogPosts.filter(post => {

            const matchesCategory =
                activeCategory === "all" ||
                post.category === activeCategory;

            const searchableText =
                `${post.title} ${post.description}`.toLowerCase();

            const matchesSearch =
                searchableText.includes(searchTerm);

            return matchesCategory && matchesSearch;

        });

        blogGrid.innerHTML = "";

        blogCount.textContent =
            `${filteredPosts.length} Articles`;

        blogEmpty.hidden = filteredPosts.length > 0;

        if (filteredPosts.length === 0) {

            const isSearching = searchTerm.length > 0;

            blogEmpty.querySelector("h3").textContent =
                isSearching ? "No Articles Found" : "No Articles Yet";

            blogEmpty.querySelector("p").textContent =
                isSearching
                    ? "Try another search term or category."
                    : "New articles and stories will be published here. Stay tuned for updates!";

            return;

        }

        filteredPosts.forEach(post => {

            const article = document.createElement("article");

            article.className = "blog-card";

            const image = document.createElement("img");
            image.className = "blog-card-image";
            image.src = post.image;
            image.alt = post.title;
            image.loading = "lazy";

            const body = document.createElement("div");
            body.className = "blog-card-body";

            const category = document.createElement("span");
            category.className = "blog-card-category";
            category.textContent = post.category;

            const title = document.createElement("h3");
            title.textContent = post.title;

            const description = document.createElement("p");
            description.className = "blog-card-description";
            description.textContent = post.description;

            const date = document.createElement("span");
            date.className = "blog-card-date";
            date.textContent = post.date;

            const link = document.createElement("a");
            link.className = "blog-card-link";
            link.href = post.url;
            link.textContent = "Read More ";

            const arrow = document.createElement("i");
            arrow.className = "fa-solid fa-arrow-right";
            arrow.setAttribute("aria-hidden", "true");

            link.appendChild(arrow);

            body.append(
                category,
                title,
                description,
                date,
                link
            );

            article.append(image, body);

            blogGrid.appendChild(article);

        });

    }

    // Search

    blogSearch.addEventListener("input", renderBlogs);

    // Category Filter

    blogCategories.querySelectorAll("button").forEach(button => {

        button.addEventListener("click", () => {

            activeCategory = button.dataset.category;

            blogCategories.querySelectorAll("button").forEach(item => {

                const isActive = item === button;

                item.classList.toggle("active", isActive);

                item.setAttribute(
                    "aria-pressed",
                    String(isActive)
                );

            });

            renderBlogs();

        });

    });

    // Initial Render

    renderBlogs();

});
