/* =========================================
   HOME PAGE HAMBURGER NAVIGATION
   Same behavior as Inner Pages
========================================= */

document.addEventListener("DOMContentLoaded", () => {

    const menuToggle = document.getElementById(
        "innerMenuToggle"
    );

    const navigation = document.getElementById(
        "innerNavigation"
    );


    // Check required elements

    if (!menuToggle || !navigation) {
        return;
    }


    // Open / Close Menu

    function toggleMenu(forceClose = false) {

        const isOpen =
            menuToggle.getAttribute("aria-expanded") === "true";

        const shouldOpen = forceClose
            ? false
            : !isOpen;


        menuToggle.setAttribute(
            "aria-expanded",
            String(shouldOpen)
        );


        navigation.classList.toggle(
            "is-visible",
            shouldOpen
        );


        navigation.setAttribute(
            "aria-hidden",
            String(!shouldOpen)
        );


        menuToggle.setAttribute(
            "aria-label",
            shouldOpen
                ? "Close navigation menu"
                : "Open navigation menu"
        );


        // Control Home Page Header Navigation

        const header = document.querySelector(".header");

        if (header) {
            header.classList.toggle("menu-open", shouldOpen);
        }

    }


    // Hamburger Button Click

    menuToggle.addEventListener("click", () => {
        toggleMenu();
    });


    // Close After Clicking Navigation Link

    navigation.querySelectorAll("a").forEach(link => {

        link.addEventListener("click", () => {
            toggleMenu(true);
        });

    });


    // Close When Clicking Outside

    document.addEventListener("click", event => {

        const clickedInsideNavigation =
            navigation.contains(event.target);

        const clickedToggle =
            menuToggle.contains(event.target);


        if (
            !clickedInsideNavigation &&
            !clickedToggle
        ) {
            toggleMenu(true);
        }

    });


    // Close With Escape

    document.addEventListener("keydown", event => {

        if (event.key === "Escape") {

            toggleMenu(true);

        }

    });

});