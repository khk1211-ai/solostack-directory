/* SoloStack Directory — progressive enhancement only.
   Everything here is optional: pages work with JavaScript disabled. */
(function () {
  "use strict";

  /* ---------- Theme ---------- */
  var root = document.documentElement;
  var stored = null;
  try { stored = localStorage.getItem("solostack-theme"); } catch (e) { stored = null; }
  if (stored === "dark" || stored === "light") {
    root.setAttribute("data-theme", stored);
  }
  var toggle = document.querySelector("[data-theme-toggle]");
  if (toggle) {
    var paint = function () {
      var isDark = root.getAttribute("data-theme") === "dark" ||
        (!root.getAttribute("data-theme") && window.matchMedia("(prefers-color-scheme: dark)").matches);
      toggle.textContent = isDark ? "☀" : "☾";
      toggle.setAttribute("aria-label", isDark ? "Switch to light theme" : "Switch to dark theme");
      toggle.setAttribute("title", isDark ? "Switch to light theme" : "Switch to dark theme");
    };
    paint();
    toggle.addEventListener("click", function () {
      var isDark = root.getAttribute("data-theme") === "dark" ||
        (!root.getAttribute("data-theme") && window.matchMedia("(prefers-color-scheme: dark)").matches);
      var next = isDark ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("solostack-theme", next); } catch (e) {}
      paint();
    });
  }

  /* ---------- Search + category filter ---------- */
  var input = document.querySelector("[data-search]");
  var cards = Array.prototype.slice.call(document.querySelectorAll("[data-tool-card]"));
  var chips = Array.prototype.slice.call(document.querySelectorAll("[data-filter]"));
  var countEl = document.querySelector("[data-count]");
  var emptyEl = document.querySelector("[data-empty]");
  var featuredEl = document.querySelector("#featured");
  var activeCat = "all";

  function normalize(value) {
    return (value || "").toLowerCase().trim();
  }

  function apply() {
    var q = normalize(input ? input.value : "");
    var shown = 0;
    cards.forEach(function (card) {
      var haystack = normalize(card.getAttribute("data-search-text") || card.textContent);
      var cat = card.getAttribute("data-category") || "";
      var matchText = !q || haystack.indexOf(q) !== -1;
      var matchCat = activeCat === "all" || cat === activeCat;
      var visible = matchText && matchCat;
      card.classList.toggle("hidden", !visible);
      if (visible) shown += 1;
    });
    if (countEl) {
      var base = countEl.getAttribute("data-total") || String(cards.length);
      countEl.textContent = q || activeCat !== "all"
        ? shown + " of " + base + " tools"
        : base + " tools";
    }
    if (emptyEl) emptyEl.classList.toggle("hidden", shown !== 0);
    if (featuredEl) featuredEl.classList.toggle("hidden", Boolean(q) || activeCat !== "all");
  }

  if (input) {
    input.addEventListener("input", apply);
    input.addEventListener("keydown", function (event) {
      if (event.key === "Escape") { input.value = ""; apply(); }
    });
    document.addEventListener("keydown", function (event) {
      var tag = (event.target && event.target.tagName) || "";
      if (event.key === "/" && tag !== "INPUT" && tag !== "TEXTAREA") {
        event.preventDefault();
        input.focus();
      }
    });
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      activeCat = chip.getAttribute("data-filter") || "all";
      chips.forEach(function (other) {
        other.setAttribute("aria-pressed", other === chip ? "true" : "false");
      });
      apply();
    });
  });

  if (cards.length) apply();

  /* ---------- Sticky header shadow on scroll ---------- */
  var header = document.querySelector(".site-header");
  if (header) {
    var onScroll = function () {
      header.classList.toggle("is-scrolled", window.scrollY > 4);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }
})();
