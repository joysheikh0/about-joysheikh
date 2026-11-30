
/* =========================================
   PROJECTS PAGE
   Search, Category Filter and Project Cards
========================================= */

document.addEventListener("DOMContentLoaded", async () => {

    /*
       Add real projects to this array later.

       Required properties:
       title
       description
       image
       category
       technologies
       detailsUrl

       Optional properties:
       demoUrl
       githubUrl
    */

    let projects;
    try {
        const response = await fetch('/api/content/projects');
        if (!response.ok) throw new Error('Content unavailable');
        projects = await response.json();
    } catch (error) {
        const empty = document.getElementById('projectsEmpty');
        if (empty) { empty.hidden = false; empty.querySelector('h3').textContent = 'Content temporarily unavailable'; }
        return;
    }


    // ELEMENTS

    const projectsGrid = document.getElementById("projectsGrid");
    const projectsEmpty = document.getElementById("projectsEmpty");
    const projectsSearch = document.getElementById("projectsSearch");
    const projectsFilters = document.getElementById("projectsFilters");
    const projectsCount = document.getElementById("projectsCount");


    // CHECK ELEMENTS

    if (
        !projectsGrid ||
        !projectsEmpty ||
        !projectsSearch ||
        !projectsFilters ||
        !projectsCount
    ) {
        return;
    }


    let activeCategory = "all";


    // =====================================
    // CREATE TECHNOLOGY TAGS
    // =====================================

    function createTechnologyTags(technologies) {

        const container = document.createElement("div");

        container.className = "project-tech-list";

        technologies.forEach(technology => {

            const tag = document.createElement("span");

            tag.className = "project-tech-tag";

            tag.textContent = technology;

            container.appendChild(tag);

        });

        return container;

    }


    // =====================================
    // CREATE ACTION LINK
    // =====================================

    function createLink(url, text, iconClass, secondary = false) {

        if (!url) {
            return null;
        }

        const link = document.createElement("a");

        link.className = secondary
            ? "project-link project-link-secondary"
            : "project-link";

        link.href = url;

        link.textContent = text + " ";

        const icon = document.createElement("i");

        icon.className = iconClass;

        icon.setAttribute("aria-hidden", "true");

        link.appendChild(icon);

        link.target = "_blank";

        link.rel = "noopener noreferrer";

        return link;

    }


    // =====================================
    // RENDER PROJECTS
    // =====================================

    function renderProjects() {

        const searchTerm = projectsSearch.value
            .trim()
            .toLowerCase();


        // FILTER

        const filteredProjects = projects.filter(project => {

            const matchesCategory =
                activeCategory === "all" ||
                project.category === activeCategory;


            const searchableText = [
                project.title,
                project.description,
                project.category,
                ...(project.technologies || [])
            ]
                .join(" ")
                .toLowerCase();


            const matchesSearch =
                searchableText.includes(searchTerm);


            return matchesCategory && matchesSearch;

        });


        // CLEAR GRID

        projectsGrid.replaceChildren();


        // COUNT

        projectsCount.textContent =
            `${filteredProjects.length} Projects`;


        // EMPTY STATE

        projectsEmpty.hidden =
            filteredProjects.length > 0;


        if (filteredProjects.length === 0) {

            const isSearching = searchTerm.length > 0;

            projectsEmpty.querySelector("h3").textContent =
                isSearching
                    ? "No Projects Found"
                    : "No Projects Yet";


            projectsEmpty.querySelector("p").textContent =
                isSearching
                    ? "Try another search term or category."
                    : "My projects and creations will be showcased here soon.";

            return;

        }


        // CREATE CARDS

        filteredProjects.forEach(project => {

            const article = document.createElement("article");

            article.className = "project-card";


            // IMAGE LINK

            const imageLink = document.createElement("a");

            imageLink.className = "project-card-image-link";

            imageLink.href = project.detailsUrl;

            imageLink.setAttribute(
                "aria-label",
                `View ${project.title}`
            );


            // IMAGE

            const image = document.createElement("img");

            image.className = "project-card-image";

            image.src = project.image;

            image.alt = project.title;

            image.loading = "lazy";


            // BODY

            const body = document.createElement("div");

            body.className = "project-card-body";


            // CATEGORY

            const category = document.createElement("span");

            category.className = "project-card-category";

            category.textContent = project.category;


            // TITLE

            const title = document.createElement("h3");

            title.textContent = project.title;


            // DESCRIPTION

            const description = document.createElement("p");

            description.className = "project-card-description";

            description.textContent = project.description;


            // TECHNOLOGIES

            const technologies = createTechnologyTags(
                project.technologies || []
            );


            // ACTIONS

            const actions = document.createElement("div");

            actions.className = "project-card-actions";


            // DETAILS

            const detailsLink = createLink(
                project.detailsUrl,
                "View Details",
                "fa-solid fa-arrow-right"
            );


            // LIVE DEMO

            const demoLink = createLink(
                project.demoUrl,
                "Live Demo",
                "fa-solid fa-arrow-up-right-from-square",
                true
            );


            // GITHUB

            const githubLink = createLink(
                project.githubUrl,
                "GitHub",
                "fa-brands fa-github",
                true
            );


            // ASSEMBLE ACTIONS

            if (detailsLink) {
                actions.appendChild(detailsLink);
            }

            if (demoLink) {
                actions.appendChild(demoLink);
            }

            if (githubLink) {
                actions.appendChild(githubLink);
            }


            // ASSEMBLE BODY

            body.append(
                category,
                title,
                description,
                technologies,
                actions
            );


            // ASSEMBLE CARD

            imageLink.appendChild(image);

            article.append(
                imageLink,
                body
            );


            // ADD TO GRID

            projectsGrid.appendChild(article);

        });

    }


    // =====================================
    // SEARCH
    // =====================================

    projectsSearch.addEventListener(
        "input",
        renderProjects
    );


    // =====================================
    // CATEGORY FILTER
    // =====================================

    projectsFilters
        .querySelectorAll("button")
        .forEach(button => {

            button.addEventListener("click", () => {

                activeCategory = button.dataset.category;


                // UPDATE BUTTON STATES

                projectsFilters
                    .querySelectorAll("button")
                    .forEach(item => {

                        const isActive = item === button;

                        item.classList.toggle(
                            "active",
                            isActive
                        );

                        item.setAttribute(
                            "aria-pressed",
                            String(isActive)
                        );

                    });


                // RENDER

                renderProjects();

            });

        });


    // =====================================
    // INITIAL RENDER
    // =====================================

    renderProjects();

});
