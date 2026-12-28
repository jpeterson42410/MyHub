const $ = (id) => document.getElementById(id);

const nowInit = new Date();
let state = {
  weather: null,
  moon: null,
  fortune: null,
  news: { sources: [], articles: [] },
  newsFilter: "all",
  settings: { weather: { name: "" }, feeds: [] },
  auth: { hasCredentials: false, connected: false, inProgress: false, lastError: null },
  calendar: { connected: false, eventsByDate: {} },
  tasks: { connected: false, lists: [] },
  selectedTaskList: 0,
  calMode: "month",
  viewYear: nowInit.getFullYear(),
  viewMonth: nowInit.getMonth() + 1,
  selectedDate: toIsoDate(nowInit),
  showSettings: false,
  backendOffline: false,
};

function toIsoDate(d) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

async function apiGet(path) {
  const res = await fetch(path, { cache: "no-store" });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

async function apiPost(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function openExternal(url) {
  if (!url || (!url.startsWith("http://") && !url.startsWith("https://"))) return;
  apiPost("/api/open-url", { url }).catch(() => window.open(url, "_blank", "noopener,noreferrer"));
}

function drawMoonCanvas(phase) {
  const c = $("moonCanvas");
  const ctx = c.getContext("2d");
  const w = c.width;
  const h = c.height;
  ctx.clearRect(0, 0, w, h);
  const r = 34;
  const cx = w / 2;
  const cy = h / 2;

  const glow = ctx.createRadialGradient(cx, cy, r * 0.6, cx, cy, r + 6);
  glow.addColorStop(0, "rgba(199, 125, 255, 0.28)");
  glow.addColorStop(1, "rgba(199, 125, 255, 0)");
  ctx.fillStyle = glow;
  ctx.beginPath();
  ctx.arc(cx, cy, r + 6, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = "#10131e";
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fill();

  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.clip();

  const p = typeof phase === "number" ? phase : 0.5;
  ctx.fillStyle = "#f4e8c1";
  ctx.beginPath();
  if (p < 0.5) {
    ctx.arc(cx, cy, r, -Math.PI / 2, Math.PI / 2);
  } else {
    ctx.arc(cx, cy, r, Math.PI / 2, -Math.PI / 2);
  }
  ctx.fill();

  const k = Math.cos(p * 2 * Math.PI);
  ctx.fillStyle = k > 0 ? "#10131e" : "#f4e8c1";
  ctx.beginPath();
  ctx.ellipse(cx, cy, Math.abs(k) * r, r, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  ctx.strokeStyle = "#484f73";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.stroke();
}

function renderStatusPill() {
  const el = $("googleStatusPill");
  el.classList.remove("connected", "disconnected", "offline");
  if (state.backendOffline) {
    el.textContent = "Backend offline";
    el.classList.add("offline");
  } else if (state.auth.connected) {
    el.textContent = "● Google Connected";
    el.classList.add("connected");
  } else {
    el.textContent = "○ Google Not Connected";
    el.classList.add("disconnected");
  }
}

function renderWeather() {
  const w = state.weather;
  if (!w) return;
  $("weatherLoc").textContent = w.location || "";
  $("weatherIcon").textContent = w.icon || "⛅";
  $("weatherTemp").textContent = `${w.temp}°F`;
  $("weatherCond").textContent = w.condition || "";
  $("weatherHiLo").textContent = `H:${w.todayHigh}°  L:${w.todayLow}°  •  Feels ${w.feelsLike}°`;
  $("weatherWind").textContent = `Wind ${w.windMph} mph  •  Humidity ${w.humidity}%`;

  const pEl = $("weatherPressure");
  pEl.textContent = "";
  if (w.pressureInHg) {
    pEl.appendChild(document.createTextNode(`Pressure ${Number(w.pressureInHg).toFixed(2)} inHg `));
    const tr = document.createElement("span");
    tr.textContent = `${w.pressureArrow || "→"} ${w.pressureTrend || "Steady"}`;
    tr.className = w.pressureTrend === "Rising" ? "trend-up" : (w.pressureTrend === "Falling" ? "trend-down" : "trend-flat");
    pEl.appendChild(tr);
  }

  const strip = $("forecastStrip");
  strip.innerHTML = "";
  (w.forecast || []).forEach((d) => {
    const box = document.createElement("div");
    box.className = "fc-day";
    box.innerHTML = `<div class="fc-name"></div><div class="fc-ico"></div><div class="fc-hl"></div>`;
    box.children[0].textContent = d.dayName;
    box.children[1].textContent = d.icon;
    box.children[2].textContent = `${d.high}°/${d.low}°`;
    strip.appendChild(box);
  });
}

function renderMoon() {
  const m = state.moon;
  if (!m) return;
  drawMoonCanvas(m.phase);
  $("moonIllum").textContent = `${Math.round(m.illumination)}%`;
  $("moonName").textContent = m.name || "Moon Phase";
  $("moonNext").textContent = `Full in ${m.daysToFull}d`;
}

function renderFortune() {
  const f = state.fortune;
  if (!f) return;
  $("fortuneText").textContent = `“${f.fortune}”`;
  const row = $("luckyRow");
  row.innerHTML = "";
  const lbl = document.createElement("span");
  lbl.className = "lucky-lbl";
  lbl.textContent = "Lucky:";
  row.appendChild(lbl);
  (f.luckyNumbers || []).forEach((n) => {
    const sp = document.createElement("span");
    sp.className = "lucky-num";
    sp.textContent = String(n);
    row.appendChild(sp);
  });
}

function renderCalendar() {
  const connectBox = $("calConnectBox");
  if (!state.auth.connected) {
    connectBox.classList.remove("hidden");
    $("calConnectText").textContent = state.auth.hasCredentials
      ? "Google credentials saved! Click below to sign in for Calendar & Tasks."
      : "Add your Google Desktop OAuth credentials in ⚙ Settings to sync Calendar & Tasks.";
    $("calConnectBtn").textContent = state.auth.hasCredentials ? "Connect Google Account" : "Open Settings";
  } else {
    connectBox.classList.add("hidden");
  }

  const monthDate = new Date(state.viewYear, state.viewMonth - 1, 1);
  $("calMonthLabel").textContent = monthDate.toLocaleDateString(undefined, { month: "long", year: "numeric" });

  const grid = $("calMonthGrid");
  grid.classList.toggle("hidden", state.calMode !== "month");
  grid.innerHTML = "";

  const dows = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"];
  dows.forEach((d) => {
    const el = document.createElement("div");
    el.className = "cal-dow";
    el.textContent = d;
    grid.appendChild(el);
  });

  const startDow = monthDate.getDay();
  const gridStart = new Date(state.viewYear, state.viewMonth - 1, 1 - startDow);
  const todayIso = toIsoDate(new Date());
  const byDate = (state.calendar && state.calendar.eventsByDate) || {};

  for (let i = 0; i < 42; i++) {
    const cur = new Date(gridStart.getFullYear(), gridStart.getMonth(), gridStart.getDate() + i);
    const iso = toIsoDate(cur);
    const cell = document.createElement("div");
    cell.className = "cal-cell"
      + (cur.getMonth() + 1 !== state.viewMonth ? " other" : "")
      + (iso === todayIso ? " today" : "")
      + (iso === state.selectedDate ? " selected" : "");
    const num = document.createElement("div");
    num.className = "cal-num";
    num.textContent = String(cur.getDate());
    cell.appendChild(num);

    const evs = byDate[iso] || [];
    if (evs.length) {
      const dots = document.createElement("div");
      dots.className = "cal-dots";
      evs.slice(0, 4).forEach((ev) => {
        const dot = document.createElement("span");
        dot.className = "cal-dot";
        dot.style.background = ev.color || "#00d4ff";
        dots.appendChild(dot);
      });
      cell.appendChild(dots);
    }

    cell.onclick = () => {
      state.selectedDate = iso;
      renderCalendar();
    };
    grid.appendChild(cell);
  }

  $("selectedDateLabel").textContent = state.selectedDate;
  $("toggleAddEventBtn").classList.toggle("hidden", !state.auth.connected);

  const list = $("dayEventsList");
  list.innerHTML = "";
  const dayEvs = byDate[state.selectedDate] || [];
  if (!dayEvs.length) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = state.auth.connected ? "No events on this day." : "Connect Google to view events.";
    list.appendChild(p);
  } else {
    dayEvs.forEach((ev) => {
      const item = document.createElement("div");
      item.className = "ev-item";
      item.style.borderLeftColor = ev.color || "#00d4ff";
      const t = document.createElement("div");
      t.className = "ev-title";
      t.textContent = ev.title;
      const tm = document.createElement("div");
      tm.className = "ev-time";
      tm.textContent = ev.allDay ? "All day" : `${ev.startTime}${ev.endTime ? " – " + ev.endTime : ""}`;
      item.append(t, tm);
      if (ev.link) item.onclick = () => openExternal(ev.link);
      list.appendChild(item);
    });
  }
}

function renderTasks() {
  const lists = (state.tasks && state.tasks.lists) || [];
  const pills = $("taskListPills");
  pills.innerHTML = "";
  const activeIdx = Math.min(state.selectedTaskList, Math.max(0, lists.length - 1));
  const active = lists[activeIdx] || null;

  $("tasksOpenCount").textContent = active ? `${active.tasks.filter((t) => !t.completed).length} open` : "";
  $("addTaskRow").classList.toggle("hidden", !(state.auth.connected && active));

  if (lists.length > 1) {
    lists.forEach((l, idx) => {
      const b = document.createElement("button");
      b.className = "pill-btn" + (idx === activeIdx ? " mint-active" : "");
      b.textContent = l.title;
      b.onclick = () => { state.selectedTaskList = idx; renderTasks(); };
      pills.appendChild(b);
    });
  }

  const statusEl = $("tasksStatus");
  const listEl = $("tasksList");
  listEl.innerHTML = "";

  if (!state.auth.connected) {
    statusEl.textContent = "Connect Google in the Calendar card above to sync your Tasks.";
    return;
  }
  if (state.tasks.error) {
    statusEl.textContent = state.tasks.error;
    return;
  }
  if (!active || !active.tasks.length) {
    statusEl.textContent = "All caught up! Add a task above.";
    return;
  }
  statusEl.textContent = "";

  active.tasks.slice(0, 50).forEach((t) => {
    const row = document.createElement("div");
    row.className = "task-row" + (t.depth > 0 ? " sub" : "");
    if (t.depth > 0) row.style.marginLeft = `${Math.min(t.depth, 3) * 16}px`;

    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = !!t.completed;
    cb.onchange = async () => {
      await apiPost("/api/tasks/toggle", { listId: t.listId, taskId: t.id, completed: cb.checked });
      loadTasks(true);
    };

    const body = document.createElement("div");
    body.className = "task-text" + (t.completed ? " done" : "");
    body.textContent = (t.depth > 0 ? "↳ " : "") + t.title;
    if (t.due) {
      const d = document.createElement("div");
      d.className = "task-due";
      d.textContent = `Due ${t.due}`;
      body.appendChild(d);
    }

    const del = document.createElement("button");
    del.className = "mini-btn";
    del.textContent = "✕";
    del.onclick = async () => {
      await apiPost("/api/tasks/delete", { listId: t.listId, taskId: t.id });
      loadTasks(true);
    };

    row.append(cb, body, del);
    listEl.appendChild(row);
  });
}

function renderNews() {
  $("newsUpdatedAt").textContent = state.news.updatedAt ? `Updated ${state.news.updatedAt}` : "";
  const pills = $("newsFilterPills");
  pills.innerHTML = "";

  const allBtn = document.createElement("button");
  allBtn.className = "pill-btn" + (state.newsFilter === "all" ? " active" : "");
  allBtn.textContent = "All (Shuffled)";
  allBtn.onclick = () => { state.newsFilter = "all"; renderNews(); };
  pills.appendChild(allBtn);

  (state.news.sources || []).forEach((s) => {
    const b = document.createElement("button");
    const isAct = state.newsFilter === s.id;
    b.className = "pill-btn";
    b.textContent = s.title;
    b.style.borderColor = s.color || "#00d4ff";
    if (isAct) {
      b.style.background = s.color || "#00d4ff";
      b.style.color = "#0b0e18";
    }
    b.onclick = () => { state.newsFilter = s.id; renderNews(); };
    pills.appendChild(b);
  });

  const grid = $("newsGrid");
  grid.innerHTML = "";
  const arts = (state.news.articles || []).filter((a) => state.newsFilter === "all" || a.feedId === state.newsFilter);
  if (!arts.length) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = "Loading news feeds...";
    grid.appendChild(p);
    return;
  }

  arts.slice(0, 40).forEach((a) => {
    const card = document.createElement("article");
    card.className = "news-card";
    card.style.setProperty("--hover-color", a.sourceColor || "#00d4ff");
    card.onclick = () => openExternal(a.link);

    const thumbWrap = document.createElement("div");
    thumbWrap.className = "news-thumb-wrap";
    const fb = document.createElement("div");
    fb.className = "news-thumb-fallback";
    fb.style.color = a.sourceColor || "#00d4ff";
    fb.textContent = a.source;
    thumbWrap.appendChild(fb);

    if (a.image) {
      const img = document.createElement("img");
      img.className = "news-thumb";
      img.src = a.image;
      img.loading = "lazy";
      img.onerror = () => img.remove();
      thumbWrap.appendChild(img);
    }

    const badge = document.createElement("span");
    badge.className = "news-badge";
    badge.style.color = a.sourceColor || "#00d4ff";
    badge.style.borderColor = a.sourceColor || "#00d4ff";
    badge.textContent = a.source;
    thumbWrap.appendChild(badge);

    const body = document.createElement("div");
    body.className = "news-body";
    const title = document.createElement("div");
    title.className = "news-title";
    title.textContent = a.title;
    const age = document.createElement("div");
    age.className = "news-age";
    age.textContent = a.age || "";
    body.append(title, age);

    card.append(thumbWrap, body);
    grid.appendChild(card);
  });
}

function renderSettingsPanel() {
  $("cityInput").value = (state.settings.weather && state.settings.weather.name) || "";
  $("disconnectGoogleBtn").classList.toggle("hidden", !state.auth.connected);

  const list = $("feedsList");
  list.innerHTML = "";
  (state.settings.feeds || []).forEach((f) => {
    const row = document.createElement("div");
    row.className = "feed-item";
    const dot = document.createElement("span");
    dot.className = "feed-dot";
    dot.style.background = f.color || "#00d4ff";
    const info = document.createElement("div");
    info.className = "feed-info";
    const nm = document.createElement("div");
    nm.className = "feed-name";
    nm.textContent = f.title;
    const ur = document.createElement("div");
    ur.className = "feed-url";
    ur.textContent = f.url;
    info.append(nm, ur);
    const del = document.createElement("button");
    del.className = "mini-btn";
    del.textContent = "✕";
    del.onclick = async () => {
      await apiPost("/api/settings/feeds/delete", { id: f.id });
      await loadSettings();
      loadNews(true);
    };
    row.append(dot, info, del);
    list.appendChild(row);
  });
}

async function loadSettings() {
  state.settings = await apiGet("/api/settings");
  renderSettingsPanel();
  try {
    const st = await apiGet("/api/system/startup");
    $("startupCheckbox").disabled = !st.supported;
    $("startupCheckbox").checked = !!st.enabled;
    $("startupFeedback").textContent = st.supported
      ? (st.enabled ? "Auto-start is enabled for Windows login." : "Auto-start is off.")
      : "Available when running on Windows.";
  } catch {}
}

async function loadWeather(force = false) {
  try {
    state.weather = await apiGet(`/api/weather${force ? "?refresh=1" : ""}`);
    state.backendOffline = false;
    renderStatusPill();
    renderWeather();
  } catch {
    state.backendOffline = true;
    renderStatusPill();
  }
}

async function loadMoon() {
  try { state.moon = await apiGet("/api/moon"); renderMoon(); } catch {}
}

async function loadFortune(reroll = false) {
  try { state.fortune = await apiGet(`/api/fortune${reroll ? "?reroll=1" : ""}`); renderFortune(); } catch {}
}

async function loadNews(force = false) {
  $("shuffleNewsBtn").textContent = "Refreshing...";
  try {
    state.news = await apiGet(`/api/news${force ? "?refresh=1" : ""}`);
    renderNews();
  } finally {
    $("shuffleNewsBtn").textContent = "🔀 Shuffle";
  }
}

async function loadCalendar(force = false) {
  const qs = `?year=${state.viewYear}&month=${state.viewMonth}${force ? "&refresh=1" : ""}`;
  state.calendar = await apiGet(`/api/calendar${qs}`);
  renderCalendar();
}

async function loadTasks(force = false) {
  state.tasks = await apiGet(`/api/tasks${force ? "?refresh=1" : ""}`);
  renderTasks();
}

let oauthPoller = null;
async function loadAuthAndGoogle(force = false) {
  try {
    state.auth = await apiGet("/api/auth/status");
    state.backendOffline = false;
    renderStatusPill();
    renderCalendar();
    renderTasks();
    renderSettingsPanel();
    if (state.auth.connected) {
      clearInterval(oauthPoller);
      oauthPoller = null;
      await Promise.all([loadCalendar(force), loadTasks(force)]);
    } else if (state.auth.inProgress && !oauthPoller) {
      oauthPoller = setInterval(() => loadAuthAndGoogle(true), 2000);
    }
  } catch {
    state.backendOffline = true;
    renderStatusPill();
  }
}

function refreshAll(force = false) {
  loadWeather(force);
  loadMoon();
  if (!state.fortune) loadFortune(false);
  loadNews(force);
  loadSettings();
  loadAuthAndGoogle(force);
}

// Event wiring
$("settingsToggleBtn").onclick = () => {
  state.showSettings = !state.showSettings;
  $("settingsPanel").classList.toggle("hidden", !state.showSettings);
  $("dashboardView").classList.toggle("hidden", state.showSettings);
  $("settingsToggleBtn").textContent = state.showSettings ? "← Hub" : "⚙ Settings";
  if (state.showSettings) loadSettings();
};
$("refreshAllBtn").onclick = () => refreshAll(true);
$("rerollFortuneBtn").onclick = () => loadFortune(true);
$("shuffleNewsBtn").onclick = () => loadNews(true);

$("calMonthBtn").onclick = () => { state.calMode = "month"; $("calMonthBtn").classList.add("active"); $("calDayBtn").classList.remove("active"); renderCalendar(); };
$("calDayBtn").onclick = () => { state.calMode = "day"; $("calDayBtn").classList.add("active"); $("calMonthBtn").classList.remove("active"); renderCalendar(); };
$("calTodayBtn").onclick = () => {
  const t = new Date();
  state.viewYear = t.getFullYear();
  state.viewMonth = t.getMonth() + 1;
  state.selectedDate = toIsoDate(t);
  if (state.auth.connected) loadCalendar(false); else renderCalendar();
};
$("calPrevBtn").onclick = () => {
  state.viewMonth -= 1;
  if (state.viewMonth < 1) { state.viewMonth = 12; state.viewYear -= 1; }
  if (state.auth.connected) loadCalendar(false); else renderCalendar();
};
$("calNextBtn").onclick = () => {
  state.viewMonth += 1;
  if (state.viewMonth > 12) { state.viewMonth = 1; state.viewYear += 1; }
  if (state.auth.connected) loadCalendar(false); else renderCalendar();
};
$("calConnectBtn").onclick = async () => {
  if (!state.auth.hasCredentials) {
    $("settingsToggleBtn").click();
    return;
  }
  await apiPost("/api/auth/start", {});
  loadAuthAndGoogle(true);
};
$("toggleAddEventBtn").onclick = () => $("addEventForm").classList.toggle("hidden");
$("saveEventBtn").onclick = async () => {
  const title = $("evTitle").value.trim();
  if (!title) return;
  await apiPost("/api/calendar/event", {
    title,
    date: state.selectedDate,
    startTime: $("evTime").value || "09:00",
    allDay: $("evAllDay").checked,
  });
  $("evTitle").value = "";
  $("addEventForm").classList.add("hidden");
  loadCalendar(true);
};

async function submitNewTask() {
  const title = $("newTaskInput").value.trim();
  const lists = (state.tasks && state.tasks.lists) || [];
  const active = lists[Math.min(state.selectedTaskList, Math.max(0, lists.length - 1))];
  if (!title || !active) return;
  $("newTaskInput").value = "";
  await apiPost("/api/tasks", { listId: active.id, title });
  loadTasks(true);
}
$("addTaskBtn").onclick = submitNewTask;
$("newTaskInput").addEventListener("keydown", (e) => { if (e.key === "Enter") submitNewTask(); });

$("saveCityBtn").onclick = async () => {
  const fb = $("weatherFeedback");
  fb.classList.remove("err");
  fb.textContent = "Looking up city...";
  try {
    const r = await apiPost("/api/settings/weather", { query: $("cityInput").value.trim() });
    if (r.ok) {
      fb.textContent = `✓ Updated to ${r.weather.name}`;
      loadSettings();
      loadWeather(true);
    } else {
      fb.classList.add("err");
      fb.textContent = r.error || "City not found";
    }
  } catch (e) { fb.classList.add("err"); fb.textContent = e.message; }
};

$("startupCheckbox").onchange = async () => {
  const fb = $("startupFeedback");
  fb.classList.remove("err");
  try {
    const r = await apiPost("/api/system/startup", { enabled: $("startupCheckbox").checked });
    fb.textContent = r.ok ? (r.enabled ? "✓ Enabled Windows auto-start" : "✓ Disabled Windows auto-start") : (r.error || "Failed");
    if (!r.ok) fb.classList.add("err");
  } catch (e) { fb.classList.add("err"); fb.textContent = e.message; }
};

$("saveGoogleCredsBtn").onclick = async () => {
  const fb = $("googleFeedback");
  fb.classList.remove("err");
  try {
    const cid = $("gClientId").value.trim();
    const csec = $("gClientSecret").value.trim();
    if (cid && csec) {
      await apiPost("/api/auth/credentials", { clientId: cid, clientSecret: csec });
    }
    const r = await apiPost("/api/auth/start", {});
    fb.textContent = r.ok ? "Opening browser for Google sign-in..." : (r.error || "Failed");
    if (!r.ok) fb.classList.add("err");
    loadAuthAndGoogle(true);
  } catch (e) { fb.classList.add("err"); fb.textContent = e.message; }
};

$("disconnectGoogleBtn").onclick = async () => {
  await apiPost("/api/auth/disconnect", {});
  state.calendar = { connected: false, eventsByDate: {} };
  state.tasks = { connected: false, lists: [] };
  loadAuthAndGoogle(true);
};

$("addFeedBtn").onclick = async () => {
  const fb = $("feedFeedback");
  fb.classList.remove("err");
  fb.textContent = "Validating RSS feed...";
  try {
    const r = await apiPost("/api/settings/feeds", {
      title: $("feedTitleInput").value.trim(),
      url: $("feedUrlInput").value.trim(),
      color: $("feedColorInput").value,
    });
    if (r.ok) {
      $("feedTitleInput").value = "";
      $("feedUrlInput").value = "";
      fb.textContent = `✓ Added ${r.feed.title} (${r.itemCount} articles)`;
      loadSettings();
      loadNews(true);
    } else {
      fb.classList.add("err");
      fb.textContent = r.error || "Failed to add feed";
    }
  } catch (e) { fb.classList.add("err"); fb.textContent = e.message; }
};

refreshAll(false);
setInterval(() => refreshAll(false), 15 * 60 * 1000);
