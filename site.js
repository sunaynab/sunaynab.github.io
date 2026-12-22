(function () {
  var runs = document.getElementById("runs");
  if (runs) for (var i = 0; i < 48; i++) {
    var dot = document.createElement("i");
    if (i === 47) dot.className = "miss";
    dot.style.setProperty("--i", i);
    runs.appendChild(dot);
  }
  var items = [].slice.call(document.querySelectorAll(".card,figure,.part h2,.part .wrap>p,.three>div,.outside,footer h2,.links"));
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
