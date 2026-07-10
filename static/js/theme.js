/**
 * theme.js — Dark / Light mode toggle (shared by all pages)
 */
(function () {
  const STORAGE_KEY = "udbhavaTheme";
  const html = document.documentElement;

  function getPreference() {
    return localStorage.getItem(STORAGE_KEY) ||
      (window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
  }

  function applyTheme(theme) {
    html.setAttribute("data-bs-theme", theme);
    localStorage.setItem(STORAGE_KEY, theme);
    // Update all toggle buttons
    document.querySelectorAll(".theme-toggle").forEach(btn => {
      const icon = btn.querySelector("i");
      if (!icon) return;
      icon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-fill";
      btn.title = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
    });
  }

  // Apply immediately (before render)
  applyTheme(getPreference());

  // Wire up toggle buttons after DOM is ready
  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(getPreference()); // re-apply to catch any SSR mismatch
    document.querySelectorAll(".theme-toggle").forEach(btn => {
      btn.addEventListener("click", function () {
        const current = html.getAttribute("data-bs-theme");
        applyTheme(current === "dark" ? "light" : "dark");
      });
    });
  });
})();
