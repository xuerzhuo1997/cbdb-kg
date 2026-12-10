(function () {
  "use strict";

  var T = {
    title: "\u4eba\u7269\u77e5\u8bc6\u56fe\u8c31",
    sub: "\u6838\u5fc3\u4e09\u5143\u7ec4 \u00b7 \u6309\u540d\u79f0\u5c55\u793a\u4e00\u5ea6\u90bb\u57df",
    search: "\u641c\u7d22\u4eba\u7269\u6216\u5b9e\u4f53\uff0c\u4f8b\u5982\u6731\u71b9",
    lead: "\u9009\u5b9a\u4e00\u4e2a\u540d\u79f0\u540e\uff0c\u5c55\u5f00\u5b83\u7684\u4e00\u5ea6\u8fde\u63a5",
    back: "\u8fd4\u56de\u641c\u7d22",
    gateRels: "\u5341\u4e8c\u79cd\u5173\u7cfb",
    gatePeople: "\u4ece\u8fd9\u4e9b\u540d\u5b57\u5f00\u59cb",
    random: "\u968f\u673a\u4eba\u7269",
    fit: "\u9002\u5e94\u753b\u5e03",
    rels: "\u5173\u7cfb\u7b5b\u9009",
    tops: "\u8fde\u63a5\u6700\u591a\u7684\u4eba\u7269",
    out: "\u51fa",
    inn: "\u5165",
    rel: "\u5173\u7cfb",
    other: "\u5bf9\u65b9",
    hint: "\u62d6\u52a8\u5e73\u79fb \u00b7 \u6eda\u8f6e\u7f29\u653e \u00b7 \u70b9\u51fb\u8282\u70b9\u6362\u4e2d\u5fc3",
    more: "\u6bcf\u7c7b\u5173\u7cfb\u5728\u56fe\u4e0a\u6700\u591a\u753b 6 \u4e2a\u90bb\u5c45\uff0c\u5176\u4f59\u5728\u53f3\u4fa7\u5217\u8868",
    note: "\u6570\u636e\u6765\u81ea data/kg_core/\u4e09\u5143\u7ec4.csv\u3002\u8fd9\u5f20\u8868\u53ea\u6709\u540d\u79f0\uff0c\u6ca1\u6709 c_personid\uff0c\u540c\u540d\u4f1a\u8fde\u5728\u540c\u4e00\u4e2a\u70b9\u4e0a\u3002",
    degree: "\u5ea6",
    entities: "\u4e2a\u4e0d\u540c\u540d\u79f0",
    triples: "\u6761\u4e09\u5143\u7ec4",
    shown: "\u56fe\u4e0a\u663e\u793a",
    hidden: "\u672a\u753b\u51fa",
    empty: "\u6ca1\u6709\u5339\u914d\u7684\u4e09\u5143\u7ec4"
  };

  var REL_ORDER = [
    "\u7c4d\u8d2f", "\u4efb\u804c", "\u5e08\u4ece", "\u540c\u50da", "\u4ea4\u5f80", "\u53c2\u4e0e",
    "\u521b\u4f5c", "\u96b6\u5c5e\u4e8e", "\u53d1\u751f\u4e8e", "\u5c5e\u4e8e", "\u6d3b\u8dc3\u4e8e", "\u4eb2\u5c5e"
  ];
  var REL_COLOR = {
    "\u7c4d\u8d2f": "#5f8f6e",
    "\u4efb\u804c": "#b58a3c",
    "\u5e08\u4ece": "#c4623a",
    "\u540c\u50da": "#6d7c8a",
    "\u4ea4\u5f80": "#3e6f97",
    "\u53c2\u4e0e": "#7d5e8c",
    "\u521b\u4f5c": "#2f7f7a",
    "\u96b6\u5c5e\u4e8e": "#5d7d55",
    "\u53d1\u751f\u4e8e": "#9a4e68",
    "\u5c5e\u4e8e": "#8d6b45",
    "\u6d3b\u8dc3\u4e8e": "#a68420",
    "\u4eb2\u5c5e": "#9a4545"
  };
  var PERSON_OUT = {
    "\u7c4d\u8d2f": 1, "\u4efb\u804c": 1, "\u5e08\u4ece": 1, "\u540c\u50da": 1, "\u4ea4\u5f80": 1,
    "\u53c2\u4e0e": 1, "\u521b\u4f5c": 1, "\u6d3b\u8dc3\u4e8e": 1, "\u4eb2\u5c5e": 1
  };
  var PER_REL = 6;

  var triples = (window.KG && window.KG.triples) || [];
  var adj = new Map();
  var relCount = {};
  triples.forEach(function (row) {
    var h = row[0], r = row[1], t = row[2];
    relCount[r] = (relCount[r] || 0) + 1;
    if (!adj.has(h)) adj.set(h, []);
    if (!adj.has(t)) adj.set(t, []);
    adj.get(h).push({ n: t, r: r, out: true });
    adj.get(t).push({ n: h, r: r, out: false });
  });

  function isPerson(name) {
    var edges = adj.get(name) || [];
    for (var i = 0; i < edges.length; i++) {
      if (edges[i].out && PERSON_OUT[edges[i].r]) return true;
    }
    return false;
  }

  var persons = [];
  adj.forEach(function (edges, name) {
    if (isPerson(name)) persons.push({ name: name, d: edges.length });
  });
  persons.sort(function (a, b) { return b.d - a.d || (a.name < b.name ? -1 : 1); });

  var enabled = {};
  REL_ORDER.forEach(function (r) { enabled[r] = true; });
  Object.keys(relCount).forEach(function (r) { if (!(r in enabled)) enabled[r] = true; });

  var center = "";

  var canvas = document.getElementById("cv");
  var ctx = canvas.getContext("2d");
  var nodes = [];
  var hover = null;
  var scale = 1;
  var panX = 0;
  var panY = 0;
  var drag = null;
  var suggestIndex = 0;

  document.getElementById("title").textContent = "CBDB " + T.title;
  document.title = "CBDB " + T.title;
  document.getElementById("subtitle").textContent = T.sub;
  document.getElementById("q").placeholder = T.search;
  document.getElementById("random").textContent = T.random;
  document.getElementById("gate-random").textContent = T.random;
  document.getElementById("back").textContent = T.back;
  document.getElementById("fit").textContent = T.fit;
  document.getElementById("rel-heading").textContent = T.rels;
  document.getElementById("top-heading").textContent = T.tops;
  document.getElementById("th-dir").textContent = "";
  document.getElementById("th-rel").textContent = T.rel;
  document.getElementById("th-other").textContent = T.other;
  document.getElementById("hint").textContent = T.hint;
  document.getElementById("footnote").textContent = T.note;
  document.getElementById("totals").textContent =
    triples.length.toLocaleString() + " " + T.triples + "\n" +
    adj.size.toLocaleString() + " " + T.entities;

  var relBox = document.getElementById("rels");
  var relNames = REL_ORDER.filter(function (r) { return relCount[r]; });
  Object.keys(relCount).forEach(function (r) {
    if (relNames.indexOf(r) < 0) relNames.push(r);
  });
  relNames.forEach(function (r) {
    var label = document.createElement("label");
    label.className = "rel";
    var box = document.createElement("input");
    box.type = "checkbox";
    box.checked = true;
    box.addEventListener("change", function () {
      enabled[r] = box.checked;
      render();
    });
    var sw = document.createElement("i");
    sw.className = "swatch";
    sw.style.background = REL_COLOR[r] || "#888";
    var name = document.createElement("span");
    name.textContent = r;
    var em = document.createElement("em");
    em.textContent = String(relCount[r]);
    label.appendChild(box);
    label.appendChild(sw);
    label.appendChild(name);
    label.appendChild(em);
    relBox.appendChild(label);
  });

  var topBox = document.getElementById("tops");
  persons.slice(0, 18).forEach(function (p) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "person";
    btn.dataset.name = p.name;
    btn.innerHTML = "<b></b><span></span>";
    btn.querySelector("b").textContent = p.name;
    btn.querySelector("span").textContent = String(p.d);
    btn.addEventListener("click", function () { focus(p.name); });
    topBox.appendChild(btn);
  });

  document.getElementById("gate-title").textContent = T.title;
  document.getElementById("gate-lead").textContent = T.lead;
  document.getElementById("gate-rel-heading").textContent = T.gateRels;
  document.getElementById("gate-people-heading").textContent = T.gatePeople;
  document.getElementById("gate-foot").textContent =
    triples.length.toLocaleString() + " " + T.triples + " \u00b7 " +
    adj.size.toLocaleString() + " " + T.entities;
  var gateRels = document.getElementById("gate-rels");
  relNames.forEach(function (r) {
    var chip = document.createElement("span");
    chip.className = "chip";
    var sw = document.createElement("i");
    sw.style.background = REL_COLOR[r] || "#888";
    var name = document.createElement("span");
    name.textContent = r;
    var em = document.createElement("em");
    em.textContent = Number(relCount[r]).toLocaleString();
    chip.appendChild(sw);
    chip.appendChild(name);
    chip.appendChild(em);
    gateRels.appendChild(chip);
  });
  var gatePeople = document.getElementById("gate-people");
  persons.slice(0, 12).forEach(function (p) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "name-pill";
    btn.textContent = p.name;
    btn.addEventListener("click", function () { focus(p.name); });
    gatePeople.appendChild(btn);
  });

  function colorOf(rel) { return REL_COLOR[rel] || "#666"; }

  function layout() {
    var edges = (adj.get(center) || []).filter(function (e) { return enabled[e.r] !== false; });
    var byName = {};
    edges.forEach(function (e) {
      if (!byName[e.n]) byName[e.n] = { n: e.n, rels: [], dirByRel: {} };
      var item = byName[e.n];
      if (item.rels.indexOf(e.r) < 0) item.rels.push(e.r);
      if (!item.dirByRel[e.r]) item.dirByRel[e.r] = [];
      var dir = e.out ? "out" : "in";
      if (item.dirByRel[e.r].indexOf(dir) < 0) item.dirByRel[e.r].push(dir);
    });
    var groups = {};
    Object.keys(byName).forEach(function (name) {
      var item = byName[name];
      item.rels.sort(function (a, b) { return relNames.indexOf(a) - relNames.indexOf(b); });
      item.r = item.rels[0];
      item.dirs = item.dirByRel[item.r];
      if (!groups[item.r]) groups[item.r] = [];
      groups[item.r].push(item);
    });
    var active = relNames.filter(function (r) { return groups[r] && groups[r].length; });
    var weights = active.map(function (r) { return Math.sqrt(Math.min(groups[r].length, 36)); });
    var weightSum = weights.reduce(function (s, w) { return s + w; }, 0) || 1;
    var angle = -Math.PI / 2;
    nodes = [];
    var hidden = 0;
    active.forEach(function (r, gi) {
      var all = groups[r].slice().sort(function (a, b) { return a.n.length - b.n.length || (a.n < b.n ? -1 : 1); });
      var shown = all.slice(0, PER_REL);
      hidden += all.length - shown.length;
      var span = (weights[gi] / weightSum) * Math.PI * 2;
      shown.forEach(function (item, i) {
        var a = angle + span * ((i + 0.5) / shown.length);
        var ring = 210 + (i % 3) * 46;
        nodes.push({
          name: item.n,
          rel: r,
          dirs: item.dirs,
          x: Math.cos(a) * ring,
          y: Math.sin(a) * ring,
          a: a,
          extra: i === shown.length - 1 ? all.length - shown.length : 0
        });
      });
      if (shown.length) {
        nodes.push({
          labelOnly: true,
          rel: r,
          x: Math.cos(angle + span / 2) * 128,
          y: Math.sin(angle + span / 2) * 128,
          a: angle + span / 2
        });
      }
      angle += span;
    });
    return { shown: nodes.filter(function (n) { return !n.labelOnly; }).length, hidden: hidden, total: edges.length };
  }

  function resize() {
    var stage = canvas.parentElement;
    var dpr = window.devicePixelRatio || 1;
    canvas.width = Math.max(1, stage.clientWidth) * dpr;
    canvas.height = Math.max(1, stage.clientHeight) * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function fit() {
    resize();
    var w = canvas.clientWidth;
    var h = canvas.clientHeight;
    var maxR = 280;
    nodes.forEach(function (n) {
      if (n.labelOnly) return;
      maxR = Math.max(maxR, Math.hypot(n.x, n.y) + 90);
    });
    scale = Math.min(w, h) * 0.46 / maxR;
    panX = w / 2;
    panY = h / 2;
  }

  function world(sx, sy) {
    return { x: (sx - panX) / scale, y: (sy - panY) / scale };
  }

  function pillSize(name) {
    ctx.font = "13px Microsoft YaHei, sans-serif";
    var text = name.length > 12 ? name.slice(0, 11) + "\u2026" : name;
    var w = Math.min(168, Math.max(54, ctx.measureText(text).width + 18));
    return { w: w, h: 28, text: text };
  }

  function hit(px, py) {
    for (var i = nodes.length - 1; i >= 0; i--) {
      var n = nodes[i];
      if (n.labelOnly) continue;
      var s = pillSize(n.name);
      if (Math.abs(px - n.x) <= s.w / 2 && Math.abs(py - n.y) <= s.h / 2) return n;
    }
    var c = pillSize(center);
    c.w += 16;
    c.h += 8;
    if (Math.abs(px) <= c.w / 2 && Math.abs(py) <= c.h / 2) return { name: center, center: true };
    return null;
  }

  function draw() {
    var w = canvas.clientWidth;
    var h = canvas.clientHeight;
    ctx.clearRect(0, 0, w, h);
    ctx.save();
    ctx.translate(panX, panY);
    ctx.scale(scale, scale);

    nodes.forEach(function (n) {
      if (n.labelOnly || !n.dirs) return;
      var incoming = n.dirs.indexOf("in") >= 0 && n.dirs.indexOf("out") < 0;
      var x2 = n.x, y2 = n.y, x1 = 0, y1 = 0;
      if (incoming) { var tmp = x1; x1 = x2; x2 = tmp; tmp = y1; y1 = y2; y2 = tmp; }
      var dx = x2 - x1, dy = y2 - y1;
      var L = Math.hypot(dx, dy) || 1;
      var padA = incoming ? 18 : 46;
      var padB = incoming ? 46 : 18;
      var ax = x1 + dx / L * padA;
      var ay = y1 + dy / L * padA;
      var bx = x2 - dx / L * padB;
      var by = y2 - dy / L * padB;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(bx, by);
      ctx.strokeStyle = colorOf(n.rel);
      ctx.globalAlpha = hover && hover.name !== n.name && hover.name !== center ? 0.28 : 0.9;
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.beginPath();
      var ux = dx / L, uy = dy / L;
      ctx.moveTo(bx, by);
      ctx.lineTo(bx - ux * 8 - uy * 4, by - uy * 8 + ux * 4);
      ctx.lineTo(bx - ux * 8 + uy * 4, by - uy * 8 - ux * 4);
      ctx.closePath();
      ctx.fillStyle = colorOf(n.rel);
      ctx.fill();
      ctx.globalAlpha = 1;
    });

    nodes.forEach(function (n) {
      if (!n.labelOnly) return;
      ctx.font = "12px Microsoft YaHei, sans-serif";
      ctx.fillStyle = colorOf(n.rel);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(n.rel, n.x, n.y);
    });

    var cs = pillSize(center);
    roundRect(-cs.w / 2 - 8, -cs.h / 2 - 4, cs.w + 16, cs.h + 8, 8, "#8f3d32", "#fff");
    ctx.fillStyle = "#fff";
    ctx.font = "600 16px Microsoft YaHei, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(center.length > 10 ? center.slice(0, 9) + "\u2026" : center, 0, 0);

    nodes.forEach(function (n) {
      if (n.labelOnly) return;
      var s = pillSize(n.name);
      var on = hover && hover.name === n.name;
      roundRect(n.x - s.w / 2, n.y - s.h / 2, s.w, s.h, 7, on ? "#fff7f2" : "#fffdf9", colorOf(n.rel));
      ctx.fillStyle = "#241f1c";
      ctx.font = "13px Microsoft YaHei, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(s.text, n.x, n.y);
      if (n.extra > 0) {
        ctx.fillStyle = "#6f675f";
        ctx.font = "11px Microsoft YaHei, sans-serif";
        ctx.fillText("+" + n.extra, n.x, n.y + 20);
      }
    });
    ctx.restore();
  }

  function roundRect(x, y, w, h, r, fill, stroke) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1.4;
    ctx.stroke();
  }

  function renderList(info) {
    document.getElementById("focus-name").textContent = center;
    var edges = adj.get(center) || [];
    var outN = 0, inN = 0;
    edges.forEach(function (e) { if (e.out) outN++; else inN++; });
    document.getElementById("focus-meta").textContent =
      T.degree + " " + edges.length + " \u00b7 " + T.out + " " + outN + " \u00b7 " + T.inn + " " + inN +
      " \u00b7 " + T.shown + " " + info.shown + (info.hidden ? " \u00b7 " + T.hidden + " " + info.hidden : "");
    var body = document.getElementById("triples");
    var rows = edges.filter(function (e) { return enabled[e.r] !== false; });
    rows.sort(function (a, b) {
      return relNames.indexOf(a.r) - relNames.indexOf(b.r) || (a.n < b.n ? -1 : 1);
    });
    if (!rows.length) {
      body.innerHTML = "<tr><td colspan='3'>" + T.empty + "</td></tr>";
      return;
    }
    body.innerHTML = rows.map(function (e) {
      var dir = e.out ? T.out : T.inn;
      return "<tr class='row' data-name='" + escapeAttr(e.n) + "'><td class='dir'>" + dir +
        "</td><td>" + escapeHtml(e.r) + "</td><td>" + escapeHtml(e.n) + "</td></tr>";
    }).join("");
  }

  function escapeHtml(s) {
    return s.replace(/[&<>]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]; });
  }
  function escapeAttr(s) {
    return escapeHtml(s).replace(/"/g, "&quot;");
  }

  function markTop() {
    Array.prototype.forEach.call(document.querySelectorAll("#tops .person"), function (btn) {
      btn.classList.toggle("on", btn.dataset.name === center);
    });
  }

  function render() {
    var info = layout();
    fit();
    draw();
    renderList(info);
    markTop();
  }

  function focus(name) {
    if (!adj.has(name)) return;
    center = name;
    history.replaceState(null, "", "#" + encodeURIComponent(name));
    hideSuggest();
    document.getElementById("q").value = "";
    document.getElementById("gq").value = "";
    showExplorer();
  }

  function showExplorer() {
    var wasGate = document.body.classList.contains("gate");
    document.body.classList.remove("gate");
    if (wasGate) requestAnimationFrame(render);
    else render();
  }

  function showGate() {
    document.body.classList.add("gate");
    history.replaceState(null, "", location.pathname + location.search);
    hideSuggest();
    document.getElementById("q").value = "";
    document.getElementById("gq").value = "";
    document.getElementById("gq").focus();
  }

  function hideSuggest() {
    document.getElementById("suggest").style.display = "none";
    document.getElementById("gsuggest").style.display = "none";
  }

  function fillSuggest(q, box) {
    q = q.trim();
    if (!q) { box.style.display = "none"; return; }
    var hits = [];
    adj.forEach(function (edges, name) {
      if (name.indexOf(q) >= 0) hits.push({ name: name, d: edges.length, person: isPerson(name) });
    });
    hits.sort(function (a, b) {
      var as = a.name.indexOf(q) === 0 ? 0 : 1;
      var bs = b.name.indexOf(q) === 0 ? 0 : 1;
      return as - bs || (b.person - a.person) || (b.d - a.d);
    });
    hits = hits.slice(0, 12);
    suggestIndex = 0;
    if (!hits.length) { box.style.display = "none"; return; }
    box.innerHTML = hits.map(function (h, i) {
      return "<button type='button' data-name='" + escapeAttr(h.name) + "'" + (i === 0 ? " class='active'" : "") +
        "><b>" + escapeHtml(h.name) + "</b><small>" + h.d + "</small></button>";
    }).join("");
    box.style.display = "block";
  }

  function bindSearch(input, box) {
    input.placeholder = T.search;
    input.addEventListener("input", function () { fillSuggest(input.value, box); });
    input.addEventListener("keydown", function (ev) {
      var buttons = box.querySelectorAll("button");
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        if (!buttons.length) return;
        ev.preventDefault();
        suggestIndex = (suggestIndex + (ev.key === "ArrowDown" ? 1 : -1) + buttons.length) % buttons.length;
        Array.prototype.forEach.call(buttons, function (b, i) { b.classList.toggle("active", i === suggestIndex); });
      } else if (ev.key === "Enter") {
        ev.preventDefault();
        if (buttons[suggestIndex]) focus(buttons[suggestIndex].dataset.name);
        else if (adj.has(input.value.trim())) focus(input.value.trim());
      } else if (ev.key === "Escape") hideSuggest();
    });
    box.addEventListener("click", function (ev) {
      var btn = ev.target.closest("button");
      if (btn) focus(btn.dataset.name);
    });
  }

  bindSearch(document.getElementById("q"), document.getElementById("suggest"));
  bindSearch(document.getElementById("gq"), document.getElementById("gsuggest"));
  function pickRandom() {
    if (!persons.length) return;
    focus(persons[Math.floor(Math.random() * persons.length)].name);
  }
  document.getElementById("random").addEventListener("click", pickRandom);
  document.getElementById("gate-random").addEventListener("click", pickRandom);
  document.getElementById("back").addEventListener("click", showGate);
  document.getElementById("fit").addEventListener("click", function () { fit(); draw(); });
  document.getElementById("triples").addEventListener("click", function (ev) {
    var tr = ev.target.closest("tr");
    if (tr && tr.dataset.name) focus(tr.dataset.name);
  });

  canvas.addEventListener("mousedown", function (ev) {
    drag = { x: ev.clientX, y: ev.clientY, panX: panX, panY: panY, moved: false };
    canvas.classList.add("dragging");
  });
  window.addEventListener("mousemove", function (ev) {
    if (drag) {
      var dx = ev.clientX - drag.x;
      var dy = ev.clientY - drag.y;
      if (dx * dx + dy * dy > 9) drag.moved = true;
      panX = drag.panX + dx;
      panY = drag.panY + dy;
      draw();
      return;
    }
    var rect = canvas.getBoundingClientRect();
    var p = world(ev.clientX - rect.left, ev.clientY - rect.top);
    var next = hit(p.x, p.y);
    var prev = hover && hover.name;
    hover = next;
    canvas.style.cursor = next ? "pointer" : "grab";
    if ((next && next.name) !== prev) {
      draw();
      Array.prototype.forEach.call(document.querySelectorAll("#triples tr"), function (tr) {
        tr.classList.toggle("on", next && tr.dataset.name === next.name);
      });
    }
  });
  window.addEventListener("mouseup", function (ev) {
    if (!drag) return;
    var moved = drag.moved;
    drag = null;
    canvas.classList.remove("dragging");
    if (moved) return;
    var rect = canvas.getBoundingClientRect();
    var p = world(ev.clientX - rect.left, ev.clientY - rect.top);
    var n = hit(p.x, p.y);
    if (n && !n.center && n.name !== center) focus(n.name);
  });
  canvas.addEventListener("wheel", function (ev) {
    ev.preventDefault();
    var rect = canvas.getBoundingClientRect();
    var mx = ev.clientX - rect.left;
    var my = ev.clientY - rect.top;
    var next = scale * (ev.deltaY < 0 ? 1.08 : 0.92);
    next = Math.max(0.25, Math.min(3.2, next));
    panX = mx - (mx - panX) * (next / scale);
    panY = my - (my - panY) * (next / scale);
    scale = next;
    draw();
  }, { passive: false });
  window.addEventListener("resize", function () {
    if (document.body.classList.contains("gate")) return;
    fit();
    draw();
  });

  var boot = "";
  if (location.hash.length > 1) {
    try { boot = decodeURIComponent(location.hash.slice(1)); } catch (e) { boot = location.hash.slice(1); }
  }
  if (adj.has(boot)) {
    center = boot;
    document.body.classList.remove("gate");
    requestAnimationFrame(render);
  } else {
    document.getElementById("gq").focus();
  }
})();
