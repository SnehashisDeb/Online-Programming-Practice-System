(function () {
    const STORAGE_KEY = "opps-theme";

    function applyTheme(theme) {
        document.documentElement.setAttribute("data-bs-theme", theme);
        localStorage.setItem(STORAGE_KEY, theme);

        const icon = document.getElementById("themeToggleIcon");
        const label = document.getElementById("themeToggleLabel");
        if (icon) {
            icon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
        }
        if (label) {
            label.textContent = theme === "dark" ? "Light" : "Dark";
        }

        if (window.monaco && window.oppsEditor) {
            window.monaco.editor.setTheme(theme === "dark" ? "vs-dark" : "vs");
        }
        window.dispatchEvent(new CustomEvent("opps-theme-changed", { detail: { theme } }));
    }

    const saved = localStorage.getItem(STORAGE_KEY) || "dark";
    applyTheme(saved);

    document.addEventListener("DOMContentLoaded", function () {
        applyTheme(localStorage.getItem(STORAGE_KEY) || "dark");
        const toggleBtn = document.getElementById("themeToggleBtn");
        if (toggleBtn) {
            toggleBtn.addEventListener("click", function () {
                const current = document.documentElement.getAttribute("data-bs-theme") || "dark";
                applyTheme(current === "dark" ? "light" : "dark");
            });
        }
    });

    window.showOppsToast = function (message, category = "info") {
        const container = document.getElementById("oppsToastContainer");
        if (!container) return;
        const bgMap = {
            success: "text-bg-success",
            danger: "text-bg-danger",
            warning: "text-bg-warning",
            info: "text-bg-primary",
        };

        const toastEl = document.createElement("div");
        toastEl.className = `toast align-items-center ${bgMap[category] || "text-bg-primary"} border-0`;
        toastEl.setAttribute("role", "alert");

        const wrapper = document.createElement("div");
        wrapper.className = "d-flex";

        const body = document.createElement("div");
        body.className = "toast-body";
        body.textContent = String(message ?? "");

        const closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "btn-close btn-close-white me-2 m-auto";
        closeBtn.setAttribute("data-bs-dismiss", "toast");
        closeBtn.setAttribute("aria-label", "Close");

        wrapper.appendChild(body);
        wrapper.appendChild(closeBtn);
        toastEl.appendChild(wrapper);
        container.appendChild(toastEl);

        const toast = new bootstrap.Toast(toastEl, { delay: 4000 });
        toast.show();
        toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
    };
})();
