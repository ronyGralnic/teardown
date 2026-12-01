/* =========================================================================
   Teardown · item renderer (v2, "the analyst's investigation room")
   Reads window.DESK_ITEM (./data.js, generated from item.json). Nothing here is item-specific.
   Stations ("evidence"): hero case file → trailer → minute (the case) → company → canvas → unit
   → risk → moat → breaks → build → rebuild → takeaways (bottom line) → docs.
   Each station: number + business name + professional tag + one-line question, a collapsible
   "how to do it yourself", the body, and a hook that pulls the reader into the next station.
   Markup on top of Desk.rich: ==highlighter== and ||redacted|| (revealed on scroll).
   Shared maths (unit economics, slate simulation) mirror tools/econ.py exactly.
   ========================================================================= */
(function(){
  "use strict";
  var h = Desk.h, rich = Desk.rich;
  var REDUCED = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var NS = "http://www.w3.org/2000/svg";
  var root = document.getElementById("item");

  /* ---------- helpers ---------- */
  function s(tag, attrs){
    var el = document.createElementNS(NS, tag), k;
    for (k in attrs || {}) if (attrs[k] != null) el.setAttribute(k, attrs[k]);
    for (var i = 2; i < arguments.length; i++){ var c = arguments[i]; if (c == null) continue;
      if (Array.isArray(c)) c.forEach(function(x){ if (x) el.append(x); }); else el.append(c.nodeType ? c : document.createTextNode(String(c))); }
    return el;
  }
  /* ==highlight== and ||redacted|| on top of Desk.rich */
  function rx(text){
    var frag = document.createDocumentFragment(); if (text == null) return frag;
    String(text).split(/(==[^=]+==|\|\|[^|]+\|\|)/).forEach(function(part){
      if (!part) return;
      if (part.slice(0, 2) === "==") frag.append(h("mark", {class:"hl"}, rich(part.slice(2, -2))));
      else if (part.slice(0, 2) === "||") frag.append(h("span", {class:"rd"}, h("span", null, rich(part.slice(2, -2)))));
      else frag.append(rich(part));
    });
    return frag;
  }
  function add(el){ for (var i = 1; i < arguments.length; i++){ var c = arguments[i]; if (c != null && c !== false) el.append(c); } return el; }
  function P(text, cls){ return h("p", cls ? {class:cls} : null, rx(text)); }
  function inView(el, cb, margin){
    if (REDUCED || !("IntersectionObserver" in window)) { setTimeout(function(){ cb(el); }, 0); return; }
    var io = new IntersectionObserver(function(es){ es.forEach(function(e){ if (e.isIntersecting){ io.disconnect(); cb(el); } }); }, {rootMargin: margin || "0px 0px -15% 0px"});
    io.observe(el);
  }
  function reveal(el){ inView(el, function(x){ x.classList.add("in"); }); return el; }
  function onWidth(el, draw){
    var last = -1;
    function go(){ var w = Math.round(el.clientWidth); if (w && w !== last){ last = w; draw(w); } }
    if ("ResizeObserver" in window) new ResizeObserver(go).observe(el); else window.addEventListener("resize", go);
    setTimeout(go, 0);
  }
  function tween(from, to, ms, step){
    if (REDUCED || ms <= 0){ step(to); return; }
    var t0 = performance.now();
    function f(now){ var k = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - k, 3); step(from + (to - from) * e); if (k < 1) requestAnimationFrame(f); }
    requestAnimationFrame(f);
  }
  function countUp(el, c){       // c: {pre, n, suf, dec, txt}
    var dec = c.dec || 0, fin = c.txt || (c.pre || "") + c.n.toFixed(dec) + (c.suf || "");
    el.textContent = (c.pre || "") + (0).toFixed(dec) + (c.suf || "");
    inView(el, function(){ tween(0, c.n, 1300, function(v){ el.textContent = (c.pre || "") + v.toFixed(dec) + (c.suf || ""); });
      setTimeout(function(){ el.textContent = fin; }, REDUCED ? 0 : 1350); });
  }
  function money(v, dec){ var a = Math.abs(v), sg = v < 0 ? "−" : ""; return a >= 1000 ? sg + "$" + (a / 1000).toFixed(dec == null ? 1 : dec) + "bn" : sg + "$" + a.toFixed(dec == null ? 0 : dec) + "m"; }
  function usd(v, dec){ return (v < 0 ? "−$" : "$") + Math.abs(v).toFixed(dec == null ? 0 : dec); }
  function pct(v, dec){ return (v * 100).toFixed(dec == null ? 0 : dec) + "%"; }
  function ltr(txt, cls){ return h("bdi", {dir:"ltr", class:cls || null}, txt); }
  function seg(options, value, onPick, label){
    var g = h("div", {class:"seg", role:"radiogroup", "aria-label":label || ""});
    var pill = h("span", {class:"seg-pill", "aria-hidden":"true"}); g.append(pill);
    function place(){ var on = g.querySelector('[aria-checked="true"]'); if (!on) return;
      pill.style.width = on.offsetWidth + "px"; pill.style.height = on.offsetHeight + "px";
      pill.style.transform = "translate(" + (on.offsetLeft - 4) + "px," + (on.offsetTop - 4) + "px)"; }
    options.forEach(function(o){
      var b = h("button", {type:"button", role:"radio", "aria-checked": o.id === value ? "true" : "false", "data-v":o.id, onclick:function(){
        g.querySelectorAll("button").forEach(function(x){ x.setAttribute("aria-checked", x === b ? "true" : "false"); }); place(); onPick(o.id); }}, o.label);
      g.append(b);
    });
    setTimeout(place, 30); window.addEventListener("resize", place);
    return g;
  }
  function slider(cfg, onInput){
    var id = "r-" + cfg.id + "-" + Math.random().toString(36).slice(2, 7);
    var out = h("output", {for:id, class:"val", dir:"ltr"});
    var inp = h("input", {type:"range", id:id, min:cfg.min, max:cfg.max, step:cfg.step, value:cfg.v});
    function show(){ out.textContent = cfg.fmt ? cfg.fmt(+inp.value) : inp.value;
      inp.style.setProperty("--p", ((inp.value - cfg.min) / (cfg.max - cfg.min) * 100) + "%"); }
    inp.addEventListener("input", function(){ show(); onInput(+inp.value); });
    show();
    var wrap = h("div", {class:"sl"},
      h("div", {class:"sl-top"}, h("label", {for:id}, rich(cfg.plain || cfg.label)), out), inp,
      cfg.tag ? h("span", {class:"sl-tag"}, rich(cfg.tag)) : null);
    wrap.set = function(v){ inp.value = v; show(); };
    return wrap;
  }

  /* ---------- icon set (original, stroke-based) ---------- */
  var I = {
    box:'<svg viewBox="0 0 24 24"><path d="M3 7l9-4 9 4-9 4z"/><path d="M3 7v10l9 4 9-4V7M12 11v10"/></svg>',
    calc:'<svg viewBox="0 0 24 24"><rect x="5" y="2" width="14" height="20" rx="2"/><path d="M8 6h8M8 11h2M12 11h2M8 15h2M12 15h2M8 19h2M12 19h4"/></svg>',
    dice:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="8" cy="8" r="1.3"/><circle cx="16" cy="16" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="16" cy="8" r="1.3"/><circle cx="8" cy="16" r="1.3"/></svg>',
    castle:'<svg viewBox="0 0 24 24"><path d="M4 21V9h3V6h2v3h2V6h2v3h2V6h2v3h3v12z"/><path d="M10 21v-4a2 2 0 0 1 4 0v4"/></svg>',
    crack:'<svg viewBox="0 0 24 24"><path d="M12 2l-2 6 4 3-3 5 2 6"/></svg>',
    wrench:'<svg viewBox="0 0 24 24"><path d="M14.7 6.3a4 4 0 0 0 5 5L21 13l-8 8-2-2 6.5-6.5a4 4 0 0 1-5-5L10 5 8 7 6 5l3-3z"/></svg>',
    check:'<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    x:'<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    info:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>',
    doc:'<svg viewBox="0 0 24 24"><path d="M6 2h9l5 5v15H6z"/><path d="M14 2v6h6M9 13h8M9 17h6"/></svg>',
    play:'<svg viewBox="0 0 24 24"><path d="M8 5l11 7-11 7z"/></svg>',
    dollar:'<svg viewBox="0 0 24 24"><path d="M12 2v20M17 6.5c-1-1.5-3-2.5-5-2.5-2.8 0-4.5 1.5-4.5 3.5 0 4.8 10 2.5 10 8 0 2-2 3.5-5 3.5-2.4 0-4.5-1-5.5-2.8"/></svg>',
    tv:'<svg viewBox="0 0 24 24"><rect x="2" y="5" width="20" height="13" rx="2"/><path d="M8 21h8M9 2l3 3 3-3"/></svg>',
    people:'<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6.5 6.5-6.5s6.5 2.9 6.5 6.5"/><circle cx="17.5" cy="9" r="2.6"/><path d="M16 13.7c3 0 5.5 2.4 5.5 5.5"/></svg>',
    gauge:'<svg viewBox="0 0 24 24"><path d="M4 18a9 9 0 1 1 16 0"/><path d="M12 15l5-6"/><circle cx="12" cy="15" r="1.5"/></svg>',
    spark:'<svg viewBox="0 0 24 24"><path d="M12 2v5M12 17v5M2 12h5M17 12h5M5 5l3.5 3.5M15.5 15.5L19 19M19 5l-3.5 3.5M8.5 15.5L5 19"/></svg>',
    flag:'<svg viewBox="0 0 24 24"><path d="M5 21V4M5 4h11l-2 4 2 4H5"/></svg>',
    eye:'<svg viewBox="0 0 24 24"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
    film:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 3v18M17 3v18M3 8h4M3 12h4M3 16h4M17 8h4M17 12h4M17 16h4"/></svg>',
    brain:'<svg viewBox="0 0 24 24"><path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 1V5a3 3 0 0 0-3-1zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 1"/></svg>',
    help:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 0 1 4.8 1c0 1.7-2.3 2-2.3 3.5M12 17v.5"/></svg>',
    arrow:'<svg viewBox="0 0 24 24"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
    arrowR:'<svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    pin:'<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="5"/><path d="M12 13v8"/></svg>',
    magnet:'<svg viewBox="0 0 24 24"><path d="M6 3v8a6 6 0 0 0 12 0V3h-4v8a2 2 0 0 1-4 0V3z"/><path d="M6 7h4M14 7h4"/></svg>',
    clock:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    search:'<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>'
  };
  function icon(n, cls){ var sp = h("span", {class:"ico " + (cls || ""), "aria-hidden":"true"}); sp.innerHTML = I[n] || I.info; return sp; }
  function ytMark(){ return h("span", {class:"yt-mark", "aria-hidden":"true"}, icon("play")); }

  /* ================================================================ */
  /* shared maths: identical to tools/econ.py                         */
  /* ================================================================ */
  var Econ = window.TeardownEcon = {
    unit: function(v){
      var contrib = v.arpu * v.margin, life = 1 / v.churn, ltv = contrib / v.churn;
      var payback = contrib > 0 ? v.cac / contrib : Infinity;
      var curve = [], acc = -v.cac, be = null;
      for (var m = 0; m <= 60; m++){
        if (m > 0) acc += contrib * Math.pow(1 - v.churn, m - 1);
        curve.push(acc);
        if (be === null && m > 0 && acc >= 0) be = m;
      }
      return {contrib:contrib, life:life, ltv:ltv, ratio: v.cac > 0 ? ltv / v.cac : Infinity, payback:payback, curve:curve, breakeven:be};
    },
    rng: function(seed){
      var a = seed >>> 0;
      return function(){ a = (a + 0x6D2B79F5) >>> 0; var t = a;
        t = Math.imul(t ^ (t >>> 15), t | 1); t = (t + Math.imul(t ^ (t >>> 7), t | 61)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    },
    draws: function(seed, seasons, n){
      var r = Econ.rng(seed), out = [];
      for (var k = 0; k < seasons; k++){ var row = []; for (var i = 0; i < n; i++) row.push([r(), r()]); out.push(row); }
      return out;
    },
    season: function(row, p){
      var rev = 0, hits = 0, shows = [];
      row.forEach(function(u){
        var hit = u[0] < p.hit, r = hit ? p.revHit * (0.6 + 0.8 * u[1]) : p.revFlop * (0.4 + 1.2 * u[1]);
        rev += r; if (hit) hits++; shows.push({hit:hit, rev:r});
      });
      var n = row.length;
      return {rev:rev, hits:hits, shows:shows, studio: rev - n * p.budget, platform: p.share * rev - n * p.excl};
    },
    stats: function(arr){
      var a = arr.slice().sort(function(x, y){ return x - y; }), n = a.length, sum = 0, loss = 0;
      a.forEach(function(x){ sum += x; if (x < 0) loss++; });
      return {mean: sum / n, ploss: loss / n, p5: a[Math.floor(0.05 * (n - 1))], p95: a[Math.floor(0.95 * (n - 1))], min:a[0], max:a[n - 1]};
    },
    breakEvenHit: function(p){
      var st = (p.budget - p.revFlop) / (p.revHit - p.revFlop);
      var pl = p.excl > 0 ? (p.excl / p.share - p.revFlop) / (p.revHit - p.revFlop) : 0;
      return {studio: st, platform: Math.max(0, pl)};
    }
  };

  /* ================================================================ */
  var DEF = {
    minute:{name:"התיק", tag:"THE CASE"}, company:{name:"תיק החברה", tag:"COMPANY CARD"}, canvas:{name:"המודל", tag:"LEAN CANVAS"},
    unit:{name:"לקוחה אחת", tag:"UNIT ECONOMICS"}, risk:{name:"מבחן לחץ", tag:"STRESS TEST"}, moat:{name:"החפיר", tag:"MOAT"},
    breaks:{name:"לוח החקירה", tag:"BREAKPOINTS"}, build:{name:"ההצעה שלי", tag:"PR/FAQ"}, rebuild:{name:"עכשיו אתם חוקרים", tag:"REBUILD"},
    takeaways:{name:"השורה התחתונה", tag:"FINDINGS"}, docs:{name:"התיק המלא להורדה", tag:"MEMO"}
  };
  function fail(err){
    root.innerHTML = "";
    root.append(h("div", {class:"wrap loading"}, h("p", null, "לא הצלחנו לטעון את התיק."), h("p", {class:"small"}, String(err.message || err))));
    if (window.console) console.error(err);
  }

  function render(d){
    Desk.terms.init(d.glossary);
    document.title = d.title + " · Teardown";
    root.innerHTML = "";
    var ST = function(id){ return Object.assign({}, DEF[id] || {}, (d.stations || {})[id] || {}); };
    var order = ["minute", "company", "canvas", "unit", "risk", "moat", "breaks", "build", "rebuild", "takeaways", "docs"].filter(function(id){ return id === "minute" || id === "takeaways" || id === "docs" || d[id]; });
    var BODY = {minute:function(){ return minute(d.minute); }, company:function(){ return company(d.company); }, canvas:function(){ return canvas(d.canvas); },
      unit:function(){ return unitCalc(d.unit); }, risk:function(){ return riskEngine(d.risk); }, moat:function(){ return moat(d.moat); },
      breaks:function(){ return breaks(d.breaks); }, build:function(){ return build(d.build); }, rebuild:function(){ return rebuild(d.rebuild); },
      takeaways:function(){ return lessons(d); }, docs:function(){ return docs(d); }};
    var INTRO = {company:d.company && d.company.intro, canvas:d.canvas && d.canvas.intro, unit:d.unit && d.unit.intro, risk:d.risk && d.risk.intro,
      moat:d.moat && d.moat.intro, breaks:d.breaks && d.breaks.intro, build:d.build && d.build.intro, rebuild:d.rebuild && d.rebuild.intro, docs:d.docsIntro};
    var NARROW = {rebuild:1, docs:1};

    if (d.ticker) root.append(ticker(d.ticker));
    root.append(hero(d, order, ST));
    root.append(h("section", {class:"wrap", id:"open", "aria-label":"פתיחה"}, h("div", {class:"trailer"}, d.trailer.map(function(t){ return reveal(P(t)); }))));

    var rail = [{id:"open", title:"פתיחה"}];
    order.forEach(function(id, i){
      var st = ST(id), next = order[i + 1], nst = next ? ST(next) : null, T = d.teach && d.teach[id];
      var no = String(i).padStart(2, "0");
      rail.push({id:id, title:st.name});
      var head = h("header", {class:"st-head reveal-up"},
        h("div", {class:"st-meta"}, h("span", {class:"st-no", dir:"ltr"}, "EXHIBIT " + no), st.tag ? h("span", {class:"st-tag", dir:"ltr"}, st.tag) : null),
        h("h2", {id:id + "-h"}, st.name),
        st.q ? h("p", {class:"st-q"}, rx(st.q)) : null);
      reveal(head);
      var sec = h("section", {id:id, class:"sec sec-" + id, "aria-labelledby":id + "-h"},
        h("div", {class: NARROW[id] ? "wrap" : "wrap-wide"},
          head,
          INTRO[id] ? reveal(P(INTRO[id], "sec-intro reveal-up")) : null,
          T ? howto(T) : null,
          BODY[id](),
          next && d.hooks && d.hooks[id] ? hook(d.hooks[id], next, nst) : null));
      root.append(sec);
    });

    /* rail + progress */
    var railEl = document.getElementById("rail");
    if (railEl){
      railEl.innerHTML = ""; railEl.append(h("p", null, "INDEX"));
      rail.forEach(function(x){ railEl.append(h("a", {href:"#" + x.id, "data-s":x.id}, x.title)); });
      var links = railEl.querySelectorAll("a");
      var io = new IntersectionObserver(function(es){
        es.forEach(function(e){ if (e.isIntersecting) links.forEach(function(a){ a.classList.toggle("on", a.getAttribute("data-s") === e.target.id); }); });
      }, {rootMargin:"-30% 0px -60% 0px"});
      rail.forEach(function(x){ var el = document.getElementById(x.id); if (el) io.observe(el); });
    }
    var bar = document.querySelector(".progress i");
    if (bar){
      var upd = function(){ var de = document.documentElement, max = de.scrollHeight - de.clientHeight; bar.style.width = (max > 0 ? de.scrollTop / max * 100 : 0) + "%"; };
      window.addEventListener("scroll", upd, {passive:true}); upd();
    }
    document.querySelectorAll(".hl, .rd").forEach(function(el){ inView(el, function(x){ x.classList.add("on"); }, "0px 0px -20% 0px"); });
    if (location.hash){ var tgt = document.getElementById(location.hash.slice(1)); if (tgt) setTimeout(function(){ tgt.scrollIntoView(); }, 50); }
  }

  /* ---------- ticker strip ---------- */
  function ticker(items){
    function row(){ return h("div", {class:"tk-row"}, items.map(function(t){
      return h("span", {class:"tk " + (t.dir || "")}, h("b", null, t.k), " ", t.v, h("i", {"aria-hidden":"true"}, t.dir === "up" ? "▲" : t.dir === "down" ? "▼" : "■")); })); }
    return h("div", {class:"ticker", dir:"ltr", role:"marquee", "aria-label":"מספרי המפתח של התיק"}, h("div", {class:"tk-track"}, row(), row()));
  }

  /* ---------- how-to (collapsed) ---------- */
  function howto(T){
    return h("details", {class:"howto"},
      h("summary", null, icon("wrench"), "איך עושים את זה לבד?"),
      h("div", {class:"howto-b"},
        h("p", null, h("b", null, "מה עושים כאן: "), rx(T.what)),
        h("p", null, h("b", null, "למה עכשיו: "), rx(T.why)),
        h("p", null, h("b", null, "איך לבד: "), rx(T.how))));
  }

  /* ---------- hook: the cliffhanger into the next station ---------- */
  function hook(text, next, nst){
    var el = h("a", {class:"hook", href:"#" + next},
      h("span", {class:"hook-pin", "aria-hidden":"true"}),
      h("span", {class:"hook-q"}, rx(text)),
      h("span", {class:"hook-go"}, "הראיה הבאה: ", h("b", null, nst.name), " ", icon("arrow")));
    return reveal(el);
  }

  /* ================================================================ */
  /* hero: the case file                                               */
  /* ================================================================ */
  function hero(d, order, ST){
    var C = d.company || {};
    var idx = h("ol", {class:"cf-index"}, order.filter(function(id){ return id !== "docs"; }).map(function(id, i){
      return h("li", null, h("a", {href:"#" + id}, h("span", {class:"n", dir:"ltr"}, String(i).padStart(2, "0")), h("span", {class:"t"}, ST(id).name), h("span", {class:"dots"})));
    }));
    var subj = h("div", {class:"cf-subject"},
      h("span", {class:"cf-label"}, "נושא החקירה"),
      h("div", {class:"cf-name"}, ytMark(), h("b", null, C.short || C.name || "")),
      d.keyMetric ? h("div", {class:"cf-metric"}, h("b", {dir:"ltr"}, d.keyMetric.value), h("span", null, d.keyMetric.label)) : null,
      h("span", {class:"stamp", "aria-hidden":"true"}, "תיק פתוח"));
    return h("header", {class:"case wrap-wide"},
      h("div", {class:"cf"},
        h("div", {class:"cf-tab", dir:"ltr"}, "CASE FILE · TD/" + d.id),
        h("div", {class:"cf-body"},
          h("div", {class:"cf-main"},
            h("p", {class:"cf-kicker"}, h("span", null, d.domain), " · ", h("span", null, d.country), " · ", h("span", null, "The Economist, " + d.sourceDateLabel)),
            h("h1", null, d.title),
            h("p", {class:"sub"}, rx(d.subtitle)),
            h("div", {class:"facts"},
              h("span", null, icon("clock"), d.readingMinutes + " דקות קריאה"),
              h("span", null, icon("search"), (order.length - 1) + " ראיות"),
              h("span", null, icon("calc"), "2 מחשבונים, סימולציה אחת"))),
          h("aside", {class:"cf-side"}, subj, h("div", {class:"cf-idx"}, h("span", {class:"cf-label"}, "תוכן התיק"), idx)))),
      h("div", {class:"disclaimer"}, icon("info"), h("div", null, rich(d.disclaimer))));
  }

  /* ================================================================ */
  /* 00 the case: four exhibits, one under the other                   */
  /* ================================================================ */
  function minute(M){
    var list = h("div", {class:"exhibits"}, M.scenes.map(function(sc, i){
      var card = h("article", {class:"exh " + (i % 2 ? "alt" : "")},
        h("div", {class:"exh-viz"}, sceneViz(sc.viz)),
        h("div", {class:"exh-txt"},
          h("span", {class:"exh-k", dir:"auto"}, sc.kicker || ("ראיה " + (i + 1))),
          h("h3", null, sc.title),
          (sc.lines || [sc.text]).map(function(l, j){ return h("p", {style:{"--d":(j * 140 + 200) + "ms"}}, rx(l)); })));
      return reveal(card);
    }));
    return h("div", null, list);
  }
  function sceneViz(v){
    if (!v) return null;
    if (v.kind === "stat"){
      var m = String(v.v).match(/^([^0-9]*)([0-9.]+)(.*)$/), b = h("b", {dir:"ltr"}, v.v);
      if (m) countUp(b, {pre:m[1], n:parseFloat(m[2]), suf:m[3], dec:(m[2].split(".")[1] || "").length});
      return h("div", {class:"v-stat " + (v.tone || "")}, b, h("span", null, v.label));
    }
    if (v.kind === "bars"){
      var max = Math.max.apply(null, v.items.map(function(x){ return x.v; }));
      return reveal(h("div", {class:"v-bars"}, v.items.map(function(x){
        return h("div", {class:"vb" + (x.hl ? " hl" : "")}, h("span", {class:"vl"}, x.label),
          h("span", {class:"vt"}, h("i", {style:{"--w":(x.v / max * 100).toFixed(1) + "%"}})), h("b", {dir:"ltr"}, x.display));
      })));
    }
    if (v.kind === "double"){
      return reveal(h("div", {class:"v-double"},
        h("div", {class:"vd a"}, h("i", {style:{"--h":(v.from / v.to * 100) + "%"}}), h("small", {dir:"ltr"}, v.fromLabel)),
        h("div", {class:"vd b"}, h("i", {style:{"--h":"100%"}}), h("small", {dir:"ltr"}, v.toLabel)),
        h("span", {class:"vd-x", dir:"ltr"}, v.badge)));
    }
    return null;
  }

  /* ================================================================ */
  /* 01 company profile                                                */
  /* ================================================================ */
  function company(C){
    var head = h("div", {class:"pf-head"},
      h("div", {class:"pf-name"}, ytMark(), h("div", null, h("h3", null, C.name), h("p", null, rich(C.tagline)))),
      C.badges ? h("div", {class:"pf-badges"}, C.badges.map(function(b){ return h("span", null, b); })) : null);
    var rows = h("div", {class:"pf-rows"}, C.rows.map(function(r, i){
      return reveal(h("div", {class:"pf-row", style:{"--d":(i * 120) + "ms"}}, h("span", {class:"pf-k"}, icon(r.icon || "info"), r.k), h("p", null, rx(r.v))));
    }));
    var figs = h("div", {class:"vitals"}, C.figures.map(function(f, i){
      var num = h("b", {dir:"ltr"}, f.v);
      if (f.count) countUp(num, f.count);
      var base = f.cmp ? Math.max(f.vNum, f.cmp.v) : 1;
      var bars = f.cmp ? h("div", {class:"cmp"},
        h("span", {class:"cmp-row me"}, h("i", {style:{"--w":(f.vNum / base * 100).toFixed(1) + "%"}})),
        h("span", {class:"cmp-row them"}, h("i", {style:{"--w":(f.cmp.v / base * 100).toFixed(1) + "%"}})),
        h("small", null, rich(f.cmp.label))) : null;
      return reveal(h("div", {class:"vital", style:{"--d":(i * 110) + "ms"}}, num, h("span", {class:"vl"}, rich(f.short || f.label)), bars, h("span", {class:"src-chip"}, f.src)));
    }));
    return h("div", {class:"profile"}, head, rows, h("h3", {class:"sub-h"}, "המספרים"), figs,
      C.dollar ? dollar(C.dollar) : null, C.share ? shareChart(C.share) : null);
  }

  /* follow the dollar: persistent DOM so switching tabs animates smoothly */
  function dollar(D){
    var cur = D.modes[0], shown = {c:cur.creator};
    var cNum = h("b", {dir:"ltr"}), pNum = h("b", {dir:"ltr"});
    var cLab = h("span"), pLab = h("span"), srcLab = h("small");
    var pipeC = h("i", {class:"c"}), pipeP = h("i", {class:"p"});
    var coins = h("div", {class:"coins", "aria-hidden":"true"});
    for (var k = 0; k < 6; k++) coins.append(h("span", {style:{"--k":k}}));
    var up = h("div", {class:"fl-up"}, icon("film"), h("span"));
    var note = h("p", {class:"flow-note"});
    function apply(m){
      var from = shown.c;
      tween(from, m.creator, 650, function(v){
        var c = Math.round(v); cNum.textContent = "$" + c; pNum.textContent = "$" + (100 - c);
        pipeC.style.width = v + "%"; pipeP.style.width = (100 - v) + "%"; shown.c = v;
      });
      cLab.textContent = m.creatorLabel; pLab.textContent = m.platLabel; srcLab.textContent = m.srcLabel;
      up.classList.toggle("on", m.upfront != null);
      up.lastChild.innerHTML = ""; if (m.upfront) up.lastChild.append(rich(m.upfront));
      note.innerHTML = ""; note.append(rich(m.note));
      flow.classList.toggle("studio", m.id === "studio");
    }
    var flow = h("div", {class:"flow", "aria-live":"polite"},
      h("div", {class:"fl-src"}, icon("dollar"), h("b", {dir:"ltr"}, "$100"), srcLab),
      h("div", {class:"fl-pipe"}, pipeC, pipeP, coins),
      h("div", {class:"fl-out"}, h("div", {class:"fl-o c"}, cNum, cLab), h("div", {class:"fl-o p"}, pNum, pLab)),
      up);
    var picker = seg(D.modes.map(function(m){ return {id:m.id, label:m.label}; }), cur.id, function(v){
      apply(D.modes.filter(function(x){ return x.id === v; })[0]); }, "מאיפה הכסף");
    pipeC.style.width = cur.creator + "%"; pipeP.style.width = (100 - cur.creator) + "%";
    apply(cur);
    return h("div", {class:"desk-card dollar"}, h("div", {class:"dc-h"}, icon("dollar"), h("h3", null, D.title)), P(D.intro, "muted"), picker, flow, note);
  }

  function shareChart(S){
    var box = h("div", {class:"chart share-chart"}), tip = h("div", {class:"ch-tip", "aria-hidden":"true"});
    var cap = h("div", {class:"ch-cap", "aria-live":"polite"});
    var n = S.series[0].pts.length, hi = n - 1, drawn = false;
    function draw(w){
      box.innerHTML = ""; box.append(tip);
      var W = w, small = W < 560, H = small ? 250 : 300, L = 34, R = small ? 14 : 124, T = 24, B = 30;
      var ymax = 20, X = function(i){ return L + i * (W - L - R) / (n - 1); }, Y = function(v){ return T + (1 - v / ymax) * (H - T - B); };
      var sv = s("svg", {viewBox:"0 0 " + W + " " + H, width:W, height:H, role:"img", "aria-label":S.aria});
      var gid = "g" + Math.random().toString(36).slice(2, 6);
      sv.append(s("defs", null, s("linearGradient", {id:gid, x1:"0", y1:"0", x2:"0", y2:"1"},
        s("stop", {offset:"0", "stop-color":"var(--yt)", "stop-opacity":".38"}), s("stop", {offset:"1", "stop-color":"var(--yt)", "stop-opacity":"0"}))));
      for (var v = 0; v <= ymax; v += 5){ sv.append(s("line", {x1:L, x2:W - R, y1:Y(v), y2:Y(v), class:"gl"})); sv.append(s("text", {x:L - 6, y:Y(v) + 4, "text-anchor":"end", class:"ax", direction:"ltr"}, v + "%")); }
      S.series[0].pts.forEach(function(p, i){ if (p[2]) sv.append(s("text", {x:X(i), y:H - 8, "text-anchor":"middle", class:"ax", direction:"ltr"}, p[2])); });
      var yt = S.series[0].pts, other = S.series[1].pts;
      var dY = yt.map(function(p, i){ return (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(p[1]).toFixed(1); }).join("");
      var dO = other.map(function(p, i){ return (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(p[1]).toFixed(1); }).join("");
      sv.append(s("path", {d:dY + "L" + X(n - 1) + " " + Y(0) + "L" + X(0) + " " + Y(0) + "Z", fill:"url(#" + gid + ")", class:"area"}));
      var pO = s("path", {d:dO, class:"ln s1"}), pY = s("path", {d:dY, class:"ln s0"});
      sv.append(pO, pY);
      var end = s("g", {class:"end"}, s("circle", {cx:X(n - 1), cy:Y(yt[n - 1][1]), r:12, class:"pulse"}), s("circle", {cx:X(n - 1), cy:Y(yt[n - 1][1]), r:5, class:"dot"}));
      sv.append(end);
      if (!small){
        var ly0 = Y(yt[n - 1][1]) + 4, ly1 = Y(other[n - 1][1]) + 4;
        if (Math.abs(ly0 - ly1) < 20){ var mid = (ly0 + ly1) / 2; ly0 = mid + (yt[n - 1][1] >= other[n - 1][1] ? -11 : 11); ly1 = mid + (yt[n - 1][1] >= other[n - 1][1] ? 11 : -11); }
        sv.append(s("text", {x:X(n - 1) + 14, y:ly0, "text-anchor":"end", direction:"rtl", class:"lab s0"}, S.series[0].name + " " + yt[n - 1][1].toFixed(1) + "%"));
        sv.append(s("text", {x:X(n - 1) + 14, y:ly1, "text-anchor":"end", direction:"rtl", class:"lab s1"}, S.series[1].name + " " + other[n - 1][1].toFixed(1) + "%"));
      }
      (S.notes || []).forEach(function(nt){
        var x = X(nt.i), y = Y(yt[nt.i][1]), ty = y + (nt.dy || -24);
        var right = nt.i > n / 2;
        sv.append(s("path", {d:"M" + x + " " + (y + (nt.dy > 0 ? 7 : -7)) + " Q" + (x + (right ? -18 : 18)) + " " + ((y + ty) / 2) + " " + (x + (right ? -34 : 34)) + " " + (ty - 4), class:"note-arrow"}));
        sv.append(s("text", {x:x + (right ? -38 : 38), y:ty, direction:"rtl", "text-anchor": right ? "start" : "end", class:"note"}, nt.t));
      });
      var cur = s("line", {x1:X(hi), x2:X(hi), y1:T, y2:H - B, class:"cur"}); sv.append(cur);
      var hit = s("rect", {x:L, y:T, width:W - L - R, height:H - T - B, fill:"transparent"});
      function pick(ev){
        var r = sv.getBoundingClientRect(), cx = (ev.touches ? ev.touches[0].clientX : ev.clientX) - r.left;
        var i = Math.max(0, Math.min(n - 1, Math.round((cx * W / r.width - L) / ((W - L - R) / (n - 1)))));
        cur.setAttribute("x1", X(i)); cur.setAttribute("x2", X(i)); show(i, X(i) * r.width / W, Y(yt[i][1]) * r.height / H);
      }
      hit.addEventListener("mousemove", pick); hit.addEventListener("touchstart", pick, {passive:true});
      hit.addEventListener("mouseleave", function(){ tip.classList.remove("on"); });
      sv.append(hit);
      box.append(sv);
      if (!drawn && !REDUCED){
        [pY, pO].forEach(function(p){ var len = p.getTotalLength(); p.style.strokeDasharray = len; p.style.strokeDashoffset = len; });
        box.classList.add("pre");
        inView(box, function(){ drawn = true; box.classList.remove("pre"); box.classList.add("go"); [pY, pO].forEach(function(p){ p.style.strokeDashoffset = 0; }); });
      }
      if (small) box.append(h("div", {class:"legend"}, S.series.map(function(se, k){ return h("span", {class:"lg s" + k}, h("i"), se.name); })));
    }
    function show(i, px, py){
      tip.innerHTML = "";
      tip.append(h("b", null, S.series[0].pts[i][3] || S.series[0].pts[i][0]),
        h("span", {class:"s0"}, S.series[0].name + " ", ltr(S.series[0].pts[i][1].toFixed(1) + "%")),
        h("span", {class:"s1"}, S.series[1].name + " ", ltr(S.series[1].pts[i][1].toFixed(1) + "%")));
      tip.style.left = px + "px"; tip.style.top = py + "px"; tip.classList.add("on");
      cap.textContent = (S.series[0].pts[i][3] || "") + ": " + S.series[0].name + " " + S.series[0].pts[i][1].toFixed(1) + "%, " + S.series[1].name + " " + S.series[1].pts[i][1].toFixed(1) + "%";
    }
    cap.textContent = (S.series[0].pts[hi][3] || "") + ": " + S.series[0].name + " " + S.series[0].pts[hi][1].toFixed(1) + "%, " + S.series[1].name + " " + S.series[1].pts[hi][1].toFixed(1) + "%";
    onWidth(box, draw);
    return h("div", {class:"desk-card terminal"},
      h("div", {class:"dc-h"}, icon("tv"), h("h3", null, S.title), h("span", {class:"live", dir:"ltr"}, "NIELSEN · US TV")),
      P(S.intro, "muted"), box, cap,
      h("p", {class:"src-line"}, icon("info"), h("span", null, rich(S.src))));
  }

  /* ================================================================ */
  /* 02 Lean Canvas: a guided scan, one part at a time                 */
  /* ================================================================ */
  var CANVAS = {problem:["בעיה", "Problem", "pr"], solution:["פתרון", "Solution", "so"], uvp:["הצעת ערך", "Unique Value Proposition", "uv"],
    unfair:["יתרון לא הוגן", "Unfair Advantage", "un"], segments:["לקוחות", "Customer Segments", "se"], metrics:["מדדי מפתח", "Key Metrics", "me"],
    channels:["ערוצים", "Channels", "ch"], costs:["עלויות", "Cost Structure", "co"], revenue:["הכנסות", "Revenue Streams", "re"]};
  var STEPS = ["problem", "segments", "uvp", "solution", "channels", "revenue", "costs", "metrics", "unfair"];
  function canvas(C){
    var i = 0, full = false;
    var map = h("div", {class:"lc-map", role:"group", "aria-label":"מפת תשעת החלקים"});
    var cells = {};
    Object.keys(CANVAS).forEach(function(k){
      var c = h("button", {type:"button", class:"lc-cell a-" + CANVAS[k][2] + ((C.b.blocks[k] || {}).diff >= 2 ? " big" : ""), onclick:function(){ go(STEPS.indexOf(k)); }},
        h("span", {class:"n", dir:"ltr"}, String(STEPS.indexOf(k) + 1)), h("span", {class:"t"}, CANVAS[k][0]));
      cells[k] = c; map.append(c);
    });
    var scan = h("span", {class:"lc-scan", "aria-hidden":"true"}); map.append(scan);
    var card = h("div", {class:"lc-card", "aria-live":"polite"});
    var prog = h("div", {class:"lc-prog"});
    var prev = h("button", {type:"button", class:"btn", onclick:function(){ go(i - 1); }}, icon("arrowR"), "הקודם");
    var next = h("button", {type:"button", class:"btn primary", onclick:function(){ go(i + 1); }}, "החלק הבא", icon("arrow"));
    function go(j){
      i = Math.max(0, Math.min(STEPS.length - 1, j));
      var k = STEPS[i], A = C.a.blocks[k], B = C.b.blocks[k], meta = CANVAS[k];
      Object.keys(cells).forEach(function(x){ cells[x].classList.toggle("on", x === k); cells[x].classList.toggle("done", STEPS.indexOf(x) < i); });
      map.classList.remove("scanning"); void map.offsetWidth; map.classList.add("scanning");
      card.innerHTML = "";
      add(card,
        h("div", {class:"lc-c-top"}, h("span", {class:"lc-step", dir:"ltr"}, (i + 1) + " / 9"), h("span", {class:"lc-en", dir:"ltr"}, meta[1].toUpperCase())),
        h("h3", null, meta[0]),
        h("p", {class:"lc-q"}, C.questions[k]),
        h("div", {class:"lc-vs"},
          h("div", {class:"lc-ans yt"}, h("span", {class:"who"}, ytMark(), C.a.name), h("p", null, rx(A.short || A.items.join(", ")))),
          h("div", {class:"lc-ans st" + (B.diff >= 2 ? " diff" : "")}, h("span", {class:"who"}, icon("film"), C.b.name), h("p", null, rx(B.short || B.items.join(", "))))),
        B.diff >= 2 ? h("p", {class:"lc-flag"}, icon("flag"), "כאן נמצא אחד ההבדלים הגדולים") : null,
        h("p", {class:"lc-why"}, rx(A.why)),
        A.ev ? h("details", {class:"lc-ev"}, h("summary", null, icon("doc"), "הראיה מהדיווח"), P(A.ev)) : null);
      card.classList.remove("flip"); void card.offsetWidth; card.classList.add("flip");
      prog.style.setProperty("--p", ((i + 1) / 9 * 100) + "%");
      prev.disabled = i === 0; next.disabled = i === STEPS.length - 1;
      next.lastChild && (next.childNodes[0].textContent = i === STEPS.length - 2 ? "החלק האחרון" : "החלק הבא");
    }
    var fullBtn = h("button", {type:"button", class:"btn ghost", "aria-expanded":"false", onclick:function(){
      full = !full; fullBtn.setAttribute("aria-expanded", full ? "true" : "false"); fullEl.hidden = !full;
      fullBtn.lastChild.textContent = full ? "הסתר את הדף המלא" : "הצג את כל תשעת החלקים על דף אחד"; }}, icon("doc"), h("span", null, "הצג את כל תשעת החלקים על דף אחד"));
    var fullEl = h("div", {class:"lc-full", hidden:true}, Object.keys(CANVAS).map(function(k){
      return h("div", {class:"lc-fb a-" + CANVAS[k][2]}, h("b", null, CANVAS[k][0]),
        h("p", {class:"yt"}, ytMark(), rx(C.a.blocks[k].short)), h("p", {class:"st"}, icon("film"), rx(C.b.blocks[k].short)));
    }));
    go(0);
    return h("div", null,
      h("div", {class:"lc"}, h("div", {class:"lc-left"}, map, h("p", {class:"lc-legend"}, h("span", {class:"big-k"}), "הבדל גדול בין המודלים")),
        h("div", {class:"lc-right"}, card, prog, h("div", {class:"lc-nav"}, prev, next))),
      h("div", {class:"lc-more"}, fullBtn), fullEl);
  }

  /* ================================================================ */
  /* 03 unit economics: Dana's receipt                                 */
  /* ================================================================ */
  function unitCalc(U){
    var v = {}; U.inputs.forEach(function(x){ v[x.id] = x.v; });
    var sliders = {}, presetNote = h("p", {class:"preset-note"});
    var receipt = h("div", {class:"receipt", "aria-live":"polite"});
    var verdict = h("p", {class:"verdict"});
    var chart = h("div", {class:"chart ue-chart"}), gauge = h("div", {class:"ue-gauge"});
    var FMT = {usd: function(x){ return "$" + (+x).toFixed(x < 10 && x % 1 ? 1 : 0); }, pct: function(x){ return (+x).toFixed(x < 10 && x % 1 ? 1 : 0) + "%"; }};
    var PS = U.persona || {name:"לקוחה", rows:[]};
    var lastW = 0;
    function vals(){ return {arpu:v.arpu, margin:v.margin / 100, churn:v.churn / 100, cac:v.cac}; }
    function recalc(){
      var r = Econ.unit(vals());
      var F = {cac:"−" + usd(v.cac), arpu:usd(v.arpu, v.arpu % 1 ? 1 : 0), contrib:usd(r.contrib, 2), life:r.life.toFixed(0) + " חודשים"};
      receipt.innerHTML = "";
      receipt.append(h("div", {class:"rc-head"}, h("b", null, "קבלה · " + PS.name), h("span", {dir:"ltr"}, "#" + String(Math.round(v.arpu * 100 + v.cac)).padStart(5, "0"))));
      PS.rows.forEach(function(row){
        receipt.append(h("div", {class:"rc-line"}, h("span", null, row.t, " ", h("small", null, rich("[[" + row.term + "]]"))), h("b", {dir:"ltr"}, F[row.f])));
      });
      receipt.append(h("div", {class:"rc-sum"}, h("span", null, "מה שדנה תשאיר, בממוצע ", h("small", null, rich("[[ltv|LTV]]"))), h("b", {dir:"ltr"}, usd(r.ltv))),
        h("div", {class:"rc-sum2"}, h("span", null, "כל דולר שהושקע בה חוזר ", h("small", null, "LTV : CAC")), h("b", {dir:"ltr", class: r.ratio >= 3 ? "ok" : r.ratio >= 1 ? "warn" : "bad"}, (r.ratio === Infinity ? "∞" : "×" + r.ratio.toFixed(1)))));
      receipt.classList.remove("print"); void receipt.offsetWidth; receipt.classList.add("print");
      var tpl = r.ratio >= 3 ? PS.good : r.ratio >= 1 ? PS.thin : PS.bad;
      verdict.className = "verdict " + (r.ratio >= 3 ? "ok" : r.ratio >= 1 ? "warn" : "bad");
      verdict.innerHTML = "";
      if (tpl) verdict.append(rx(tpl.replace("{ltv}", usd(r.ltv)).replace("{cac}", usd(v.cac)).replace("{ratio}", r.ratio === Infinity ? "∞" : r.ratio.toFixed(1))));
      drawCurve(r); drawGauge(r);
    }
    function drawCurve(r){
      if (!lastW) return;
      chart.innerHTML = "";
      var W = lastW, H = W < 560 ? 220 : 250, L = 46, R = 14, T = 16, B = 30;
      var lo = Math.min.apply(null, r.curve), hi = Math.max.apply(null, r.curve.concat([r.ltv - v.cac, 10]));
      lo = Math.min(lo, 0); var pad = (hi - lo) * .08; lo -= pad; hi += pad;
      var X = function(m){ return L + m / 60 * (W - L - R); }, Y = function(y){ return T + (hi - y) / (hi - lo) * (H - T - B); };
      var sv = s("svg", {viewBox:"0 0 " + W + " " + H, width:W, height:H, role:"img", "aria-label":"הרווח המצטבר הצפוי מ" + PS.name + " לאורך 60 חודשים"});
      [0, 12, 24, 36, 48, 60].forEach(function(m){ sv.append(s("line", {x1:X(m), x2:X(m), y1:T, y2:H - B, class:"gl"})); sv.append(s("text", {x:X(m), y:H - 10, "text-anchor":"middle", class:"ax", direction:"ltr"}, m === 0 ? "0" : m / 12 + "y")); });
      niceTicks(lo, hi, 4).forEach(function(t){ sv.append(s("text", {x:L - 6, y:Y(t) + 4, "text-anchor":"end", class:"ax", direction:"ltr"}, usd(t))); });
      sv.append(s("line", {x1:L, x2:W - R, y1:Y(0), y2:Y(0), class:"zero"}));
      var dPath = r.curve.map(function(y, m){ return (m ? "L" : "M") + X(m).toFixed(1) + " " + Y(y).toFixed(1); }).join("");
      sv.append(s("path", {d:dPath + "L" + X(60) + " " + Y(0) + "L" + X(0) + " " + Y(0) + "Z", class:"area"}));
      sv.append(s("path", {d:dPath, class:"ln"}));
      sv.append(s("line", {x1:L, x2:W - R, y1:Y(r.ltv - v.cac), y2:Y(r.ltv - v.cac), class:"asym"}));
      sv.append(s("text", {x:W - R, y:Y(r.ltv - v.cac) - 6, "text-anchor":"end", class:"ax asym-t", direction:"ltr"}, "LTV − CAC = " + usd(r.ltv - v.cac)));
      if (r.breakeven != null){
        var bx = X(r.breakeven), lx = r.breakeven > 40 ? bx - 8 : bx + 8;
        sv.append(s("line", {x1:bx, x2:bx, y1:T, y2:H - B, class:"be"}));
        sv.append(s("circle", {cx:bx, cy:Y(0), r:6, class:"be-dot"}));
        sv.append(s("text", {x:lx, y:Math.min(H - B - 6, Y(0) + 18), direction:"rtl", "text-anchor": r.breakeven > 40 ? "start" : "end", class:"be-t"}, "החזירה את עצמה: חודש " + r.breakeven));
      } else sv.append(s("text", {x:(L + W - R) / 2, y:T + 14, "text-anchor":"middle", direction:"rtl", class:"be-t bad"}, "אין נקודת איזון בתוך 5 שנים"));
      chart.append(sv);
    }
    function drawGauge(r){
      gauge.innerHTML = "";
      var max = 10, val = Math.min(max, r.ratio === Infinity ? max : r.ratio);
      gauge.append(h("div", {class:"g-track"},
        h("i", {class:"z bad", style:{"--w":"10%"}}), h("i", {class:"z warn", style:{"--w":"20%"}}), h("i", {class:"z ok", style:{"--w":"70%"}}),
        h("span", {class:"g-mark", style:{"--x":(val / max * 100).toFixed(1) + "%"}}),
        h("span", {class:"g-be", style:{"--x":"10%"}}, h("small", null, "1×"))),
        h("div", {class:"g-lab"}, h("span", null, "מפסידה"), h("span", null, "בקושי"), h("span", null, "רווחית מאוד")));
    }
    var sl = h("div", {class:"ue-sl"}, U.inputs.map(function(x){
      var cfg = Object.assign({}, x, {fmt: FMT[x.fmt], tag: x.label});
      var w = slider(cfg, function(val){ v[x.id] = val; markPreset(null); recalc(); });
      sliders[x.id] = w; return w;
    }));
    var presetBar = h("div", {class:"presets", role:"group", "aria-label":"תרחישים מוכנים"});
    function markPreset(id){
      presetBar.querySelectorAll(".chip").forEach(function(c){ c.setAttribute("aria-pressed", c.getAttribute("data-p") === id ? "true" : "false"); });
      var p = U.presets.filter(function(x){ return x.id === id; })[0];
      presetNote.innerHTML = ""; if (p) presetNote.append(icon("info"), h("span", null, rich(p.note)));
      else presetNote.append(icon("wrench"), h("span", null, "ערכים שלכם. הזיזו מחוון אחד בכל פעם, ונחשו מה יקרה לפני שאתם מסתכלים."));
    }
    U.presets.forEach(function(p){
      presetBar.append(h("button", {type:"button", class:"chip", "data-p":p.id, "aria-pressed":"false", onclick:function(){
        Object.keys(p.vals).forEach(function(k){ v[k] = p.vals[k]; sliders[k].set(p.vals[k]); }); markPreset(p.id); recalc(); }}, p.label));
    });
    onWidth(chart, function(w){ lastW = w; recalc(); });
    var first = U.presets[0]; Object.keys(first.vals).forEach(function(k){ v[k] = first.vals[k]; sliders[k].set(first.vals[k]); });
    markPreset(first.id);
    return h("div", null,
      h("div", {class:"persona"}, h("span", {class:"avatar", "aria-hidden":"true"}, PS.name.charAt(0)), h("div", null, h("b", null, PS.name), P(PS.line))),
      h("div", {class:"ue"},
        h("div", {class:"desk-card ue-in"}, h("div", {class:"dc-h"}, icon("calc"), h("h3", null, "ארבעה מספרים, ואתם קובעים")), presetBar, presetNote, sl),
        h("div", {class:"ue-res"}, receipt, verdict)),
      h("div", {class:"ue-charts"},
        h("div", {class:"desk-card"}, h("div", {class:"dc-h"}, icon("dollar"), h("h3", null, PS.name + ", לאורך חמש שנים")), P(U.curveNote, "muted small"), chart),
        h("div", {class:"desk-card"}, h("div", {class:"dc-h"}, icon("gauge"), h("h3", null, "כמה פעמים חוזר הכסף")), gauge, P("מתחת ל-1×: כל לקוח מפסיד. מעל 3×: נחשב בריא, כי צריך לממן גם את כל השאר.", "muted small"))),
      U.formula ? h("details", {class:"tech"}, h("summary", null, "הנוסחאות, שורה אחר שורה"),
        h("div", {class:"code-wrap"}, h("pre", {class:"code"}, U.formula.code)),
        h("ol", {class:"code-notes"}, U.formula.notes.map(function(x){ return h("li", null, rich(x)); }))) : null,
      U.lesson ? h("div", {class:"finding"}, h("span", {class:"stamp-s"}, "ממצא"), P(U.lesson)) : null);
  }
  function niceTicks(lo, hi, n){
    var span = hi - lo, step = Math.pow(10, Math.floor(Math.log10(span / n))), err = span / n / step;
    step *= err >= 7.5 ? 10 : err >= 3 ? 5 : err >= 1.5 ? 2 : 1;
    var out = []; for (var t = Math.ceil(lo / step) * step; t <= hi; t += step) out.push(Math.round(t * 1e6) / 1e6);
    return out;
  }

  /* ================================================================ */
  /* 04 stress test: upfront commissioning vs revenue share            */
  /* ================================================================ */
  function riskEngine(R){
    var p = {}; R.inputs.forEach(function(x){ p[x.id] = x.v; });
    var draws = Econ.draws(R.seed, R.seasons, R.shows);
    var season = 0;
    var rings = h("div", {class:"rings"});
    var tiles = h("div", {class:"slate", "aria-label":"עונה אחת: " + R.shows + " מופעים"});
    var tally = h("div", {class:"tally", "aria-live":"polite"});
    var hist = h("div", {class:"chart hist"}), stats = h("div", {class:"re-stats", "aria-live":"polite"});
    var beLine = h("p", {class:"be-line"});
    var shownLoss = {s:0, p:0};
    function params(){ return {hit:p.hit / 100, revHit:R.revHit, revFlop:R.revFlop, budget:p.budget, share:p.share / 100, excl:p.excl}; }
    function ring(cls, label, sub){
      var C = 2 * Math.PI * 52;
      var arc = s("circle", {cx:60, cy:60, r:52, class:"arc", "stroke-dasharray":C, "stroke-dashoffset":C, transform:"rotate(-90 60 60)"});
      var num = h("b", {dir:"ltr"}, "0%");
      var el = h("div", {class:"ring " + cls}, h("div", {class:"ring-g"}, s("svg", {viewBox:"0 0 120 120", "aria-hidden":"true"}, s("circle", {cx:60, cy:60, r:52, class:"bg"}), arc), num),
        h("div", {class:"ring-t"}, h("b", null, label), h("span", null, sub)));
      el.set = function(from, to){ tween(from, to, 700, function(x){ arc.setAttribute("stroke-dashoffset", C * (1 - x)); num.textContent = Math.round(x * 100) + "%"; }); };
      return el;
    }
    var rS = ring("studio", R.labels.studio, "סיכוי לעונה מפסידה"), rP = ring("plat", R.labels.platform, "סיכוי לעונה מפסידה");
    rings.append(rS, rP);
    function drawSeason(anim){
      var res = Econ.season(draws[season], params());
      tiles.innerHTML = "";
      res.shows.forEach(function(x, i){
        tiles.append(h("span", {class:"sh " + (x.hit ? "hit" : "flop") + (anim && !REDUCED ? " pop" : ""), style:{"--d":(i * 40) + "ms"}, title:(x.hit ? "להיט" : "פלופ") + " · " + money(x.rev)}, x.hit ? "★" : ""));
      });
      tally.innerHTML = "";
      tally.append(h("span", {class:"t-n"}, "עונה " + (season + 1) + ": ", h("b", null, res.hits + " להיטים"), " מתוך " + R.shows),
        h("span", {class:"t-m studio" + (res.studio < 0 ? " neg" : "")}, R.labels.studio + ": ", ltr(money(res.studio))),
        h("span", {class:"t-m plat" + (res.platform < 0 ? " neg" : "")}, R.labels.platform + ": ", ltr(money(res.platform))));
    }
    var lastW = 0, ringsSeen = false;
    function drawAll(){
      var pr = params(), st = [], pl = [];
      draws.forEach(function(row){ var r = Econ.season(row, pr); st.push(r.studio); pl.push(r.platform); });
      var S = Econ.stats(st), Pl = Econ.stats(pl), be = Econ.breakEvenHit(pr);
      if (ringsSeen){ rS.set(shownLoss.s, S.ploss); rP.set(shownLoss.p, Pl.ploss); }
      shownLoss = {s:S.ploss, p:Pl.ploss};
      stats.innerHTML = "";
      stats.append(statCol(R.labels.studio, S, "studio"), statCol(R.labels.platform, Pl, "plat"));
      beLine.innerHTML = "";
      beLine.append(icon("flag"), h("span", null, "כדי להגיע לאיזון, ", h("b", null, R.labels.studio), " צריך ", ltr(pct(be.studio, 1), "num"), " להיטים. ",
        h("b", null, R.labels.platform), ": ", be.platform > 0 ? ltr(pct(be.platform, 1), "num") : "מאוזנת כבר מהלהיט הראשון", ". עכשיו: ", ltr(pct(pr.hit), "num"), "."));
      if (lastW) drawHist(st, pl);
      drawSeason(false);
    }
    inView(rings, function(){ ringsSeen = true; rS.set(0, shownLoss.s); rP.set(0, shownLoss.p); });
    function statCol(name, S, cls){
      return h("div", {class:"rs " + cls}, h("b", null, name),
        h("dl", null,
          h("dt", null, "רווח ממוצע לעונה"), h("dd", {dir:"ltr"}, money(S.mean)),
          h("dt", null, "סיכוי לעונה מפסידה"), h("dd", {dir:"ltr", class: S.ploss > .2 ? "bad" : S.ploss > 0 ? "warn" : "ok"}, pct(S.ploss)),
          h("dt", null, "העונה הגרועה (5%)"), h("dd", {dir:"ltr"}, money(S.p5))));
    }
    function drawHist(st, pl){
      hist.innerHTML = "";
      var W = lastW, H = W < 560 ? 230 : 250, L = 14, Rr = 14, T = 16, B = 40, bins = W < 560 ? 24 : 36;
      var lo = Math.min(Math.min.apply(null, st), Math.min.apply(null, pl), 0), hi = Math.max(Math.max.apply(null, st), Math.max.apply(null, pl));
      var span = hi - lo || 1; lo -= span * .03; hi += span * .03;
      var bw = (hi - lo) / bins, cs = new Array(bins).fill(0), cp = new Array(bins).fill(0);
      st.forEach(function(x){ cs[Math.min(bins - 1, Math.floor((x - lo) / bw))]++; });
      pl.forEach(function(x){ cp[Math.min(bins - 1, Math.floor((x - lo) / bw))]++; });
      var ymax = Math.max(Math.max.apply(null, cs), Math.max.apply(null, cp));
      var X = function(x){ return L + (x - lo) / (hi - lo) * (W - L - Rr); }, Y = function(c){ return T + (1 - c / ymax) * (H - T - B); };
      var sv = s("svg", {viewBox:"0 0 " + W + " " + H, width:W, height:H, role:"img", "aria-label":"התפלגות הרווח לעונה בשני המודלים, " + R.seasons + " עונות מדומות"});
      sv.append(s("rect", {x:L, y:T, width:Math.max(0, X(0) - L), height:H - T - B, class:"loss-zone"}));
      if (X(0) - L > 70) sv.append(s("text", {x:X(0) - 8, y:T + 14, direction:"rtl", "text-anchor":"start", class:"ax loss-t"}, "← אזור ההפסד"));
      [cs, cp].forEach(function(c, k){
        c.forEach(function(n, i){ if (!n) return;
          var x0 = X(lo + i * bw), w0 = Math.max(1, X(lo + (i + 1) * bw) - x0 - 1);
          sv.append(s("rect", {x:x0, y:Y(n), width:w0, height:H - B - Y(n), class:"bar " + (k ? "plat" : "studio")}));
        });
      });
      sv.append(s("line", {x1:X(0), x2:X(0), y1:T - 4, y2:H - B, class:"zero"}));
      niceTicks(lo, hi, W < 560 ? 3 : 5).forEach(function(t){ sv.append(s("text", {x:X(t), y:H - B + 16, "text-anchor":"middle", class:"ax", direction:"ltr"}, money(t))); });
      sv.append(s("text", {x:(L + W - Rr) / 2, y:H - 6, "text-anchor":"middle", direction:"rtl", class:"ax"}, "רווח או הפסד לעונה של " + R.shows + " מופעים"));
      hist.append(sv);
    }
    var sl = h("div", {class:"re-sl"}, R.inputs.map(function(x){
      var cfg = Object.assign({}, x, {fmt: x.fmt === "pct" ? function(v){ return v + "%"; } : function(v){ return "$" + v + "m"; }});
      return slider(cfg, function(val){ p[x.id] = val; drawAll(); });
    }));
    var play = h("button", {type:"button", class:"btn primary play", onclick:function(){ season = (season + 1) % R.seasons; drawSeason(true); }}, icon("play"), "שחקו עונה הבאה");
    onWidth(hist, function(w){ lastW = w; drawAll(); });
    return h("div", null,
      rings,
      h("div", {class:"re"},
        h("div", {class:"desk-card re-in"}, h("div", {class:"dc-h"}, icon("dice"), h("h3", null, "הכפתורים")), sl),
        h("div", {class:"re-main"},
          h("div", {class:"desk-card"}, h("div", {class:"dc-h"}, icon("film"), h("h3", null, "עונה אחת, מופע אחרי מופע")), P(R.seasonNote, "muted small"), tiles, tally, play),
          h("div", {class:"desk-card"}, h("div", {class:"dc-h"}, icon("gauge"), h("h3", null, R.seasons + " עונות על גרף אחד")),
            h("div", {class:"legend"}, h("span", {class:"lg studio"}, h("i"), R.labels.studio), h("span", {class:"lg plat"}, h("i"), R.labels.platform)),
            hist, stats, beLine))),
      R.formula ? h("details", {class:"tech"}, h("summary", null, "איך הסימולציה עובדת, שורה אחר שורה"),
        h("div", {class:"code-wrap"}, h("pre", {class:"code"}, R.formula.code)),
        h("ol", {class:"code-notes"}, R.formula.notes.map(function(x){ return h("li", null, rich(x)); }))) : null,
      R.lesson ? h("div", {class:"finding"}, h("span", {class:"stamp-s"}, "ממצא"), P(R.lesson)) : null);
  }

  /* ================================================================ */
  /* 05 moat: the flywheel on an evidence board, red string            */
  /* ================================================================ */
  function moat(M){
    var F = M.flywheel, on = {}, sel = F.nodes[0].id;
    var wheel = h("div", {class:"wheel"}), panel = h("div", {class:"wheel-panel", "aria-live":"polite"});
    var lastW = 0;
    function broken(){ var b = {}; F.threats.forEach(function(t){ if (on[t.id]) t.breaks.forEach(function(i){ b[i] = (b[i] || []).concat([t]); }); }); return b; }
    function draw(){
      if (!lastW) return;
      wheel.innerHTML = "";
      var W = lastW, small = W < 520, H = small ? 360 : 400, cx = W / 2, cy = H / 2, R = Math.min(W / 2 - (small ? 58 : 96), H / 2 - 52), n = F.nodes.length;
      var br = broken(), nb = Object.keys(br).length;
      var sv = s("svg", {viewBox:"0 0 " + W + " " + H, width:W, height:H, role:"img", "aria-label":"גלגל התנופה: " + F.nodes.map(function(x){ return x.label; }).join(" ← ")});
      var pos = F.nodes.map(function(nd, i){ var a = -Math.PI / 2 + i * 2 * Math.PI / n; return [cx + R * Math.cos(a), cy + R * Math.sin(a)]; });
      F.nodes.forEach(function(nd, i){
        var a = pos[i], b = pos[(i + 1) % n], mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
        var dx = mx - cx, dy = my - cy, dl = Math.sqrt(dx * dx + dy * dy) || 1, sag = 16;
        var qx = mx + dx / dl * sag, qy = my + dy / dl * sag + 10;   // string sags under gravity
        var isB = !!br[i];
        if (!isB) sv.append(s("path", {d:"M" + a[0] + " " + a[1] + " Q" + qx + " " + qy + " " + b[0] + " " + b[1], class:"string"}));
        else {
          var c1x = (a[0] + qx) / 2, c1y = (a[1] + qy) / 2 + 14, c2x = (b[0] + qx) / 2, c2y = (b[1] + qy) / 2 + 14;
          sv.append(s("path", {d:"M" + a[0] + " " + a[1] + " Q" + c1x + " " + (c1y + 10) + " " + (qx - 6) + " " + (qy + 18), class:"string cut"}));
          sv.append(s("path", {d:"M" + b[0] + " " + b[1] + " Q" + c2x + " " + (c2y + 10) + " " + (qx + 6) + " " + (qy + 22), class:"string cut"}));
          sv.append(s("text", {x:qx, y:qy + 6, "text-anchor":"middle", class:"brk"}, "✂"));
        }
      });
      F.nodes.forEach(function(nd, i){
        var g = s("g", {class:"node" + (sel === nd.id ? " on" : ""), tabindex:"0", role:"button", "aria-label":nd.label, "aria-pressed": sel === nd.id ? "true" : "false"});
        var w = small ? 78 : 104, hh = small ? 40 : 46, rot = ((i * 37) % 7 - 3) * .8;
        g.append(s("rect", {x:pos[i][0] - w / 2, y:pos[i][1] - hh / 2, width:w, height:hh, rx:3, class:"nc", transform:"rotate(" + rot + " " + pos[i][0] + " " + pos[i][1] + ")"}));
        g.append(s("circle", {cx:pos[i][0], cy:pos[i][1] - hh / 2 + 2, r:5, class:"pinh"}));
        wrapText(nd.label, small ? 9 : 12).forEach(function(line, j, arr){
          g.append(s("text", {x:pos[i][0], y:pos[i][1] + (j - (arr.length - 1) / 2) * (small ? 13 : 15) + 6, "text-anchor":"middle", class:"nt"}, line));
        });
        function pick(){ sel = nd.id; draw(); }
        g.addEventListener("click", pick);
        g.addEventListener("keydown", function(e){ if (e.key === "Enter" || e.key === " "){ e.preventDefault(); pick(); } });
        sv.append(g);
      });
      sv.append(s("text", {x:cx, y:cy - 4, "text-anchor":"middle", class:"hub"}, nb ? "החוט נקרע" : "כל חוליה מושכת את הבאה"));
      sv.append(s("text", {x:cx, y:cy + 18, "text-anchor":"middle", class:"hub-s"}, nb ? nb + " חוליות נפגעו" : "ככה עסק צובר תנופה"));
      wheel.append(sv);
      var nd = F.nodes.filter(function(x){ return x.id === sel; })[0], idx = F.nodes.indexOf(nd);
      panel.innerHTML = "";
      add(panel, h("span", {class:"cf-label"}, "חוליה " + (idx + 1) + " מתוך " + n), h("h3", null, nd.label), P(nd.text), nd.ev ? h("p", {class:"ev"}, icon("doc"), h("span", null, rich(nd.ev))) : null);
      if (br[idx] || br[(idx - 1 + n) % n]){
        var ts = (br[idx] || []).concat(br[(idx - 1 + n) % n] || []);
        panel.append(h("div", {class:"callout warn"}, P("**החוט כאן נקרע:** " + ts.map(function(t){ return t.label; }).filter(function(x, i, a){ return a.indexOf(x) === i; }).join(", "))));
      }
    }
    var tnote = h("div", {class:"tnote", "aria-live":"polite"}, P(F.threatHint, "muted"));
    var chips = h("div", {class:"chips threats", role:"group", "aria-label":"איומים על הגלגל"}, F.threats.map(function(t){
      var c = h("button", {type:"button", class:"chip threat", "aria-pressed":"false", onclick:function(){
        on[t.id] = !on[t.id]; c.setAttribute("aria-pressed", on[t.id] ? "true" : "false");
        tnote.innerHTML = ""; var act = F.threats.filter(function(x){ return on[x.id]; });
        if (act.length) act.forEach(function(x){ tnote.append(h("p", null, h("b", null, x.label + ": "), rich(x.text))); });
        else tnote.append(P(F.threatHint, "muted"));
        draw(); }}, icon("crack"), t.label);
      return c;
    }));
    onWidth(wheel, function(w){ lastW = w; draw(); });

    var mode = "before", board = h("div", {class:"moats"});
    function drawBoard(){
      board.innerHTML = "";
      M.moats.forEach(function(m){
        var sc = mode === "before" ? m.score : m.after, delta = m.after - m.score;
        var body = h("div", {class:"m-body", hidden:true}, P(m.why), h("p", {class:"m-test"}, h("b", null, "המבחן: "), rx(m.test)));
        var btn = h("button", {type:"button", class:"m-top", "aria-expanded":"false", onclick:function(){
          var o = btn.getAttribute("aria-expanded") === "true"; btn.setAttribute("aria-expanded", o ? "false" : "true"); body.hidden = o; }},
          icon(m.kind === "weak" ? "crack" : "castle"), h("span", {class:"m-n"}, m.name),
          h("span", {class:"pips", "aria-label":"חוזק " + sc + " מתוך 5"}, [1, 2, 3, 4, 5].map(function(i){ return h("i", {class: i <= sc ? "on" : ""}); })),
          mode === "after" && delta ? h("span", {class:"delta", dir:"ltr"}, (delta > 0 ? "+" : "") + delta) : null);
        board.append(h("article", {class:"moat " + (m.kind === "weak" ? "weak" : "strong")}, btn, body));
      });
    }
    var tog = seg([{id:"before", label:"לפני המתקפה של הוליווד"}, {id:"after", label:"אחרי"}], "before", function(v){ mode = v; drawBoard(); }, "מצב");
    drawBoard();
    return h("div", null,
      h("div", {class:"wheel-grid"},
        h("div", {class:"board"}, h("div", {class:"board-h"}, h("h3", null, F.title), P(F.intro, "muted small")), chips, wheel, tnote),
        h("div", {class:"desk-card"}, panel)),
      h("div", {class:"moat-board"}, h("div", {class:"mb-h"}, h("h3", null, M.boardTitle), tog), P(M.boardIntro, "muted small"), board),
      M.quote ? h("figure", {class:"quote"}, h("p", {class:"q", lang:"en", dir:"ltr"}, "“" + M.quote.text + "”"), h("figcaption", {class:"tr"}, rich(M.quote.he + " — " + M.quote.who))) : null);
  }
  function wrapText(t, max){
    var w = t.split(" "), out = [], cur = "";
    w.forEach(function(x){ if ((cur + " " + x).trim().length > max && cur){ out.push(cur); cur = x; } else cur = (cur + " " + x).trim(); });
    if (cur) out.push(cur); return out.slice(0, 3);
  }

  /* ================================================================ */
  /* 06 breakpoints: the investigation board (likelihood × impact)     */
  /* ================================================================ */
  function breaks(B){
    var filt = "all", sel = null;
    var board = h("div", {class:"rboard"});
    var detail = h("div", {class:"rdetail desk-card", "aria-live":"polite"});
    function drawBoard(){
      board.innerHTML = "";
      var grid = h("div", {class:"rb-grid"});
      for (var imp = 3; imp >= 1; imp--) for (var lik = 1; lik <= 3; lik++){
        var cell = h("div", {class:"rb-cell s" + (lik * imp)});
        B.items.filter(function(x){ return x.lik === lik && x.imp === imp && (filt === "all" || x.src === filt); }).forEach(function(x, k){
          cell.append(h("button", {type:"button", class:"rnote" + (sel === x.id ? " on" : "") + (x.src === "analysis" ? " ana" : ""), style:{"--r":(((x.no.charCodeAt(1) * 7) % 9) - 4) + "deg"}, "aria-label":x.title, onclick:function(){ pick(x.id); }},
            h("span", {class:"rn-no", dir:"ltr"}, x.no), h("span", {class:"rn-t"}, x.title)));
        });
        grid.append(cell);
      }
      board.append(h("span", {class:"rb-y"}, "השפעה ↑"), grid, h("span", {class:"rb-x"}, "סבירות →"));
    }
    function pick(id){
      sel = id; drawBoard();
      var x = B.items.filter(function(i){ return i.id === id; })[0];
      detail.innerHTML = "";
      if (!x){ detail.append(h("p", {class:"muted"}, "בחרו כרטיס מהלוח.")); return; }
      detail.append(h("div", {class:"rd-top"}, h("span", {class:"rno", dir:"ltr"}, x.no), h("span", {class:"rsrc " + x.src}, x.src === "report" ? "מהדיווח" : "ניתוח שלנו"),
          h("span", {class:"rlvl s" + (x.lik * x.imp)}, "סבירות " + x.lik + "/3 · השפעה " + x.imp + "/3")),
        h("h3", null, x.title), P(x.what),
        h("div", {class:"rd-two"},
          h("div", null, h("b", null, icon("eye"), " הסימן שתראו קודם"), P(x.signal)),
          h("div", null, h("b", null, icon("wrench"), " מה היה מתקן"), P(x.fix))));
      detail.classList.remove("flip"); void detail.offsetWidth; detail.classList.add("flip");
    }
    var f = seg([{id:"all", label:"הכול"}, {id:"report", label:"מהדיווח"}, {id:"analysis", label:"ניתוח שלנו"}], "all", function(v){ filt = v; drawBoard(); }, "מקור הסיכון");
    drawBoard(); pick(B.items[0].id);
    return h("div", null, h("div", {class:"rk-bar"}, f, h("span", {class:"small muted"}, rich(B.mxNote))),
      h("div", {class:"rk"}, h("div", {class:"board"}, board), detail));
  }

  /* ================================================================ */
  /* 07 my proposal: PR/FAQ + funnel                                   */
  /* ================================================================ */
  function build(Bd){
    var PR = Bd.pr;
    var paper = reveal(h("article", {class:"press"},
      h("div", {class:"pr-k", dir:"ltr"}, "PRESS RELEASE · " + PR.dateline),
      h("h3", null, PR.headline), h("p", {class:"pr-sub"}, rich(PR.sub)),
      P(PR.summary), h("h4", null, "הבעיה"), P(PR.problem), h("h4", null, "הפתרון"), P(PR.solution),
      h("ol", {class:"pr-how"}, PR.how.map(function(x){ return h("li", null, rich(x)); })),
      h("blockquote", {class:"pr-q"}, P(PR.quote.text), h("cite", null, rich(PR.quote.who))),
      h("p", {class:"pr-cta"}, rich(PR.cta))));
    var faq = h("div", {class:"faq"}, [["שאלות של לקוחות", Bd.faqExt], ["שאלות קשות מבפנים", Bd.faqInt]].map(function(gr){
      return h("div", null, h("h4", null, gr[0]), gr[1].map(function(q){ return h("details", {class:"fq"}, h("summary", null, rich(q.q)), P(q.a)); }));
    }));
    return h("div", null, h("div", {class:"build-grid"}, paper, h("div", null, Bd.funnel ? funnel(Bd.funnel) : null, faq)),
      Bd.kill ? h("div", {class:"finding warn"}, h("span", {class:"stamp-s"}, "קו אדום"), P(Bd.kill)) : null);
  }
  function funnel(F){
    var v = {}; F.inputs.forEach(function(x){ v[x.id] = x.v; });
    var out = h("div", {class:"fn", "aria-live":"polite"});
    function fmtN(n){ return n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + "M" : n >= 1e3 ? Math.round(n / 1e3) + "K" : String(Math.round(n)); }
    function recalc(){
      var fans = v.fans * 1e6, pledges = fans * v.rate / 100, gross = pledges * v.price, cities = Math.floor(pledges / F.cityThreshold);
      var steps = [[F.labels[0], fans, fmtN(fans)], [F.labels[1], pledges, fmtN(pledges)], [F.labels[2], gross, "$" + fmtN(gross)]];
      out.innerHTML = "";
      var top = Math.log10(fans);
      steps.forEach(function(st){
        var w = Math.max(3, Math.min(100, Math.log10(Math.max(1, st[1])) / top * 100));
        out.append(h("div", {class:"fn-r"}, h("span", null, st[0]), h("span", {class:"fn-t"}, h("i", {style:{"--w":w.toFixed(1) + "%"}})), h("b", {dir:"ltr"}, st[2])));
      });
      out.append(h("p", {class:"small muted fn-scale"}, "הפסים בסקאלה לוגריתמית: כל צעד הוא סדר גודל."));
      var ok = pledges >= F.goNoGo;
      out.append(h("p", {class:"fn-v " + (ok ? "ok" : "bad")}, icon(ok ? "check" : "x"), h("span", null,
        rich((ok ? F.yes : F.no).replace("{cities}", String(cities)).replace("{need}", fmtN(F.goNoGo))))));
    }
    var sl = F.inputs.map(function(x){
      var cfg = Object.assign({}, x, {fmt: x.fmt === "m" ? function(z){ return z + "M"; } : x.fmt === "pct" ? function(z){ return z + "%"; } : function(z){ return "$" + z; }});
      return slider(cfg, function(val){ v[x.id] = val; recalc(); });
    });
    recalc();
    return h("div", {class:"desk-card funnel"}, h("div", {class:"dc-h"}, icon("people"), h("h3", null, F.title)), P(F.intro, "small muted"), sl, out);
  }

  /* ================================================================ */
  /* 08 rebuild                                                        */
  /* ================================================================ */
  function rebuild(Rb){
    var steps = h("ol", {class:"rb-steps"}, Rb.steps.map(function(x, i){ return reveal(h("li", {style:{"--d":(i * 80) + "ms"}}, h("b", null, x.t.replace(/^\d+\.\s*/, "")), P(x.d))); }));
    var shown = 0, cardsEl = h("div", {class:"rb-cards"});
    var counter = h("span", {class:"small muted", "aria-live":"polite"});
    function upd(){ counter.textContent = "נחשפו " + shown + " מתוך " + Rb.cards.length; }
    Rb.cards.forEach(function(c, i){
      var a = h("p", {class:"rb-a", hidden:true}, rich(c.a));
      var b = h("button", {type:"button", class:"rb-card", "aria-expanded":"false", onclick:function(){
        var o = b.getAttribute("aria-expanded") === "true"; b.setAttribute("aria-expanded", o ? "false" : "true"); a.hidden = o; shown += o ? -1 : 1; upd(); }},
        h("span", {class:"rb-n", dir:"ltr"}, String(i + 1).padStart(2, "0")), h("b", null, c.t), h("small", null, "נסו לענות, ואז לחצו"), a);
      cardsEl.append(b);
    });
    upd();
    var quiz = h("div", {class:"quiz"}, Rb.quiz.map(function(q, qi){
      var fb = h("div", {class:"q-fb", hidden:true, "aria-live":"polite"});
      var opts = h("div", {class:"q-opts", role:"group", "aria-label":"תשובות"}, q.o.map(function(o, oi){
        return h("button", {type:"button", class:"q-o", onclick:function(){
          opts.querySelectorAll(".q-o").forEach(function(x, xi){ x.classList.toggle("right", xi === q.a); x.classList.toggle("wrong", xi === oi && oi !== q.a); x.setAttribute("aria-pressed", xi === oi ? "true" : "false"); });
          fb.hidden = false; fb.innerHTML = ""; fb.append(icon(oi === q.a ? "check" : "x"), h("p", null, h("b", null, oi === q.a ? "נכון. " : "לא בדיוק. "), rich(q.why)));
        }}, rich(o));
      }));
      return h("div", {class:"q"}, h("span", {class:"q-n"}, qi + 1), h("div", null, h("p", {class:"q-q"}, rich(q.q)), opts, fb));
    }));
    return h("div", null, h("h3", {class:"rb-h"}, "שישה צעדים לחקור עסק בעצמכם"), steps,
      h("div", {class:"rb-h2"}, h("h3", {class:"rb-h"}, "כרטיסי חזרה"), counter), cardsEl,
      h("h3", {class:"rb-h"}, "בדיקה עצמית"), quiz);
  }

  /* ================================================================ */
  /* bottom line + docs                                                */
  /* ================================================================ */
  function lessons(d){
    var BL = d.doc && d.doc.bottomLine;
    return h("div", null,
      BL ? reveal(h("div", {class:"bottomline"}, h("span", {class:"stamp big"}, "מסקנה"), h("p", null, rx(BL)))) : null,
      h("div", {class:"lessons"}, d.takeaways.map(function(x, i){
        return reveal(h("article", {class:"lesson", style:{"--d":(i * 110) + "ms"}}, h("div", {class:"l-ico"}, icon(x.icon || "info")),
          h("span", {class:"l-kind"}, x.kind), h("h3", null, x.head), P(x.text)));
      })));
  }
  function docs(d){
    var prev = d.docsPreview ? h("a", {class:"doc-prev", href:d.docsPreview.href, "aria-label":"פתיחת המסמך בעברית"},
      h("img", {src:d.docsPreview.img, alt:d.docsPreview.alt || "העמוד הראשון של המזכר", loading:"lazy", width:"424", height:"600"})) : null;
    return h("div", {class:"docs-wrap" + (prev ? " has-prev" : "")}, prev,
      h("div", null,
        d.docsHighlights ? h("ul", {class:"doc-hl"}, d.docsHighlights.map(function(x){ return h("li", null, icon("check"), h("span", null, rich(x))); })) : null,
        h("div", {class:"dl"}, d.docs.map(function(x){
          return h("a", {href:x.href, download:""}, h("span", {class:"ext"}, x.ext), h("span", null, x.label, h("small", null, x.note)));
        })),
        d.template ? h("div", {class:"tpl"}, h("div", {class:"tpl-h"}, icon("doc"), h("b", null, d.template.title)), P(d.template.text),
          h("div", {class:"dl"}, d.template.files.map(function(x){ return h("a", {href:x.href, download:""}, h("span", {class:"ext"}, x.ext), h("span", null, x.label)); }))) : null,
        h("p", {class:"source-line"}, rich(d.sourceLine))));
  }

  if (window.DESK_ITEM) render(window.DESK_ITEM);
  else if (location.protocol === "file:") fail(new Error("data.js חסר. הריצו tools/build_item.py"));
  else fetch("item.json", {cache:"no-cache"}).then(function(r){ if (!r.ok) throw new Error("item.json " + r.status); return r.json(); }).then(render).catch(fail);
})();
