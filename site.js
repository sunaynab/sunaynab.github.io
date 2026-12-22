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
