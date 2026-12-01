/* The Stats screen: draws one deck's (or all decks') statistics into a
   container. Used by the study window. The numbers come from stats.py (build_stats). */

(function () {
  "use strict";

  const MODE_NAMES = { flashcards: "Flashcards", learn: "Learn", write: "Write" };

  function h(tag, cls, text) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text != null) el.textContent = text;
    return el;
  }
  const fmtInt = (n) => Math.round(n).toLocaleString();
  function fmtTime(sec) {
    sec = Math.round(sec || 0);
    if (sec < 60) return sec ? "under 1 min" : "0 min";
    const m = Math.round(sec / 60);
    if (m < 60) return m + " min";
    const hrs = Math.floor(m / 60), rest = m % 60;
    return hrs + " h" + (rest ? " " + rest + " min" : "");
  }
  const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);
  function dateOf(iso) {
    const [y, m, d] = iso.split("-").map(Number);
    return new Date(y, m - 1, d);
  }
  const dayLabel = (iso, opts) => dateOf(iso).toLocaleDateString(undefined, opts || { weekday: "short", day: "numeric", month: "short" });
  function ago(iso, today) {
    if (!iso) return "never";
    const days = Math.round((dateOf(today) - dateOf(iso)) / 86400000);
    if (days <= 0) return "today";
    if (days === 1) return "yesterday";
    if (days < 7) return days + " days ago";
    return dayLabel(iso, { day: "numeric", month: "short" });
  }

  // ------------------------------------------------------------ tooltip
  let tip = null;
  function showTip(e, lines) {
    if (!tip) {
      tip = h("div", "qz-stats-tip");
      tip.setAttribute("role", "tooltip");
      document.body.appendChild(tip);
    }
    tip.replaceChildren(...lines.map((l, i) => h(i ? "span" : "b", "", l)));
    tip.hidden = false;
    const r = tip.getBoundingClientRect();
    let x = e.clientX + 14, y = e.clientY + 14;
    if (x + r.width > window.innerWidth - 8) x = e.clientX - r.width - 14;
    if (y + r.height > window.innerHeight - 8) y = e.clientY - r.height - 14;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }
  function hideTip() { if (tip) tip.hidden = true; }
  function hoverable(el, lines) {
    el.addEventListener("pointermove", (e) => showTip(e, lines));
    el.addEventListener("pointerleave", hideTip);
    el.setAttribute("aria-label", lines.join(", "));
  }

  // ------------------------------------------------------------ pieces
  function tile(label, value, note) {
    const t = h("div", "qz-stat-tile");
    t.append(h("span", "qz-stat-label", label), h("b", "qz-stat-value", value));
    if (note) t.append(h("span", "qz-stat-note", note));
    return t;
  }

  function section(title, note) {
    const s = h("section", "qz-stats-block");
    const head = h("div", "qz-stats-head");
    head.append(h("h3", "", title));
    if (note) head.append(h("span", "qz-stats-sub", note));
    s.append(head);
    return s;
  }

  function cardProgress(d) {
    const c = d.cards;
    const s = section("Cards", d.scope === "deck" ? c.total + " in this deck" : c.total + " in your collection");
    const parts = [
      ["learned", "Learned", c.learned],
      ["review", "Needs review", c.review || 0],
      ["learning", "Still learning", c.learning],
      ["new", "Not studied yet", c.new],
    ];
    const bar = h("div", "qz-stats-stack");
    parts.forEach(([key, name, n]) => {
      if (!n) return;
      const seg = h("i", "seg-" + key);
      seg.style.flexGrow = n;
      hoverable(seg, [name, fmtInt(n) + " card" + (n === 1 ? "" : "s") + " (" + pct(n, c.total) + "%)"]);
      bar.append(seg);
    });
    if (!c.total) bar.append(h("i", "seg-empty"));
    const legend = h("ul", "qz-stats-legend");
    parts.forEach(([key, name, n]) => {
      const li = h("li", "");
      li.append(h("i", "seg-" + key), h("span", "", name + " "), h("b", "", fmtInt(n)));
      legend.append(li);
    });
    s.append(bar, legend);
    if (d.scope === "deck" && c.total && c.learned >= c.total) {
      s.append(h("p", "qz-stats-done", "Every card in this deck is learned."));
    }
    const foot = "A card counts as learned once you get it right " + d.learnedRule + " times in a row. Miss a learned card and it needs review until you get it right " + d.learnedRule + " times in a row again." +
      (c.trouble ? " " + c.trouble + " are trouble cards (missed twice or more)." : "");
    s.append(h("p", "qz-stats-foot", foot));
    return s;
  }

  function heatmap(d) {
    const s = section("Activity", "last 26 weeks");
    const series = d.series;
    const max = Math.max(1, ...series.map((x) => x[1]));
    // levels split the busiest day into quarters, so one huge day doesn't wash out the rest
    const level = (n) => (n <= 0 ? 0 : Math.min(4, Math.ceil((n / max) * 4)));
    const first = dateOf(series[0][0]);
    const lead = (first.getDay() + 6) % 7; // Monday-first rows
    const wrap = h("div", "qz-heat-wrap");
    const grid = h("div", "qz-heat");
    grid.style.setProperty("--weeks", Math.ceil((lead + series.length) / 7));
    const months = h("div", "qz-heat-months");
    months.style.setProperty("--weeks", Math.ceil((lead + series.length) / 7));
    for (let i = 0; i < lead; i++) grid.append(h("i", "pad"));
    let lastMonth = -1;
    series.forEach(([iso, a, c, sec, g, l, r, f], i) => {
      const cell = h("i", "lv" + level(a));
      const date = dateOf(iso);
      if (date.getDate() <= 7 && date.getDay() === 1 && date.getMonth() !== lastMonth) {
        lastMonth = date.getMonth();
        const m = h("span", "", date.toLocaleDateString(undefined, { month: "short" }));
        m.style.gridColumn = Math.floor((lead + i) / 7) + 1;
        months.append(m);
      }
      const lines = [dayLabel(iso)];
      if (a || sec || g) {
        if (a) lines.push(fmtInt(a) + " card" + (a === 1 ? "" : "s") + " answered, " + pct(c, a) + "% right");
        if (l) lines.push(fmtInt(l) + " newly learned");
        if (r) lines.push(fmtInt(r) + " reviewed (learned again)");
        if (f) lines.push(fmtInt(f) + " forgotten (now need review)");
        if (sec) lines.push(fmtTime(sec) + " studied");
        if (g) lines.push(g + " Match game" + (g === 1 ? "" : "s"));
      } else lines.push("No study");
      hoverable(cell, lines);
      if (iso === d.today) cell.classList.add("today");
      grid.append(cell);
    });
    const days = h("div", "qz-heat-days");
    ["Mon", "", "Wed", "", "Fri", "", ""].forEach((t) => days.append(h("span", "", t)));
    const body = h("div", "qz-heat-body");
    body.append(days, grid);
    wrap.append(months, body);
    const scale = h("div", "qz-heat-scale");
    scale.append(h("span", "", "Less"));
    for (let i = 0; i <= 4; i++) scale.append(h("i", "lv" + i));
    scale.append(h("span", "", "More"));
    s.append(wrap, scale);
    return s;
  }

  // inside each day's bar, from the bottom: cards newly learned, cards
  // reviewed (learned again after being forgotten) and cards forgotten
  const DAY_PARTS = [
    [5, "learned", "Newly learned", "newly learned"],
    [6, "reviewed", "Reviewed", "reviewed (learned again)"],
    [7, "forgot", "Forgotten", "forgotten (now need review)"],
  ];
  function recentBars(d) {
    const days = d.series.slice(-14);
    const s = section("Last two weeks", "cards answered each day");
    const max = Math.max(1, ...days.map((x) => x[1]));
    const chart = h("div", "qz-bars");
    const axis = h("div", "qz-bars-axis");
    axis.append(h("span", "", fmtInt(max)), h("span", "", "0"));
    const plot = h("div", "qz-bars-plot");
    days.forEach((day) => {
      const [iso, a, c, sec] = day;
      const col = h("div", "qz-bar-col");
      const bar = h("i", a ? "" : "zero");
      bar.style.height = (a / max) * 100 + "%";
      let left = a;
      const parts = [];
      DAY_PARTS.forEach(([k, cls]) => {
        const n = Math.min(day[k] || 0, left);
        left -= n;
        if (n) parts.push([cls, n]);
      });
      // stack from the bottom: the column runs bottom-up, so add in reverse
      parts.slice().reverse().forEach(([cls, n], j) => {
        const seg = h("b", "part " + cls);
        seg.style.height = (n / a) * 100 + "%";
        bar.append(seg);
      });
      if (parts.length && left === 0) bar.classList.add("full");
      col.append(bar, h("span", "qz-bar-x" + (iso === d.today ? " today" : ""), dateOf(iso).toLocaleDateString(undefined, { weekday: "narrow" })));
      hoverable(col, [dayLabel(iso),
        ...(a ? [fmtInt(a) + " answered, " + pct(c, a) + "% right"] : ["No study"]),
        ...DAY_PARTS.filter(([k]) => day[k]).map(([k, , , words]) => fmtInt(day[k]) + " " + words),
        ...(sec ? [fmtTime(sec) + " studied"] : [])]);
      plot.append(col);
    });
    chart.append(axis, plot);
    const legend = h("ul", "qz-stats-legend qz-bars-legend");
    const sum = (k) => days.reduce((n, x) => n + (x[k] || 0), 0);
    [["seg-answered", "Answered", sum(1)], ...DAY_PARTS.map(([k, cls, name]) => ["seg-day-" + cls, name, sum(k)])].forEach(([cls, name, n]) => {
      const li = h("li", "");
      li.append(h("i", cls), h("span", "", name + " "), h("b", "", fmtInt(n)));
      legend.append(li);
    });
    s.append(chart, legend);
    return s;
  }

  function modes(d) {
    const m = d.totals.modes || {};
    const s = section("By mode", "cards answered");
    const max = Math.max(1, ...Object.values(m));
    const list = h("div", "qz-modebars");
    Object.keys(MODE_NAMES).forEach((k) => {
      const row = h("div", "qz-modebar");
      const track = h("div", "track");
      const fill = h("i", "");
      fill.style.width = ((m[k] || 0) / max) * 100 + "%";
      track.append(fill);
      row.append(h("span", "name", MODE_NAMES[k]), track, h("b", "", fmtInt(m[k] || 0)));
      list.append(row);
    });
    const row = h("div", "qz-modebar qz-modebar-match");
    row.append(h("span", "name", "Match"), h("span", "games", d.totals.games + " game" + (d.totals.games === 1 ? "" : "s")));
    const best = Object.entries(d.matchBest || {}).sort((a, b) => Number(a[0]) - Number(b[0]));
    if (best.length) row.append(h("span", "best", "Best: " + best.map(([p, t]) => p + " pairs " + Number(t).toFixed(1) + " s").join(" · ")));
    list.append(row);
    s.append(list);
    return s;
  }

  function deckTable(d, onPick) {
    const s = section("Decks", d.decks.length + " studied here");
    if (!d.decks.length) {
      s.append(h("p", "qz-stats-foot", "Decks show up here once you've studied them with statistics on."));
      return s;
    }
    const scroll = h("div", "qz-stats-tablewrap");
    const t = h("table", "qz-stats-table");
    const head = h("tr");
    ["Deck", "Learned", "Answered", "Time", "Last studied"].forEach((x) => head.append(h("th", "", x)));
    t.append(h("thead"));
    t.tHead.append(head);
    const body = h("tbody");
    d.decks.forEach((k) => {
      const tr = h("tr");
      const nameCell = h("td", "deck");
      if (onPick) {
        const b = h("button", "qz-linkbtn", k.name);
        b.type = "button";
        b.addEventListener("click", () => onPick(k.id));
        nameCell.append(b);
      } else nameCell.textContent = k.name;
      const learned = h("td", "num");
      learned.append(document.createTextNode(fmtInt(k.learned) + " "), h("span", "of", "of " + fmtInt(k.total)));
      tr.append(nameCell, learned, h("td", "num", fmtInt(k.answers)), h("td", "num", fmtTime(k.seconds)), h("td", "", ago(k.last, d.today)));
      body.append(tr);
    });
    t.append(body);
    scroll.append(t);
    s.append(scroll);
    return s;
  }

  // ------------------------------------------------------------ the screen
  function render(el, d, opts) {
    opts = opts || {};
    hideTip();
    const out = h("div", "qz-stats-body");
    if (!d.tracking) {
      const off = h("p", "qz-stats-notice", "Statistics are off, so practice isn't being recorded. Card progress below still comes from your answers. Turn statistics on in Options.");
      out.append(off);
    }

    const tiles = h("div", "qz-stat-tiles");
    const c = d.cards, t = d.totals;
    tiles.append(
      tile("Cards learned", fmtInt(c.learned), (c.total ? pct(c.learned, c.total) + "% of " + fmtInt(c.total) : "") +
        (d.last7.learned ? " · +" + fmtInt(d.last7.learned) + " this week" : "") +
        (c.review ? " · " + fmtInt(c.review) + " to review" : "")),
      tile("Day streak", d.streak.current + (d.streak.current === 1 ? " day" : " days"), "Longest: " + d.streak.longest),
      tile("Days practised", d.last30.days + " of 30", "in the last 30 days"),
      tile("Time studied", fmtTime(t.seconds), fmtTime(d.last7.seconds) + " this week"),
      tile("Accuracy", d.last30.answers ? pct(d.last30.correct, d.last30.answers) + "%" : "–", d.last30.answers ? fmtInt(d.last30.answers) + " answers, last 30 days" : "no answers in 30 days")
    );
    out.append(tiles);

    out.append(cardProgress(d));
    if (d.hasLog || d.tracking) {
      const pair = h("div", "qz-stats-pair");
      pair.append(recentBars(d), modes(d));
      out.append(heatmap(d), pair);
    }
    if (!d.hasLog && d.tracking) {
      out.append(h("p", "qz-stats-foot", "Practice is recorded from now on: days, time, streaks and accuracy fill in as you study."));
    }
    if (d.scope === "all") out.append(deckTable(d, opts.onPickDeck));
    el.replaceChildren(out);
  }

  // ------------------------------------------------------------ confetti
  // A short burst over the Stats screen the first time a deck is 100% learned.
  function confetti(host) {
    if (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const canvas = h("canvas", "qz-confetti");
    canvas.setAttribute("aria-hidden", "true");
    host.append(canvas);
    const dpr = window.devicePixelRatio || 1;
    const W = host.clientWidth, H = host.clientHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    const ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);
    const css = getComputedStyle(host);
    const pick = (v, f) => (css.getPropertyValue(v).trim() || f);
    const colors = [pick("--accent", "#3b4ed6"), pick("--know", "#13896a"), pick("--star", "#e3a000"), pick("--learning", "#d9772a"), "#e8508a", "#4fb3e8"];
    // pieces start above the top edge, staggered, and drift down with a sway
    const bits = [];
    const N = Math.round(Math.min(220, Math.max(120, W / 5)));
    for (let i = 0; i < N; i++) {
      bits.push({
        x: Math.random() * W, y: -20 - Math.random() * H * 0.5,
        vy: 1.5 + Math.random() * 1.5,           // px per frame at 60 fps: a gentle fall
        drift: (Math.random() - 0.5) * 0.6,
        sway: 0.6 + Math.random() * 1.2, swayRate: 0.02 + Math.random() * 0.03, phase: Math.random() * Math.PI * 2,
        w: 6 + Math.random() * 6, hgt: 4 + Math.random() * 4,
        rot: Math.random() * Math.PI, vr: (Math.random() - 0.5) * 0.12,
        flip: Math.random() * Math.PI * 2, flipRate: 0.05 + Math.random() * 0.08,
        color: colors[i % colors.length],
      });
    }
    const LIFE = 5200, FADE = 1000;
    let start = 0, prev = 0;
    function frame(now) {
      if (!start) start = prev = now;
      const t = now - start;
      const k = Math.min(3, (now - prev) / (1000 / 60)); // frame-rate independent
      prev = now;
      ctx.clearRect(0, 0, W, H);
      const fade = t > LIFE - FADE ? Math.max(0, (LIFE - t) / FADE) : 1;
      bits.forEach((b) => {
        b.vy = Math.min(b.vy + 0.012 * k, 3.8);  // light gravity, low top speed
        b.phase += b.swayRate * k;
        b.x += (b.drift + Math.sin(b.phase) * b.sway) * k;
        b.y += b.vy * k;
        b.rot += b.vr * k;
        b.flip += b.flipRate * k;
        if (b.y > H + 20) return;
        ctx.save();
        ctx.globalAlpha = fade;
        ctx.translate(b.x, b.y);
        ctx.rotate(b.rot);
        ctx.scale(1, Math.cos(b.flip) * 0.8 + 0.2 * Math.sign(Math.cos(b.flip) || 1)); // tumbling
        ctx.fillStyle = b.color;
        ctx.fillRect(-b.w / 2, -b.hgt / 2, b.w, b.hgt);
        ctx.restore();
      });
      if (t < LIFE && canvas.isConnected) requestAnimationFrame(frame);
      else canvas.remove();
    }
    requestAnimationFrame(frame);
  }

  window.QZ_STATS = { render, hideTip, confetti };
})();
