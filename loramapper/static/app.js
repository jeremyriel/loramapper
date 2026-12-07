/* LoRaMapper frontend. The browser only displays: every coordinate, circle, line,
   bearing, distance, coverage polygon and terrain profile comes from the Python API. */
"use strict";

const MI = 1609.344;   // exact international mile, m
const FT = 0.3048;     // exact international foot, m
const $ = (id) => document.getElementById(id);
const shortOf = (s) => s.short_name ? `<span class="sc">${esc(s.short_name)}</span>` : "";
const linkEnd = (l, k) => esc(l[`short_${k}`] || l[`name_${k}`]);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const S = {
  pid: null, view: null, coverage: [], los: {},
  mode: null,            // null | "pick" | "link" | "measure" | "draw"
  linkFrom: null, drawKind: null, pendingCoords: null, pendingType: null,
  measurePts: [], editing: false,
};

// ------------------------------------------------------------------ API
async function api(method, url, body) {
  const opt = { method, headers: {} };
  if (body !== undefined) { opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body); }
  const r = await fetch(url, opt);
  if (!r.ok) {
    let msg = `${r.status} ${r.statusText}`;
    try { const j = await r.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch (_) { /* keep default */ }
    throw new Error(msg);
  }
  const ct = r.headers.get("content-type") || "";
  return ct.includes("json") ? r.json() : r.blob();
}

function toast(msg, info = false) {
  const t = $("toast");
  t.textContent = msg; t.className = info ? "info" : ""; t.hidden = false;
  clearTimeout(toast._t); toast._t = setTimeout(() => (t.hidden = true), info ? 2500 : 5000);
}

// ------------------------------------------------------------------ map + layers
const map = L.map("map", { zoomControl: true, doubleClickZoom: true }).setView([39.5, -98.35], 4);
L.control.scale({ imperial: true, metric: true, maxWidth: 200, position: "bottomleft" }).addTo(map);

map.createPane("satPane");
map.getPane("satPane").style.zIndex = 250;   // above base topo (200), below overlays (400)

const BASES = {
  usgs_topo: L.tileLayer("https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
    { maxNativeZoom: 16, maxZoom: 19, attribution: 'Topo: <a href="https://www.usgs.gov/programs/national-geospatial-program/national-map">USGS The National Map</a>' }),
  opentopomap: L.tileLayer("https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    { subdomains: "abc", maxNativeZoom: 17, maxZoom: 19, attribution: 'Map: © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, SRTM | © <a href="https://opentopomap.org">OpenTopoMap</a> (CC-BY-SA)' }),
};
const SATS = {
  esri_imagery: L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { pane: "satPane", maxNativeZoom: 19, maxZoom: 19, attribution: "Imagery © Esri, Maxar, Earthstar Geographics" }),
  usgs_imagery: L.tileLayer("https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
    { pane: "satPane", maxNativeZoom: 16, maxZoom: 19, attribution: "Imagery: USGS The National Map" }),
};
let baseLayer = BASES.usgs_topo.addTo(map);
let satLayer = null;

const G = {
  ranges: L.featureGroup().addTo(map),
  gaps: L.featureGroup().addTo(map),
  aois: L.featureGroup().addTo(map),
  obstacles: L.featureGroup().addTo(map),
  links: L.featureGroup().addTo(map),
  bearings: L.featureGroup().addTo(map),
  los: L.featureGroup().addTo(map),
  measure: L.featureGroup().addTo(map),
  sites: L.featureGroup().addTo(map),
  labels: L.featureGroup().addTo(map),
};

function xIcon(selected) {
  return L.divIcon({
    className: "site-x" + (selected ? " selected" : ""),
    iconSize: [22, 22], iconAnchor: [11, 11],
    html: '<svg width="22" height="22" viewBox="0 0 22 22">' +
      '<line x1="3" y1="3" x2="19" y2="19" stroke="#fff" stroke-width="6" stroke-linecap="round"/>' +
      '<line x1="3" y1="19" x2="19" y2="3" stroke="#fff" stroke-width="6" stroke-linecap="round"/>' +
      '<line class="fg" x1="3" y1="3" x2="19" y2="19" stroke="#000" stroke-width="2.5" stroke-linecap="round"/>' +
      '<line class="fg" x1="3" y1="19" x2="19" y2="3" stroke="#000" stroke-width="2.5" stroke-linecap="round"/></svg>',
  });
}

function textLabel(latlng, html, cls, transform) {
  return L.marker(latlng, {
    interactive: false, keyboard: false,
    icon: L.divIcon({ className: "", iconSize: null, html: `<div class="leaflet-tooltip ${cls}" style="position:absolute;transform:${transform}">${html}</div>` }),
  });
}

// ------------------------------------------------------------------ rendering
function render() {
  const v = S.view;
  Object.values(G).forEach((g) => g !== G.measure && g.clearLayers());
  if (!v) return;
  const showRanges = $("show-ranges").checked;
  const showBearings = $("show-bearings").checked;

  if (showRanges) {
    for (const s of v.sites) for (const c of s.circles) {
      L.polygon(c.ring, { color: "#7fb3e6", weight: 1.5, fillColor: "#cfe6ff", fillOpacity: 0.18, interactive: false }).addTo(G.ranges);
    }
  }

  if ($("show-coverage").checked) {
    for (const cov of S.coverage) for (const poly of cov.gaps) {
      L.polygon(poly, { color: "#c81e1e", weight: 1, dashArray: "4 3", fillColor: "url(#hatch-gap)", fillOpacity: 1, interactive: false }).addTo(G.gaps);
    }
  }

  for (const a of v.aois) {
    const lyr = L.polygon(a.coords, { color: "#333", weight: 2, dashArray: "8 5", fill: false });
    lyr.lm = { type: "aoi", rec: a };
    lyr.addTo(G.aois);
    const cov = S.coverage.find((c) => c.aoi_id === a.id);
    const txt = esc(a.name) + (cov ? ` — ${cov.covered_pct.toFixed(1)}% covered` : "");
    textLabel(lyr.getBounds().getNorthWest(), txt, "feature-label gap", "translate(4px, 4px)").addTo(G.labels);
  }

  for (const o of v.obstacles) {
    const style = { color: "#7a4a2a", weight: o.geom_type === "line" ? 4 : 2, fillColor: "url(#hatch-obst)", fillOpacity: 1 };
    const lyr = o.geom_type === "polygon" ? L.polygon(o.coords, style) : L.polyline(o.coords, style);
    lyr.lm = { type: "obstacle", rec: o };
    lyr.bindPopup(`<b>${esc(o.name || o.kind)}</b><br>${esc(o.kind)}${o.height_m != null ? ` · ${(o.height_m / FT).toFixed(0)} ft` : ""}`);
    lyr.addTo(G.obstacles);
    if (o.name) textLabel(lyr.getCenter(), esc(o.name), "feature-label", "translate(-50%, -50%)").addTo(G.labels);
  }

  for (const l of v.links) {
    if (l.obstacle_hits.length) {
      L.polyline(l.line, { color: "#f0a000", weight: 10, opacity: 0.45, dashArray: "6 6", interactive: false }).addTo(G.links);
    }
    const pl = L.polyline(l.line, { color: "#d00000", weight: 3 });
    pl.bindPopup(linkPopup(l));
    pl.addTo(G.links);
    if (showBearings) {
      const html = `${l.true_ab.toFixed(1)}°T · ${l.mag_ab.toFixed(1)}°M · ${l.distance_mi.toFixed(2)} mi`;
      textLabel(l.midpoint, html, "bearing-label", "translate(-50%, -130%)").addTo(G.bearings);
    }
    const los = S.los[l.id];
    if (los && los.worst) {
      L.circleMarker([los.worst.lat, los.worst.lon], { radius: 6, color: "#fff", weight: 2, fillOpacity: 1,
        fillColor: { clear: "#2e7d32", fresnel: "#c77700", blocked: "#c62828" }[los.status] })
        .bindTooltip(`Worst clearance: ${(los.worst.clearance_m / FT).toFixed(0)} ft (${(los.worst.fresnel_ratio * 100).toFixed(0)}% F1)`)
        .addTo(G.los);
    }
  }

  for (const s of v.sites) {
    const m = L.marker([s.lat, s.lon], { icon: xIcon(S.linkFrom === s.id), draggable: S.mode === null, title: s.name });
    m.on("click", (e) => onSiteClick(s, m, e));
    m.on("dragend", () => moveSite(s, m.getLatLng()));
    m.bindPopup(sitePopup(s));
    m.addTo(G.sites);
    const lbl = s.short_name ? `<span class="sc">${esc(s.short_name)}</span><span class="ln"> ${esc(s.name)}</span>` : esc(s.name);
    textLabel([s.lat, s.lon], lbl, "topo-label", "translate(16px, -50%)").addTo(G.labels);
  }

  if (S.editing) enableShapeEditing(true);
}

function sitePopup(s) {
  const f = s.formats;
  return `${shortOf(s)} <b>${esc(s.name)}</b><br><small>DD ${esc(f.dd)}<br>DMS ${esc(f.dms)}<br>MGRS ${esc(f.mgrs)}<br>UTM ${esc(f.utm)}<br>` +
    `Antenna ${(s.antenna_m / FT).toFixed(0)} ft AGL · rings ${s.radii_m.map((r) => (r / MI).toFixed(2)).join(", ")} mi</small>`;
}

function linkPopup(l) {
  const warn = l.obstacle_hits.length ? `<br><span style="color:#c77700">⚠ crosses: ${l.obstacle_hits.map((h) => esc(h.name || h.kind)).join(", ")}</span>` : "";
  return `<b>${esc(l.name_a)} → ${esc(l.name_b)}</b><br>${l.distance_mi.toFixed(3)} mi / ${l.distance_km.toFixed(3)} km<br>` +
    `True ${l.true_ab.toFixed(1)}° (back ${l.true_ba.toFixed(1)}°)<br>Magnetic ${l.mag_ab.toFixed(1)}° (back ${l.mag_ba.toFixed(1)}°)<br>` +
    `<small>Declination ${l.declination >= 0 ? "+" : ""}${l.declination.toFixed(2)}° (${esc(S.view.magnetic_model)}, ${esc(S.view.date)})</small>${warn}`;
}

function renderSidebar() {
  const v = S.view;
  $("project-name").value = v.name;
  $("project-freq").value = String(Math.round(v.freq_mhz));
  $("mag-model").textContent = `${v.magnetic_model}, ${v.date}`;
  $("site-count").textContent = `(${v.sites.length})`;

  $("site-list").innerHTML = v.sites.map((s) => `
    <li data-id="${s.id}">
      <span class="actions"><button data-act="edit">Edit</button> <button data-act="del" class="danger">✕</button></span>
      ${shortOf(s)}<span class="name" data-act="fly">${esc(s.name)}</span>
      <div class="coords">${esc(s.formats.dd)}<br>${esc(s.formats.mgrs)} · ${(s.antenna_m / FT).toFixed(0)} ft</div>
    </li>`).join("") || '<li class="hint">No sites yet. Enter a location above or use “Pick on map”.</li>';

  const opts = v.sites.map((s) => `<option value="${s.id}">${s.short_name ? esc(s.short_name) + " · " : ""}${esc(s.name)}</option>`).join("");
  const a = $("link-a").value, b = $("link-b").value;
  $("link-a").innerHTML = opts; $("link-b").innerHTML = opts;
  if (a) $("link-a").value = a;
  if (b) $("link-b").value = b;
  if (v.sites.length > 1 && $("link-a").value === $("link-b").value) {
    $("link-b").selectedIndex = $("link-a").selectedIndex === 0 ? 1 : 0;
  }

  $("link-table").innerHTML = v.links.length ? `
    <table class="links"><thead><tr><th>Link</th><th>mi</th><th>True°</th><th>Back°</th><th>Mag°</th><th></th></tr></thead><tbody>
    ${v.links.map((l) => {
      const los = S.los[l.id];
      return `<tr data-id="${l.id}">
        <td><span class="dot ${los ? los.status : ""}" title="${los ? "LOS: " + los.status : "LOS not analysed"}"></span><span title="${esc(l.name_a)} → ${esc(l.name_b)}">${linkEnd(l, "a")} → ${linkEnd(l, "b")}</span>
          ${l.obstacle_hits.length ? `<div class="warn">⚠ ${l.obstacle_hits.map((h) => esc(h.name || h.kind)).join(", ")}</div>` : ""}</td>
        <td class="n">${l.distance_mi.toFixed(2)}</td><td class="n">${l.true_ab.toFixed(1)}</td>
        <td class="n">${l.true_ba.toFixed(1)}</td><td class="n">${l.mag_ab.toFixed(1)}</td>
        <td><button data-act="los" title="Terrain line-of-sight">LOS</button><button data-act="rev" title="Reverse direction">⇄</button><button data-act="del" class="danger">✕</button></td></tr>`;
    }).join("")}</tbody></table>` : '<div class="hint">No links. Pick two sites and press Link.</div>';

  $("obstacle-list").innerHTML = v.obstacles.map((o) => `
    <li data-id="${o.id}"><span class="actions"><button data-act="del" class="danger">✕</button></span>
      <em>${esc(o.name || "(unnamed)")}</em> <span class="hint">${esc(o.kind)} · ${o.geom_type}${o.height_m != null ? ` · ${(o.height_m / FT).toFixed(0)} ft` : ""}</span></li>`).join("");

  $("aoi-list").innerHTML = v.aois.map((a) => {
    const cov = S.coverage.find((c) => c.aoi_id === a.id);
    return `<li data-id="${a.id}"><span class="actions"><button data-act="del" class="danger">✕</button></span>
      <em>${esc(a.name)}</em> <span class="hint">${cov ? `${cov.covered_pct.toFixed(1)}% covered · ${(cov.gap_area_m2 / (MI * MI)).toFixed(2)} sq mi gaps` : ""}</span></li>`;
  }).join("");

  $("export-geojson").href = `/api/projects/${S.pid}/export.geojson`;
  $("export-kml").href = `/api/projects/${S.pid}/export.kml`;
}

async function setView(view, fit = false) {
  S.view = view;
  S.pid = view.id;
  // drop LOS results for links that no longer exist or whose sites moved (server recomputes on demand)
  const ids = new Set(view.links.map((l) => l.id));
  for (const k of Object.keys(S.los)) if (!ids.has(Number(k))) delete S.los[k];
  await refreshCoverage();
  renderSidebar();
  render();
  if (fit) fitToProject();
}

async function refreshCoverage() {
  S.coverage = [];
  if (S.view && S.view.aois.length) {
    try { S.coverage = await api("GET", `/api/projects/${S.pid}/coverage?ring=${$("coverage-ring").value}`); }
    catch (e) { toast("Coverage: " + e.message); }
  }
}

function fitToProject() {
  const v = S.view;
  const b = L.latLngBounds([]);
  v.sites.forEach((s) => s.circles.forEach((c) => c.ring.forEach((p) => b.extend(p))));
  v.sites.forEach((s) => b.extend([s.lat, s.lon]));
  v.obstacles.forEach((o) => o.coords.forEach((p) => b.extend(p)));
  v.aois.forEach((a) => a.coords.forEach((p) => b.extend(p)));
  if (b.isValid()) map.fitBounds(b, { padding: [30, 30], maxZoom: 15 });
}

// ------------------------------------------------------------------ projects
async function loadProjects(selectId) {
  const list = await api("GET", "/api/projects");
  $("project-select").innerHTML = list.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
  const saved = Number(localGet("loramapper.pid"));
  const id = selectId ?? (saved || list[0]?.id);
  const pick = list.find((p) => p.id === id) ? id : list[0].id;
  $("project-select").value = String(pick);
  await openProject(pick);
}

async function openProject(pid) {
  S.los = {};
  localSet("loramapper.pid", pid);
  await setView(await api("GET", `/api/projects/${pid}`), true);
}

$("project-select").onchange = (e) => openProject(Number(e.target.value));
$("project-new").onclick = async () => {
  const v = await api("POST", "/api/projects", { name: "New network", freq_mhz: 915 });
  await loadProjects(v.id);
  $("project-name").focus(); $("project-name").select();
};
$("project-save").onclick = async () => {
  try {
    const v = await api("PUT", `/api/projects/${S.pid}`, { name: $("project-name").value.trim() || "Untitled", freq_mhz: Number($("project-freq").value) });
    S.los = {};
    await setView(v);
    const opt = $("project-select").selectedOptions[0]; if (opt) opt.textContent = v.name;
    toast("Project saved", true);
  } catch (e) { toast(e.message); }
};
$("project-freq").onchange = () => $("project-save").click();
$("demo-load").onclick = async () => {
  try {
    const { ids } = await api("POST", "/api/demo");
    await loadProjects(ids[0]);
    toast("Added 4 synthetic TRAILblazer demo maps (Chicago). Pick them from the project list.", true);
  } catch (e) { toast(e.message); }
};
$("project-delete").onclick = async (e) => {
  const btn = e.currentTarget;
  if (!btn.dataset.armed) {
    btn.dataset.armed = "1"; btn.textContent = "Click again to delete";
    setTimeout(() => { delete btn.dataset.armed; btn.textContent = "Delete"; }, 3000);
    return;
  }
  delete btn.dataset.armed; btn.textContent = "Delete";
  const all = await api("GET", "/api/projects");
  if (all.length <= 1) return toast("Can't delete the only project — create another first.");
  await api("DELETE", `/api/projects/${S.pid}`);
  await loadProjects();
};

// ------------------------------------------------------------------ site form
let previewTimer = null;
$("site-coord").addEventListener("input", () => {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(previewCoord, 300);
});

async function previewCoord() {
  const txt = $("site-coord").value.trim();
  const el = $("coord-preview");
  if (!txt) { el.textContent = ""; el.className = "hint"; return; }
  try {
    const r = await api("POST", "/api/parse-coord", { text: txt });
    el.className = "hint";
    el.textContent = `✓ ${r.format.toUpperCase()} → ${r.formats.dd}\n${r.formats.dms}\n${r.formats.mgrs}  ·  ${r.formats.utm}`;
  } catch (e) { el.className = "hint err"; el.textContent = e.message; }
}

function radiiFromForm() {
  const r = [];
  if ($("r2").checked) r.push(2 * MI);
  if ($("r4").checked) r.push(4 * MI);
  const c = parseFloat($("rcustom").value);
  if (c > 0) r.push(c * MI);
  return r;
}

function resetSiteForm() {
  $("site-form").reset();
  $("site-id").value = "";
  $("site-form-title").textContent = "Add site";
  $("site-submit").textContent = "Add site";
  $("site-cancel").hidden = true;
  $("coord-preview").textContent = "";
}

$("site-form").onsubmit = async (e) => {
  e.preventDefault();
  const radii = radiiFromForm();
  if (!radii.length) return toast("Pick at least one range circle");
  const body = {
    name: $("site-name").value.trim(), short_name: $("site-short").value.trim() || null, coord: $("site-coord").value.trim(),
    radii_m: radii, antenna_m: (parseFloat($("site-ant").value) || 0) * FT,
  };
  const id = $("site-id").value;
  try {
    const v = id ? await api("PUT", `/api/projects/${S.pid}/sites/${id}`, body)
                 : await api("POST", `/api/projects/${S.pid}/sites`, body);
    resetSiteForm();
    const fit = !id && v.sites.length <= 2;
    if (id) S.los = {};
    await setView(v, fit);
    if (!fit && !id) { const s = v.sites[v.sites.length - 1]; map.panTo([s.lat, s.lon]); }
  } catch (err) { toast(err.message); }
};
$("site-cancel").onclick = resetSiteForm;

function editSite(s) {
  $("site-id").value = s.id;
  $("site-name").value = s.name;
  $("site-short").value = s.short_name || "";
  $("site-coord").value = s.formats.dd;
  const mi = s.radii_m.map((r) => +(r / MI).toFixed(3));
  $("r2").checked = mi.includes(2);
  $("r4").checked = mi.includes(4);
  const other = mi.filter((m) => m !== 2 && m !== 4);
  $("rcustom").value = other.length ? other[0] : "";
  $("site-ant").value = (s.antenna_m / FT).toFixed(0);
  $("site-form-title").textContent = `Edit site: ${s.name}`;
  $("site-submit").textContent = "Update site";
  $("site-cancel").hidden = false;
  previewCoord();
  $("site-name").scrollIntoView({ behavior: "smooth", block: "center" });
}

async function moveSite(s, ll) {
  try {
    const v = await api("PUT", `/api/projects/${S.pid}/sites/${s.id}`,
      { name: s.name, short_name: s.short_name, lat: ll.lat, lon: ll.lng, radii_m: s.radii_m, antenna_m: s.antenna_m, notes: s.notes });
    S.los = {};
    await setView(v);
  } catch (e) { toast(e.message); render(); }
}

$("site-list").onclick = async (e) => {
  const li = e.target.closest("li[data-id]"); if (!li) return;
  const s = S.view.sites.find((x) => x.id === Number(li.dataset.id));
  const act = e.target.dataset.act;
  if (act === "fly") map.flyTo([s.lat, s.lon], Math.max(map.getZoom(), 13));
  else if (act === "edit") editSite(s);
  else if (act === "del") {
    if (!e.target.dataset.armed) { e.target.dataset.armed = 1; e.target.textContent = "sure?"; return; }
    await setView(await api("DELETE", `/api/projects/${S.pid}/sites/${s.id}`));
  }
};

// ------------------------------------------------------------------ modes
function setMode(mode, banner) {
  S.mode = mode;
  $("mode-banner").hidden = !mode;
  $("mode-banner").textContent = banner || "";
  map.getContainer().classList.toggle("map-cursor-crosshair", !!mode);
  document.querySelectorAll("#pick-on-map, #link-click-mode, #measure-mode").forEach((b) => b.classList.remove("active"));
  if (mode === "pick") $("pick-on-map").classList.add("active");
  if (mode === "link") $("link-click-mode").classList.add("active");
  if (mode === "measure") $("measure-mode").classList.add("active");
  if (mode !== "link") S.linkFrom = null;
  if (mode !== "measure") { S.measurePts = []; G.measure.clearLayers(); }
  render();
}

$("pick-on-map").onclick = () => setMode(S.mode === "pick" ? null : "pick", "Click the map to set the site location · Esc to cancel");
$("link-click-mode").onclick = () => setMode(S.mode === "link" ? null : "link", "Click site A, then site B · Esc to finish");
$("measure-mode").onclick = () => setMode(S.mode === "measure" ? null : "measure", "Click two points to measure · Esc to finish");

document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (S.mode === "draw") map.pm.disableDraw();
  $("dialog").hidden = true;
  setMode(null);
});

map.on("click", async (e) => {
  if (S.mode === "pick") {
    $("site-coord").value = `${e.latlng.lat.toFixed(6)}, ${e.latlng.lng.toFixed(6)}`;
    previewCoord();
    setMode(null);
    $("site-name").focus();
  } else if (S.mode === "measure") {
    if (S.measurePts.length >= 2) { S.measurePts = []; G.measure.clearLayers(); }
    S.measurePts.push(e.latlng);
    L.circleMarker(e.latlng, { radius: 4, color: "#000", fillColor: "#fff", fillOpacity: 1 }).addTo(G.measure);
    if (S.measurePts.length === 2) {
      const [a, b] = S.measurePts;
      try {
        const r = await api("GET", `/api/inverse?lat1=${a.lat}&lon1=${a.lng}&lat2=${b.lat}&lon2=${b.lng}`);
        L.polyline(r.line, { color: "#000", weight: 2, dashArray: "6 4" }).addTo(G.measure);
        const mid = r.line[Math.floor(r.line.length / 2)];
        textLabel(mid, `${r.distance_mi.toFixed(3)} mi · ${r.true_ab.toFixed(1)}°T · ${r.mag_ab.toFixed(1)}°M`, "bearing-label", "translate(-50%, -130%)").addTo(G.measure);
      } catch (err) { toast(err.message); }
    }
  }
});

async function onSiteClick(s, marker, e) {
  if (S.mode !== "link") return;
  marker.closePopup();
  if (S.linkFrom === null) { S.linkFrom = s.id; render(); return; }
  if (S.linkFrom === s.id) { S.linkFrom = null; render(); return; }
  try {
    const v = await api("POST", `/api/projects/${S.pid}/links`, { site_a: S.linkFrom, site_b: s.id });
    S.linkFrom = null;
    await setView(v);
  } catch (err) { S.linkFrom = null; render(); toast(err.message); }
}

map.on("mousemove", (e) => {
  $("cursor-readout").textContent = `${e.latlng.lat.toFixed(5)}, ${e.latlng.lng.toFixed(5)} · z${map.getZoom()}`;
});
map.on("moveend", () => {
  if (S.pid) localSet(`loramapper.view.${S.pid}`, JSON.stringify([map.getCenter().lat, map.getCenter().lng, map.getZoom()]));
});

// ------------------------------------------------------------------ links
$("link-add").onclick = async () => {
  const a = Number($("link-a").value), b = Number($("link-b").value);
  if (!a || !b) return toast("Add at least two sites first");
  try { await setView(await api("POST", `/api/projects/${S.pid}/links`, { site_a: a, site_b: b })); }
  catch (e) { toast(e.message); }
};

$("link-table").onclick = async (e) => {
  const tr = e.target.closest("tr[data-id]"); if (!tr) return;
  const lid = Number(tr.dataset.id);
  const act = e.target.dataset.act;
  try {
    if (act === "del") { delete S.los[lid]; await setView(await api("DELETE", `/api/projects/${S.pid}/links/${lid}`)); }
    else if (act === "rev") { delete S.los[lid]; await setView(await api("POST", `/api/projects/${S.pid}/links/${lid}/reverse`)); }
    else if (act === "los") await runLos(lid, e.target);
    else {
      const l = S.view.links.find((x) => x.id === lid);
      map.fitBounds(L.latLngBounds(l.line), { padding: [60, 60] });
    }
  } catch (err) { toast(err.message); }
};

async function runLos(lid, btn) {
  const old = btn.textContent; btn.textContent = "…"; btn.disabled = true;
  try {
    const r = await api("GET", `/api/projects/${S.pid}/links/${lid}/analysis`);
    S.los[lid] = { status: r.status, worst: r.worst };
    renderSidebar(); render();
    showProfile(r);
  } finally { btn.textContent = old; btn.disabled = false; }
}

// ------------------------------------------------------------------ terrain profile chart (display only)
function niceStep(range, target) {
  const raw = range / target;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  for (const m of [1, 2, 2.5, 5, 10]) if (raw <= m * mag) return m * mag;
  return 10 * mag;
}

function showProfile(r) {
  $("profile-panel").hidden = false;
  $("profile-title").textContent = `${r.name_a} → ${r.name_b}`;
  const st = $("profile-status");
  st.className = "badge " + r.status;
  st.textContent = { clear: "Clear", fresnel: "Fresnel obstructed", blocked: "Blocked" }[r.status];
  const w = r.worst;
  $("profile-meta").textContent = `${(r.distance_m / MI).toFixed(2)} mi · ${r.freq_mhz} MHz · k=${r.k_factor.toFixed(3)} · ` +
    `antennas ${(r.antenna_a_m / FT).toFixed(0)} / ${(r.antenna_b_m / FT).toFixed(0)} ft AGL` +
    (w ? ` · worst clearance ${(w.clearance_m / FT).toFixed(0)} ft (${(w.fresnel_ratio * 100).toFixed(0)}% of F1) at ${(w.distance_m / MI).toFixed(2)} mi` : "");

  const P = r.profile;
  const box = $("profile-chart").getBoundingClientRect();
  const W = Math.max(400, box.width), H = Math.max(150, box.height);
  const m = { l: 52, r: 14, t: 10, b: 24 };
  const xs = P.distance_m.map((d) => d / MI);
  const toFt = (a) => a.map((v) => v / FT);
  const terr = toFt(P.terrain_m), los = toFt(P.los_m), flo = toFt(P.fresnel_lower_m), f60 = toFt(P.fresnel60_m), gnd = toFt(P.ground_m);
  const ymin = Math.min(...gnd, ...flo), ymax = Math.max(...terr, ...los);
  const pad = (ymax - ymin) * 0.08 || 10;
  const y0 = ymin - pad, y1 = ymax + pad, xmax = xs[xs.length - 1] || 1;
  const X = (x) => m.l + (x / xmax) * (W - m.l - m.r);
  const Y = (y) => m.t + (1 - (y - y0) / (y1 - y0)) * (H - m.t - m.b);
  const path = (arr) => arr.map((y, i) => `${i ? "L" : "M"}${X(xs[i]).toFixed(1)},${Y(y).toFixed(1)}`).join("");
  const area = `${path(terr)}L${X(xmax)},${Y(y0)}L${X(0)},${Y(y0)}Z`;
  let grid = "";
  const ys = niceStep(y1 - y0, 5);
  for (let y = Math.ceil(y0 / ys) * ys; y <= y1; y += ys)
    grid += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(y)}" y2="${Y(y)}" stroke="#ddd5c2"/><text x="${m.l - 6}" y="${Y(y) + 4}" text-anchor="end">${Math.round(y)} ft</text>`;
  const xstep = niceStep(xmax, 8);
  for (let x = 0; x <= xmax + 1e-9; x += xstep)
    grid += `<text x="${X(x)}" y="${H - 6}" text-anchor="middle">${+x.toFixed(2)} mi</text>`;
  const worst = w ? `<circle cx="${X(w.distance_m / MI)}" cy="${Y(terr[w.index])}" r="4" fill="#c62828"/>` : "";
  $("profile-chart").innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
    ${grid}
    <path d="${area}" fill="#c9b48f" stroke="#7a4a2a" stroke-width="1.2"/>
    <path d="${path(flo)}" fill="none" stroke="#2f6fae" stroke-dasharray="5 4" stroke-width="1.2"/>
    <path d="${path(f60)}" fill="none" stroke="#2f6fae" stroke-dasharray="1.5 3" stroke-width="1.2"/>
    <path d="${path(los)}" fill="none" stroke="#d00000" stroke-width="2"/>
    ${worst}
    <text x="${W - m.r}" y="${m.t + 12}" text-anchor="end">— LOS · - - 1st Fresnel · ··· 60% F1 · terrain incl. earth curvature &amp; obstacle heights</text>
  </svg>`;
}
$("profile-close").onclick = () => ($("profile-panel").hidden = true);

// ------------------------------------------------------------------ drawing obstacles / AOIs (Geoman)
map.pm.setGlobalOptions({ snappable: true, snapDistance: 15, allowSelfIntersection: false,
  templineStyle: { color: "#7a4a2a" }, hintlineStyle: { color: "#7a4a2a", dashArray: "5 5" } });

document.querySelectorAll("[data-draw]").forEach((btn) => {
  btn.onclick = () => {
    const [kind, shape] = btn.dataset.draw.split(":");
    S.drawKind = kind;
    setMode("draw", kind === "aoi" ? "Draw the area of interest: click vertices, click the first point to close · Esc cancels"
      : shape === "Line" ? "Draw the obstacle line: click points, double-click to finish · Esc cancels"
      : shape === "Rectangle" ? "Drag/click two corners · Esc cancels"
      : "Draw the obstacle: click vertices, click the first point to close · Esc cancels");
    map.pm.enableDraw(shape, { finishOn: shape === "Line" ? "dblclick" : null,
      pathOptions: kind === "aoi" ? { color: "#333", dashArray: "8 5", fill: false } : { color: "#7a4a2a" } });
  };
});

map.on("pm:create", (e) => {
  const layer = e.layer;
  const isLine = e.shape === "Line";
  let lls = layer.getLatLngs();
  if (!isLine) lls = lls[0];
  S.pendingCoords = lls.map((p) => [p.lat, p.lng]);
  S.pendingType = isLine ? "line" : "polygon";
  map.removeLayer(layer);
  setMode(null);
  openDialog(S.drawKind);
});

function openDialog(kind) {
  $("dialog").hidden = false;
  $("dialog-title").textContent = kind === "aoi" ? "Area of interest" : "Obstacle";
  $("dlg-kind-wrap").hidden = $("dlg-height-wrap").hidden = kind === "aoi";
  $("dlg-name").value = kind === "aoi" ? "Area of interest" : "";
  $("dlg-height").value = "";
  $("dlg-kind").value = S.pendingType === "line" ? "ridge" : "building";
  $("dlg-name").focus();
}
$("dlg-cancel").onclick = () => { $("dialog").hidden = true; S.pendingCoords = null; };
$("dialog-form").onsubmit = async (e) => {
  e.preventDefault();
  const name = $("dlg-name").value.trim();
  try {
    let v;
    if (S.drawKind === "aoi") {
      v = await api("POST", `/api/projects/${S.pid}/aois`, { name: name || "Area of interest", coords: S.pendingCoords });
    } else {
      const h = parseFloat($("dlg-height").value);
      v = await api("POST", `/api/projects/${S.pid}/obstacles`, {
        name, kind: $("dlg-kind").value, geom_type: S.pendingType, coords: S.pendingCoords,
        height_m: Number.isFinite(h) ? h * FT : null });
    }
    $("dialog").hidden = true;
    S.pendingCoords = null;
    await setView(v);
  } catch (err) { toast(err.message); }
};

function enableShapeEditing(on) {
  const layers = [...G.obstacles.getLayers(), ...G.aois.getLayers()];
  for (const lyr of layers) {
    if (on) {
      lyr.pm.enable({ allowSelfIntersection: false, snappable: true });
      lyr.off("pm:edit").on("pm:edit", () => saveShape(lyr));
    } else lyr.pm.disable();
  }
}

let saveTimer = null;
function saveShape(lyr) {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(async () => {
    const { type, rec } = lyr.lm;
    let lls = lyr.getLatLngs();
    if (rec.geom_type !== "line") lls = lls[0];
    const coords = lls.map((p) => [p.lat, p.lng]);
    try {
      const v = type === "aoi"
        ? await api("PUT", `/api/projects/${S.pid}/aois/${rec.id}`, { name: rec.name, coords })
        : await api("PUT", `/api/projects/${S.pid}/obstacles/${rec.id}`, { ...rec, coords });
      await setView(v);
    } catch (e) { toast(e.message); }
  }, 400);
}

$("edit-shapes").onchange = (e) => { S.editing = e.target.checked; enableShapeEditing(S.editing); };

$("obstacle-list").onclick = async (e) => {
  const li = e.target.closest("li[data-id]"); if (!li) return;
  if (e.target.dataset.act === "del") await setView(await api("DELETE", `/api/projects/${S.pid}/obstacles/${li.dataset.id}`));
  else {
    const o = S.view.obstacles.find((x) => x.id === Number(li.dataset.id));
    map.fitBounds(L.latLngBounds(o.coords), { padding: [80, 80], maxZoom: 16 });
  }
};
$("aoi-list").onclick = async (e) => {
  const li = e.target.closest("li[data-id]"); if (!li) return;
  if (e.target.dataset.act === "del") await setView(await api("DELETE", `/api/projects/${S.pid}/aois/${li.dataset.id}`));
  else {
    const a = S.view.aois.find((x) => x.id === Number(li.dataset.id));
    map.fitBounds(L.latLngBounds(a.coords), { padding: [40, 40] });
  }
};
$("show-coverage").onchange = render;
$("coverage-ring").onchange = async () => { await refreshCoverage(); renderSidebar(); render(); };

// ------------------------------------------------------------------ layer controls
document.querySelectorAll('input[name="base"]').forEach((r) => r.onchange = () => {
  map.removeLayer(baseLayer);
  baseLayer = BASES[r.value].addTo(map);
  localSet("loramapper.base", r.value);
});
function applySat() {
  if (satLayer) { map.removeLayer(satLayer); satLayer = null; }
  if ($("sat-toggle").checked) {
    satLayer = SATS[$("sat-source").value];
    satLayer.setOpacity($("sat-opacity").value / 100);
    satLayer.addTo(map);
  }
}
$("sat-toggle").onchange = applySat;
$("sat-source").onchange = applySat;
$("sat-opacity").oninput = () => {
  $("sat-opacity-val").textContent = $("sat-opacity").value + "%";
  if (satLayer) satLayer.setOpacity($("sat-opacity").value / 100);
};
$("show-ranges").onchange = render;
$("show-bearings").onchange = render;

// ------------------------------------------------------------------ export / print / import
function currentBounds() {
  const b = map.getBounds();
  return { n: b.getNorth(), s: b.getSouth(), e: b.getEast(), w: b.getWest() };
}

$("export-pdf").onclick = async (e) => {
  const btn = e.currentTarget; btn.disabled = true; btn.textContent = "Rendering…";
  try {
    const blob = await api("POST", `/api/projects/${S.pid}/export.pdf`, {
      bounds: currentBounds(),
      base: document.querySelector('input[name="base"]:checked').value,
      sat: $("sat-toggle").checked, sat_source: $("sat-source").value, sat_opacity: $("sat-opacity").value / 100,
      paper: $("pdf-paper").value, orientation: $("pdf-orient").value,
      show_coverage: $("show-coverage").checked, coverage_ring: $("coverage-ring").value,
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `${S.view.name.replace(/[^\w-]+/g, "_")}.pdf`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  } catch (err) { toast("PDF: " + err.message); }
  finally { btn.disabled = false; btn.textContent = "PDF"; }
};

function fillPrintBlock() {
  const v = S.view;
  $("pb-title").textContent = v.name;
  const d = v.declination;
  $("pb-meta").textContent = `LoRaMapper · ${v.date} · ${v.freq_mhz} MHz · ${v.magnetic_model}` +
    (d != null ? ` declination ${d >= 0 ? "+" : ""}${d.toFixed(2)}°` : "");
  // north arrow: TN vertical, MN rotated by declination (display only)
  const ang = d ?? 0;
  $("pb-north-svg").innerHTML = `
    <line x1="30" y1="62" x2="30" y2="14" stroke="#000" stroke-width="1.5"/>
    <polygon points="30,4 25,16 35,16" fill="#000"/>
    <text x="30" y="70" text-anchor="middle" font-size="8">TN</text>
    ${d != null ? `<g transform="rotate(${ang} 30 62)"><line x1="30" y1="62" x2="30" y2="18" stroke="#000" stroke-dasharray="3 2"/>
      <text x="30" y="15" text-anchor="middle" font-size="8">MN</text></g>
      <text x="48" y="50" font-size="7">${Math.abs(d).toFixed(1)}°${d >= 0 ? "E" : "W"}</text>` : ""}`;
  $("pb-links").innerHTML = v.links.length ? `<table><thead><tr><th>Link</th><th>mi</th><th>True°</th><th>Back°</th><th>Mag°</th><th>Obstacles</th></tr></thead><tbody>
    ${v.links.map((l) => `<tr><td>${linkEnd(l, "a")} → ${linkEnd(l, "b")}</td><td class="n">${l.distance_mi.toFixed(2)}</td>
      <td class="n">${l.true_ab.toFixed(1)}</td><td class="n">${l.true_ba.toFixed(1)}</td><td class="n">${l.mag_ab.toFixed(1)}</td>
      <td>${l.obstacle_hits.map((h) => esc(h.name || h.kind)).join(", ") || "–"}</td></tr>`).join("")}</tbody></table>` : "";
}

let printCenter = null;
window.addEventListener("beforeprint", () => {
  fillPrintBlock();
  printCenter = [map.getCenter(), map.getZoom()];
  map.invalidateSize({ pan: false });
  map.setView(printCenter[0], printCenter[1], { animate: false });
});
window.addEventListener("afterprint", () => {
  map.invalidateSize({ pan: false });
  if (printCenter) map.setView(printCenter[0], printCenter[1], { animate: false });
});
$("print-btn").onclick = () => window.print();

$("import-file").onchange = async (e) => {
  const f = e.target.files[0]; if (!f) return;
  try {
    const data = JSON.parse(await f.text());
    await setView(await api("POST", `/api/projects/${S.pid}/import`, data), true);
    toast("Imported " + f.name, true);
  } catch (err) { toast("Import failed: " + err.message); }
  e.target.value = "";
};

// ------------------------------------------------------------------ local prefs (best-effort)
function localGet(k) { try { return localStorage.getItem(k); } catch (_) { return null; } }
function localSet(k, v) { try { localStorage.setItem(k, v); } catch (_) { /* ignore */ } }

// ------------------------------------------------------------------ boot
// short codes only when zoomed out, so dense maps stay readable
const syncLabelZoom = () => $("map").classList.toggle("labels-short", map.getZoom() < 14);
map.on("zoomend", syncLabelZoom);

(async function boot() {
  syncLabelZoom();
  api("GET", "/api/health").then((h) => { $("app-version").textContent = "v" + h.version; }).catch(() => {});
  const base = localGet("loramapper.base");
  if (base && BASES[base]) {
    document.querySelector(`input[name="base"][value="${base}"]`).checked = true;
    map.removeLayer(baseLayer); baseLayer = BASES[base].addTo(map);
  }
  try { await loadProjects(); }
  catch (e) { toast("Failed to load: " + e.message); }
  const saved = localGet(`loramapper.view.${S.pid}`);
  if (saved && S.view && !S.view.sites.length) {
    try { const [la, lo, z] = JSON.parse(saved); map.setView([la, lo], z); } catch (_) { /* ignore */ }
  }
})();
