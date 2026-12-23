// Workspace tabs on the home page; film pages, the "Your turn" list and the watched meter in the documentation.
(function () {
  var all = function (sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); };
  var calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

  var tabs = all(".tabs [role=tab]"), panels = all(".stage [role=tabpanel]");
  function show(i, focus) {
    tabs.forEach(function (t, n) { t.setAttribute("aria-selected", String(n === i)); t.tabIndex = n === i ? 0 : -1; });
    panels.forEach(function (p, n) { p.hidden = n !== i; });
    if (focus) tabs[i].focus();
  }
  tabs.forEach(function (t, i) {
    t.addEventListener("click", function () { show(i); });
    t.addEventListener("keydown", function (e) {
      var d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (d) { e.preventDefault(); show((i + d + tabs.length) % tabs.length, true); }
    });
  });
  if (tabs.length) show(0);

  var hero = document.querySelector(".hero video");
  if (hero && !calm) { hero.muted = true; var p = hero.play(); if (p) p.catch(function () {}); }

  var KEY = "fmu-watched", watched = [];
  try { watched = JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) {}
  if (!Array.isArray(watched)) watched = [];

  // Film page: steps follow the video, and a click on a step plays from there
  var video = document.querySelector(".player video");
  if (video) {
    var film = document.body.dataset.film, steps = all(".steps button");
    var mark = function () {
      var now = -1;
      steps.forEach(function (b, n) { if (video.currentTime + 0.05 >= +b.dataset.t) now = n; });
      steps.forEach(function (b, n) {
        if (n === now && !b.hasAttribute("aria-current")) {
          b.setAttribute("aria-current", "step");
          var box = b.closest(".steps");
          if (box.scrollHeight > box.clientHeight) box.scrollTo({ top: b.offsetTop - 60, behavior: calm ? "auto" : "smooth" });
        } else if (n !== now) b.removeAttribute("aria-current");
      });
      if (video.duration && video.currentTime > video.duration * 0.8 && watched.indexOf(film) < 0) {
        watched.push(film);
        try { localStorage.setItem(KEY, JSON.stringify(watched)); } catch (e) {}
      }
    };
    video.addEventListener("timeupdate", mark);
    steps.forEach(function (b) {
      b.addEventListener("click", function () { video.currentTime = +b.dataset.t + 0.05; video.play(); mark(); });
    });
  }

  all(".try").forEach(function (box) {
    var win = box.querySelector(".win");
    box.addEventListener("change", function () {
      var done = all("input", box).every(function (i) { return i.checked; });
      win.innerHTML = done ? '<span class="bam">Ka-boom!</span>' : "";
    });
  });

  // Documentation home: which films were watched
  var meter = document.querySelector(".meter");
  if (meter) {
    var cards = all(".eps a"), n = 0;
    cards.forEach(function (c) { if (watched.indexOf(c.dataset.film) >= 0) { c.classList.add("seen"); n++; } });
    meter.querySelector("span").textContent = n;
    cards.forEach(function (_, i) { var s = document.createElement("s"); if (i < n) s.className = "on"; meter.querySelector("i").appendChild(s); });
  }
})();

// Manual pages on very wide screens: the headings of this page, at the right (hidden by CSS below 2000px)
const book = document.querySelector(".book");
if (book) {
  const here = document.createElement("nav");
  here.className = "here";
  here.setAttribute("aria-label", "On this page");
  here.innerHTML = "<b>On this page</b>";
  for (const h of book.querySelectorAll(".prose h2[id]")) {
    const a = document.createElement("a");
    a.href = "#" + h.id;
    a.textContent = h.textContent;
    here.append(a);
  }
  book.append(here);
}
