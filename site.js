/* The hourglass runs slowly, and speeds up without a jump while its card is hovered or focused. */
(function () {
  var glass = document.querySelector(".hourglass");
  if (!glass || !glass.getAnimations) return;
  var card = glass.closest(".card");
  if (!card) return;
  function speed(rate) { glass.getAnimations({ subtree: true }).forEach(function (a) { a.updatePlaybackRate(rate); }); }
  ["pointerenter", "focus"].forEach(function (e) { card.addEventListener(e, function () { speed(2.4); }); });
  ["pointerleave", "blur"].forEach(function (e) { card.addEventListener(e, function () { speed(1); }); });
})();
(function () {
  var runs = document.getElementById("runs");
  if (runs) for (var i = 0; i < 48; i++) {
    var dot = document.createElement("i");
    if (i === 47) dot.className = "miss";
    dot.style.setProperty("--i", i);
    runs.appendChild(dot);
  }
  var items = [].slice.call(document.querySelectorAll(".card,figure,.part h2,.part .wrap>p,.three>div,footer h2,footer .open,.links"));
  items.forEach(function (e) { e.classList.add("reveal"); });
  if (runs) items.push(runs);
  if (!("IntersectionObserver" in window)) { items.forEach(function (e) { e.classList.add("in"); }); return; }
  var seen = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting || e.boundingClientRect.top < 0) { e.target.classList.add("in"); seen.unobserve(e.target); }
    });
  }, { threshold: 0.12 });
  items.forEach(function (e) { seen.observe(e); });
})();
/* Project pages: the arrow steps to the next section, and leaves once the footer arrives or a video is playing. */
(function () {
  var arrow = document.querySelector(".next");
  if (!arrow) return;
  var video = document.querySelector("figure video"), foot = document.querySelector("footer"), playing = false;
  var stops = [].slice.call(document.querySelectorAll("main figure,.part,footer"));
  function top(e) { var y = 0; for (var n = e; n; n = n.offsetParent) y += n.offsetTop; return Math.round(y - (e.tagName === "FIGURE" ? 24 : 0)); }
  function next() {
    // On wide screens the video already sits beside the title, so it isn't a stop.
    return stops.filter(function (e) { return (e.tagName !== "FIGURE" || innerWidth < 960) && top(e) > scrollY + 40; })[0];
  }
  function show() {
    var hide = playing || !next() || foot.getBoundingClientRect().top < innerHeight - 40;
    arrow.classList.toggle("gone", hide); arrow.tabIndex = hide ? -1 : 0;
  }
  arrow.addEventListener("click", function (e) {
    var to = next(); if (!to) return;
    e.preventDefault(); scrollTo({ top: top(to), behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  });
  if (video) { video.addEventListener("play", function () { playing = true; show(); }); ["pause", "ended"].forEach(function (n) { video.addEventListener(n, function () { playing = false; show(); }); }); }
  addEventListener("scroll", show, { passive: true }); addEventListener("resize", show); show();
})();
