// DG-UniCa website: builds header/footer and renders each page from the YAML files in /data.

const NAV = [
  ["index.html", "Home"],
  ["research.html", "Research"],
  ["people.html", "People"],
  ["seminars.html", "Seminars"],
  ["events.html", "Events"],
  ["publications.html", "Publications"],
  ["preprints.html", "Preprints"],
];

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const link = (url, text, cls = "") => url ? `<a href="${esc(url)}" target="_blank" rel="noopener" class="${cls}">${text}</a>` : text;
const initials = (name) => name.split(/\s+/).filter((w) => /^[A-ZÀ-Ý]/.test(w)).map((w) => w[0]).slice(0, 2).join("");

async function load(name) {
  const res = await fetch(`data/${name}.yml`, { cache: "no-cache" }); // always pick up edited data files
  if (!res.ok) throw new Error(`Cannot load data/${name}.yml`);
  return jsyaml.load(await res.text());
}

function parseDate(d) {
  if (d instanceof Date) return d;
  const [y, m, day] = String(d).split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, day));
}
function today() {
  const n = new Date();
  return new Date(Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()));
}
const fmt = (d, opts) => d.toLocaleDateString("en-GB", { timeZone: "UTC", ...opts });

/* ---------- Layout ---------- */
function buildChrome(site) {
  let page = location.pathname.split("/").pop() || "index.html";
  if (page === "topic.html") page = "research.html";
  const header = document.createElement("header");
  header.className = "site-header";
  header.innerHTML = `
    <div class="wrap">
      <a class="brand" href="index.html">
        <span class="brand-mark"><img src="assets/img/logo.png" alt="DG-UniCa logo"></span>
        <span>${esc(site.name)}<small>Differential Geometry · ${esc(site.university)}</small></span>
      </a>
      <button class="menu-btn" aria-label="Menu">☰</button>
      <nav><ul>${NAV.map(([href, label]) => `<li><a href="${href}" class="${href === page ? "active" : ""}">${label}</a></li>`).join("")}</ul></nav>
    </div>`;
  document.body.prepend(header);
  header.querySelector(".menu-btn").onclick = () => header.querySelector("nav").classList.toggle("open");

  const footer = document.createElement("footer");
  footer.innerHTML = `
    <div class="wrap foot-right">
      <div class="foot-addr">${site.address.map((l) => l === site.university ? link(site.university_url, esc(l)) : l === site.department ? link(site.department_url, esc(l)) : link(site.map_url, esc(l))).join("<br>")}</div>
      ${link(site.department_url, `<img class="foot-logo" src="assets/img/logo-dmi.png" alt="Department of Mathematics and Computer Science (DMI)">`)}
    </div>`;
  document.body.append(footer);
}

/* ---------- Components ---------- */
// A body block: "## Title" -> heading, a list -> bullet list, "$$...$$" -> displayed formula, else paragraph.
function block(b) {
  if (Array.isArray(b)) return `<ul>${b.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
  const s = String(b).trim();
  if (s.startsWith("## ")) return `<h3>${esc(s.slice(3))}</h3>`;
  if (s.startsWith("$$")) return `<div class="display-math">${esc(s)}</div>`;
  return `<p>${esc(s)}</p>`;
}

const topicUrl = (t) => `topic.html?t=${encodeURIComponent(t.slug)}`;

function topicCard(t) {
  return `<a class="card topic-card" href="${topicUrl(t)}">
    <div class="topic-thumb symbol">${esc(t.icon || "•")}</div>
    <h3>${esc(t.title)}</h3><p>${esc(t.text)}</p><span class="more">Read more →</span></a>`;
}

function personCard(p) {
  const av = p.photo ? `<img src="${esc(String(p.photo).replace(/^\/+/, ""))}" alt="">` : esc(initials(p.name));
  const meta = p.role || p.now || "";
  const inner = `<div class="avatar">${av}</div><div><div class="name">${esc(p.name)}</div>${meta ? `<div class="meta">${esc(meta)}</div>` : ""}</div>`;
  return p.url
    ? `<a class="card person" href="${esc(p.url)}" target="_blank" rel="noopener">${inner}</a>`
    : `<div class="card person">${inner}</div>`;
}

function talkRow(t, isNext = false) {
  const d = parseDate(t.date);
  const abstract = t.abstract ? `<details class="abstract"><summary>Abstract</summary>${String(t.abstract).trim().split(/\n\s*\n/).map((x) => `<p>${esc(x)}</p>`).join("")}</details>` : "";
  return `
    <div class="talk ${isNext ? "next" : ""}">
      <div class="date-box"><div class="m">${fmt(d, { month: "short" })}</div><div class="d">${fmt(d, { day: "numeric" })}</div><div class="m">${fmt(d, { year: "numeric" })}</div></div>
      <div>
        ${isNext ? `<div class="badge">Next talk</div>` : ""}
        <div class="title">${esc(t.title)}</div>
        <div class="speaker">${esc(t.speaker)}${t.affiliation ? ` · ${esc(t.affiliation)}` : ""}${t.note ? ` · ${esc(t.note)}` : ""}</div>
        ${abstract}
      </div>
    </div>`;
}

function splitTalks(sem) {
  const now = today();
  const talks = [...sem.talks].sort((a, b) => parseDate(a.date) - parseDate(b.date));
  return {
    upcoming: talks.filter((t) => parseDate(t.date) >= now),
    past: talks.filter((t) => parseDate(t.date) < now).reverse(),
  };
}

// Events grouped by year on a vertical timeline (newest year first).
function eventTimeline(events) {
  const years = [...new Set(events.map((e) => e.year ?? "—"))].sort((a, b) => (b === "—") - (a === "—") || b - a);
  return `<div class="timeline">${years.map((y) => {
    const list = events.filter((e) => (e.year ?? "—") === y);
    return `<div class="tl-year">
      <div class="tl-marker"><span class="tl-dot"></span><span class="tl-label">${esc(y)}</span><span class="tl-count">${list.length} event${list.length === 1 ? "" : "s"}</span></div>
      <div class="tl-events">${list.map((e) => `
        <${e.url ? `a href="${esc(e.url)}" target="_blank" rel="noopener"` : "div"} class="card tl-event">
          <div class="tl-title">${esc(e.title)}</div>
          ${e.place ? `<div class="tl-place">📍 ${esc(e.place)}</div>` : ""}
          ${e.url ? `<span class="tl-link">Website ↗</span>` : ""}
        </${e.url ? "a" : "div"}>`).join("")}
      </div></div>`;
  }).join("")}</div>`;
}

function pubRow(p) {
  return `<li class="pub" data-search="${esc((p.authors + " " + p.title + " " + p.journal + " " + p.year).toLowerCase())}">
    <div class="authors">${esc(p.authors)}</div>
    <div>${link(p.url, `<span class="ptitle">${esc(p.title)}</span>`)}</div>
    <div class="journal"><i>${esc(p.journal)}</i> ${esc(p.details || "")}${p.arxiv && p.arxiv !== "none" ? ` ${link(p.arxiv, `arXiv:${esc(p.arxiv.split("/abs/")[1] || "")}`, "arxiv-link")}` : ""}</div>
  </li>`;
}

/* ---------- Pages ---------- */
const pages = {
  async home(main, site) {
    const [sem, pre, vis] = await Promise.all([load("seminars"), load("preprints").catch(() => ({})), load("visitors").catch(() => ({}))]);
    const now = today();
    const visitors = (vis.visitors || []).filter((v) => (!v.from || parseDate(v.from) <= now) && (!v.until || parseDate(v.until) >= now));
    const expected = (vis.visitors || []).filter((v) => v.from && parseDate(v.from) > now).sort((a, b) => parseDate(a.from) - parseDate(b.from));
    // Period of stay in a date box: "NOV / 9–27 / 2026"; whole months: "APR–MAY / 2027"
    const mon = (d) => d.toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" });
    const stay = (v) => {
      if (!v.from && !v.until) return "";
      const f = parseDate(v.from || v.until), u = parseDate(v.until || v.from);
      const lastDay = new Date(Date.UTC(u.getUTCFullYear(), u.getUTCMonth() + 1, 0)).getUTCDate();
      const months = mon(f) === mon(u) && f.getUTCFullYear() === u.getUTCFullYear() ? mon(f) : `${mon(f)}–${mon(u)}`;
      const years = f.getUTCFullYear() === u.getUTCFullYear() ? f.getUTCFullYear() : `${f.getUTCFullYear()}–${String(u.getUTCFullYear()).slice(2)}`;
      if (v.from && v.until && f.getUTCDate() === 1 && u.getUTCDate() === lastDay)
        return `<div class="date-box stay"><div class="d small">${months}</div><div class="m">${years}</div></div>`;
      const days = !v.from ? `–${u.getUTCDate()}` : !v.until ? `${f.getUTCDate()}–` : `${f.getUTCDate()}–${u.getUTCDate()}`;
      return `<div class="date-box stay"><div class="m">${months}</div><div class="d">${days}</div><div class="m">${years}</div></div>`;
    };
    const visitorRow = (v) => `<li>
              ${stay(v)}
              <div><div class="vname">${link(v.url, esc(v.name))}</div>
              <div class="vaff">${esc(v.affiliation || "")}</div></div>
            </li>`;
    const preprints = (pre.preprints || []).slice(0, 5);
    const { upcoming } = splitTalks(sem);
    main.innerHTML = `
      <section class="hero"><div class="wrap">
        <div>
          <div class="eyebrow">${esc(site.university)}</div>
          <h1>${esc(site.tagline)}</h1>
          <p class="lead">${esc(site.intro)}</p>
          <div class="btns"><a class="btn primary" href="research.html">Our research</a><a class="btn" href="people.html">People</a></div>
        </div>
        <figure class="hero-figure" title="Helicoid ⟷ catenoid: an associated family of minimal surfaces"><canvas id="surface" aria-label="Animation: helicoid deforming into a catenoid"></canvas></figure>
      </div></section>

      <section class="block"><div class="wrap home-cols">
        <div>
          <div class="section-title"><h2>Upcoming seminars</h2><a href="seminars.html">All seminars →</a></div>
          ${upcoming.length ? upcoming.slice(0, 3).map((t, i) => talkRow(t, i === 0)).join("") : `<p class="empty">No seminars scheduled at the moment.</p>`}
          ${visitors.length || expected.length ? `<div class="visitors">
            <h2>Visitors</h2>
            ${visitors.length ? `<p class="preprints-sub">Currently visiting the group</p>
            <ul>${visitors.map(visitorRow).join("")}</ul>` : ""}
            ${expected.length ? `<p class="preprints-sub visitors-next">Expected visitors</p>
            <ul>${expected.map(visitorRow).join("")}</ul>` : ""}
          </div>` : ""}
        </div>
        ${preprints.length ? `<aside class="preprints">
          <div class="section-title"><h2>New on arXiv</h2><a href="preprints.html">All →</a></div>
          <p class="preprints-sub">Recent preprints by members of the group</p>
          <ul>${preprints.map((p) => `<li>
            ${link(p.url, `<span class="ptitle">${esc(p.title)}</span>`)}
            <div class="authors">${esc(p.authors)}</div>
            <div class="pdate">arXiv:${esc(p.url.split("/abs/")[1] || "")} · ${parseDate(p.date).toLocaleDateString("en-GB", { month: "short", year: "numeric" })}</div>
          </li>`).join("")}</ul>
        </aside>` : ""}
      </div></section>`;
    drawSurface(document.getElementById("surface"));
  },

  async research(main, site) {
    const research = await load("research");
    main.innerHTML = `
      <section class="page-head"><div class="wrap"><h1>Research</h1>
        <p>Our main lines of research. Choose a topic to read more about it, see who works on it and find related papers.</p></div></section>
      <section class="block"><div class="wrap"><div class="grid cols-3">${research.map(topicCard).join("")}</div></div></section>
      ${site.opportunities ? `
      <section class="block" id="opportunities"><div class="wrap">
        <h2>Opportunities for students</h2>
        <p class="section-intro">Interested in writing a thesis or a PhD in differential geometry? Here are some possible topics: get in touch with any member of the group.</p>
        <div class="two-col">
          <div class="card"><h3>Possible Master's theses</h3><ul class="topics-list">${site.opportunities.master.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
          <div class="card"><h3>Possible PhD projects</h3><ul class="topics-list">${site.opportunities.phd.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
        </div>
      </div></section>` : ""}`;
  },

  async topic(main) {
    const [research, people, pubs, pre] = await Promise.all([load("research"), load("people"), load("publications"), load("preprints").catch(() => ({}))]);
    const slug = new URLSearchParams(location.search).get("t");
    const i = research.findIndex((t) => t.slug === slug);
    if (i < 0) { location.replace("research.html"); return; }
    const t = research[i];
    document.title = `${t.title} · DG-UniCa`;
    const everyone = [...people.faculty, ...people.junior];
    const members = (t.people || []).map((n) => everyone.find((p) => p.name === n) || { name: n });
    const related = pubs.filter((p) => (p.topics || []).includes(t.slug));
    // "selected" in research.yml lists the DOI addresses of the papers to show; without it, the 6 most recent
    // an arXiv address picks a preprint; once the paper is published, its journal version is shown instead
    const preprintRow = (u) => {
      const q = (pre.preprints || []).find((x) => x.url === u);
      return q && { authors: q.authors.split(/,\s*/).map((n) => n.replace(/^([A-ZÀ-Ý])[a-zà-ÿ]+\s+/, "$1. ")).join(", "), title: q.title, url: q.url, journal: "Preprint", details: `(${String(q.date).slice(0, 4)})`, arxiv: q.url };
    };
    const chosen = (t.selected || []).map((u) => pubs.find((p) => p.url === u || p.arxiv === u) || preprintRow(u)).filter(Boolean);
    const shown = chosen.length ? chosen : related.slice(0, 6);
    const prev = research[(i - 1 + research.length) % research.length], next = research[(i + 1) % research.length];
    main.innerHTML = `
      <section class="page-head"><div class="wrap">
        <div class="crumbs"><a href="research.html">Research</a> / ${esc(t.title)}</div>
        <h1>${esc(t.title)}</h1><p>${esc(t.text)}</p>
      </div></section>
      <section class="block"><div class="wrap topic-layout">
        <article class="prose">${(t.body || []).map(block).join("")}
          ${t.reading?.length ? `<h3>Further reading</h3><ul>${t.reading.map((r) => `<li>${link(r.url, esc(r.text))}</li>`).join("")}</ul>` : ""}
        </article>
        ${t.figures?.length ? `<aside class="figures">${t.figures.map((f) => `<figure><img src="${esc(f.src)}" alt="${esc(f.caption)}" loading="lazy"><figcaption>${esc(f.caption)}</figcaption></figure>`).join("")}</aside>` : ""}
      </div></section>
      ${members.length ? `<section class="block"><div class="wrap"><h2>People</h2><div class="grid cols-4">${members.map(personCard).join("")}</div></div></section>` : ""}
      ${shown.length ? `<section class="block"><div class="wrap"><div class="section-title"><h2>${chosen.length ? "Selected publications" : "Recent publications"}</h2>${related.length > shown.length ? `<a href="publications.html?topic=${encodeURIComponent(t.slug)}">All ${related.length} papers →</a>` : ""}</div><ul class="list">${shown.map(pubRow).join("")}</ul></div></section>` : ""}
      <section class="block"><div class="wrap topic-nav">
        <a class="card" href="${topicUrl(prev)}"><span class="meta">← Previous</span><br>${esc(prev.title)}</a>
        <a class="card" href="${topicUrl(next)}" style="text-align:right"><span class="meta">Next →</span><br>${esc(next.title)}</a>
      </div></section>`;
  },

  async people(main) {
    const p = await load("people");
    main.innerHTML = `
      <section class="page-head"><div class="wrap"><h1>People</h1><p>Faculty and PhD students of the group.</p></div></section>
      <section class="block"><div class="wrap"><h2>Faculty</h2><div class="grid cols-4">${p.faculty.map(personCard).join("")}</div></div></section>
      <section class="block"><div class="wrap"><h2>PhD students</h2><div class="grid cols-4">${p.junior.map(personCard).join("")}</div></div></section>
      ${p.show_alumni && p.alumni?.length ? `<section class="block"><div class="wrap"><h2>Alumni</h2><div class="grid cols-3">${p.alumni.map(personCard).join("")}</div></div></section>` : ""}
      ${p.show_former && p.former?.length ? `<section class="block"><div class="wrap"><h2>Former members</h2><div class="chips">${p.former.map((x) => x.url ? link(x.url, esc(x.name), "chip") : `<span class="chip">${esc(x.name)}</span>`).join("")}</div></div></section>` : ""}`;
  },

  async seminars(main) {
    const sem = await load("seminars");
    const { upcoming, past } = splitTalks(sem);
    main.innerHTML = `
      <section class="page-head"><div class="wrap"><h1>Seminars</h1><p>${esc(sem.title)}: research talks in geometry, algebra and logic, open to everyone.</p></div></section>
      <section class="block"><div class="wrap">
        <div class="info-bar"><span><b>When</b> ${esc(sem.schedule)}</span><span><b>Where</b> ${esc(sem.room)}, Department of Mathematics and Computer Science</span></div>
        <h2>Upcoming</h2>
        ${upcoming.length ? upcoming.map((t, i) => talkRow(t, i === 0)).join("") : `<p class="empty">No seminars scheduled at the moment.</p>`}
      </div></section>
      <section class="block past"><div class="wrap">
        <h2>Past talks</h2>
        ${past.map((t) => talkRow(t)).join("") || `<p class="empty">None yet.</p>`}
        <p style="margin-top:20px">${link(sem.past_editions_url, "Past editions of the seminar →")}</p>
      </div></section>`;
  },

  async events(main) {
    const events = await load("events");
    main.innerHTML = `
      <section class="page-head"><div class="wrap"><h1>Events</h1><p>Conferences and workshops organised or co-organised by members of the group in the last decade.</p></div></section>
      <section class="block"><div class="wrap">${eventTimeline(events)}</div></section>`;
  },

  async preprints(main) {
    const pre = await load("preprints");
    const items = pre.preprints || [];
    const year = (p) => String(p.date).slice(0, 4);
    const years = [...new Set(items.map(year))];
    const row = (p) => `<li class="pub" data-search="${esc((p.authors + " " + p.title).toLowerCase())}">
      <div class="authors">${esc(p.authors)}</div>
      <div>${link(p.url, `<span class="ptitle">${esc(p.title)}</span>`)}</div>
      <div class="journal">${link(p.url, `arXiv:${esc(p.url.split("/abs/")[1] || "")}`, "arxiv-link")} <span class="pdate-inline">submitted ${parseDate(p.date).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}</span></div>
    </li>`;
    main.innerHTML = `
      <section class="page-head"><div class="wrap"><h1>Preprints</h1><p>Recent preprints of members of the group on arXiv, not yet published. Published papers are listed under ${`<a href="publications.html">Publications</a>`}.</p></div></section>
      <section class="block"><div class="wrap">
        <div class="filters"><input class="search" type="search" placeholder="Filter by author or title…" aria-label="Filter preprints"></div>
        <p class="count"></p>
        ${years.map((y) => `<div class="year-group"><h2 class="year-head">${y}</h2>
          <ul class="list">${items.filter((p) => year(p) === y).map(row).join("")}</ul></div>`).join("") || `<p class="empty">No preprints at the moment.</p>`}
      </div></section>`;
    const q = main.querySelector("input.search"), count = main.querySelector(".count");
    const apply = () => {
      const text = q.value.toLowerCase().trim();
      let n = 0;
      main.querySelectorAll(".year-group").forEach((g) => {
        let shown = 0;
        g.querySelectorAll("li").forEach((li) => { const ok = li.dataset.search.includes(text); li.style.display = ok ? "" : "none"; shown += ok; });
        g.style.display = shown ? "" : "none"; n += shown;
      });
      count.textContent = `${n} preprint${n === 1 ? "" : "s"}`;
    };
    q.addEventListener("input", apply); apply();
  },

  async publications(main) {
    const [pubs, research] = await Promise.all([load("publications"), load("research")]);
    const years = [...new Set(pubs.map((p) => p.year))].sort((a, b) => b - a);
    const initial = new URLSearchParams(location.search).get("topic") || "";
    main.innerHTML = `
      <section class="page-head"><div class="wrap"><h1>Publications</h1><p>All publications of members of the group since 2000, collected from zbMATH Open.</p></div></section>
      <section class="block"><div class="wrap">
        <div class="filters">
          <input class="search" type="search" placeholder="Filter by author, title, journal…" aria-label="Filter publications">
          <select class="search topic-filter" aria-label="Filter by research topic">
            <option value="">All topics</option>
            ${research.map((t) => `<option value="${esc(t.slug)}" ${t.slug === initial ? "selected" : ""}>${esc(t.title)}</option>`).join("")}
          </select>
          <select class="search year-filter" aria-label="Filter by year">
            <option value="">All years</option>
            ${years.map((y) => `<option value="${y}">${y}</option>`).join("")}
          </select>
        </div>
        <p class="count"></p>
        <div id="pubs">${years.map((y) => `
          <div class="year-group" data-year="${y}"><h2 class="year-head">${y}</h2>
          <ul class="list">${pubs.filter((p) => p.year === y).map((p) => pubRow(p).replace("<li ", `<li data-topics="${esc((p.topics || []).join(" "))}" `)).join("")}</ul></div>`).join("")}
        </div>
      </div></section>`;
    const q = main.querySelector('input.search'), sel = main.querySelector(".topic-filter"), ysel = main.querySelector(".year-filter"), count = main.querySelector(".count");
    const apply = () => {
      const text = q.value.toLowerCase().trim(), topic = sel.value, year = ysel.value;
      let n = 0;
      main.querySelectorAll(".year-group").forEach((g) => {
        let shown = 0;
        if (year && g.dataset.year !== year) { g.style.display = "none"; return; }
        g.querySelectorAll("li").forEach((li) => {
          const ok = li.dataset.search.includes(text) && (!topic || li.dataset.topics.split(" ").includes(topic));
          li.style.display = ok ? "" : "none"; shown += ok;
        });
        g.style.display = shown ? "" : "none"; n += shown;
      });
      count.textContent = `${n} publication${n === 1 ? "" : "s"}`;
    };
    q.addEventListener("input", apply); sel.addEventListener("change", apply); ysel.addEventListener("change", apply); apply();
  },
};

/* ---------- Helicoid ↔ catenoid animation ---------- */
function drawSurface(canvas) {
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const NU = 40, NV = 16, VMAX = 1.25, TILT = 0.38;
  const t0 = performance.now();

  function frame(now) {
    const dpr = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
    if (canvas.width !== Math.round(w * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const s = reduce ? 4 : (now - t0) / 1000;
    const a = ((1 - Math.cos(s * 0.4)) / 2) * (Math.PI / 2); // 0 = helicoid, π/2 = catenoid
    const rot = s * 0.25;
    const ca = Math.cos(a), sa = Math.sin(a), cr = Math.cos(rot), sr = Math.sin(rot);
    const S = Math.min(w, h) / 6.2, cx = w / 2, cy = h / 2 - 8;
    const col = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim();

    const P = (u, v) => {
      const x = ca * Math.sinh(v) * Math.sin(u) + sa * Math.cosh(v) * Math.cos(u);
      const y = -ca * Math.sinh(v) * Math.cos(u) + sa * Math.cosh(v) * Math.sin(u);
      const z = u * ca + v * sa;
      const x1 = x * cr - y * sr, y1 = x * sr + y * cr;
      const Y = z * Math.cos(TILT) - y1 * Math.sin(TILT);
      const depth = y1 * Math.cos(TILT) + z * Math.sin(TILT);
      return [cx + x1 * S, cy - Y * S * 0.9, depth];
    };
    const line = (pts) => {
      for (let k = 1; k < pts.length; k++) {
        const [x0, y0, d0] = pts[k - 1], [x1, y1, d1] = pts[k];
        ctx.globalAlpha = Math.max(0.12, Math.min(0.9, 0.5 - (d0 + d1) / 8));
        ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
      }
    };
    ctx.strokeStyle = col; ctx.lineWidth = 1;
    for (let i = 0; i <= NU; i++) {
      const u = -Math.PI + (2 * Math.PI * i) / NU, pts = [];
      for (let j = 0; j <= 24; j++) pts.push(P(u, -VMAX + (2 * VMAX * j) / 24));
      line(pts);
    }
    for (let j = 0; j <= NV; j++) {
      const v = -VMAX + (2 * VMAX * j) / NV, pts = [];
      for (let i = 0; i <= 60; i++) pts.push(P(-Math.PI + (2 * Math.PI * i) / 60, v));
      line(pts);
    }
    ctx.globalAlpha = 1;
    if (!reduce) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

/* ---------- Boot ---------- */
(async function () {
  const main = document.getElementById("content");
  try {
    const site = await load("site");
    buildChrome(site);
    await pages[document.body.dataset.page](main, site);
    if (window.renderMathInElement) renderMathInElement(main, { delimiters: [{ left: "$$", right: "$$", display: true }, { left: "$", right: "$", display: false }], throwOnError: false });
  } catch (err) {
    main.innerHTML = `<div class="wrap" style="padding:40px 20px"><p>Could not load the page data (${esc(err.message)}). If you opened the file directly, start a local server: <code>python3 -m http.server</code>.</p></div>`;
    console.error(err);
  }
})();

/* ---------- Spectral Geometry: animated Chladni figures ---------- */
// Optional. Replaces the image assets/img/research/chladni.png with its animated version and adds a
// link to a video at the end of its caption. Without this block the page shows the static image.
(() => {
  // Neumann eigenfunctions of the Laplacian. Square [0,1]^2: cos(nπx)cos(mπy)cosα + cos(mπx)cos(nπy)sinα;
  // disc: J_n(j'_{n,k} r) cos(nθ).
  function drawChladni(canvas) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const NAVY = "#2a3a64", RED = "#8e2f33", GREY = "#8a93a8";
    const G = 96; // grid points per side
    const HOLD = 2.4, MOVE = 2.0; // seconds

    // Bessel J_n by its integral representation (trapezoidal rule, exponentially accurate)
    const J = (n, x) => {
      let s = 0;
      const M = 64;
      for (let i = 0; i <= M; i++) {
        const t = (Math.PI * i) / M, w = i === 0 || i === M ? 0.5 : 1;
        s += w * Math.cos(n * t - x * Math.sin(t));
      }
      return s / M;
    };
    const normalize = (a) => {
      let m = 0;
      for (const v of a) m = Math.max(m, Math.abs(v));
      for (let i = 0; i < a.length; i++) a[i] /= m;
      return a;
    };

    const square = [[1, 2, 1], [1, 2, -1], [1, 3, 1], [1, 3, -1], [2, 3, 1], [2, 3, 0], [2, 3, -1],
      [1, 4, -1], [3, 4, 1], [3, 4, -1], [2, 5, 1], [1, 5, -1]].map(([n, m, s]) => {
      const al = (s * Math.PI) / 4, ca = Math.cos(al), sa = Math.sin(al), a = new Float32Array(G * G);
      for (let i = 0; i < G; i++) for (let j = 0; j < G; j++) {
        const x = i / (G - 1), y = j / (G - 1);
        a[i * G + j] = Math.cos(n * Math.PI * x) * Math.cos(m * Math.PI * y) * ca +
          Math.cos(m * Math.PI * x) * Math.cos(n * Math.PI * y) * sa;
      }
      return normalize(a);
    });

    // [n, j'_{n,k}] : zeros of J_n' (Neumann condition on the unit circle)
    const discModes = [[2, 3.0542], [0, 3.8317], [3, 4.2012], [1, 5.3314], [4, 5.3176], [2, 6.7061],
      [0, 7.0156], [5, 6.4156], [3, 8.0152], [1, 8.5363], [6, 7.5013], [4, 9.2824]];
    const disc = discModes.map(([n, z]) => {
      const R = 240, rad = new Float32Array(R + 2);
      for (let i = 0; i <= R + 1; i++) rad[i] = J(n, (z * 1.05 * i) / R);
      const ang = 0.37 * n, a = new Float32Array(G * G);
      for (let i = 0; i < G; i++) for (let j = 0; j < G; j++) {
        const x = (2 * i) / (G - 1) - 1, y = (2 * j) / (G - 1) - 1, r = Math.hypot(x, y);
        const q = Math.min(R, (r / 1.05) * R), k = Math.floor(q), f = q - k;
        a[i * G + j] = (rad[k] * (1 - f) + rad[k + 1] * f) * Math.cos(n * Math.atan2(y, x) + ang);
      }
      return normalize(a);
    });

    const LEVELS = [-0.75, -0.5, -0.25, 0.25, 0.5, 0.75];
    const buf = new Float32Array(G * G);

    // marching squares on buf, drawn in the box (x0, y0, size)
    function contour(L, x0, y0, size) {
      const h = size / (G - 1);
      ctx.beginPath();
      for (let i = 0; i < G - 1; i++) for (let j = 0; j < G - 1; j++) {
        const v = [buf[i * G + j], buf[(i + 1) * G + j], buf[(i + 1) * G + j + 1], buf[i * G + j + 1]];
        const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]];
        let pts = [];
        for (let k = 0; k < 4; k++) {
          const a = v[k] - L, b = v[(k + 1) % 4] - L;
          if ((a < 0) !== (b < 0)) {
            const t = a / (a - b), p = c[k], q = c[(k + 1) % 4];
            pts.push([x0 + (p[0] + t * (q[0] - p[0])) * h, y0 + size - (p[1] + t * (q[1] - p[1])) * h]);
          }
        }
        for (let k = 0; k + 1 < pts.length; k += 2) { ctx.moveTo(pts[k][0], pts[k][1]); ctx.lineTo(pts[k + 1][0], pts[k + 1][1]); }
      }
      ctx.stroke();
    }

    function plate(states, t, x0, y0, size, round) {
      const per = HOLD + MOVE, n = states.length, k = Math.floor(t / per) % n;
      const u = (t % per) - HOLD, s = u <= 0 ? 0 : (1 - Math.cos((Math.PI * u) / MOVE)) / 2;
      const A = states[k], B = states[(k + 1) % n];
      let m = 0;
      for (let i = 0; i < buf.length; i++) { buf[i] = (1 - s) * A[i] + s * B[i]; m = Math.max(m, Math.abs(buf[i])); }
      for (let i = 0; i < buf.length; i++) buf[i] /= m;

      ctx.save();
      ctx.beginPath();
      if (round) ctx.arc(x0 + size / 2, y0 + size / 2, size / 2, 0, 2 * Math.PI); else ctx.rect(x0, y0, size, size);
      ctx.clip();
      ctx.lineWidth = 1; ctx.globalAlpha = 0.8;
      for (const L of LEVELS) {
        ctx.strokeStyle = L > 0 ? NAVY : GREY;
        ctx.setLineDash(L > 0 ? [] : [3, 3]);
        contour(L, x0, y0, size);
      }
      ctx.setLineDash([]); ctx.globalAlpha = 1;
      ctx.strokeStyle = RED; ctx.lineWidth = 2.4; ctx.lineCap = "round";
      contour(0, x0, y0, size);
      ctx.restore();
      ctx.strokeStyle = NAVY; ctx.lineWidth = 1.6;
      ctx.beginPath();
      if (round) ctx.arc(x0 + size / 2, y0 + size / 2, size / 2, 0, 2 * Math.PI); else ctx.rect(x0, y0, size, size);
      ctx.stroke();
    }

    let visible = true;
    if ("IntersectionObserver" in window)
      new IntersectionObserver((e) => { visible = e[0].isIntersecting; }).observe(canvas);
    const t0 = performance.now();
    function frame(now) {
      if (visible || reduce) {
        const dpr = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
        if (canvas.width !== Math.round(w * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, w, h);
        const pad = 6, size = Math.min(h - 2 * pad, (w - 3 * pad) / 2 - 4);
        const gap = (w - 2 * size) / 3;
        const t = reduce ? 0 : Math.max(0, (now - t0) / 1000);
        plate(disc, t, gap, (h - size) / 2, size, true);
        plate(square, t + (HOLD + MOVE) / 2, 2 * gap + size, (h - size) / 2, size, false);
      }
      if (!reduce) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  const VIDEO = "https://www.youtube.com/watch?v=wvJAgrUBF4w";
  const swap = () => document.querySelectorAll('img[src$="chladni.png"]').forEach((img) => {
    const c = document.createElement("canvas");
    c.style.cssText = "width:100%;aspect-ratio:2/1;display:block";
    c.setAttribute("aria-label", img.alt);
    const cap = img.parentElement.querySelector("figcaption");
    img.replaceWith(c);
    drawChladni(c);
    if (cap) cap.insertAdjacentHTML("beforeend",
      ` <a href="${VIDEO}" target="_blank" rel="noopener" style="color:#2a3a64">Watch a real Chladni plate</a>.`);
  });
  new MutationObserver(swap).observe(document.documentElement, { childList: true, subtree: true });
})();

/* ---------- Harmonic maps: animated r-harmonic parallels of S^2 ---------- */
// Replaces assets/img/research/r-harmonic-parallels.svg with an animation: the parallel of radius 1/√r
// of the unit sphere, which is r-harmonic, climbs from the equator (r = 1) to r = 8.
// Without this block the page shows the static image.
(() => {
  function drawParallels(canvas) {
    const ctx = canvas.getContext("2d");
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const NAVY = "#2a3a64", RED = "#8e2f33", GREY = "#8a93a8";
    const E = (25 * Math.PI) / 180, ce = Math.cos(E), se = Math.sin(E);
    const RMAX = 8, HOLD = 1.9, MOVE = 1.2, END = 3.0, FADE = 0.6;
    const CYCLE = (RMAX - 1) * (HOLD + MOVE) + END + FADE;
    const N = 240;
    const name = (k) => k === 1 ? "harmonic (the equator)" : k === 2 ? "biharmonic" : k === 3 ? "triharmonic" : `${k}-harmonic`;
    const ease = (s) => s * s * (3 - 2 * s);

    // the curve t -> P(t) on the unit sphere, solid where visible and dashed where hidden
    function curve(P, cx, cy, R, color, width, alpha) {
      for (const front of [false, true]) {
        ctx.beginPath();
        let pen = false;
        for (let i = 0; i <= N; i++) {
          const [x, y, z] = P((2 * Math.PI * i) / N);
          if ((-y * ce + z * se >= 0) === front) {
            const X = cx + R * x, Y = cy - R * (y * se + z * ce);
            pen ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y);
            pen = true;
          } else pen = false;
        }
        ctx.setLineDash(front ? [] : [3, 4]);
        ctx.globalAlpha = alpha * (front ? 1 : 0.35);
        ctx.strokeStyle = color;
        ctx.lineWidth = width;
        ctx.stroke();
      }
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;
    }
    const parallel = (r) => {
      const h = Math.sqrt(1 - 1 / r), p = 1 / Math.sqrt(r);
      return (t) => [p * Math.cos(t), p * Math.sin(t), h];
    };

    function scene(w, h, r, trail, label, labelAlpha) {
      const fs = Math.max(13, Math.min(22, w / 20));
      const R = Math.min(w * 0.42, (h - fs * 3.1 - 10) / 2), cx = w / 2, cy = h - R - 6;
      const g = ctx.createRadialGradient(cx - R * 0.3, cy - R * 0.4, R * 0.1, cx, cy, R);
      g.addColorStop(0, "#ffffff");
      g.addColorStop(1, "#dfe5f1");
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, 2 * Math.PI);
      ctx.fillStyle = g;
      ctx.fill();
      ctx.strokeStyle = NAVY;
      ctx.lineWidth = 1.4;
      ctx.stroke();
      for (let k = 0; k < 6; k++) {
        const ph = (k * Math.PI) / 6;
        curve((t) => [Math.cos(t) * Math.cos(ph), Math.cos(t) * Math.sin(ph), Math.sin(t)], cx, cy, R, GREY, 0.7, 0.5);
      }
      for (const k of trail) curve(parallel(k), cx, cy, R, RED, 1.3, 0.5);
      curve(parallel(r), cx, cy, R, RED, 2.6, 1);
      ctx.beginPath();
      ctx.arc(cx, cy - R * ce, 2.5, 0, 2 * Math.PI);
      ctx.fillStyle = NAVY;
      ctx.fill();

      ctx.textBaseline = "alphabetic";
      ctx.globalAlpha = labelAlpha;
      ctx.fillStyle = RED;
      ctx.font = `italic ${fs * 1.25}px Georgia, 'Times New Roman', serif`;
      ctx.fillText(label[0], 10, fs * 1.4);
      ctx.font = `italic ${fs * 0.85}px Georgia, 'Times New Roman', serif`;
      ctx.fillText(label[1], 10, fs * 2.5);
      ctx.globalAlpha = 1;
    }

    let visible = true;
    if ("IntersectionObserver" in window)
      new IntersectionObserver((e) => { visible = e[0].isIntersecting; }).observe(canvas);
    const t0 = performance.now();
    function frame(now) {
      if (visible || reduce) {
        const dpr = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
        if (canvas.width !== Math.round(w * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, w, h);
        if (reduce) {
          scene(w, h, RMAX, [1, 2, 3, 4, 5, 6, 7], ["r = 1, 2, …, 8", "the parallel of radius 1/√r is r-harmonic"], 1);
        } else {
          let t = ((now - t0) / 1000) % CYCLE, k = 1;
          while (k < RMAX && t >= HOLD + MOVE) { t -= HOLD + MOVE; k++; }
          let r = k, alpha = 1, shown = k;
          if (k < RMAX && t > HOLD) {                 // moving from r = k to r = k + 1
            const s = ease((t - HOLD) / MOVE);
            r = k + s;
            alpha = Math.abs(1 - 2 * s);
            shown = s < 0.5 ? k : k + 1;
          } else if (k === RMAX && t > END) {        // fade out before starting again
            alpha = 1 - (t - END) / FADE;
          }
          const trail = [];
          for (let j = 1; j < shown && j < r; j++) trail.push(j);
          ctx.globalAlpha = 1;
          scene(w, h, r, trail, [`r = ${shown}`, `${name(shown)}, radius 1/√${shown}`], Math.max(0, alpha));
        }
      }
      if (!reduce) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  const swap = () => document.querySelectorAll('img[src$="r-harmonic-parallels.svg"]').forEach((img) => {
    const c = document.createElement("canvas");
    c.style.cssText = "width:100%;aspect-ratio:1/1;display:block";
    c.setAttribute("aria-label", img.alt);
    img.replaceWith(c);
    drawParallels(c);
  });
  new MutationObserver(swap).observe(document.documentElement, { childList: true, subtree: true });
})();
