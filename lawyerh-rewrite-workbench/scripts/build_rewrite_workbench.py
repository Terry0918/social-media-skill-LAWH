"""一键生成 Excel 式「冻结首列 + 横向拖拽滚动 + 逐段对齐 + 差异高亮 + 评论沉淀」改写对比工作台。

作者：黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）
仓库：https://github.com/Terry0918/social-media-skill-LAWH
协议：基于 MIT 修改的自定义协议（排除 Anthropic 与 Claude）
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path


def parse_label_path(spec: str) -> tuple[str, Path]:
    if ":" not in spec:
        p = Path(spec)
        return p.stem, p
    idx = spec.find(":")
    # 兼容 Windows 盘符如 C:\... 无标签传入
    if idx == 1 and len(spec) > 2 and spec[2] in ("\\", "/"):
        p = Path(spec)
        return p.stem, p
    return spec[:idx].strip(), Path(spec[idx + 1 :].strip())


def split_blocks(md_text: str) -> dict:
    raw = md_text.replace("\r\n", "\n").strip()
    lines = raw.splitlines()
    title = ""
    if lines and lines[0].lstrip().startswith("#"):
        title = lines[0].lstrip("# ").strip()
        body = "\n".join(lines[1:]).strip()
    else:
        body = raw
    words = len(re.findall(r"[\u4e00-\u9fff]", body)) + len(
        re.findall(r"[A-Za-z0-9]+(?:[._\-/][A-Za-z0-9]+)*", body)
    )
    paras = []
    for chunk in re.split(r"\n\s*\n", body):
        t = chunk.strip()
        if not t:
            continue
        kind = "h2" if t.startswith("## ") else ("h3" if t.startswith("### ") else "p")
        if kind == "h2":
            t = t[3:].strip()
        elif kind == "h3":
            t = t[4:].strip()
        paras.append({"kind": kind, "text": t})
    return {"title": title, "words": words, "paras": paras}


def align_paragraphs(base_paras: list[dict], var_paras: list[dict]) -> list[dict]:
    """基于相似度将改写稿段落对齐到原稿行，未匹配段落保留为独立行。"""
    n = len(base_paras)
    matched_idx: dict[int, list[dict]] = {i: [] for i in range(n)}
    extras: list[dict] = []

    if n == 0:
        return [{"kind": p["kind"], "text": p["text"], "status": "added", "sim": 0.0} for p in var_paras]

    # 先按顺序做全局 SequenceMatcher/相似度贪心对齐
    cursor = 0
    for vp in var_paras:
        vt = vp["text"]
        best_i = -1
        best_r = 0.0
        # 优先在当前窗口内找，再放宽全量找
        search_order = list(range(cursor, n)) + list(range(0, cursor))
        for i in search_order:
            bt = base_paras[i]["text"]
            if vt == bt:
                best_i, best_r = i, 1.0
                break
            r = difflib.SequenceMatcher(None, bt, vt).ratio()
            # 对顺序靠前的段落略给位置偏置，防止短标题错配
            pos_bonus = 0.03 if abs(i - cursor) <= 2 else 0.0
            if r + pos_bonus > best_r:
                best_r = r + pos_bonus
                best_i = i
        if best_i >= 0:
            raw_r = difflib.SequenceMatcher(None, base_paras[best_i]["text"], vt).ratio()
            if raw_r >= 0.20:
                status = "same" if raw_r >= 0.94 else "mod"
                matched_idx[best_i].append({"kind": vp["kind"], "text": vt, "status": status, "sim": round(raw_r, 3)})
                if best_i >= cursor:
                    cursor = best_i
                continue
        extras.append({"kind": vp["kind"], "text": vt, "status": "added", "sim": 0.0})

    # 把未匹配的 extras 挂到最后一行，避免丢段
    aligned = []
    for i in range(n):
        items = matched_idx[i]
        if items:
            aligned.append({"items": items, "status": items[0]["status"] if len(items) == 1 else "mod"})
        else:
            aligned.append({"items": [], "status": "del"})
    return {"rows": aligned, "extras": extras}


def build_html(title: str, base_label: str, base_doc: dict, variants: list[dict], store_key: str, subtitle: str) -> str:
    payload = {
        "title": title,
        "subtitle": subtitle,
        "storeKey": store_key,
        "baseLabel": base_label,
        "base": base_doc,
        "variants": variants,
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · lawyerh 改写对比工作台</title>
<style>
  :root {{
    --bg: #f6f4ef;
    --card: #ffffff;
    --ink: #1e2328;
    --muted: #5c6670;
    --line: #dcd6ca;
    --accent: #b84a39;
    --sticky-bg: #fffdf8;
    --same-bg: #f8fafc;
    --mod-bg: #fffbeb;
    --mod-bd: #fcd34d;
    --del-bg: #fef2f2;
    --add-bg: #f0fdf4;
    --good-bg: #dcfce7;
    --good-ink: #166534;
    --tweak-bg: #fef3c7;
    --tweak-ink: #92400e;
    --drop-bg: #fee2e2;
    --drop-ink: #991b1b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.72;
  }}
  header {{
    background: #1e2328;
    color: #fff;
    padding: 14px 20px 12px;
    border-bottom: 3px solid var(--accent);
  }}
  .hdr-row {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; }}
  .brand {{ font-size: 11px; color: #f59e0b; font-weight: 700; letter-spacing: 0.08em; }}
  h1 {{ margin: 2px 0 4px; font-size: 19px; }}
  .sub {{ font-size: 12px; color: #cbd5e1; }}
  .sub a {{ color: #fde68a; text-decoration: none; border-bottom: 1px dashed #fde68a; }}
  .toolbar {{
    position: sticky;
    top: 0;
    z-index: 40;
    background: rgba(246,244,239,0.96);
    backdrop-filter: blur(6px);
    border-bottom: 1px solid var(--line);
    padding: 9px 18px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
  }}
  .btn-group {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  button.ctrl {{
    border: 1px solid var(--line);
    background: #fff;
    color: var(--ink);
    padding: 5px 11px;
    border-radius: 8px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
  }}
  button.ctrl:hover {{ border-color: #6b7280; }}
  button.ctrl.active {{ background: var(--ink); color: #fff; border-color: var(--ink); }}
  button.ctrl.primary {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  .hint {{ font-size: 12px; color: var(--muted); }}
  /* 核心：Excel 式冻结最左列 + 右侧水平拖拽滚动容器 */
  .sheet-wrap {{
    margin: 12px 14px 20px;
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 14px;
    overflow-x: auto;
    overflow-y: visible;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    cursor: grab;
  }}
  .sheet-wrap.dragging {{ cursor: grabbing; user-select: none; }}
  .sheet-wrap::-webkit-scrollbar {{ height: 12px; }}
  .sheet-wrap::-webkit-scrollbar-track {{ background: #efeae0; border-radius: 8px; }}
  .sheet-wrap::-webkit-scrollbar-thumb {{ background: #9ca3af; border-radius: 8px; border: 2px solid #efeae0; }}
  .sheet-wrap::-webkit-scrollbar-thumb:hover {{ background: #6b7280; }}
  table.compare {{
    border-collapse: separate;
    border-spacing: 0;
    width: max-content;
    min-width: 100%;
    table-layout: fixed;
  }}
  table.compare th, table.compare td {{
    vertical-align: top;
    border-right: 1px solid var(--line);
    border-bottom: 1px solid var(--line);
    padding: 12px 14px;
    font-size: 14px;
    width: 420px;
    min-width: 390px;
    max-width: 460px;
    word-break: break-word;
  }}
  table.compare thead th {{
    position: sticky;
    top: 48px;
    z-index: 25;
    background: #27303a;
    color: #fff;
    padding: 10px 14px;
    font-size: 13px;
    border-bottom: 2px solid var(--accent);
  }}
  /* 冻结最左列（Excel Freeze First Column） */
  table.compare th.sticky-col,
  table.compare td.sticky-col {{
    position: sticky;
    left: 0;
    z-index: 20;
    background: var(--sticky-bg);
    box-shadow: 4px 0 10px rgba(0,0,0,0.06);
    border-right: 2px solid var(--accent);
    width: 430px;
    min-width: 400px;
  }}
  table.compare thead th.sticky-col {{
    z-index: 35;
    background: #1e2328;
  }}
  .col-hdr {{ display: flex; align-items: center; justify-content: space-between; gap: 6px; }}
  .col-title {{ font-weight: 700; font-size: 13.5px; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .freeze-tag {{
    font-size: 10.5px; padding: 1px 6px; border-radius: 999px;
    background: var(--accent); color: #fff; font-weight: 700;
  }}
  .w-tag {{
    font-size: 11px; padding: 1px 7px; border-radius: 999px;
    background: rgba(255,255,255,0.16); color: #fde68a; font-weight: 600;
  }}
  .copy-mini {{
    border: 1px solid rgba(255,255,255,0.3); background: transparent; color: #fff;
    font-size: 11px; padding: 2px 7px; border-radius: 6px; cursor: pointer;
  }}
  .copy-mini:hover {{ background: rgba(255,255,255,0.18); }}
  .row-no {{
    display: inline-block; font-size: 10.5px; font-weight: 700; color: var(--muted);
    background: #efeae0; padding: 1px 6px; border-radius: 5px; margin-bottom: 5px;
  }}
  .p-h2 {{ font-weight: 700; font-size: 15px; color: #111827; padding-left: 8px; border-left: 3px solid var(--accent); margin: 2px 0; }}
  .p-h3 {{ font-weight: 700; font-size: 14px; color: #374151; margin: 2px 0; }}
  .p-text {{ margin: 0; white-space: pre-wrap; }}
  .status-pill {{
    display: inline-block; font-size: 10.5px; font-weight: 700;
    padding: 1px 6px; border-radius: 999px; margin-right: 5px; margin-bottom: 4px;
  }}
  .st-same {{ background: #e2e8f0; color: #334155; }}
  .st-mod {{ background: #fef3c7; color: #92400e; }}
  .st-del {{ background: #fee2e2; color: #991b1b; }}
  .st-add {{ background: #dcfce7; color: #166534; }}
  td.cell-same {{ background: #fcfcfd; }}
  td.cell-mod {{ background: #fffdf5; }}
  td.cell-del {{ background: #fff5f5; color: #991b1b; }}
  td.cell-add {{ background: #f3fdf6; }}
  .diff-ins {{ background: #bbf7d0; color: #14532d; padding: 0 2px; border-radius: 3px; }}
  .diff-del {{ background: #fecaca; color: #7f1d1d; text-decoration: line-through; padding: 0 2px; border-radius: 3px; font-size: 0.9em; }}
  .var-block + .var-block {{ margin-top: 10px; padding-top: 8px; border-top: 1px dashed #e5e7eb; }}
  .c-actions {{ display: flex; flex-wrap: wrap; gap: 4px; margin-top: 8px; align-items: center; }}
  .cbtn {{
    border: 1px solid #d1d5db; background: #fff; color: #374151;
    font-size: 11px; padding: 2px 7px; border-radius: 999px; cursor: pointer;
  }}
  .cbtn.on-good {{ background: var(--good-bg); border-color: #22c55e; color: var(--good-ink); font-weight: 700; }}
  .cbtn.on-tweak {{ background: var(--tweak-bg); border-color: #f59e0b; color: var(--tweak-ink); font-weight: 700; }}
  .cbtn.on-drop {{ background: var(--drop-bg); border-color: #ef4444; color: var(--drop-ink); font-weight: 700; }}
  .cinput {{
    width: 100%; margin-top: 5px; padding: 4px 8px; font-size: 12px;
    border: 1px solid #cbd5e1; border-radius: 7px; background: #fff;
  }}
  .col-toggles {{ display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }}
  .chip {{
    font-size: 11.5px; padding: 3px 9px; border-radius: 999px;
    border: 1px solid var(--line); background: #fff; cursor: pointer;
  }}
  .chip.on {{ background: #1e2328; color: #fff; border-color: #1e2328; }}
  .extra-sec {{
    margin: 10px 14px 28px;
    background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 14px 18px;
  }}
  .extra-sec h3 {{ margin: 0 0 10px; font-size: 14.5px; }}
  footer {{
    text-align: center; padding: 12px 18px 26px; font-size: 12px; color: var(--muted);
  }}
  footer a {{ color: var(--accent); text-decoration: none; }}
  #toast {{
    position: fixed; bottom: 20px; right: 20px; background: #1e2328; color: #fff;
    padding: 8px 14px; border-radius: 999px; font-size: 12.5px; opacity: 0;
    pointer-events: none; transition: opacity 0.2s; z-index: 99;
  }}
  #toast.show {{ opacity: 1; }}
</style>
</head>
<body>
<header>
  <div class="hdr-row">
    <div>
      <div class="brand">LAWYERH-REWRITE-WORKBENCH · 冻结首列横向改写对比工作台</div>
      <h1 id="pageTitle"></h1>
      <div class="sub">
        <span id="pageSub"></span> · 出品：<strong>黄泰瑜（懂点技术的黄律师 / LAWH）</strong> ·
        <a href="https://github.com/Terry0918/social-media-skill-LAWH" target="_blank">Terry0918/social-media-skill-LAWH</a>
      </div>
    </div>
    <div style="font-size:11.5px;color:#fde68a;text-align:right;" id="statsBadge"></div>
  </div>
</header>

<div class="toolbar">
  <div class="btn-group">
    <button class="ctrl active" id="diffBtn" onclick="toggleDiff()">差异高亮：开</button>
    <button class="ctrl" onclick="scrollSheet(-440)">← 向左看</button>
    <button class="ctrl" onclick="scrollSheet(440)">向右看 →</button>
    <div class="col-toggles" id="colToggles"></div>
  </div>
  <div class="btn-group">
    <button class="ctrl" onclick="exportJsonl()">导出评论 JSONL</button>
    <button class="ctrl primary" onclick="exportMd()">导出复盘 MD</button>
    <button class="ctrl" onclick="clearComments()">清空评论</button>
  </div>
</div>

<div class="sheet-wrap" id="sheetWrap">
  <table class="compare" id="compareTable"></table>
</div>

<div class="extra-sec" id="extraSec" style="display:none;"></div>

<footer>
  <strong>lawyerh-rewrite-workbench</strong> · Excel 式冻结首列横向改写对比 · 作者：黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918） · 自定义 MIT 协议（排除 Anthropic 与 Claude）
</footer>
<div id="toast"></div>

<script>
const DATA = {data_json};
const STORE_KEY = DATA.storeKey;
let showDiff = true;
let visibleCols = new Set(DATA.variants.map(v => v.id));
let state = {{ marks: {{}} }};
try {{ const s = JSON.parse(localStorage.getItem(STORE_KEY) || "null"); if (s && s.marks) state = s; }} catch (e) {{}}

function toast(m) {{ const el = document.getElementById("toast"); el.textContent = m; el.classList.add("show"); setTimeout(() => el.classList.remove("show"), 1500); }}
function esc(s) {{ return String(s || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }}
function save() {{ try {{ localStorage.setItem(STORE_KEY, JSON.stringify(state)); }} catch (e) {{}} updateStats(); }}

function updateStats() {{
  const vals = Object.values(state.marks);
  const g = vals.filter(x => x.mark === "good").length;
  const t = vals.filter(x => x.mark === "tweak").length;
  const d = vals.filter(x => x.mark === "drop").length;
  const c = vals.filter(x => (x.comment || "").trim()).length;
  document.getElementById("statsBadge").textContent = `已标：喜欢 ${{g}} · 微调 ${{t}} · 删掉 ${{d}} · 评论 ${{c}} 条（自动存本地）`;
}}

function charDiffHtml(a, b) {{
  if (!showDiff || a === b) return esc(b);
  // 轻量公共前后缀 + 词块差异高亮，避免大段卡顿
  let p = 0;
  while (p < a.length && p < b.length && a[p] === b[p]) p++;
  let sA = a.length - 1, sB = b.length - 1;
  while (sA >= p && sB >= p && a[sA] === b[sB]) {{ sA--; sB--; }}
  const pre = esc(b.slice(0, p));
  const midB = esc(b.slice(p, sB + 1));
  const suf = esc(b.slice(sB + 1));
  return `${{pre}}${{midB ? `<span class="diff-ins">${{midB}}</span>` : ""}}${{suf}}`;
}}

function setMark(vid, ridx, mark) {{
  const k = `${{vid}}::${{ridx}}`;
  if (!state.marks[k]) state.marks[k] = {{ vid, ridx, mark: "", comment: "" }};
  state.marks[k].mark = state.marks[k].mark === mark ? "" : mark;
  save(); render();
}}
function setComment(vid, ridx, val) {{
  const k = `${{vid}}::${{ridx}}`;
  if (!state.marks[k]) state.marks[k] = {{ vid, ridx, mark: "", comment: "" }};
  state.marks[k].comment = val;
  save();
}}
function clearComments() {{
  if (!confirm("确定清空所有段落标记与评论？")) return;
  state = {{ marks: {{}} }}; save(); render();
}}
function toggleDiff() {{
  showDiff = !showDiff;
  const b = document.getElementById("diffBtn");
  b.textContent = showDiff ? "差异高亮：开" : "差异高亮：关";
  b.classList.toggle("active", showDiff);
  render();
}}
function toggleCol(vid) {{
  if (visibleCols.has(vid)) {{
    if (visibleCols.size <= 1) {{ toast("至少保留 1 个右侧对比栏"); return; }}
    visibleCols.delete(vid);
  }} else visibleCols.add(vid);
  render();
}}
function scrollSheet(dx) {{
  document.getElementById("sheetWrap").scrollBy({{ left: dx, behavior: "smooth" }});
}}
function copyCol(kind, vid) {{
  let txt = "";
  if (kind === "base") {{
    txt = (DATA.base.title ? DATA.base.title + "\\n\\n" : "") + DATA.base.paras.map(p => (p.kind === "h2" ? "## " : p.kind === "h3" ? "### " : "") + p.text).join("\\n\\n");
  }} else {{
    const v = DATA.variants.find(x => x.id === vid);
    if (!v) return;
    txt = (v.title ? v.title + "\\n\\n" : "") + v.raw_body;
  }}
  navigator.clipboard.writeText(txt).then(() => toast("已复制纯正文"));
}}

function renderCellActions(vid, ridx) {{
  const k = `${{vid}}::${{ridx}}`;
  const m = state.marks[k] || {{ mark: "", comment: "" }};
  return `
    <div class="c-actions">
      <button class="cbtn ${{m.mark==='good'?'on-good':''}}" onclick="setMark('${{vid}}',${{ridx}},'good')">喜欢</button>
      <button class="cbtn ${{m.mark==='tweak'?'on-tweak':''}}" onclick="setMark('${{vid}}',${{ridx}},'tweak')">微调</button>
      <button class="cbtn ${{m.mark==='drop'?'on-drop':''}}" onclick="setMark('${{vid}}',${{ridx}},'drop')">删掉</button>
    </div>
    <input class="cinput" placeholder="留评论 / 微调建议（自动存本地）" value="${{esc(m.comment||'')}}" oninput="setComment('${{vid}}',${{ridx}},this.value)">`;
}}

function render() {{
  document.getElementById("pageTitle").textContent = DATA.title;
  document.getElementById("pageSub").textContent = DATA.subtitle;
  document.getElementById("colToggles").innerHTML = DATA.variants.map(v =>
    `<span class="chip ${{visibleCols.has(v.id)?'on':''}}" onclick="toggleCol('${{v.id}}')">${{esc(v.label)}}</span>`
  ).join("");

  const activeVars = DATA.variants.filter(v => visibleCols.has(v.id));
  const tbl = document.getElementById("compareTable");
  let html = "<thead><tr>";
  html += `<th class="sticky-col"><div class="col-hdr"><div class="col-title"><span class="freeze-tag">固定</span><span>${{esc(DATA.baseLabel)}}</span><span class="w-tag">${{DATA.base.words}} 字</span></div><button class="copy-mini" onclick="copyCol('base','')">复制</button></div></th>`;
  activeVars.forEach(v => {{
    html += `<th><div class="col-hdr"><div class="col-title"><span>${{esc(v.label)}}</span><span class="w-tag">${{v.words}} 字</span></div><button class="copy-mini" onclick="copyCol('var','${{v.id}}')">复制</button></div></th>`;
  }});
  html += "</tr></thead><tbody>";

  // 标题对照行
  html += `<tr><td class="sticky-col"><span class="row-no">标题</span><div class="p-h2">${{esc(DATA.base.title || '（无标题）')}}</div></td>`;
  activeVars.forEach(v => {{
    const same = v.title === DATA.base.title;
    html += `<td class="${{same?'cell-same':'cell-mod'}}"><span class="status-pill ${{same?'st-same':'st-mod'}}">${{same?'一致':'改动'}}</span><div class="p-h2">${{charDiffHtml(DATA.base.title||'', v.title||'')}}</div>${{renderCellActions(v.id, -1)}}</td>`;
  }});
  html += "</tr>";

  // 逐段对齐行
  DATA.base.paras.forEach((bp, i) => {{
    const cls = bp.kind === "h2" ? "p-h2" : (bp.kind === "h3" ? "p-h3" : "p-text");
    html += `<tr><td class="sticky-col"><span class="row-no">第 ${{i+1}} 段</span><div class="${{cls}}">${{esc(bp.text)}}</div></td>`;
    activeVars.forEach(v => {{
      const cell = v.aligned.rows[i] || {{ items: [], status: "del" }};
      if (!cell.items.length) {{
        html += `<td class="cell-del"><span class="status-pill st-del">未保留 / 已压缩删除</span><div style="font-size:12.5px;opacity:0.85;">这一段在「${{esc(v.label)}}」中未单独对应保留。</div>${{renderCellActions(v.id, i)}}</td>`;
      }} else {{
        const stCls = cell.status === "same" ? "cell-same" : "cell-mod";
        const bodyHtml = cell.items.map(it => {{
          const pill = it.status === "same" ? '<span class="status-pill st-same">几乎未改</span>' : `<span class="status-pill st-mod">改写（相似度 ${{Math.round(it.sim*100)}}%）</span>`;
          const icls = it.kind === "h2" ? "p-h2" : (it.kind === "h3" ? "p-h3" : "p-text");
          return `<div class="var-block">${{pill}}<div class="${{icls}}">${{charDiffHtml(bp.text, it.text)}}</div></div>`;
        }}).join("");
        html += `<td class="${{stCls}}">${{bodyHtml}}${{renderCellActions(v.id, i)}}</td>`;
      }}
    }});
    html += "</tr>";
  }});
  html += "</tbody>";
  tbl.innerHTML = html;

  // 各版新增但未匹配原稿的独立段落
  const extraParts = activeVars.filter(v => v.aligned.extras && v.aligned.extras.length).map(v => `
    <div style="margin-bottom:12px;">
      <strong>${{esc(v.label)}} · 新增/重组段落（${{v.aligned.extras.length}} 段）</strong>
      ${{v.aligned.extras.map((ep, ei) => `<div style="margin-top:6px;padding:9px 12px;border:1px solid #bbf7d0;background:#f0fdf4;border-radius:10px;"><span class="status-pill st-add">新增</span>${{esc(ep.text)}}${{renderCellActions(v.id, 1000+ei)}}</div>`).join("")}}
    </div>`).join("");
  const es = document.getElementById("extraSec");
  if (extraParts) {{ es.style.display = "block"; es.innerHTML = `<h3>各版本新增 / 重组段落（原稿无对应行）</h3>` + extraParts; }}
  else {{ es.style.display = "none"; }}
  updateStats();
}}

function exportJsonl() {{
  const lines = Object.values(state.marks).filter(x => x.mark || (x.comment||'').trim()).map(x => JSON.stringify({{
    schema: "lawyerh-rewrite-feedback-v1",
    workbench: DATA.title,
    variant_id: x.vid,
    row_index: x.ridx,
    mark: x.mark,
    comment: x.comment,
    ts: new Date().toISOString()
  }}));
  if (!lines.length) {{ toast("还没有标记或评论"); return; }}
  const blob = new Blob([lines.join("\\n") + "\\n"], {{ type: "application/jsonl;charset=utf-8" }});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "rewrite_feedback.jsonl"; a.click();
  toast(`已导出 ${{lines.length}} 条 JSONL`);
}}

function exportMd() {{
  const items = Object.values(state.marks).filter(x => x.mark || (x.comment||'').trim());
  let md = `# ${{DATA.title}} — 改写对比复盘\\n\\n- 基准原稿：${{DATA.baseLabel}}（${{DATA.base.words}} 字）\\n- 标注条目：${{items.length}} 条\\n\\n`;
  items.forEach(x => {{
    const v = DATA.variants.find(vv => vv.id === x.vid);
    const where = x.ridx === -1 ? "标题" : (x.ridx >= 1000 ? `新增段#${{x.ridx-999}}` : `第${{x.ridx+1}}段`);
    md += `- **[${{v?.label || x.vid}} · ${{where}}]** 标记：${{x.mark || '仅评论'}}${{x.comment ? ' ｜ 评论：' + x.comment : ''}}\\n`;
  }});
  const blob = new Blob([md], {{ type: "text/markdown;charset=utf-8" }});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "rewrite_review.md"; a.click();
  toast("已导出复盘 MD");
}}

// 鼠标按住空白区左右拖拽滑动（像拖拽 Excel 表格一样）
(function enableDragScroll() {{
  const wrap = document.getElementById("sheetWrap");
  let down = false, startX = 0, scrollL = 0;
  wrap.addEventListener("mousedown", e => {{
    if (["INPUT","TEXTAREA","BUTTON","SPAN"].includes(e.target.tagName) && e.target.className.includes("cbtn")) return;
    if (["INPUT","TEXTAREA","BUTTON"].includes(e.target.tagName)) return;
    if (window.getSelection && window.getSelection().toString()) return;
    down = true; startX = e.pageX - wrap.offsetLeft; scrollL = wrap.scrollLeft; wrap.classList.add("dragging");
  }});
  window.addEventListener("mouseup", () => {{ down = false; wrap.classList.remove("dragging"); }});
  wrap.addEventListener("mousemove", e => {{
    if (!down) return;
    e.preventDefault();
    wrap.scrollLeft = scrollL - (e.pageX - wrap.offsetLeft - startX) * 1.1;
  }});
}})();

render();
</script>
</body>
</html>"""


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 Excel 式冻结首列横向改写对比工作台")
    ap.add_argument("--base", required=True, help="基准原稿，格式 标签:文件路径 或 文件路径")
    ap.add_argument("--variant", action="append", required=True, help="改写稿（可多次传入），格式 标签:文件路径")
    ap.add_argument("--title", default="lawyerh 改写对比工作台")
    ap.add_argument("--subtitle", default="最左列冻结原始底稿，右侧多栏可横向拖拽/滚动逐段对比，支持留评论与导出")
    ap.add_argument("--store-key", default="lawyerh-rewrite-wb-v1")
    ap.add_argument("--out", required=True, help="输出 HTML 路径")
    args = ap.parse_args()

    b_label, b_path = parse_label_path(args.base)
    base_doc = split_blocks(b_path.read_text(encoding="utf-8"))

    variants = []
    for idx, spec in enumerate(args.variant, 1):
        vl, vp = parse_label_path(spec)
        raw = vp.read_text(encoding="utf-8").strip()
        lines = raw.splitlines()
        raw_body = "\n".join(lines[1:]).strip() if lines and lines[0].lstrip().startswith("#") else raw
        doc = split_blocks(raw)
        aligned = align_paragraphs(base_doc["paras"], doc["paras"])
        variants.append({
            "id": f"v{idx}",
            "label": vl,
            "title": doc["title"],
            "words": doc["words"],
            "raw_body": raw_body,
            "aligned": aligned,
        })

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    html = build_html(args.title, b_label, base_doc, variants, args.store_key, args.subtitle)
    out_p.write_text(html, encoding="utf-8")
    print(f"BUILT WORKBENCH: {out_p} ({out_p.stat().st_size:,} bytes, 1 base + {len(variants)} variants)")


if __name__ == "__main__":
    main()
