
/* =========================================
   INNER PAGES - JAVASCRIPT
   Hamburger Navigation
========================================= */

document.addEventListener("DOMContentLoaded", () => {

    const menuToggle = document.getElementById("innerMenuToggle");
    const navigation = document.getElementById("innerNavigation");

    // Stop if required elements are unavailable
    if (!menuToggle || !navigation) {
        return;
    }

    // Open / Close Menu
    function toggleMenu(forceClose = false) {

        const isOpen = menuToggle.getAttribute("aria-expanded") === "true";

        const shouldOpen = forceClose ? false : !isOpen;

        menuToggle.setAttribute("aria-expanded", String(shouldOpen));

        navigation.classList.toggle("is-visible", shouldOpen);
    }

    // Hamburger Button Click
    menuToggle.addEventListener("click", () => {
        toggleMenu();
    });

    // Close Menu When Navigation Link Is Selected
    navigation.querySelectorAll("a").forEach(link => {

        link.addEventListener("click", () => {
            toggleMenu(true);
        });

    });

    // Close Menu When Clicking Outside
    document.addEventListener("click", event => {

        const clickedInsideMenu = navigation.contains(event.target);
        const clickedToggle = menuToggle.contains(event.target);

        if (!clickedInsideMenu && !clickedToggle) {
            toggleMenu(true);
        }

    });

    // Close Menu With Escape Key
    document.addEventListener("keydown", event => {

        if (event.key === "Escape") {
            toggleMenu(true);
        }

    });

});
