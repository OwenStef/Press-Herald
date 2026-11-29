/* The Deep Dive: small progressive enhancements. Every page reads fine without this file. */
(function () {
  "use strict";

  // Preview build: one page, views routed on #slug, anchors inside a view as #slug--id.
  if (window.DEEP_DIVE_PREVIEW) {
    var views = Array.prototype.slice.call(document.querySelectorAll("[data-view]"));
    var names = views.map(function (v) { return v.getAttribute("data-view"); });
    var route = function () {
      var hash = decodeURIComponent((location.hash || "").slice(1));
      var view = hash.split("--")[0];
      if (names.indexOf(view) < 0) view = "home";
      views.forEach(function (v) { v.hidden = v.getAttribute("data-view") !== view; });
      var target = hash.indexOf("--") > 0 ? document.getElementById(hash) : null;
      if (target) target.scrollIntoView();
      else window.scrollTo(0, 0);
      var title = document.querySelector('[data-view="' + view + '"] h1');
      document.title = view === "home" || !title ? "The Deep Dive" : title.textContent + " | The Deep Dive";
    };
    window.addEventListener("hashchange", route);
    route();
  }

  // Chart tooltips: any [data-tip] mark inside a .chart-box.
  var tip = null;
  var showTip = function (el) {
    var box = el.closest(".chart-box");
    if (!box) return;
    if (!tip) { tip = document.createElement("div"); tip.className = "viz-tip"; tip.setAttribute("role", "status"); }
    box.appendChild(tip);
    tip.textContent = el.getAttribute("data-tip");
    var r = el.getBoundingClientRect(), b = box.getBoundingClientRect();
    var x = r.left + r.width / 2 - b.left;
    tip.style.left = Math.max(70, Math.min(b.width - 70, x)) + "px";
    tip.style.top = (r.top + r.height / 2 - b.top) + "px";
    tip.hidden = false;
  };
  var hideTip = function () { if (tip) tip.hidden = true; };
  document.addEventListener("pointerover", function (e) {
    var el = e.target.closest && e.target.closest("[data-tip]");
    if (el) showTip(el); else if (!(e.target.closest && e.target.closest(".viz-tip"))) hideTip();
  });
  document.addEventListener("focusin", function (e) {
    var el = e.target.closest && e.target.closest("[data-tip]");
    if (el) showTip(el); else hideTip();
  });

  // Long Reads filters by section.
  document.querySelectorAll(".filters").forEach(function (group) {
    group.addEventListener("click", function (e) {
      var chip = e.target.closest(".chip");
      if (!chip) return;
      var want = chip.getAttribute("data-filter");
      group.querySelectorAll(".chip").forEach(function (c) { c.setAttribute("aria-pressed", String(c === chip)); });
      var archive = group.closest(".archive");
      archive.querySelectorAll(".entry").forEach(function (en) {
        en.hidden = !!want && en.getAttribute("data-section") !== want;
      });
      archive.querySelectorAll(".month").forEach(function (m) {
        m.hidden = !m.querySelector(".entry:not([hidden])");
      });
    });
  });

  // On a phone the navigation row scrolls inside itself: bring the current item into view, without animation.
  document.querySelectorAll(".sitenav").forEach(function (nav) {
    var cur = nav.querySelector('[aria-current="page"]');
    if (!cur || nav.scrollWidth <= nav.clientWidth) return;
    nav.scrollLeft = Math.max(0, cur.offsetLeft - (nav.clientWidth - cur.offsetWidth) / 2);
    try { cur.scrollIntoView({ inline: "center", block: "nearest", behavior: "auto" }); } catch (e) { /* older browsers */ }
  });

  // Highlight the current section in the contents rail.
  if ("IntersectionObserver" in window) {
    document.querySelectorAll(".toc-rail").forEach(function (rail) {
      var links = Array.prototype.slice.call(rail.querySelectorAll("a"));
      var byId = {};
      links.forEach(function (a) { byId[decodeURIComponent(a.getAttribute("href").slice(1))] = a; });
      var obs = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting && byId[en.target.id]) {
            links.forEach(function (a) { a.classList.remove("active"); });
            byId[en.target.id].classList.add("active");
          }
        });
      }, { rootMargin: "0px 0px -70% 0px" });
      Object.keys(byId).forEach(function (id) { var h = document.getElementById(id); if (h) obs.observe(h); });
    });
  }
})();
