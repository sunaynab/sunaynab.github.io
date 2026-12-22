/* Homepage scroll effects. Skipped when the visitor prefers reduced motion. */
(function () {
  if (!window.matchMedia || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var $ = function (s) { return document.querySelector(s); };
  var root = document.documentElement, pitch = $(".pitch"), ask = $(".ask h2"), down = $(".down"), glass = $(".hourglass"), work = $(".work");
  var top = glass.querySelector(".sand-top"), low = glass.querySelector(".sand-low"), level = -1, busy = false;
  glass.classList.add("follows");
  var clamp = function (x) { return Math.max(0, Math.min(1, x)); };
  var mix = function (a, b, t) { return a + (b - a) * t; };
  function draw() {
    busy = false;
    var y = window.scrollY, h = window.innerHeight, max = Math.max(1, root.scrollHeight - h);
    // 1. The headline hands off to the question.
    var p = clamp(y / (h * 0.5));
    pitch.style.opacity = 1 - p;
    pitch.style.transform = "translateY(" + (-60 * p) + "px) scale(" + (1 - 0.08 * p) + ")";
    ask.style.transform = "translateY(" + Math.min(66, y * 0.2) + "px) scale(" + (1 + (window.innerWidth < 600 ? 0.06 : 0.22) * p) + ")";
    down.style.opacity = 1 - clamp(y / (h * 0.18));
    // 2. The sand drains as the page scrolls.
    var start = Math.max(0, work.offsetTop - h), want = clamp((y - start) / Math.max(1, max - start));
    level = level < 0 ? want : level + (want - level) * 0.14;
    if (Math.abs(want - level) > 0.001) queue(); else level = want;
    top.style.transform = "translate(" + mix(0, -70, level) + "px," + mix(-22, 24, level) + "px)";
    low.style.transform = "translateY(" + mix(34, -10, level) + "px)";
    // 3. The background deepens on the way to the footer.
    var d = clamp((y - max * 0.35) / (max * 0.65));
    document.body.style.backgroundColor = "rgb(" + [mix(244, 211, d), mix(248, 229, d), mix(248, 231, d)].map(Math.round) + ")";
  }
  function queue() { if (!busy) { busy = true; requestAnimationFrame(draw); } }
  addEventListener("scroll", queue, { passive: true });
  addEventListener("resize", queue);
  draw();
})();
