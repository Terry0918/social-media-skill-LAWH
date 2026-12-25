(() => {
  const FALLBACK_KEY = "hot-radar-std-v2";
  const STATUS_LABEL = { new:"新发现", queue:"预备题", generating:"生成中", done:"已成稿", ignored:"已忽略" };
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

  let liveMode = false;
  let state = { channels: [], items: [], dispatches: [] };
  let activeView = "pool";
  let selectedChannel = "all";
  let activeItem = null;
  let toastTimer = null;

  const toast = msg => {
    const el = $("toast"); el.textContent = msg; el.classList.add("show");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove("show"), 1800);
  };

  function normalizeSeed() {
    const d = window.RADAR_DATA || {};
    const chNames = Array.isArray(d.channels)
      ? d.channels
      : (d.watchlist || []).map((name, i) => ({ id: "ch_" + (i + 1), name, keywords: [name], enabled: true }));
    const items = (d.items || []).map((it, i) => ({
      id: it.id || `H-${String(i + 1).padStart(2, "0")}`,
      title: it.title || "",
      channel: it.channel || it.category || (chNames[0]?.name || "综合"),
      heat: it.heat ?? null,
      summary: it.summary || "",
      hook: it.hook || "",
      source: it.source || "",
      source_url: it.source_url || "",
      published_at: it.published_at || "",
      facts: Array.isArray(it.facts) ? it.facts : [],
      pending: Array.isArray(it.pending) ? it.pending : [],
      status: it.status && STATUS_LABEL[it.status] ? it.status : "new",
    }));
    return { channels: chNames, items, dispatches: [] };
  }

  function saveLocal() {
    try { localStorage.setItem(FALLBACK_KEY, JSON.stringify(state)); } catch {}
  }

  async function api(path, method = "GET", body = null) {
    const res = await fetch(path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  async function init() {
    try {
      const data = await api("/api/state");
      state = data;
      liveMode = true;
      $("modePill").textContent = "本地持久化";
      $("modePill").classList.add("live");
    } catch {
      liveMode = false;
      $("modePill").textContent = "离线示例";
      const saved = localStorage.getItem(FALLBACK_KEY);
      state = saved ? JSON.parse(saved) : normalizeSeed();
    }
    render();
  }

  function setView(v) {
    activeView = v;
    document.querySelectorAll("nav.seg button").forEach(b => b.classList.toggle("on", b.dataset.view === v));
    $("viewPool").hidden = v !== "pool";
    $("viewQueue").hidden = v !== "queue";
    $("viewChannels").hidden = v !== "channels";
    render();
  }

  function enabledChannels() {
    return (state.channels || []).filter(c => c.enabled !== false);
  }

  function matchChannel(item, chName) {
    if (chName === "all") return true;
    if (item.channel === chName) return true;
    const ch = (state.channels || []).find(c => c.name === chName);
    if (!ch || !(ch.keywords || []).length) return false;
    const hay = [item.title, item.summary, ...(item.facts || [])].join(" ").toLowerCase();
    return ch.keywords.some(k => k && hay.includes(String(k).toLowerCase()));
  }

  function renderChannelChips() {
    const en = enabledChannels();
    const list = [{ name: "all", label: "全部频道" }, ...en.map(c => ({ name: c.name, label: c.name }))];
    $("channelChips").innerHTML = list.map(c =>
      `<button class="chip ${selectedChannel === c.name ? "on" : ""}" data-ch="${esc(c.name)}">${esc(c.label)}</button>`
    ).join("");
    $("channelChips").querySelectorAll("[data-ch]").forEach(btn => {
      btn.onclick = () => { selectedChannel = btn.dataset.ch; renderPool(); };
    });
  }

  function statusBadge(st) {
    const cls = st === "queue" ? "b-mid" : st === "generating" ? "b-gen" : st === "done" ? "b-ok" : "";
    return `<span class="badge ${cls}">${esc(STATUS_LABEL[st] || st)}</span>`;
  }

  function cardHtml(it, inQueue = false) {
    const hCls = (it.heat || 0) >= 90 ? "b-hot" : (it.heat || 0) >= 80 ? "b-mid" : "";
    const facts = (it.facts || []).slice(0, 3).map(f => `<li>${esc(f)}</li>`).join("");
    const pend = (it.pending || []).length ? `<div class="item-pending">待核：${esc(it.pending.join("；"))}</div>` : "";
    const src = it.source_url
      ? `<a href="${esc(it.source_url)}" target="_blank" rel="noopener">${esc(it.source || "信源")} ↗</a>`
      : `<span class="spacer-l hint">${esc(it.source || "未填信源")}</span>`;
    const cls = it.status === "queue" ? "is-queue" : it.status === "done" ? "is-done" : it.status === "ignored" ? "is-ignored" : "";
    const toggleBtn = it.status === "queue"
      ? `<button class="btn-plain" data-st="new" data-id="${esc(it.id)}">移出预备题</button>`
      : `<button class="btn-warn" data-st="queue" data-id="${esc(it.id)}">加入预备题</button>`;
    const ignoreBtn = it.status === "ignored"
      ? `<button class="btn-plain" data-st="new" data-id="${esc(it.id)}">恢复</button>`
      : `<button class="btn-plain" data-st="ignored" data-id="${esc(it.id)}">忽略</button>`;
    return `<article class="item-card ${cls}">
      <div class="item-meta">
        ${statusBadge(it.status)}
        <span class="badge">${esc(it.channel || "综合")}</span>
        ${it.published_at ? `<span>${esc(it.published_at)}</span>` : ""}
        <span class="heat-num ${hCls ? "" : "hint"}">${it.heat != null ? "热度 " + it.heat : "热度待核"}</span>
      </div>
      <h3 class="item-title">${esc(it.title)}</h3>
      ${it.summary ? `<p class="item-summary">${esc(it.summary)}</p>` : ""}
      ${it.hook ? `<div class="item-hook">${esc(it.hook)}</div>` : ""}
      ${facts ? `<ul class="item-facts">${facts}</ul>` : ""}
      ${pend}
      <div class="item-actions">
        ${src}
        ${toggleBtn}
        ${inQueue ? `<button class="btn-plain" data-st="done" data-id="${esc(it.id)}">标已成稿</button>` : ignoreBtn}
        <button class="btn-accent" data-dispatch="${esc(it.id)}">生成派单</button>
      </div>
    </article>`;
  }

  function bindCardActions(root) {
    root.querySelectorAll("[data-st]").forEach(btn => {
      btn.onclick = () => updateStatus(btn.dataset.id, btn.dataset.st);
    });
    root.querySelectorAll("[data-dispatch]").forEach(btn => {
      btn.onclick = () => openDispatch(btn.dataset.dispatch);
    });
  }

  function renderPool() {
    renderChannelChips();
    const q = $("searchInput").value.trim().toLowerCase();
    const stF = $("statusFilter").value;
    const sort = $("sortSelect").value;
    let list = (state.items || []).filter(it => {
      if (!matchChannel(it, selectedChannel)) return false;
      if (stF === "active" && it.status === "ignored") return false;
      if (stF !== "all" && stF !== "active" && it.status !== stF) return false;
      if (q && ![it.title, it.summary, it.hook, it.source, ...(it.facts || [])].join(" ").toLowerCase().includes(q)) return false;
      return true;
    });
    list = [...list];
    if (sort === "heat") list.sort((a, b) => (b.heat ?? -1) - (a.heat ?? -1));
    else list.sort((a, b) => String(b.published_at || "").localeCompare(String(a.published_at || "")));
    $("poolMeta").textContent = `当前显示 ${list.length} / ${(state.items || []).length} 条热点`;
    $("poolList").innerHTML = list.length ? list.map(it => cardHtml(it, false)).join("") : `<div class="empty">当前筛选条件下暂无热点，可切换频道、清空搜索或点击右上角「新增热点 / 导入 JSON」。</div>`;
    bindCardActions($("poolList"));
  }

  function renderQueue() {
    const list = (state.items || []).filter(it => it.status === "queue" || it.status === "generating");
    $("queueCount").textContent = list.length;
    $("queueMeta").textContent = `预备题与生成中共 ${list.length} 条`;
    $("queueList").innerHTML = list.length ? list.map(it => cardHtml(it, true)).join("") : `<div class="empty">还没有预备题。去「热点池」把值得写的热点点「加入预备题」即可。</div>`;
    bindCardActions($("queueList"));
  }

  function renderChannels() {
    const chs = state.channels || [];
    $("channelTable").innerHTML = chs.length ? chs.map(c => `
      <div class="ch-row ${c.enabled === false ? "off" : ""}">
        <span class="ch-name">${esc(c.name)}</span>
        <span class="ch-kws">关键词：${esc((c.keywords || []).join("、") || "仅匹配频道名")}</span>
        <button class="btn-plain" data-ch-toggle="${esc(c.id)}">${c.enabled === false ? "启用" : "停用"}</button>
        <button class="btn-plain" data-ch-del="${esc(c.id)}">删除</button>
      </div>
    `).join("") : `<div class="empty">暂未配置监控频道，请在上方添加。</div>`;
    $("channelTable").querySelectorAll("[data-ch-toggle]").forEach(btn => {
      btn.onclick = () => toggleChannel(btn.dataset.chToggle);
    });
    $("channelTable").querySelectorAll("[data-ch-del]").forEach(btn => {
      btn.onclick = () => deleteChannel(btn.dataset.chDel);
    });
    const addSel = $("addChannel");
    addSel.innerHTML = chs.map(c => `<option value="${esc(c.name)}">${esc(c.name)}</option>`).join("") || `<option value="综合">综合</option>`;
  }

  function render() {
    $("queueCount").textContent = (state.items || []).filter(it => it.status === "queue" || it.status === "generating").length;
    renderChannels();
    if (activeView === "pool") renderPool();
    else if (activeView === "queue") renderQueue();
  }

  async function syncSave(action, payload) {
    if (liveMode) {
      state = await api(action, "POST", payload);
    } else {
      saveLocal();
    }
    render();
  }

  async function updateStatus(id, status) {
    const it = state.items.find(x => x.id === id);
    if (!it) return;
    it.status = status;
    await syncSave("/api/items/status", { id, status });
    toast(`已更新为：${STATUS_LABEL[status] || status}`);
  }

  async function toggleChannel(id) {
    const c = state.channels.find(x => x.id === id);
    if (!c) return;
    c.enabled = c.enabled === false;
    await syncSave("/api/channels/save", { channels: state.channels });
    toast(c.enabled ? "已启用频道" : "已停用频道");
  }

  async function deleteChannel(id) {
    state.channels = state.channels.filter(x => x.id !== id);
    if (selectedChannel !== "all" && !state.channels.some(c => c.name === selectedChannel)) selectedChannel = "all";
    await syncSave("/api/channels/save", { channels: state.channels });
    toast("已删除频道");
  }

  function buildPrompt(it) {
    const kinds = [];
    if ($("chkArticle").checked) kinds.push("公众号母盘（完整论证与证据）");
    if ($("chkLong").checked) kinds.push("长视频口播（950–1150字，8–12条旁证带出处）");
    if ($("chkShort").checked) kinds.push("短视频口播（380–440字，4–5条旁证，首句禁重复标题）");
    const facts = (it.facts || []).map(x => `- ${x}`).join("\n") || "- （待补已核事实）";
    const pend = (it.pending || []).map(x => `- ${x}`).join("\n") || "- 无";
    return [
      `请按自媒体改写 Skill（先母盘、再压缩派生）处理以下选题：`,
      `【编号】${it.id}｜【频道】${it.channel || "综合"}｜【执行方式】${$("dEngine").value}`,
      `【标题】${it.title}`,
      it.hook ? `【开场钩子参考】${it.hook}` : "",
      `【体裁】${kinds.length ? kinds.join(" + ") : "请先勾选至少一种体裁"}`,
      `【已核实事实】\n${facts}`,
      `【待核边界（照写“待核”）】\n${pend}`,
      `【要求】说话完整少碎片、每句有明确主语、因果顺滑、禁AI套话与假老练过渡词、禁对比腔与说明书清单腔、正文无反引号。`,
    ].filter(Boolean).join("\n\n");
  }

  function openDispatch(id) {
    activeItem = state.items.find(x => x.id === id);
    if (!activeItem) return;
    $("dTitle").textContent = `派单 · ${activeItem.id}`;
    $("dPrompt").value = buildPrompt(activeItem);
    $("dispatchDlg").showModal();
  }

  function downloadJson(name, obj) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 2)], { type: "application/json;charset=utf-8" }));
    a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  }

  // 事件绑定
  document.querySelectorAll("nav.seg button").forEach(b => b.onclick = () => setView(b.dataset.view));
  document.querySelectorAll("[data-close]").forEach(b => b.onclick = () => $(b.dataset.close).close());
  $("btnHelp").onclick = () => $("helpDlg").showModal();
  $("btnAddItem").onclick = () => { renderChannels(); $("addDlg").showModal(); };
  $("searchInput").oninput = renderPool;
  $("statusFilter").onchange = renderPool;
  $("sortSelect").onchange = renderPool;
  ["chkArticle", "chkLong", "chkShort", "dEngine"].forEach(id => {
    $(id).addEventListener("change", () => { if (activeItem) $("dPrompt").value = buildPrompt(activeItem); });
  });

  $("channelForm").onsubmit = async e => {
    e.preventDefault();
    const name = $("chName").value.trim();
    if (!name) return;
    if (state.channels.some(c => c.name === name)) return toast("该频道已存在");
    const keywords = $("chKeywords").value.split(/[,，、]/).map(s => s.trim()).filter(Boolean);
    state.channels.push({ id: "ch_" + Date.now(), name, keywords, enabled: true });
    $("chName").value = ""; $("chKeywords").value = "";
    await syncSave("/api/channels/save", { channels: state.channels });
    toast("已添加监控频道");
  };

  $("addForm").onsubmit = async e => {
    e.preventDefault();
    const heatRaw = $("addHeat").value.trim();
    const item = {
      id: "H-" + String(Date.now()).slice(-4),
      title: $("addTitle").value.trim(),
      channel: $("addChannel").value || "综合",
      heat: heatRaw === "" ? null : Number(heatRaw),
      summary: $("addSummary").value.trim(),
      hook: $("addHook").value.trim(),
      source: $("addSource").value.trim(),
      source_url: $("addUrl").value.trim(),
      published_at: new Date().toISOString().slice(0, 16).replace("T", " "),
      facts: $("addFacts").value.split("\n").map(s => s.trim()).filter(Boolean),
      pending: $("addPending").value.split("\n").map(s => s.trim()).filter(Boolean),
      status: "new",
    };
    state.items.unshift(item);
    await syncSave("/api/items/add", { item });
    $("addForm").reset();
    $("addDlg").close();
    toast("已添加到热点池");
  };

  $("btnImport").onclick = () => $("fileImport").click();
  $("fileImport").onchange = async e => {
    const f = e.target.files?.[0];
    if (!f) return;
    try {
      const parsed = JSON.parse(await f.text());
      const incoming = Array.isArray(parsed) ? parsed : (parsed.items || []);
      const exist = new Set(state.items.map(x => x.id));
      const added = [];
      for (const raw of incoming) {
        if (!raw || !raw.title) continue;
        const id = raw.id && !exist.has(raw.id) ? raw.id : ("IMP-" + Math.random().toString(36).slice(2, 6).toUpperCase());
        exist.add(id);
        added.push({
          id,
          title: raw.title,
          channel: raw.channel || raw.category || "综合",
          heat: raw.heat ?? null,
          summary: raw.summary || "",
          hook: raw.hook || "",
          source: raw.source || "",
          source_url: raw.source_url || "",
          published_at: raw.published_at || "",
          facts: Array.isArray(raw.facts) ? raw.facts : [],
          pending: Array.isArray(raw.pending) ? raw.pending : [],
          status: raw.status && STATUS_LABEL[raw.status] ? raw.status : "new",
        });
      }
      state.items = [...added, ...state.items];
      await syncSave("/api/items/import", { items: added });
      toast(`已导入 ${added.length} 条热点`);
    } catch {
      toast("导入失败：请确认 JSON 格式有效");
    } finally {
      e.target.value = "";
    }
  };

  $("btnCopyDispatch").onclick = async () => {
    try { await navigator.clipboard.writeText($("dPrompt").value); }
    catch { $("dPrompt").select(); document.execCommand("copy"); }
    toast("已复制派单提示词");
  };

  $("btnSaveDispatch").onclick = async () => {
    if (!activeItem) return;
    const rec = {
      ts: new Date().toISOString(),
      item_id: activeItem.id,
      title: activeItem.title,
      engine: $("dEngine").value,
      kinds: { article: $("chkArticle").checked, long: $("chkLong").checked, short: $("chkShort").checked },
      prompt: $("dPrompt").value,
    };
    activeItem.status = "generating";
    state.dispatches = state.dispatches || [];
    state.dispatches.push(rec);
    await syncSave("/api/dispatch", rec);
    $("dispatchDlg").close();
    toast("已记录派单并标为生成中");
  };

  $("btnExportQueue").onclick = () => {
    const list = (state.items || []).filter(it => it.status === "queue" || it.status === "generating");
    if (!list.length) return toast("预备题为空");
    downloadJson("radar_queue.json", { exported_at: new Date().toISOString(), items: list });
    toast(`已导出 ${list.length} 条预备题`);
  };

  init();
})();
