#!/usr/bin/env python3
"""build_hot_radar.py — 固定模板 + 数据分离的极简热点监控台生成器

用法：
  python build_hot_radar.py --data radar.json --out output/hot_radar.html
  python build_hot_radar.py --data radar.json --no-author --out examples/sample_radar/demo_hot_radar.html
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SHELL_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title><!-- TITLE --></title>
<style>
  :root {
    --bg:#f6f4ef; --card:#fffdf9; --ink:#1f2429; --muted:#66707a; --line:#e4dfd4;
    --accent:#b45309; --accent-bg:#fef3c7; --hot:#dc2626; --hot-bg:#fee2e2;
    --ok:#15803d; --ok-bg:#dcfce7; --top:#1f2429;
  }
  * { box-sizing:border-box; }
  html,body { margin:0; height:100%; background:var(--bg); color:var(--ink);
    font:14px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif; }
  .topbar { position:sticky; top:0; z-index:40; background:var(--top); color:#fff;
    padding:8px 16px; border-bottom:1px solid #30373f; }
  .top-inner { max-width:1380px; margin:0 auto; display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
  .brand { font-weight:700; font-size:15px; white-space:nowrap; margin-right:4px; }
  .dot { width:7px; height:7px; border-radius:999px; background:#f59e0b; display:inline-block; margin-right:6px; vertical-align:1px; }
  .meta { font-size:12px; color:#cbd5e1; white-space:nowrap; }
  .controls { display:flex; align-items:center; gap:6px; flex-wrap:wrap; margin-left:auto; }
  .ctrl, select, .search {
    height:30px; padding:0 10px; border-radius:8px; border:1px solid #424b55;
    background:#2a3138; color:#f1f5f9; font-size:12.5px; cursor:pointer;
  }
  .ctrl.on { background:#f59e0b; border-color:#f59e0b; color:#1f2429; font-weight:700; }
  .ctrl.primary { background:#d97706; border-color:#d97706; color:#fff; font-weight:700; }
  .search { width:160px; cursor:text; outline:none; }
  .search::placeholder { color:#94a3b8; }
  .wrap { max-width:1380px; margin:0 auto; padding:12px 16px 32px; }
  .cat-bar { display:flex; align-items:center; gap:6px; flex-wrap:wrap; margin-bottom:10px; }
  .chip {
    border:1px solid var(--line); background:var(--card); color:#334155;
    border-radius:999px; padding:4px 12px; font-size:12.5px; cursor:pointer;
  }
  .chip.on { background:var(--ink); border-color:var(--ink); color:#fff; font-weight:600; }
  .watch-hint { margin-left:auto; font-size:12px; color:var(--muted); }
  .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(390px,1fr)); gap:12px; }
  .card {
    background:var(--card); border:1px solid var(--line); border-radius:14px;
    padding:14px 16px; display:flex; flex-direction:column; gap:8px;
    box-shadow:0 2px 8px rgba(31,36,41,.04); transition:border-color .15s, box-shadow .15s;
  }
  .card:hover { border-color:#d6c8ad; box-shadow:0 6px 20px rgba(31,36,41,.07); }
  .card.selected { border-color:#d97706; background:#fffaf0; }
  .card-top { display:flex; align-items:center; gap:6px; font-size:12px; color:var(--muted); }
  .badge { padding:1px 7px; border-radius:999px; font-weight:700; font-size:11px; }
  .b-hot { background:var(--hot-bg); color:var(--hot); }
  .b-mid { background:var(--accent-bg); color:var(--accent); }
  .b-ok { background:var(--ok-bg); color:var(--ok); }
  .heat { font-weight:700; color:#b91c1c; margin-left:auto; }
  .card h2 { margin:0; font-size:16px; line-height:1.42; color:var(--ink); }
  .summary { margin:0; color:#3b444e; font-size:13.5px; }
  .hook { background:#faf6ec; border-left:3px solid #d97706; padding:6px 10px;
    border-radius:0 8px 8px 0; font-size:13px; color:#5c3d0c; }
  .facts { font-size:12px; color:#475569; margin:0; padding-left:16px; }
  .facts li { margin:2px 0; }
  .pending { font-size:12px; color:#9a3412; }
  .card-ftr { margin-top:auto; padding-top:8px; border-top:1px dashed var(--line);
    display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
  .src-link { font-size:12px; color:#475569; text-decoration:none; }
  .src-link:hover { text-decoration:underline; }
  .btn-go {
    margin-left:auto; border:none; border-radius:8px; padding:6px 12px;
    background:#1f2429; color:#fff; font-size:12.5px; font-weight:600; cursor:pointer;
  }
  .btn-go:hover { background:#b45309; }
  .btn-star { border:1px solid var(--line); background:#fff; border-radius:8px; padding:5px 9px; font-size:12px; cursor:pointer; color:#475569; }
  .btn-star.on { background:#fef3c7; border-color:#f59e0b; color:#92400e; font-weight:700; }
  dialog {
    width:min(680px,92vw); max-height:86vh; border:1px solid #dfd7c5; border-radius:16px;
    padding:0; background:var(--card); color:var(--ink); box-shadow:0 24px 70px rgba(24,30,38,.22);
  }
  dialog::backdrop { background:rgba(24,30,38,.28); backdrop-filter:blur(2px); }
  .dlg-hdr { display:flex; align-items:center; justify-content:space-between; padding:12px 18px;
    border-bottom:1px solid var(--line); background:#fffaf2; }
  .dlg-body { padding:14px 18px; display:flex; flex-direction:column; gap:10px; overflow:auto; max-height:66vh; }
  .dlg-ftr { display:flex; justify-content:flex-end; gap:8px; padding:10px 18px; border-top:1px solid var(--line); }
  .opt-row { display:flex; align-items:center; gap:10px; flex-wrap:wrap; font-size:13px; }
  textarea.prompt-box { width:100%; min-height:210px; border:1px solid #cbd5e1; border-radius:10px;
    padding:10px; font:12.5px/1.55 ui-monospace,SFMono-Regular,Consolas,monospace; background:#fafaf7; color:#1e293b; }
  .btn-plain { padding:6px 12px; border:1px solid var(--line); border-radius:8px; background:#fff; cursor:pointer; font-size:13px; }
  .btn-accent { padding:6px 14px; border:none; border-radius:8px; background:#d97706; color:#fff; font-weight:700; cursor:pointer; font-size:13px; }
  .toast { position:fixed; left:50%; bottom:22px; transform:translateX(-50%); background:#1f2429;
    color:#fff; padding:7px 14px; border-radius:999px; font-size:12.5px; opacity:0; transition:opacity .2s; pointer-events:none; z-index:99; }
  .toast.show { opacity:1; }
  footer { max-width:1380px; margin:0 auto; padding:0 16px 24px; font-size:11.5px; color:#86909c; }
  @media (max-width:640px) { .grid { grid-template-columns:1fr; } .watch-hint { width:100%; margin-left:0; } }
</style>
</head>
<body data-data-src="<!-- DATA_SRC -->">
<header class="topbar">
  <div class="top-inner">
    <div class="brand"><span class="dot"></span><span id="titleText">热点监控台</span></div>
    <span class="meta" id="updatedMeta"></span>
    <div class="controls">
      <input class="search" id="searchInput" type="search" placeholder="筛选标题/事实…">
      <select id="sortSelect" aria-label="排序">
        <option value="heat">热度优先</option>
        <option value="time">最新优先</option>
        <option value="star">已收藏优先</option>
      </select>
      <select id="engineSelect" aria-label="默认生成方式">
        <option value="当前会话">生成：当前会话</option>
        <option value="ZCode · 便宜优先">生成：ZCode · 便宜优先</option>
        <option value="Gemini">生成：Gemini</option>
        <option value="Claude Code">生成：Claude Code</option>
        <option value="WorkBuddy">生成：WorkBuddy</option>
        <option value="多 Agent 并发盲测">生成：多 Agent 并发盲测</option>
      </select>
      <button class="ctrl" id="btnExportSel">导出已选</button>
      <button class="ctrl" id="btnHelp" aria-label="说明">?</button>
    </div>
  </div>
</header>
<main class="wrap">
  <div class="cat-bar" id="catBar"></div>
  <div class="grid" id="grid"></div>
</main>
<!-- FOOTER -->
<div class="toast" id="toast"></div>

<dialog id="genDlg">
  <div class="dlg-hdr">
    <strong id="dlgTitle">选定热点 · 生成派单</strong>
    <button class="btn-plain" id="dlgClose">关闭</button>
  </div>
  <div class="dlg-body">
    <div class="opt-row">
      <b>体裁：</b>
      <label><input type="checkbox" id="chkArticle" checked> 公众号母盘</label>
      <label><input type="checkbox" id="chkLong" checked> 长视频口播</label>
      <label><input type="checkbox" id="chkShort" checked> 短视频口播</label>
    </div>
    <div class="opt-row">
      <b>执行方式：</b>
      <select id="dlgEngine" style="background:#fff;color:#1f2429;border-color:#cbd5e1;">
        <option value="当前会话">当前会话（默认）</option>
        <option value="ZCode · 便宜优先">ZCode · 便宜优先</option>
        <option value="Gemini">Gemini</option>
        <option value="Claude Code">Claude Code</option>
        <option value="WorkBuddy">WorkBuddy</option>
        <option value="多 Agent 并发盲测">多 Agent 并发盲测</option>
      </select>
      <span style="font-size:12px;color:#64748b;">建议顺序：先母盘 → 再压缩派生视频</span>
    </div>
    <textarea class="prompt-box" id="promptBox" readonly></textarea>
  </div>
  <div class="dlg-ftr">
    <button class="btn-plain" id="btnDownloadOne">下载本条 JSON</button>
    <button class="btn-accent" id="btnCopyPrompt">复制派单提示词</button>
  </div>
</dialog>

<dialog id="helpDlg">
  <div class="dlg-hdr"><strong>使用说明</strong><button class="btn-plain" id="helpClose">关闭</button></div>
  <div class="dlg-body" style="font-size:13.5px;line-height:1.7;">
    <div>1. <b>固定模板 + 数据分离</b>：每次更新热点只替换同目录 <code>*_data.js</code>，星标与已选记录自动保留在浏览器本地。</div>
    <div>2. <b>选点即生成</b>：点任意卡片「选定生成」，勾选体裁与引擎（默认当前会话），复制派单提示词发回 Agent 即可启动三稿生成。</div>
    <div>3. <b>事实红线</b>：派单会自动带上已核实事实与待核项，未知不填 0、待核照写待核。</div>
  </div>
</dialog>

<script src="<!-- DATA_SRC -->"></script>
<script>
(() => {
  const DATA = window.RADAR_DATA || { title:"热点监控台", updated_at:"", watchlist:[], items:[] };
  const STORE_KEY = "hot-radar-state-v1:" + (DATA.title || "default");
  const state = JSON.parse(localStorage.getItem(STORE_KEY) || '{"stars":[],"picked":[],"cat":"全部"}');
  const save = () => localStorage.setItem(STORE_KEY, JSON.stringify(state));
  const $ = id => document.getElementById(id);
  const esc = s => String(s || "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  let activeItem = null;
  let toastTimer = null;
  const toast = msg => {
    const el = $("toast"); el.textContent = msg; el.classList.add("show");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove("show"), 1800);
  };

  $("titleText").textContent = DATA.title || "热点监控台";
  $("updatedMeta").textContent = DATA.updated_at ? `更新 ${DATA.updated_at} · 共 ${(DATA.items||[]).length} 条` : `共 ${(DATA.items||[]).length} 条`;

  function cats() {
    const set = new Set(["全部"]);
    for (const it of (DATA.items || [])) if (it.category) set.add(it.category);
    return [...set];
  }

  function renderCats() {
    const wl = (DATA.watchlist || []).slice(0, 6).join(" · ");
    $("catBar").innerHTML = cats().map(c =>
      `<button class="chip ${state.cat===c?"on":""}" data-cat="${esc(c)}">${esc(c)}</button>`
    ).join("") + (wl ? `<span class="watch-hint">监控词：${esc(wl)}</span>` : "");
    $("catBar").querySelectorAll("[data-cat]").forEach(btn => {
      btn.onclick = () => { state.cat = btn.dataset.cat; save(); render(); };
    });
  }

  function filteredItems() {
    const q = $("searchInput").value.trim().toLowerCase();
    const sort = $("sortSelect").value;
    let list = (DATA.items || []).filter(it => state.cat === "全部" || it.category === state.cat);
    if (q) list = list.filter(it => [it.title, it.summary, it.hook, ...(it.facts||[])].join(" ").toLowerCase().includes(q));
    list = [...list];
    if (sort === "heat") list.sort((a,b) => (b.heat||0) - (a.heat||0));
    else if (sort === "time") list.sort((a,b) => String(b.published_at||"").localeCompare(String(a.published_at||"")));
    else if (sort === "star") list.sort((a,b) => (state.stars.includes(b.id)?1:0) - (state.stars.includes(a.id)?1:0));
    return list;
  }

  function render() {
    renderCats();
    const list = filteredItems();
    if (!list.length) {
      $("grid").innerHTML = `<div style="grid-column:1/-1;text-align:center;padding:48px 0;color:#64748b;">暂无匹配热点</div>`;
      return;
    }
    $("grid").innerHTML = list.map(it => {
      const isStar = state.stars.includes(it.id);
      const isPicked = state.picked.includes(it.id);
      const bCls = (it.heat||0) >= 90 ? "b-hot" : (it.heat||0) >= 80 ? "b-mid" : "b-ok";
      const facts = (it.facts||[]).slice(0,3).map(f => `<li>${esc(f)}</li>`).join("");
      const pend = (it.pending||[]).length ? `<div class="pending">待核：${esc(it.pending.join("；"))}</div>` : "";
      const src = it.source_url ? `<a class="src-link" href="${esc(it.source_url)}" target="_blank" rel="noopener">${esc(it.source||"信源")} ↗</a>` : `<span class="src-link">${esc(it.source||"待补信源")}</span>`;
      return `<article class="card ${isPicked?"selected":""}" data-id="${esc(it.id)}">
        <div class="card-top">
          <span class="badge ${bCls}">${esc(it.heat_label||"热点")}</span>
          <span>${esc(it.category||"综合")}</span>
          <span>· ${esc(it.published_at||"")}</span>
          <span class="heat">${it.heat != null ? "热度 " + it.heat : "热度待核"}</span>
        </div>
        <h2>${esc(it.title)}</h2>
        <p class="summary">${esc(it.summary||"")}</p>
        ${it.hook ? `<div class="hook">${esc(it.hook)}</div>` : ""}
        ${facts ? `<ul class="facts">${facts}</ul>` : ""}
        ${pend}
        <div class="card-ftr">
          ${src}
          <button class="btn-star ${isStar?"on":""}" data-star="${esc(it.id)}">${isStar?"★ 已藏":"☆ 收藏"}</button>
          <button class="btn-go" data-go="${esc(it.id)}">${isPicked?"再次生成":"选定生成"}</button>
        </div>
      </article>`;
    }).join("");
    $("grid").querySelectorAll("[data-star]").forEach(b => b.onclick = () => {
      const id = b.dataset.star;
      state.stars = state.stars.includes(id) ? state.stars.filter(x => x !== id) : [...state.stars, id];
      save(); render();
    });
    $("grid").querySelectorAll("[data-go]").forEach(b => b.onclick = () => openGen(b.dataset.go));
  }

  function buildPrompt(it) {
    const kinds = [];
    if ($("chkArticle").checked) kinds.push("公众号母盘（完整论证与证据）");
    if ($("chkLong").checked) kinds.push("长视频口播（950–1150字，8–12条旁证带出处）");
    if ($("chkShort").checked) kinds.push("短视频口播（380–440字，4–5条旁证，首句禁重复标题）");
    const eng = $("dlgEngine").value;
    const facts = (it.facts||[]).map(x => `- ${x}`).join("\n") || "- （待补充已核事实）";
    const pend = (it.pending||[]).map(x => `- ${x}`).join("\n") || "- 无";
    return [
      `请按自媒体改写 Skill（先母盘、再压缩派生）处理以下已选热点：`,
      `【热点编号】${it.id}｜【分类】${it.category || "综合"}｜【执行方式】${eng}`,
      `【热点标题】${it.title}`,
      `【开场钩子参考】${it.hook || ""}`,
      `【需要产出】${kinds.length ? kinds.join(" + ") : "请先勾选至少一种体裁"}`,
      `【已核实事实（禁止增删编造）】\n${facts}`,
      `【待核边界（照写“待核”，严禁写死）】\n${pend}`,
      `【写作要求】说话完整少碎片、每句有明确主语、因果承接顺滑、禁AI套话与假老练过渡词、禁对比腔（不是…而是…）、禁说明书步骤清单腔、正文无反引号。`,
      `完成后如有多个版本，请写入数据文件并接入改写对比工作台供审阅。`
    ].join("\n\n");
  }

  function openGen(id) {
    activeItem = (DATA.items||[]).find(x => x.id === id);
    if (!activeItem) return;
    $("dlgEngine").value = $("engineSelect").value;
    $("dlgTitle").textContent = `选定热点 ${activeItem.id} · 生成派单`;
    $("promptBox").value = buildPrompt(activeItem);
    $("genDlg").showModal();
  }

  function downloadJson(name, obj) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 2)], { type:"application/json;charset=utf-8" }));
    a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  }

  ["chkArticle","chkLong","chkShort","dlgEngine"].forEach(id => {
    $(id).addEventListener("change", () => { if (activeItem) $("promptBox").value = buildPrompt(activeItem); });
  });
  $("btnCopyPrompt").onclick = async () => {
    if (!activeItem) return;
    try { await navigator.clipboard.writeText($("promptBox").value); }
    catch { $("promptBox").select(); document.execCommand("copy"); }
    if (!state.picked.includes(activeItem.id)) { state.picked.push(activeItem.id); save(); render(); }
    toast("已复制派单提示词，发回 Agent 即可生成");
  };
  $("btnDownloadOne").onclick = () => {
    if (!activeItem) return;
    downloadJson(`selected_${activeItem.id}.json`, {
      selected_at: new Date().toISOString(),
      engine: $("dlgEngine").value,
      kinds: { article:$("chkArticle").checked, long:$("chkLong").checked, short:$("chkShort").checked },
      item: activeItem
    });
    toast("已下载选中热点 JSON");
  };
  $("btnExportSel").onclick = () => {
    const list = (DATA.items||[]).filter(x => state.stars.includes(x.id) || state.picked.includes(x.id));
    if (!list.length) return toast("还没有收藏或选定的热点");
    downloadJson("selected_hot_topics.json", { exported_at: new Date().toISOString(), engine:$("engineSelect").value, items: list });
    toast(`已导出 ${list.length} 条热点`);
  };
  $("dlgClose").onclick = () => $("genDlg").close();
  $("btnHelp").onclick = () => $("helpDlg").showModal();
  $("helpClose").onclick = () => $("helpDlg").close();
  $("searchInput").oninput = render;
  $("sortSelect").onchange = render;
  render();
})();
</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="生成固定模板 + 数据分离的极简热点监控台 HTML")
    ap.add_argument("--data", required=True, help="热点数据 JSON 路径")
    ap.add_argument("--out", required=True, help="输出 HTML 路径")
    ap.add_argument("--data-name", default="", help="可选：自定义同目录数据 JS 文件名")
    ap.add_argument("--no-author", action="store_true", help="生成零个人署名的纯净示例演示页")
    args = ap.parse_args()

    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    data_name = args.data_name or f"{out_p.stem}_data.js"
    data_p = out_p.parent / data_name

    payload = json.dumps(data, ensure_ascii=False, indent=2)
    data_p.write_text(f"window.RADAR_DATA = {payload};\n", encoding="utf-8")

    title = str(data.get("title") or "热点监控台")
    footer_html = (
        "<footer>hot-topic-radar v1.0 · 纯净示例演示页（替换同目录 *_data.js 即可更新热点）</footer>"
        if args.no_author
        else '<footer>lawyerh-hot-topic-radar v1.0 · 黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918） · 自定义 MIT（排除 Anthropic 与 Claude）</footer>'
    )
    html = (
        SHELL_HTML
        .replace("<!-- TITLE -->", title)
        .replace("<!-- DATA_SRC -->", data_name)
        .replace("<!-- FOOTER -->", footer_html)
    )
    out_p.write_text(html, encoding="utf-8")
    print(f"BUILT RADAR: {out_p} ({out_p.stat().st_size:,} bytes) + {data_p.name} ({data_p.stat().st_size:,} bytes, {len(data.get('items', []))} items)")


if __name__ == "__main__":
    main()
