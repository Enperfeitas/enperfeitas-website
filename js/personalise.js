/* Personalise: the guided commission journey (personalise.html).
   Shows one step at a time, keeps the answers in this browser
   (localStorage) so a client can come back later, and ends with a
   written brief that is sent to the studio by email.

   Answers can be chosen in advance from the link, for the wedding project:
   personalise.html?make=album&moment=wedding&from=wedding */
(function () {
  var form = document.getElementById("pj");
  if (!form) return;

  var KEY = "enperfeitas-personalise-v1";
  var EMAIL = "info@enperfeitas.com";
  var steps = Array.prototype.slice.call(form.querySelectorAll(".pj-step"));
  var nav = document.getElementById("pj-nav");
  var nextBtn = document.getElementById("pj-next");
  var skipBtn = document.getElementById("pj-skip");
  var progress = document.getElementById("pj-progress");
  var progressLabel = document.getElementById("pj-progress-label");
  var progressBar = document.getElementById("pj-progress-bar");
  var guide = JSON.parse(form.getAttribute("data-guide") || "{}");
  var current = 0;
  var cameFrom = "";

  var PROMPTS = {
    notebook: "A few things you might mention: where you'll use it, what you'll write or draw in it, a notebook you once loved and why.",
    album: "A few things you might mention: the day or the years it holds, the people in it, the feeling you'd like when it's opened in twenty years.",
    box: "A few things you might mention: what it will protect, where it will live, whether it will be opened often or kept for special days."
  };
  var MAKE_LABEL = { notebook: "A notebook or journal", album: "An album or guest book", box: "A box or portfolio" };

  function stepKey(i) { return steps[i].getAttribute("data-step"); }
  function indexOf(key) {
    for (var i = 0; i < steps.length; i++) if (stepKey(i) === key) return i;
    return 0;
  }

  // ---------- reading and saving answers
  function values(name) {
    return Array.prototype.slice.call(form.querySelectorAll('[name="' + name + '"]:checked'))
      .map(function (el) { return el.value; });
  }
  function value(name) {
    var el = form.querySelector('[name="' + name + '"]');
    if (!el) return "";
    if (el.type === "radio" || el.type === "checkbox") return values(name).join(", ");
    return el.value.trim();
  }
  function snapshot() {
    var data = { _step: current, _from: cameFrom };
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el.name) return;
      if (el.type === "radio" || el.type === "checkbox") {
        if (el.checked) (data[el.name] = data[el.name] || []).push(el.value);
      } else if (el.value) {
        data[el.name] = el.value;
      }
    });
    return data;
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(snapshot())); } catch (e) { /* private mode */ }
  }
  function restore(data) {
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el.name || !(el.name in data)) return;
      var v = data[el.name];
      if (el.type === "radio" || el.type === "checkbox") {
        el.checked = Array.isArray(v) && v.indexOf(el.value) !== -1;
      } else {
        el.value = v;
      }
    });
    cameFrom = data._from || cameFrom;
  }
  function saved() {
    try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { return null; }
  }
  function tick(name, val) {
    var els = form.querySelectorAll('[name="' + name + '"]');
    for (var i = 0; i < els.length; i++) {
      // "wedding" finds "A wedding", "album" finds "album"
      if (els[i].value.toLowerCase().indexOf(val.toLowerCase()) !== -1) { els[i].checked = true; return true; }
    }
    return false;
  }

  // ---------- moving between steps
  function canContinue() {
    var key = stepKey(current);
    if (key === "make") return !!value("make");
    if (key === "you") return !!value("first") && /.+@.+\..+/.test(value("email"));
    return true;
  }
  function refreshNav() {
    var key = stepKey(current);
    var ok = canContinue();
    nextBtn.setAttribute("aria-disabled", ok ? "false" : "true");
    nextBtn.textContent = key === "you" ? "See my brief" : "Continue";
    skipBtn.hidden = (key === "make" || key === "you" || key === "brief");
    nextBtn.hidden = key === "brief";
  }

  function show(i, focus) {
    current = Math.max(0, Math.min(steps.length - 1, i));
    steps.forEach(function (s, n) { s.hidden = n !== current; });
    var key = stepKey(current);
    var isWelcome = key === "welcome";
    nav.hidden = isWelcome;
    progress.hidden = isWelcome;

    // chapters run from "make" (1) to "you" (8); the brief is the end of the line
    var total = steps.length - 2;
    var pos = Math.min(current, total);
    progressLabel.textContent = steps[current].getAttribute("data-chapter").replace(/&middot;/g, "·");
    progressBar.style.width = (key === "brief" ? 100 : Math.round((pos - 1) / total * 100 + 100 / total / 2)) + "%";

    if (key === "shape") {
      var make = value("make");
      form.querySelectorAll(".pj-for").forEach(function (b) { b.hidden = b.getAttribute("data-for") !== make; });
    }
    if (key === "story") {
      document.getElementById("pj-prompts").textContent = PROMPTS[value("make")] || "";
    }
    if (key === "brief") writeBrief();
    refreshNav();
    if (!isWelcome) save(); // the welcome screen must not overwrite answers saved earlier

    if (focus) {
      var h = steps[current].querySelector(".pj-q, .pj-title");
      // keep the progress line just below the sticky header
      var header = document.querySelector("header.site");
      var offset = (header ? header.offsetHeight : 0) + 24;
      var top = progress.getBoundingClientRect().top + window.pageYOffset - offset;
      if (window.pageYOffset > top) window.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
      if (h) h.focus({ preventScroll: true });
    }
  }

  function next() {
    if (!canContinue()) {
      if (stepKey(current) === "you") document.getElementById("pj-you-note").hidden = false;
      return;
    }
    show(current + 1, true);
  }

  form.addEventListener("click", function (e) {
    var t = e.target.closest("[data-action]");
    if (!t) return;
    var a = t.getAttribute("data-action");
    if (a === "next" || a === "skip") next();
    if (a === "back") show(current - 1, true);
    if (a === "resume") {
      var d = saved();
      if (d) { restore(d); show(Math.max(1, d._step || 1), true); }
    }
    if (a === "restart") {
      try { localStorage.removeItem(KEY); } catch (err) { /* ignore */ }
      form.reset();
      document.getElementById("pj-resume").hidden = true;
      show(1, true);
    }
  });

  form.addEventListener("change", function (e) {
    // up to two mood words
    if (e.target.name === "mood") {
      var picked = form.querySelectorAll('[name="mood"]:checked');
      if (picked.length > 2) e.target.checked = false;
    }
    // writing in a touch's text box means the touch is wanted
    if (e.target.classList.contains("pj-touch-field") && e.target.value) {
      document.getElementById(e.target.getAttribute("data-for")).checked = true;
    }
    if (e.target.name === "date") {
      var d = new Date(e.target.value);
      var soon = e.target.value && (d - new Date()) / 86400000 < 21;
      document.getElementById("pj-date-note").hidden = !soon;
      if (e.target.value) form.querySelectorAll('[name="nodate"]').forEach(function (n) { n.checked = false; });
    }
    if (e.target.name === "nodate" && e.target.checked) {
      document.getElementById("pj-date").value = "";
      document.getElementById("pj-date-note").hidden = true;
    }
    // picking the piece is a clear answer: move on by itself
    if (e.target.name === "make") {
      refreshNav(); save();
      setTimeout(function () { if (stepKey(current) === "make") show(current + 1, true); }, 350);
      return;
    }
    refreshNav();
    save();
  });
  form.addEventListener("input", function () {
    if (stepKey(current) === "you" && canContinue()) document.getElementById("pj-you-note").hidden = true;
    refreshNav();
    save();
  });
  form.addEventListener("submit", function (e) { e.preventDefault(); next(); });

  // ---------- the brief
  function shapeRows(make) {
    if (make === "notebook") return [
      ["Used for", value("nb-use")], ["Size", value("nb-size")],
      ["Pages", value("nb-paper")], ["Binding", value("nb-binding")]];
    if (make === "album") return [
      ["Kind", value("al-kind")], ["Photographs", value("al-photos")],
      ["Pages filled by", value("al-fill")], ["Size", value("al-size")]];
    if (make === "box") {
      var dims = [value("bx-w"), value("bx-h"), value("bx-d")];
      var dimText = dims.some(Boolean) ? dims.map(function (d) { return d || "?"; }).join(" × ") + " cm" : "";
      return [["It will hold", value("bx-holds")], ["Kind of box", value("bx-kind")], ["Contents measure", dimText]];
    }
    return [];
  }
  function touchesText() {
    return Array.prototype.slice.call(form.querySelectorAll('[name="touches"]:checked')).map(function (el) {
      var field = form.querySelector('.pj-touch-field[data-for="' + el.id + '"]');
      return el.value + (field && field.value.trim() ? " (" + field.value.trim() + ")" : "");
    });
  }
  function briefRows() {
    var make = value("make");
    var date = value("date");
    var when = date ? new Date(date).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })
                    : (value("nodate") ? "No fixed date" : "");
    return [
      ["The piece", MAKE_LABEL[make] || ""],
      ["For", [value("for"), value("recipient")].filter(Boolean).join(", ")],
      ["The occasion", value("moment")]
    ].concat(shapeRows(make)).concat([
      ["Feeling", value("mood")],
      ["Materials", value("materials")],
      ["Colours", value("colours")],
      ["Rather avoid", value("avoid")],
      ["Personal touches", touchesText().join("; ")],
      ["Needed by", when],
      ["Budget", value("budget")],
      ["Meeting", value("meet")],
      ["Language", value("lang")]
    ]).filter(function (r) { return r[1]; });
  }
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }
  function fullName() { return [value("first"), value("last")].filter(Boolean).join(" "); }

  function writeBrief() {
    var rows = briefRows();
    var story = value("story");
    var html = '<p class="pj-dear">Dear Suzete,</p>'
      + "<p>I would love to commission something made only for me. Here is what I have in mind.</p>";
    if (story) html += '<p class="pj-quote">' + esc(story) + "</p>";
    html += "<dl>" + rows.map(function (r) {
      return "<div><dt>" + esc(r[0]) + "</dt><dd>" + esc(r[1]) + "</dd></div>";
    }).join("") + "</dl>";
    html += '<p class="pj-sign">With warm wishes,<br>' + esc(fullName()) + "<br>"
      + '<span style="font-family:Roboto,Arial,sans-serif;font-size:var(--fs-p2);color:var(--muted);">'
      + esc([value("email"), value("phone")].filter(Boolean).join(" · ")) + "</span></p>";
    document.getElementById("pj-letter").innerHTML = html;
    document.getElementById("pj-guide").textContent = guide[value("make")] || "";

    var subject = "Personal commission: " + (MAKE_LABEL[value("make")] || "a new piece")
      + (value("moment") ? " for " + value("moment").split(",")[0].toLowerCase() : "") + " (" + fullName() + ")";
    document.getElementById("pj-send").href = "mailto:" + EMAIL + "?subject=" + encodeURIComponent(subject)
      + "&body=" + encodeURIComponent(plainBrief());
  }
  function plainBrief() {
    var lines = ["Dear Suzete,", "", "I would love to commission something made only for me. Here is what I have in mind.", ""];
    if (value("story")) lines.push(value("story"), "");
    briefRows().forEach(function (r) { lines.push(r[0] + ": " + r[1]); });
    lines.push("", "With warm wishes,", fullName(), value("email"));
    if (value("phone")) lines.push(value("phone"));
    if (value("found")) lines.push("", "Found the studio through: " + value("found"));
    if (cameFrom) lines.push("(Started from: " + cameFrom + ")");
    return lines.join("\n");
  }

  document.getElementById("pj-copy").addEventListener("click", function () {
    var btn = this;
    var done = function () { btn.textContent = "Copied. Paste it into an email to " + EMAIL; };
    if (navigator.clipboard) navigator.clipboard.writeText(plainBrief()).then(done, function () {});
    else {
      var ta = document.createElement("textarea");
      ta.value = plainBrief(); document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); done(); } catch (e) { /* ignore */ }
      document.body.removeChild(ta);
    }
  });

  // ---------- start
  var params = new URLSearchParams(window.location.search);
  var prior = saved();
  var preset = false;
  ["make", "moment", "for"].forEach(function (p) {
    if (params.get(p) && tick(p, params.get(p))) preset = true;
  });
  if (params.get("from")) cameFrom = params.get("from");

  if (prior && !preset && (prior.make || prior.story || prior.first)) {
    document.getElementById("pj-resume").hidden = false;
  }
  show(0, false);
})();
