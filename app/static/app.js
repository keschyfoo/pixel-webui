"use strict";
// Pixel Display web UI. Plain JS, no build step.

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

// -- icons (Lucide-style strokes, inlined so the UI works offline) ----------------------------------
const ICONS = {
  wifi: '<path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><circle cx="12" cy="20" r="1"/>',
  bluetooth: '<path d="m7 7 10 10-5 5V2l5 5L7 17"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
  power: '<path d="M12 2v10"/><path d="M18.4 6.6a9 9 0 1 1-12.77.04"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  unlink: '<path d="m18.84 12.25 1.72-1.71a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="m5.17 11.75-1.71 1.71a5 5 0 0 0 7.07 7.07l1.71-1.71"/><path d="M8 2v3M2 8h3M16 22v-3M22 16h-3"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.09-3.09a2 2 0 0 0-2.82 0L6 21"/>',
  type: '<path d="M4 7V4h16v3M9 20h6M12 4v16"/>',
  palette: '<circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.93 0 1.65-.75 1.65-1.69 0-.44-.18-.84-.44-1.13-.29-.29-.44-.65-.44-1.13a1.64 1.64 0 0 1 1.67-1.67h2c3.05 0 5.55-2.5 5.55-5.55C21.96 6.01 17.46 2 12 2Z"/>',
  settings: '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 0 20 15.3 15.3 0 0 1 0-20Z"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5"/><path d="M12 3v12"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  play: '<polygon points="7 4 20 12 7 20 7 4" fill="currentColor" stroke="none"/>',
  trash: '<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  alert: '<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>',
  sparkles: '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.29 1.29L3 12l5.8 1.9a2 2 0 0 1 1.29 1.29L12 21l1.9-5.8a2 2 0 0 1 1.29-1.29L21 12l-5.8-1.9a2 2 0 0 1-1.29-1.29Z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  loader: '<path d="M21 12a9 9 0 1 1-6.22-8.56"/>',
};
const icon = (name) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ""}</svg>`;
const renderIcons = (root = document) => $$("[data-icon]", root).forEach((el) => {
  el.outerHTML = icon(el.dataset.icon);
});

// -- helpers ----------------------------------------------------------------------------------------
const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const formatBytes = (n) => (n < 1024 ? `${n} B` : n < 1024 * 1024 ? `${(n / 1024).toFixed(n < 10240 ? 1 : 0)} KB` : `${(n / 1048576).toFixed(1)} MB`);
const formatSeconds = (s) => (s < 1 ? "<1 s" : s < 60 ? `${Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`);
const ago = (t) => {
  const s = Math.max(0, Date.now() / 1000 - t);
  return s < 60 ? "just now" : s < 3600 ? `${Math.floor(s / 60)} min ago` : `${Math.floor(s / 3600)} h ago`;
};
// "RGBSwipeOutline" / "REVERSED_MARQUEE" -> "RGB swipe outline" / "Reversed marquee"
const prettyName = (s) => {
  const words = s.includes("_") ? s.split("_") : s.match(/[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+/g) || [s];
  const text = words.map((w) => (/^RGB$/.test(w) ? w : w.toLowerCase())).join(" ");
  return text.charAt(0).toUpperCase() + text.slice(1);
};

function toast(message, kind = "ok") {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.innerHTML = `${icon(kind === "ok" ? "check" : "alert")}<span>${escapeHtml(message)}</span>`;
  $("#toasts").appendChild(el);
  setTimeout(() => { el.classList.add("out"); setTimeout(() => el.remove(), 300); }, kind === "ok" ? 2500 : 6000);
}

async function api(path, body, method) {
  const opts = { method: method || (body === undefined ? "GET" : "POST"), headers: {} };
  if (body !== undefined) { opts.body = JSON.stringify(body); opts.headers["Content-Type"] = "application/json"; }
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data.detail === "string" ? data.detail : data.detail ? data.detail.map((d) => d.msg).join(", ") : res.statusText;
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  return data;
}

function uploadFile(file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/media");
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded / e.total);
    xhr.onload = () => {
      let data = {};
      try { data = JSON.parse(xhr.responseText); } catch { /* not json */ }
      xhr.status < 300 ? resolve(data) : reject(new Error(data.detail || xhr.statusText));
    };
    xhr.onerror = () => reject(new Error("network error"));
    const fd = new FormData();
    fd.append("file", file);
    xhr.send(fd);
  });
}

// Runs an action; the button shows a spinner meanwhile. The display job itself is shown from the status.
async function act(button, path, body, okMessage) {
  const iconEl = button && button.querySelector("svg.i");
  const oldIcon = iconEl && iconEl.outerHTML;
  if (button) { button.classList.add("loading"); if (iconEl) iconEl.outerHTML = icon("loader"); }
  pollSoon();
  try {
    const result = await api(path, body);
    if (okMessage) toast(okMessage);
    return result;
  } catch (e) {
    toast(e.message, e.status === 409 ? "ok" : "err");
  } finally {
    if (button) { button.classList.remove("loading"); const i = button.querySelector("svg.i"); if (i && oldIcon) i.outerHTML = oldIcon; }
    pollSoon();
  }
}

// -- reusable controls -----------------------------------------------------------------------------
function radioGroup(container, onChange) {
  const buttons = () => $$("button", container);
  const select = (btn, fire = true) => {
    buttons().forEach((b) => b.setAttribute("aria-checked", String(b === btn)));
    if (fire && onChange) onChange(btn.dataset.value);
  };
  container.addEventListener("click", (e) => {
    const btn = e.target.closest("button");
    if (btn && container.contains(btn)) select(btn);
  });
  return {
    get value() { const b = buttons().find((x) => x.getAttribute("aria-checked") === "true"); return b && b.dataset.value; },
    set value(v) { const b = buttons().find((x) => x.dataset.value === String(v)); if (b) select(b, false); },
  };
}

const PALETTE = ["#ffffff", "#ff3b30", "#ff9500", "#ffcc00", "#34c759", "#00c7be", "#00c8ff", "#007aff", "#7c5cff", "#ff2d92"];

function swatchPicker(container, initial) {
  let value = initial;
  const render = () => {
    container.innerHTML = PALETTE.map((c) => `<button class="swatch" style="background:${c}" data-value="${c}" aria-checked="${c === value}" title="${c}"></button>`).join("")
      + `<label class="swatch custom" title="Custom color" aria-checked="${!PALETTE.includes(value)}"><input type="color" value="${value}"></label>`;
  };
  render();
  container.addEventListener("click", (e) => {
    const btn = e.target.closest("button.swatch");
    if (btn) { value = btn.dataset.value; render(); container.dispatchEvent(new Event("change")); }
  });
  container.addEventListener("input", (e) => {
    if (e.target.type === "color") {
      value = e.target.value;
      $$(".swatch", container).forEach((s) => s.setAttribute("aria-checked", String(s.classList.contains("custom"))));
      container.dispatchEvent(new Event("change"));
    }
  });
  return { get value() { return value; } };
}

// -- tabs --------------------------------------------------------------------------------------------
function showTab(name) {
  $$(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === name)));
  $$(".panel").forEach((p) => (p.hidden = p.dataset.panel !== name));
  history.replaceState(null, "", `#${name}`);
  if (name === "gallery") loadGallery();
}
$(".tabs").addEventListener("click", (e) => { const b = e.target.closest("button[data-tab]"); if (b) showTab(b.dataset.tab); });

// -- status polling ----------------------------------------------------------------------------------
let status = null;
let clockOffset = 0; // server time - local time, seconds
let pollTimer = null;
let sheetHideTimer = null;
let lastJob = null;

function pollSoon(delay = 150) { clearTimeout(pollTimer); pollTimer = setTimeout(poll, delay); }

async function poll() {
  clearTimeout(pollTimer);
  try {
    status = await api("/api/status");
    clockOffset = status.server_time - Date.now() / 1000;
    renderStatus();
  } catch {
    setChip($("#bridgeChip"), "err", "Server unreachable");
  }
  pollTimer = setTimeout(poll, status && status.job ? 300 : 2500);
}

function setChip(chip, state, label) {
  chip.className = `chip ${state}`;
  $(".label", chip).textContent = label;
}

function renderStatus() {
  const { bridge, display, job, config } = status;
  if (bridge.reachable) setChip($("#bridgeChip"), "ok", bridge.host || "Bridge online");
  else setChip($("#bridgeChip"), config.esp_host ? "err" : "warn", config.esp_host ? "Bridge offline" : "Bridge not set up");
  if (job && !display.connected) setChip($("#displayChip"), "busy", "Connecting…");
  else if (display.connected) setChip($("#displayChip"), "ok", display.name || "Display");
  else setChip($("#displayChip"), "", "Display idle");

  const facts = [
    ["Bridge", bridge.reachable ? `${bridge.ip || config.esp_host}` : config.esp_host || "—"],
    ["Firmware", bridge.fw],
    ["WiFi signal", bridge.wifi_rssi != null ? `${bridge.wifi_rssi} dBm` : null],
    ["Display", display.connected ? display.name : "not connected"],
    ["Bluetooth", display.address],
    ["MTU / interval", display.mtu ? `${display.mtu} B / ${display.interval_ms ?? "?"} ms` : null],
  ].filter(([, v]) => v);
  $("#facts").innerHTML = facts.map(([k, v]) => `<dt>${k}</dt><dd title="${escapeHtml(v)}">${escapeHtml(v)}</dd>`).join("");
  $("#connectBtn").hidden = display.connected;
  const err = $("#lastError");
  err.hidden = !status.last_error;
  err.textContent = status.last_error || "";

  document.body.classList.toggle("busy", !!job);
  $("#topline").classList.toggle("active", !!job);
  renderShowing();
  renderJob(job);
  if (!settingsLoaded) loadSettings(config);
}

// -- "now showing" preview -------------------------------------------------------------------------
let showingKey = null;
let previewClockTimer = null;

function renderShowing() {
  const s = status.now_showing;
  $("#showingSince").textContent = s ? ago(s.since) : "";
  const key = s ? `${s.kind}|${s.title}|${s.since}` : "none";
  if (key === showingKey) return;
  showingKey = key;
  clearInterval(previewClockTimer);
  const box = $("#matrixContent");
  if (!s) { box.innerHTML = '<span class="matrix-empty">Nothing sent yet</span>'; $("#showingTitle").textContent = "—"; return; }
  const titles = { clock: "Clock", text: "Text", color: "Solid color", effect: "Effect", gif: "GIF", image: "Picture" };
  $("#showingTitle").textContent = `${titles[s.kind] || ""} · ${s.kind === "clock" || s.kind === "effect" ? prettyName(s.title) : s.title}`;
  if (s.kind === "gif" || s.kind === "image") {
    box.innerHTML = `<img src="/media/${encodeURIComponent(s.media)}?t=${Math.floor(s.since)}" alt="">`;
  } else if (s.kind === "clock") {
    box.innerHTML = `<span class="m-clock" style="color:${s.color}"></span>`;
    const tick = () => { const d = new Date(); $(".m-clock", box).textContent = `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };
    tick();
    previewClockTimer = setInterval(tick, 5000);
  } else if (s.kind === "text") {
    box.innerHTML = `<span class="m-text" style="color:${s.color}">${escapeHtml(s.title)}</span>`;
  } else if (s.kind === "color") {
    box.innerHTML = `<div style="position:absolute;inset:0;background:${s.color}"></div>`;
  } else if (s.kind === "effect") {
    box.innerHTML = `<div class="m-effect" style="background:linear-gradient(135deg, ${s.colors.join(",")})"></div>`;
  }
}

// -- transfer sheet ----------------------------------------------------------------------------------
function jobProgress(job) {
  if (job.phase !== "transferring" || !job.transfer_started_at) return { fraction: 0, remaining: null };
  const now = Date.now() / 1000 + clockOffset;
  const elapsed = Math.max(0, now - job.transfer_started_at);
  const byPackets = job.total ? job.done / job.total : 0;
  // between two packet reports the time estimate moves the bar along, but never past the next packet
  const byTime = job.estimated_seconds ? Math.min(0.97, elapsed / job.estimated_seconds) : 0;
  const ceiling = job.total ? (job.done + 1) / job.total : 0.97;
  const fraction = Math.max(byPackets, Math.min(byTime, ceiling, 0.99));
  let remaining = job.estimated_seconds - elapsed;
  if (byPackets > 0.08) remaining = elapsed / byPackets - elapsed;
  return { fraction, remaining: Math.max(0, remaining) };
}

function renderJob(job) {
  const sheet = $("#sheet");
  if (job && job.media) {
    clearTimeout(sheetHideTimer);
    lastJob = job;
    sheet.hidden = false;
    document.body.classList.add("has-sheet");
    const { fraction, remaining } = jobProgress(job);
    const pct = Math.round(fraction * 100);
    $("#sheetKicker").textContent = job.label === "GIF" ? "Sending GIF to display" : "Sending picture to display";
    $("#sheetTitle").textContent = job.media;
    if ($("#sheetThumb").dataset.media !== job.media) {
      $("#sheetThumb").dataset.media = job.media;
      $("#sheetThumb").innerHTML = `<img src="/media/${encodeURIComponent(job.media)}" alt="">`;
    }
    const order = ["connecting", "preparing", "transferring"];
    $$("#steps li").forEach((li) => {
      const i = order.indexOf(li.dataset.step), cur = order.indexOf(job.phase);
      li.className = i < cur ? "done" : i === cur ? "active" : "";
    });
    const bar = $("#sheetBar");
    bar.classList.toggle("indeterminate", job.phase !== "transferring");
    $("#sheetFill").style.width = `${pct}%`;
    $("#sheetPercent").textContent = job.phase === "transferring" ? `${pct}%` : "…";
    $("#sheetDetail").textContent = {
      connecting: "Connecting to the display…",
      preparing: "Converting for the screen…",
      transferring: job.total ? `${formatBytes(Math.round(fraction * job.size_bytes))} of ${formatBytes(job.size_bytes)} · packet ${Math.min(job.done + 1, job.total)}/${job.total}` : `${formatBytes(job.size_bytes)}`,
    }[job.phase];
    $("#sheetEta").textContent = remaining != null ? `about ${formatSeconds(remaining)} left` : "";
    document.title = job.phase === "transferring" ? `${pct}% · Pixel Display` : "Sending… · Pixel Display";
    renderTileProgress(job.media, job.phase === "transferring" ? fraction : null);
  } else if (!sheet.hidden && !sheetHideTimer) {
    // finished: show the full bar for a moment
    $("#sheetFill").style.width = "100%";
    $("#sheetBar").classList.remove("indeterminate");
    $("#sheetPercent").textContent = "100%";
    $$("#steps li").forEach((li) => (li.className = "done"));
    $("#sheetDetail").textContent = lastJob ? `${formatBytes(lastJob.size_bytes)} sent` : "Done";
    $("#sheetEta").textContent = "";
    document.title = "Pixel Display";
    renderTileProgress(null);
    sheetHideTimer = setTimeout(() => {
      sheet.hidden = true;
      document.body.classList.remove("has-sheet");
      sheetHideTimer = null;
    }, 1400);
  } else if (!job) {
    document.title = "Pixel Display";
  }
}

$("#cancelBtn").onclick = () => act(null, "/api/cancel", {});

// -- media library -----------------------------------------------------------------------------------
let media = [];
let filter;
let resize;

async function loadMedia() {
  try { media = await api("/api/media"); } catch { return; }
  renderMedia();
  renderImported();
}

function renderMedia() {
  const query = $("#search").value.trim().toLowerCase();
  const items = media.filter((m) => (filter.value === "all" || m.type === filter.value) && m.name.toLowerCase().includes(query));
  const grid = $("#media");
  if (!items.length) {
    grid.innerHTML = `<div class="empty">${media.length ? "No matches." : "No GIFs or pictures yet. Drop some files above, or put them into the mounted media folder."}</div>`;
    return;
  }
  grid.innerHTML = items.map((m) => `
    <article class="tile" data-name="${escapeHtml(m.name)}">
      <span class="badge ${m.type}">${m.type === "gif" ? "GIF" : "IMG"}</span>
      <div class="matrix" tabindex="0" role="button" aria-label="Show ${escapeHtml(m.name)} on the display">
        <div class="matrix-content"><img loading="lazy" src="/media/${encodeURIComponent(m.name)}?v=${Math.floor(m.modified)}" alt=""></div>
        <div class="matrix-leds"></div>
        <div class="play"><span>${icon("play")}</span></div>
      </div>
      <div class="meta">
        <div style="min-width:0;flex:1"><div class="name" title="${escapeHtml(m.name)}">${escapeHtml(m.name)}</div><div class="sub">${formatBytes(m.size)}</div></div>
        <button class="del" title="Delete">${icon("trash")}</button>
      </div>
    </article>`).join("");
  if (status && status.job && status.job.media) renderTileProgress(status.job.media, null);
}

function renderTileProgress(name, fraction) {
  $$(".tile").forEach((tile) => {
    const active = tile.dataset.name === name;
    tile.classList.toggle("sending", active);
    let ring = $(".ring", tile);
    if (!active) { if (ring) ring.remove(); return; }
    if (!ring) {
      ring = document.createElement("div");
      ring.className = "ring";
      ring.innerHTML = '<svg viewBox="0 0 64 64"><circle class="bg" cx="32" cy="32" r="26"/><circle class="fg" cx="32" cy="32" r="26" stroke-dasharray="163.4" stroke-dashoffset="163.4"/></svg><span class="pct"></span>';
      $(".matrix", tile).appendChild(ring);
    }
    ring.classList.toggle("indeterminate", fraction == null);
    $(".fg", ring).style.strokeDashoffset = String(163.4 * (1 - (fraction == null ? 0.25 : fraction)));
    $(".pct", ring).textContent = fraction == null ? "" : `${Math.round(fraction * 100)}%`;
  });
}

$("#media").addEventListener("click", async (e) => {
  const tile = e.target.closest(".tile");
  if (!tile) return;
  const name = tile.dataset.name;
  const del = e.target.closest(".del");
  if (del) {
    if (!del.classList.contains("confirm")) {
      del.classList.add("confirm");
      del.textContent = "Delete?";
      setTimeout(() => { if (del.isConnected) { del.classList.remove("confirm"); del.innerHTML = icon("trash"); } }, 3000);
      return;
    }
    try { await api(`/api/media/${encodeURIComponent(name)}`, undefined, "DELETE"); toast(`Deleted ${name}`); } catch (err) { toast(err.message, "err"); }
    loadMedia();
    return;
  }
  if (e.target.closest(".matrix")) showMedia(name);
});
$("#media").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.matches(".matrix")) showMedia(e.target.closest(".tile").dataset.name);
});

async function showMedia(name) {
  if (status && status.job) { toast("The display is busy, please wait for the current transfer.", "err"); return; }
  renderTileProgress(name, null);
  await act(null, `/api/media/${encodeURIComponent(name)}/show`, { resize: resize.value, pixel_art: $("#pixelArt").checked }, `Showing ${name}`);
}

async function uploadFiles(files) {
  const queue = $("#uploadQueue");
  for (const file of files) {
    const li = document.createElement("li");
    li.innerHTML = `<span>${escapeHtml(file.name)}</span><span class="muted">${formatBytes(file.size)}</span><div class="progress"><div class="progress-fill"></div></div>`;
    queue.appendChild(li);
    try {
      await uploadFile(file, (f) => ($(".progress-fill", li).style.width = `${Math.round(f * 100)}%`));
      $(".progress-fill", li).style.width = "100%";
      toast(`Uploaded ${file.name}`);
    } catch (e) {
      toast(`${file.name}: ${e.message}`, "err");
    }
    setTimeout(() => li.remove(), 800);
  }
  loadMedia();
}

// -- online gallery ----------------------------------------------------------------------------------
const GALLERY_PAGE = 60;
let gallery = null;
let galleryLoading = false;
let galleryFilter;
let galleryShown = GALLERY_PAGE;

async function loadGallery() {
  if (gallery || galleryLoading) return;
  galleryLoading = true;
  $("#gallery").innerHTML = '<div class="empty">Loading the gallery…</div>';
  try {
    const data = await api("/api/gallery");
    gallery = data.images;
    $("#galleryLink").href = data.url;
    const counts = new Map();
    gallery.forEach((g) => g.tags.forEach((t) => counts.set(t, (counts.get(t) || 0) + 1)));
    counts.delete("animated"); // the GIF filter does that
    $("#galleryTag").innerHTML = '<option value="">All tags</option>' + [...counts].filter(([, n]) => n > 1)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([t, n]) => `<option value="${escapeHtml(t)}">${escapeHtml(t)} (${n})</option>`).join("");
    renderGallery();
  } catch (e) {
    $("#gallery").innerHTML = `<div class="empty">${escapeHtml(e.message)}<br><br><button class="btn" id="galleryRetry">Try again</button></div>`;
    $("#galleryRetry").onclick = loadGallery;
  } finally {
    galleryLoading = false;
  }
}

function renderGallery() {
  if (!gallery) return;
  const words = $("#gallerySearch").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const tag = $("#galleryTag").value;
  const items = gallery.filter((g) => {
    const text = `${g.title} ${g.tags.join(" ")}`.toLowerCase();
    return (galleryFilter.value === "all" || g.format === galleryFilter.value)
      && (!tag || g.tags.includes(tag)) && words.every((w) => text.includes(w));
  });
  $("#galleryCount").textContent = `${items.length} picture${items.length === 1 ? "" : "s"}`;
  $("#galleryMore").hidden = items.length <= galleryShown;
  // data-name is the name the file gets in the library, so the transfer ring shows up here as well
  $("#gallery").innerHTML = items.slice(0, galleryShown).map((g) => `
    <article class="tile" data-id="${escapeHtml(g.id)}" data-name="${escapeHtml(`${g.id}.${g.format}`)}">
      <span class="badge ${g.format === "gif" ? "gif" : ""}">${g.format === "gif" ? "GIF" : "IMG"}</span>
      <div class="matrix" tabindex="0" role="button" aria-label="Import ${escapeHtml(g.title)} and show it on the display">
        <div class="matrix-content"><img loading="lazy" src="/api/gallery/${encodeURIComponent(g.id)}/file" alt=""></div>
        <div class="matrix-leds"></div>
        <div class="play"><span>${icon("play")}</span></div>
      </div>
      <div class="meta">
        <div style="min-width:0;flex:1"><div class="name" title="${escapeHtml(`${g.title} by ${g.author}`)}">${escapeHtml(g.title)}</div><div class="sub tags">${escapeHtml(g.tags.join(", "))}</div></div>
        <button class="add"></button>
      </div>
    </article>`).join("") || '<div class="empty">No matches.</div>';
  renderImported();
  if (status && status.job && status.job.media) renderTileProgress(status.job.media, null);
}

function renderImported() {
  const names = new Set(media.map((m) => m.name));
  $$("#gallery .tile").forEach((tile) => {
    const btn = $(".add", tile);
    if (btn.disabled) return;
    const done = names.has(tile.dataset.name);
    btn.classList.toggle("done", done);
    btn.title = done ? "In your library" : "Add to library";
    btn.setAttribute("aria-label", btn.title);
    btn.innerHTML = icon(done ? "check" : "download");
  });
}

// Returns the file name in the library, or null if the import failed.
async function importFromGallery(tile) {
  const btn = $(".add", tile);
  if (btn.disabled) return null;
  btn.disabled = true;
  btn.innerHTML = icon("loader");
  try {
    const { name, created } = await api(`/api/gallery/${encodeURIComponent(tile.dataset.id)}/import`, {});
    tile.dataset.name = name;
    toast(created ? `Added ${name} to your library` : `${name} is already in your library`);
    return name;
  } catch (e) {
    toast(e.message, "err");
    return null;
  } finally {
    btn.disabled = false;
    await loadMedia();
    renderImported();
  }
}

async function importAndShow(tile) {
  if (status && status.job) { toast("The display is busy, please wait for the current transfer.", "err"); return; }
  const name = await importFromGallery(tile);
  if (name) showMedia(name);
}

$("#gallery").addEventListener("click", (e) => {
  const tile = e.target.closest(".tile");
  if (!tile) return;
  if (e.target.closest(".add")) importFromGallery(tile);
  else if (e.target.closest(".matrix")) importAndShow(tile);
});
$("#gallery").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.matches(".matrix")) importAndShow(e.target.closest(".tile"));
});

// -- clock / text / color / effect -----------------------------------------------------------------
const CLOCK_ART = [
  "conic-gradient(from 0deg, #ff3b30, #ffcc00, #34c759, #00c8ff, #7c5cff, #ff3b30)",
  "linear-gradient(135deg, #0f5132, #1f8f4e 45%, #d4202a 46%, #0f5132 70%)",
  "repeating-conic-gradient(#fff 0 25%, #333 0 50%) 0 0 / 12px 12px",
  "var(--clock-color)",
  "linear-gradient(180deg, #ffcc00 0 30%, transparent 30% 70%, #ffcc00 70%)",
  "radial-gradient(circle at 50% 60%, #ff3b30 0 30%, transparent 32%), #2a0d0d",
  "linear-gradient(var(--surface), var(--surface)) padding-box, linear-gradient(135deg, var(--clock-color), #7c5cff) border-box",
  "radial-gradient(circle at 0 0, #ff3b30, transparent 50%), radial-gradient(circle at 100% 0, #34c759, transparent 50%), radial-gradient(circle at 0 100%, #007aff, transparent 50%), radial-gradient(circle at 100% 100%, #ffcc00, transparent 50%)",
];
const EFFECT_ART = [
  "linear-gradient(180deg, red, orange, yellow, green, blue, violet)",
  "radial-gradient(circle, #ff2d92 2px, transparent 3px) 0 0 / 10px 10px, radial-gradient(circle, #00c8ff 2px, transparent 3px) 5px 5px / 10px 10px, #000",
  "radial-gradient(circle, #fff 1.5px, transparent 2px) 0 0 / 9px 9px, linear-gradient(90deg, #7c5cff, #22d3ee)",
  "linear-gradient(90deg, red, orange, yellow, green, blue, violet)",
  "repeating-linear-gradient(45deg, #ff3b30 0 6px, #ffcc00 6px 12px, #34c759 12px 18px, #007aff 18px 24px)",
  "repeating-linear-gradient(-45deg, #000 0 4px, #ff2d92 4px 8px)",
  "radial-gradient(circle, #ffcc00 2px, transparent 3px) 0 0 / 8px 8px, radial-gradient(circle, #34c759 2px, transparent 3px) 4px 4px / 8px 8px, #1d1f2a",
];

function optionCards(container, names, art, selected) {
  container.innerHTML = names.map((n, i) => `<button data-value="${i}" aria-checked="${i === selected}"><span class="art" style="background:${art[i] || "var(--surface-2)"}${i === 6 && art === CLOCK_ART ? ";border:3px solid transparent" : ""}"></span><span class="title">${prettyName(n)}</span></button>`).join("");
  return radioGroup(container);
}

function chipSelect(container, names, selected, onChange) {
  container.innerHTML = names.map((n, i) => `<button data-value="${i}" aria-checked="${i === selected}">${prettyName(n)}</button>`).join("");
  return radioGroup(container, onChange);
}

let effectColors = ["#ff3b30", "#34c759", "#007aff"];
function renderEffectColors() {
  const list = $("#effectColors");
  list.innerHTML = effectColors.map((c, i) => `
    <span class="color-pill"><span class="swatch" style="background:${c}"></span><input type="color" value="${c}" data-i="${i}" aria-label="Color ${i + 1}">${c}
      <button data-remove="${i}" title="Remove" ${effectColors.length <= 2 ? "disabled" : ""}>${icon("x")}</button></span>`).join("")
    + (effectColors.length < 7 ? `<button class="add-pill" id="addEffectColor" title="Add color">${icon("plus")}</button>` : "");
}
$("#effectColors").addEventListener("input", (e) => {
  if (e.target.dataset.i == null) return;
  effectColors[+e.target.dataset.i] = e.target.value;
  const pill = e.target.closest(".color-pill");
  $(".swatch", pill).style.background = e.target.value;
  pill.lastChild.previousSibling.textContent = e.target.value;
});
$("#effectColors").addEventListener("change", () => renderEffectColors());
$("#effectColors").addEventListener("click", (e) => {
  const rm = e.target.closest("[data-remove]");
  if (rm && effectColors.length > 2) { effectColors.splice(+rm.dataset.remove, 1); renderEffectColors(); }
  if (e.target.closest("#addEffectColor")) { effectColors.push(PALETTE[(effectColors.length * 3) % PALETTE.length]); renderEffectColors(); }
});

// -- settings ----------------------------------------------------------------------------------------
let settingsLoaded = false;
let screenSize;
function loadSettings(config) {
  settingsLoaded = true;
  $("#espHost").value = config.esp_host;
  $("#espPort").value = config.esp_port;
  $("#displayAddr").value = config.display_address;
  screenSize.value = config.screen_size;
  // first start: nothing configured yet, so open the settings
  if (!config.esp_host) showTab("settings");
}

// -- init --------------------------------------------------------------------------------------------
async function init() {
  renderIcons();
  filter = radioGroup($("#filter"), renderMedia);
  resize = radioGroup($("#resize"));
  screenSize = radioGroup($("#screenSize"));
  $("#search").addEventListener("input", renderMedia);
  const refilterGallery = () => { galleryShown = GALLERY_PAGE; renderGallery(); };
  galleryFilter = radioGroup($("#galleryFilter"), refilterGallery);
  $("#gallerySearch").addEventListener("input", refilterGallery);
  $("#galleryTag").addEventListener("change", refilterGallery);
  $("#galleryMore").onclick = () => { galleryShown += GALLERY_PAGE; renderGallery(); };

  const options = await api("/api/options");
  const clockStyle = optionCards($("#clockStyles"), options.clock_styles, CLOCK_ART, 3);
  const clockColor = swatchPicker($("#clockColor"), "#00c8ff");
  const setClockVar = () => $("#clockStyles").style.setProperty("--clock-color", clockColor.value);
  setClockVar();
  $("#clockColor").addEventListener("change", setClockVar);
  $("#clockBtn").onclick = (e) => act(e.currentTarget, "/api/clock",
    { style: +clockStyle.value, color: clockColor.value, show_date: $("#clockDate").checked, hour24: $("#clock24").checked }, "Clock is showing");

  const textMode = chipSelect($("#textMode"), options.text_modes, 1);
  const textColorMode = chipSelect($("#textColorMode"), options.text_color_modes, 1,
    (v) => ($("#textColorWrap").hidden = v !== "1"));
  const textColor = swatchPicker($("#textColor"), "#ffffff");
  $("#textInput").addEventListener("input", () => ($("#textCount").textContent = `${$("#textInput").value.length} / 500`));
  $("#textSpeed").addEventListener("input", () => ($("#textSpeedVal").textContent = $("#textSpeed").value));
  $("#textBtn").onclick = (e) => {
    const text = $("#textInput").value.trim();
    if (!text) { $("#textInput").focus(); toast("Type a message first.", "err"); return; }
    act(e.currentTarget, "/api/text", { text, mode: +textMode.value, color_mode: +textColorMode.value, color: textColor.value, speed: +$("#textSpeed").value }, "Text is showing");
  };
  $("#textInput").addEventListener("keydown", (e) => { if (e.key === "Enter") $("#textBtn").click(); });

  const solid = swatchPicker($("#solidColor"), "#7c5cff");
  $("#colorBtn").onclick = (e) => act(e.currentTarget, "/api/color", { color: solid.value }, "Color is showing");
  const effectStyle = optionCards($("#effectStyles"), options.effect_styles, EFFECT_ART, 0);
  renderEffectColors();
  $("#effectBtn").onclick = (e) => act(e.currentTarget, "/api/effect", { style: +effectStyle.value, colors: effectColors }, "Effect is showing");

  let brightnessTimer;
  $("#brightness").addEventListener("input", () => {
    $("#brightnessVal").textContent = `${$("#brightness").value}%`;
    clearTimeout(brightnessTimer);
    brightnessTimer = setTimeout(() => act(null, "/api/brightness", { percent: +$("#brightness").value }), 350);
  });
  $("#onBtn").onclick = (e) => act(e.currentTarget, "/api/power", { on: true }, "Display on");
  $("#offBtn").onclick = (e) => act(e.currentTarget, "/api/power", { on: false }, "Display off");
  $("#timeBtn").onclick = (e) => act(e.currentTarget, "/api/sync-time", {}, "Time synced");
  $("#connectBtn").onclick = (e) => act(e.currentTarget, "/api/connect", {}, "Connected");
  $("#disconnectBtn").onclick = (e) => act(e.currentTarget, "/api/disconnect", {}, "Disconnected");
  $("#settingsForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = $("button[type=submit]", e.target);
    await act(btn, "/api/config", {
      esp_host: $("#espHost").value.trim(), esp_port: +$("#espPort").value,
      display_address: $("#displayAddr").value.trim().toLowerCase(), screen_size: +screenSize.value,
    }, "Settings saved");
  });

  const drop = $("#drop");
  drop.onclick = () => $("#fileInput").click();
  drop.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("#fileInput").click(); } };
  $("#fileInput").onchange = () => { uploadFiles([...$("#fileInput").files]); $("#fileInput").value = ""; };
  ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, () => drop.classList.remove("over")));
  drop.addEventListener("drop", (e) => { e.preventDefault(); uploadFiles([...e.dataTransfer.files]); });
  // also accept files dropped anywhere on the library tab
  document.addEventListener("dragover", (e) => e.preventDefault());
  document.addEventListener("drop", (e) => { if (!drop.contains(e.target)) { e.preventDefault(); if (e.dataTransfer.files.length) { showTab("library"); uploadFiles([...e.dataTransfer.files]); } } });

  $("#galleryTab").hidden = !options.gallery;
  const startTab = (location.hash || "#library").slice(1);
  showTab(startTab === "gallery" && !options.gallery ? "library" : startTab);
  await poll();
  loadMedia();
  // files can also appear through the mounted media folder
  setInterval(loadMedia, 15000);
  setInterval(() => status && renderShowing(), 30000);
}

init();
