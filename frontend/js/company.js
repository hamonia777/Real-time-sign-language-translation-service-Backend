(() => {
    "use strict";

    document.querySelectorAll("[data-current-year]").forEach((element) => {
        element.textContent = new Date().getFullYear();
    });

    // Keep the published service URL in HTML; local previews use the local app.
    const localHosts = new Set(["localhost", "127.0.0.1", "[::1]"]);
    if (localHosts.has(window.location.hostname)) {
        document.querySelectorAll("[data-signlab-link]").forEach((link) => {
            link.href = "./home.html";
        });
    }
})();
