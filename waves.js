/* Homepage background: one set of fine lines that slowly change shape, and drift in and out of focus together.
   Holds still for visitors who prefer reduced motion. */
(function () {
  var cv = document.createElement("canvas"), c = cv.getContext("2d"), W, H, S, last = -1;
  cv.className = "waves"; cv.setAttribute("aria-hidden", "true"); document.body.prepend(cv);
  // Each swell: across, down, starting point, size, speed. Sizes are kept small enough that lines never cross.
  var swells = [[-0.00686, 0.01098, 1.54, 17.4, 0.075], [0.00567, 0.02024, 1.74, 18.0, -0.06], [-0.00482, 0.01442, 0.37, 13.6, 0.05], [-0.00531, 0.01119, 1.11, 16.9, -0.085]];
  var rows = [-260, -248.3, -237.5, -227.0, -212.5, -199.7, -186.4, -173.8, -162.2, -148.6, -135.9, -122.1, -108.9, -94.8, -82.8, -72.4, -62.0, -48.4, -37.9, -24.8, -11.9, -1.9, 11.9, 21.7, 36.0, 50.1, 60.9, 74.4, 87.9, 98.2, 111.4, 121.7, 136.2, 149.6, 164.4, 174.3, 185.7, 198.6, 211.5, 222.1, 236.5, 250.6, 261.9, 272.2, 285.5, 297.3, 310.4, 322.7, 334.4, 344.1, 354.5, 366.6, 380.1, 392.0, 405.6, 418.1, 432.5, 445.6, 456.9, 467.3, 477.3, 487.1, 501.3, 515.6, 529.3, 539.5, 552.7, 562.9, 577.3, 590.5, 604.1, 617.0, 628.9, 643.1, 657.9, 668.8, 680.7, 694.3, 707.6, 719.4, 731.4, 746.2, 757.3, 768.1, 781.4, 792.5, 806.9, 818.3, 832.9, 844.5, 858.9, 872.5, 886.1, 896.9, 907.3, 917.1, 927.7, 940.9, 950.8, 961.7, 974.4];
  function size() {
    W = innerWidth; H = innerHeight;
    var d = Math.min(1.5, devicePixelRatio || 1, Math.sqrt(2.6e6 / (W * H))); // keeps very large screens light
    S = Math.max(W / 1280, H / 720);
    cv.width = W * d; cv.height = H * d; c.setTransform(d, 0, 0, d, 0, 0);
  }
  function draw(t) {
    var x0 = (W - 1280 * S) / 2, y0 = (H - 720 * S) / 2, from = Math.floor((-x0 / S - 60) / 32) * 32, to = (W - x0) / S + 60;
    c.clearRect(0, 0, W, H); c.beginPath();
    rows.forEach(function (row) {
      var px, py;
      for (var x = from; x <= to; x += 32) {
        var y = row; for (var i = 0; i < 4; i++) { var s = swells[i]; y += s[3] * Math.sin(s[0] * x + s[1] * row + s[2] + s[4] * t); }
        var X = x0 + x * S, Y = y0 + y * S;
        if (x === from) c.moveTo(X, Y); else c.quadraticCurveTo(px, py, (px + X) / 2, (py + Y) / 2);
        px = X; py = Y;
      }
    });
    c.strokeStyle = "#1B6675"; c.lineWidth = 1.2; c.stroke();
    var soft = Math.pow(.5 - .5 * Math.cos(t * 2 * Math.PI / 14), 1.3); // one focus cycle every 14 seconds
    cv.style.filter = "blur(" + (soft * 1.6).toFixed(2) + "px)"; cv.style.opacity = (.15 + .02 * soft).toFixed(3);
  }
  size(); draw(0);
  var still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  addEventListener("resize", function () { size(); draw(Math.max(0, last)); });
  if (!still) requestAnimationFrame(function loop(ms) { var t = ms / 1000; if (t - last > .045) { last = t; draw(t); } requestAnimationFrame(loop); });
})();
