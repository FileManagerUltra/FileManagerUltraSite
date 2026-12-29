// Tabs on the home page (workspaces and files); film pages, the "Your turn" list and the watched meter in the documentation.
(function () {
  var all = function (sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); };
  var calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Each row of tabs on the home page (workspaces, files) with its own pictures
  all(".tabs").forEach(function (list) {
    var box = list.parentNode;
    var tabs = all("[role=tab]", box), panels = all("[role=tabpanel]", box);
    function show(i, focus) {
      tabs.forEach(function (t, n) { t.setAttribute("aria-selected", String(n === i)); t.tabIndex = n === i ? 0 : -1; });
      panels.forEach(function (p, n) { p.hidden = n !== i; });
      if (focus) tabs[i].focus();
      var bar = tabs[i].parentNode;  // keep the chosen tab in view when the row is wider than the screen
      bar.scrollTo({ left: tabs[i].offsetLeft - (bar.clientWidth - tabs[i].offsetWidth) / 2, behavior: calm ? "auto" : "smooth" });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { show(i); });
      t.addEventListener("keydown", function (e) {
        var d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
        if (d) { e.preventDefault(); show((i + d + tabs.length) % tabs.length, true); }
      });
    });
    if (tabs.length) show(0);

    // Touch: slide the picture itself to the next or previous tab. Up and down still scrolls the page.
    var stage = box.querySelector(".stage"), swipe = null;
    function current() { return panels.findIndex(function (p) { return !p.hidden; }); }
    function settle(panel, from) {
      panel.style.transform = "";
      if (!calm && panel.animate) panel.animate([{ transform: "translateX(" + from + "px)" }, { transform: "none" }], { duration: 220, easing: "ease-out" });
    }
    if (stage) {
      stage.addEventListener("touchstart", function (e) {
        if (swipe) settle(panels[swipe.i], 0);
        var t = e.touches[0];
        swipe = e.touches.length === 1 ? { x: t.clientX, y: t.clientY, dx: 0, i: current() } : null;
        if (swipe) [swipe.i - 1, swipe.i + 1].forEach(function (n) { if (panels[n]) all("img", panels[n]).forEach(function (m) { m.loading = "eager"; }); });
      }, { passive: true });
      stage.addEventListener("touchmove", function (e) {
        if (!swipe) return;
        var dx = e.touches[0].clientX - swipe.x, dy = e.touches[0].clientY - swipe.y;
        if (!swipe.on) {
          if (Math.abs(dx) < 10 && Math.abs(dy) < 10) return;
          if (Math.abs(dy) > Math.abs(dx)) { swipe = null; return; }
          swipe.on = true;
        }
        swipe.dx = panels[swipe.i + (dx < 0 ? 1 : -1)] ? dx : dx / 4;  // no neighbour on that side: it only gives a little
        panels[swipe.i].style.transform = "translateX(" + swipe.dx + "px)";
      }, { passive: true });
      stage.addEventListener("touchend", function () {
        if (!swipe || !swipe.on) { swipe = null; return; }
        var s = swipe, next = s.i + (s.dx < 0 ? 1 : -1);
        swipe = null;
        if (panels[next] && Math.abs(s.dx) > 45) {
          panels[s.i].style.transform = "";
          show(next);
          settle(panels[next], s.dx < 0 ? stage.clientWidth : -stage.clientWidth);
        } else settle(panels[s.i], s.dx);
      });
      stage.addEventListener("touchcancel", function () { if (swipe) settle(panels[swipe.i], swipe.dx); swipe = null; });
    }
  });

  // A big play button on every video, until it starts and again when it has ended. Not on pause: then you want to read the picture.
  all("video").forEach(function (v) {
    var box = document.createElement("div"), b = document.createElement("button");
    box.className = "vid";
    b.type = "button";
    b.className = "play";
    b.setAttribute("aria-label", "Play video");
    v.parentNode.insertBefore(box, v);
    box.append(v, b);
    b.addEventListener("click", function () { v.focus(); v.play(); });
    v.addEventListener("play", function () { b.hidden = true; });
    v.addEventListener("ended", function () { b.hidden = false; });
  });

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
