/* Homepage scroll effects: the greeting fades, and each logo finishes its own small movement as it comes into view.
   Skipped when the visitor prefers reduced motion. */
(function () {
  if (!window.matchMedia || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var $ = function (s) { return document.querySelector(s); }, pitch = $(".pitch"), down = $(".down"), ask = $("#ask"), glass = $(".hourglass");
  var top = glass.querySelector(".sand-top"), low = glass.querySelector(".sand-low"), needle = $(".card .needle"), bars = [].slice.call(document.querySelectorAll(".card .bar"));
  var shots = [bars[0], glass, needle].map(function (e) { return e.closest(".shot"); }), now = [-1, -1, -1], busy = false;
  $(".choice").classList.add("follows");
  var clamp = function (x) { return Math.max(0, Math.min(1, x)); }, mix = function (a, b, t) { return a + (b - a) * t; }, ease = function (t) { return t * t * (3 - 2 * t); };
  function draw() {
    busy = false;
    var y = window.scrollY, h = window.innerHeight, moving = false;
    pitch.style.opacity = 1 - clamp(y / (h * 0.6));
    down.style.opacity = 1 - clamp(y / (h * 0.3));
    now = now.map(function (v, i) {
      var want = clamp((h * 0.95 - shots[i].getBoundingClientRect().top) / (h * 0.7));
      if (v < 0 || Math.abs(want - v) < 0.002) return want;
      moving = true; return v + (want - v) * 0.09;
    });
    bars.forEach(function (b, i) { b.style.strokeDashoffset = 100 - mix(8, 100, ease(clamp(now[0] * 1.4 - i * 0.2))); });
    var sand = ease(now[1]), dial = ease(now[2]);
    top.style.transform = "translate(" + mix(0, -70, sand) + "px," + mix(-22, 24, sand) + "px)";
    low.style.transform = "translateY(" + mix(34, -10, sand) + "px)";
    needle.style.transform = "rotate(" + mix(-100, 0, dial) + "deg)";
    if (moving) queue();
  }
  function queue() { if (!busy) { busy = true; requestAnimationFrame(draw); } }
  addEventListener("scroll", queue, { passive: true });
  addEventListener("resize", queue);
  draw();

  // The arrow glides to the projects. Any scroll, touch or key hands control back.
  var ride = 0;
  down.addEventListener("click", function (e) {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    var a = scrollY, b = Math.min(document.documentElement.scrollHeight - innerHeight, a + ask.getBoundingClientRect().top - innerHeight * .12), t0 = 0, me = ride = Date.now();
    requestAnimationFrame(function go(t) {
      if (ride !== me) return; t0 = t0 || t; var u = Math.min(1, (t - t0) / 1500);
      scrollTo({ top: a + (b - a) * (.5 - .5 * Math.cos(Math.PI * u)), behavior: "instant" });
      if (u < 1) requestAnimationFrame(go); else { ride = 0; var p = $("#projects"); p.tabIndex = -1; p.style.outline = "none"; p.focus({ preventScroll: true }); }
    });
  });
  ["wheel", "touchstart", "keydown", "pointerdown"].forEach(function (n) { addEventListener(n, function () { ride = 0; }, { passive: true }); });
})();
