/* Visit counts through GoatCounter: no cookies, no personal data. Only runs on the live site.
   To leave your own visits out, open https://sunaynabhikha.com/#toggle-goatcounter once in each browser. */
(function () {
  if (!/^(www\.)?sunaynabhikha\.com$/.test(location.hostname)) return;
  window.goatcounter = { path: function () { if (location.pathname === "/vibe-check/") return "/vibe-check-prototype"; return location.pathname.replace(/index\.html$/, "").replace(/\.html$/, "") || "/"; } };
  var s = document.createElement("script");
  s.async = true; s.src = "https://gc.zgo.at/count.js";
  s.setAttribute("data-goatcounter", "https://sunaynabhikha.goatcounter.com/count");
  document.head.appendChild(s);

  function count(name, title) {
    if (window.goatcounter.count) window.goatcounter.count({ path: function () { return name; }, title: title, event: true });
  }
  function clicked(e) {
    if (e.type === "auxclick" && e.button !== 1) return;
    var a = e.target.closest && e.target.closest("a[href]"); if (!a) return;
    var h = a.href, page = location.pathname.replace(/\W*(\.html)?$/, "").replace(/^\//, "") || "home";
    if (h.indexOf("mailto:") === 0) count("click-email", "Clicked your email");
    else if (/linkedin\.com\/in\//.test(h)) count("click-linkedin", "Clicked LinkedIn");
    else if (/github\.com/.test(h)) count(page === "home" || page === "about" ? "click-github" : "click-github-" + page, "Clicked GitHub");
    else if (a.classList.contains("card")) { var n = h.split("/").pop().replace(".html", ""); count("card-" + n, "Homepage card: " + n); }
    else if (a.matches(".actions .main")) count("try-" + page, "Tried " + page);
  }
  addEventListener("click", clicked); addEventListener("auxclick", clicked);

  document.querySelectorAll("figure video").forEach(function (v) {
    v.addEventListener("play", function () { var n = location.pathname.replace(/^\/|\.html$/g, ""); count("video-" + n, "Played the video: " + n); }, { once: true });
  });
  var rec = document.querySelector(".words details");
  if (rec) rec.addEventListener("toggle", function () { count("read-recommendation", "Opened the full recommendation"); }, { once: true });
})();
