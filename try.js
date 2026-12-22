/* Browser simulation of Time Steward. No AI and no network calls.
   Pacing rules mirror week_summary in github.com/sunaynab/time-steward. */
(function () {
  "use strict";
  var TODAY = 3, DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
  var GOALS = [
    { id: "sleep", label: "Sleep", target: 3570, kind: "at_least", ask: "How long did you sleep?" },
    { id: "exercise", label: "Exercise", target: 90, kind: "at_least", ask: "How long did you exercise?" },
    { id: "stretching", label: "Stretching", target: 140, kind: "at_least", ask: "How long did you stretch?" },
    { id: "reading", label: "Reading", target: 180, kind: "at_least", ask: "How long did you read?" },
    { id: "side_project", label: "Side project", target: 300, kind: "at_least", ask: "How long did you spend on your side project?" },
    { id: "chores", label: "Chores", target: 180, kind: "at_least", ask: "How long did you spend on chores?" },
    { id: "tv", label: "TV", target: 300, kind: "at_most", ask: "How long did you watch TV?" }
  ];
  var WORDS = [
    ["side_project", /\b(side[ -]?project|cod(?:ed|ing)|programm(?:ed|ing))\b/],
    ["stretching", /\b(stretch(?:ed|ing|es)?|yoga)\b/],
    ["sleep", /\b(slept|sleep|sleeping)\b/],
    ["reading", /\b(read|reading|book)\b/],
    ["tv", /\b(tv|television|netflix|show|shows|movie|movies|watched)\b/],
    ["chores", /\b(chores?|laundry|clean(?:ed|ing)|dishes|vacuum(?:ed|ing)?|groceries)\b/],
    ["exercise", /\b(ran|run|running|jog(?:ged|ging)?|gym|work(?:ed)? ?out|exercis(?:e|ed|ing)|lift(?:ed|ing)|bik(?:ed|ing)|cycl(?:ed|ing)|swam|swim|swimming)\b/]
  ];
  var BUSY = [];
  for (var d = 0; d < 5; d++) BUSY.push({ day: d, start: 540, end: 1050, title: "Work" });
  BUSY.push({ day: 2, start: 1110, end: 1230, title: "Dinner with family" }, { day: 5, start: 570, end: 690, title: "Farmers market" }, { day: 6, start: 660, end: 780, title: "Brunch" });
  // Preferred times, best first. Any that clash with the calendar are skipped.
  var SLOTS = {
    sleep: ["Wind-down, no screens", 30, [[0, 1305], [2, 1305]]],
    exercise: ["Morning run", 30, [[1, 420], [3, 420]]],
    stretching: ["Stretch", 20, [[0, 495], [4, 495]]],
    reading: ["Read", 45, [[2, 1200], [1, 1200], [3, 1200]]],
    side_project: ["Side project", 120, [[5, 540], [5, 780], [6, 900]]],
    chores: ["Chores", 90, [[6, 690], [6, 795], [5, 960]]]
  };
  var $ = function (id) { return document.getElementById(id); };
  var logs, pending, plan, added, nextId;

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function dur(m) { var h = Math.floor(m / 60), r = m % 60; return h ? h + "h" + (r ? " " + r + "m" : "") : r + "m"; }
  function clock(m) { var h = Math.floor(m / 60), r = m % 60; return ((h + 11) % 12 + 1) + ":" + (r < 10 ? "0" : "") + r + (h < 12 ? " AM" : " PM"); }
  function goal(id) { return GOALS.filter(function (g) { return g.id === id; })[0]; }
  function list(a) { return a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1]; }
  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

  function summary() {
    return GOALS.map(function (g) {
      var actual = logs.reduce(function (n, l) { return n + (l.cat === g.id ? l.min : 0); }, 0);
      var expected = Math.round(g.target * (TODAY + 1) / 7), status;
      if (g.kind === "at_most") status = actual > g.target ? "over cap" : actual > expected ? "near cap" : "on track";
      else status = actual >= g.target ? "met" : actual >= expected * 0.9 ? "on track" : "behind";
      return { g: g, actual: actual, expected: expected, status: status };
    });
  }
  function behind() {
    return summary().filter(function (r) { return r.status === "behind"; })
      .sort(function (a, b) { return a.actual / a.expected - b.actual / b.expected; });
  }

  // ---- Plain language to log entries
  var NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, fifteen: 15, twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, ninety: 90 };
  function toMinutes(t) {
    var H = "(?:hours?|hrs?|h)", M = "(?:minutes?|mins?|m)";
    function sub(re, fn) { t = t.replace(new RegExp(re, "g"), function () { return " " + Math.round(fn.apply(null, arguments)) + "min "; }); }
    t = t.replace(/\b(twenty|thirty|forty|fifty)[ -]five\b/g, function (_, a) { return NUM[a] + 5; });
    t = t.replace(new RegExp("\\b(" + Object.keys(NUM).join("|") + ")\\b", "g"), function (w) { return NUM[w]; });
    sub("\\b(?:half an hour|half hour|a half hour)\\b", function () { return 30; });
    sub("\\b(?:an|1) hour and a half\\b", function () { return 90; });
    sub("(\\d+) and a half " + H + "\\b", function (_, a) { return +a * 60 + 30; });
    sub("(\\d+(?:\\.\\d+)?) ?" + H + "(?: ?(?:and|,)? ?)(\\d+) ?" + M + "\\b", function (_, a, b) { return +a * 60 + +b; });
    sub("(\\d+) ?h ?(\\d{1,2})\\b(?! ?" + H + ")", function (_, a, b) { return +a * 60 + +b; });
    sub("(\\d+(?:\\.\\d+)?) ?-?" + H + "\\b", function (_, a) { return +a * 60; });
    sub("\\ban hour\\b", function () { return 60; });
    sub("(\\d+(?:\\.\\d+)?) ?-?" + M + "\\b", function (_, a) { return +a; });
    return t;
  }
  function parse(text) {
    var t = toMinutes(" " + text.toLowerCase().replace(/[’]/g, "'").replace(/[~≈]/g, "") + " ");
    return t.split(/[,;!?\n]|\.(?!\d)|\b(?:and|then|plus|also|but)\b/).map(function (c) { return c.replace(/\s+/g, " ").trim(); }).filter(Boolean).map(function (c) {
      var m = c.match(/(\d+)min\b/), hit = WORDS.filter(function (w) { return w[1].test(c); })[0];
      var label = c.replace(/\d+min\b/g, " ").replace(/\b(i|i'm|we|my|me|went|go|for|a|an|the|did|do|had|got|some|spent|on|of|to|in|at|it|was|about|around|just|only|like|today|tonight|yesterday|this|morning|evening|afternoon|last|night|with)\b/g, " ").replace(/[^\p{L}\p{N}' -]/gu, " ").replace(/\s+/g, " ").trim();
      return { raw: c, min: m ? +m[1] : null, cat: hit ? hit[0] : null, label: label.slice(0, 30), day: /\byesterday\b/.test(c) ? TODAY - 1 : TODAY, no: /\b(no|not|didn't|didnt|skipped|never|without|zero)\b/.test(c) };
    });
  }
  function add(cat, min, day) { logs.push({ id: nextId++, cat: cat, min: min, day: day, mine: true }); }
  function name(cat) { var g = goal(cat); return g ? g.label : cap(cat); }

  function checkIn(text) {
    say("you", text);
    var items = parse(text), done = [], asks = [], notes = [];
    if (pending.length && items.length === 1 && items[0].min && !items[0].cat && !items[0].label) {
      items[0].cat = pending[0].cat; items[0].day = pending[0].day; pending.shift();
    }
    items.forEach(function (i) {
      if (i.no) { if (i.cat) notes.push("No " + (i.cat === "tv" ? "TV" : name(i.cat).toLowerCase()) + ", so nothing to log there."); return; }
      if (i.min !== null && (i.min < 1 || i.min > 1440)) { notes.push("That duration doesn't fit in a day, so I didn't log it."); return; }
      if (i.cat && i.min) {
        pending = pending.filter(function (p) { return p.cat !== i.cat; });
        add(i.cat, i.min, i.day); done.push(name(i.cat) + " " + dur(i.min) + (i.day !== TODAY ? " (" + DAYS[i.day] + ")" : ""));
      }
      else if (i.cat) { if (!pending.some(function (p) { return p.cat === i.cat; })) pending.push({ cat: i.cat, day: i.day }); }
      else if (i.min && i.label) { add(i.label, i.min, i.day); done.push(cap(i.label) + " " + dur(i.min)); notes.push(cap(i.label) + " has no goal, so it shows as untracked."); }
      else if (i.min) asks.push("What did you spend " + dur(i.min) + " on?");
    });
    if (pending.length) asks.push(goal(pending[0].cat).ask);
    var out = [];
    if (done.length) out.push("Logged: " + done.join(", ") + ".");
    out = out.concat(notes);
    if (asks.length) out.push(asks[0] + (done.length ? "" : " I'd rather ask than guess."));
    else if (done.length) {
      var b = behind(), tv = summary()[6];
      out.push(b.length ? "Your biggest gap is " + b[0].g.label.toLowerCase() + "." : "You're on pace for every goal.");
      if (tv.status === "over cap") out.push("TV is over its cap.");
    }
    if (!out.length) out.push("I didn't catch an activity there. Try something like \"read 40 min\".");
    say("agent", out.join(" "));
    dropPlan(); render();
  }
  function say(who, text) {
    var p = el("p", "msg " + who); p.appendChild(el("b", "", who === "you" ? "You" : "Time Steward")); p.appendChild(el("span", "", text));
    $("chat").appendChild(p); $("chat").scrollTop = $("chat").scrollHeight;
  }

  // ---- Planning
  function clash(a, all) { return all.some(function (b) { return a.day === b.day && a.start < b.end && b.start < a.end; }); }
  function makePlan() {
    var gaps = behind(), out = [], used = {};
    for (var round = 0; round < 2; round++) gaps.forEach(function (r) {
      if (out.length >= 5) return;
      var s = SLOTS[r.g.id]; used[r.g.id] = used[r.g.id] || 0;
      while (used[r.g.id] < s[2].length) {
        var c = s[2][used[r.g.id]++], b = { day: c[0], start: c[1], end: c[1] + s[1], title: s[0], proposed: true };
        if (!clash(b, BUSY.concat(added, out))) { out.push(b); break; }
      }
    });
    return { blocks: out, gaps: gaps };
  }
  function dropPlan() { if (plan) { plan = null; status("Your log changed, so I cleared the old proposal."); } }
  function status(t) { $("plan-status").textContent = t; }

  // ---- Drawing
  function render() {
    var goals = $("goals"); goals.textContent = "";
    summary().forEach(function (r) {
      var row = el("div", "goal " + r.status.replace(" ", "-")), pct = Math.min(100, r.actual / r.g.target * 100);
      var top = el("div", "goal-top"); top.appendChild(el("b", "", r.g.label)); top.appendChild(el("span", "", cap(r.status)));
      var bar = el("div", "bar"), fill = el("i"), tick = el("u");
      fill.style.width = pct + "%"; tick.style.left = r.expected / r.g.target * 100 + "%"; bar.appendChild(fill); bar.appendChild(tick);
      row.appendChild(top); row.appendChild(bar);
      row.appendChild(el("small", "", dur(r.actual) + (r.g.kind === "at_most" ? " of a " + dur(r.g.target) + " cap" : " of " + dur(r.g.target))));
      goals.appendChild(row);
    });
    var extra = {}; logs.forEach(function (l) { if (!goal(l.cat)) extra[l.cat] = (extra[l.cat] || 0) + l.min; });
    $("untracked").textContent = Object.keys(extra).length ? "Untracked: " + Object.keys(extra).map(function (k) { return cap(k) + " " + dur(extra[k]); }).join(", ") : "";
    var mine = $("mine"); mine.textContent = "";
    logs.filter(function (l) { return l.mine; }).forEach(function (l) {
      var li = el("li", "", name(l.cat) + " " + dur(l.min)), b = el("button", "", "Remove"); b.type = "button"; b.setAttribute("aria-label", "Remove " + name(l.cat) + " " + dur(l.min));
      b.onclick = function () { logs = logs.filter(function (x) { return x !== l; }); dropPlan(); render(); $("entry").focus(); };
      li.appendChild(b); mine.appendChild(li);
    });
    var cal = $("cal"); cal.textContent = "";
    DAYS.forEach(function (n, i) {
      var col = el("div", "day"); col.appendChild(el("h3", "", n));
      var ev = BUSY.concat(added, plan ? plan.blocks : []).filter(function (e) { return e.day === i; }).sort(function (a, b) { return a.start - b.start; });
      ev.forEach(function (e) {
        var x = el("div", "event" + (e.proposed ? " proposed" : e.added ? " added" : ""));
        x.appendChild(el("b", "", e.title)); x.appendChild(el("small", "", clock(e.start) + " to " + clock(e.end)));
        if (e.proposed) x.appendChild(el("small", "tag", "Proposed"));
        col.appendChild(x);
      });
      cal.appendChild(col);
    });
    var waiting = !!(plan && plan.blocks.length);
    $("approve").hidden = $("decline").hidden = !waiting; $("plan").hidden = waiting;
  }
  function reset() {
    nextId = 1; pending = []; plan = null; added = []; logs = [];
    [["sleep", 430, 0], ["sleep", 450, 1], ["sleep", 480, 2], ["exercise", 30, 1], ["stretching", 20, 0], ["reading", 30, 0], ["reading", 45, 2], ["side_project", 60, 1], ["chores", 45, 2], ["tv", 60, 0], ["tv", 60, 1], ["tv", 30, 2]]
      .forEach(function (l) { logs.push({ id: nextId++, cat: l[0], min: l[1], day: l[2] }); });
    $("chat").textContent = ""; say("agent", "Evening! It's Thursday. How did today go?");
    status("It will look for open time around the events below."); render();
  }

  $("form").addEventListener("submit", function (e) { e.preventDefault(); var v = $("entry").value.trim(); if (!v) return; $("entry").value = ""; checkIn(v); });
  [].forEach.call(document.querySelectorAll("[data-say]"), function (b) { b.addEventListener("click", function () { checkIn(b.dataset.say); }); });
  $("plan").addEventListener("click", function () {
    plan = makePlan();
    if (!plan.gaps.length) { plan = null; status("You're on pace for every goal, so there's nothing to add."); }
    else if (!plan.blocks.length) { plan = null; status("I've already used the open times I know about. Start over to try another week."); }
    else status("I'd like to add " + plan.blocks.length + (plan.blocks.length === 1 ? " event" : " events") + ", aimed at " + list(plan.gaps.slice(0, 3).map(function (r) { return r.g.label.toLowerCase(); })) + ". Nothing is on your calendar yet. Approve?");
    render(); if (plan) $("approve").focus({ preventScroll: true });
  });
  $("approve").addEventListener("click", function () {
    var n = plan.blocks.length; plan.blocks.forEach(function (b) { added.push({ day: b.day, start: b.start, end: b.end, title: b.title, added: true }); });
    plan = null; status("Approved. " + n + (n === 1 ? " event is" : " events are") + " now on the sample calendar."); render(); $("plan").focus({ preventScroll: true });
  });
  $("decline").addEventListener("click", function () { plan = null; status("Declined. Nothing was added to the calendar."); render(); $("plan").focus({ preventScroll: true }); });
  $("reset").addEventListener("click", reset);
  reset();
})();
