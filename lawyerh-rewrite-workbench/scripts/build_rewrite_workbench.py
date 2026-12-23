"""lawyerh-rewrite-workbench v2.0
Excel 式「冻结首列 + 横向拖拽 + 结构块 N:M 对齐（原 3 段 ↔ 改 1 段放同一空间） + 一键切换逐句精对 + 逐块/逐句留评论」HTML 工作台生成器。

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
    return {"title": title, "words": words, "paras": paras, "raw_body": body}


def split_sentences(text: str) -> list[str]:
    """按中文句末标点拆句，保留标点符号。"""
    parts = re.split(r"([。！？!?；;]+)", text.replace("\n", " ").strip())
    out: list[str] = []
    buf = ""
    for p in parts:
        if not p:
            continue
        buf += p
        if re.fullmatch(r"[。！？!?；;]+", p):
            s = buf.strip()
            if s:
                out.append(s)
            buf = ""
    if buf.strip():
        out.append(buf.strip())
    return out


def auto_structure_blocks(base_paras: list[dict], variants: list[dict]) -> list[dict]:
    """未提供 --align-json 时，按原稿标题（##）自动聚合成结构块，再用相似度把每个改写稿段落归入最合适块。"""
    base_groups: list[tuple[str, list[int]]] = []
    cur_title = "开场"
    cur_idx: list[int] = []
    for i, bp in enumerate(base_paras):
        if bp["kind"] == "h2" and cur_idx:
            base_groups.append((cur_title, cur_idx))
            cur_title = bp["text"]
            cur_idx = [i]
        else:
            if bp["kind"] == "h2":
                cur_title = bp["text"]
            cur_idx.append(i)
    if cur_idx:
        base_groups.append((cur_title, cur_idx))

    block_texts = [" ".join(base_paras[i]["text"] for i in idxs) for _, idxs in base_groups]
    out_blocks = []
    var_assign: dict[str, list[list[int]]] = {
        v["id"]: [[] for _ in base_groups] for v in variants
    }
    for v in variants:
        for vi, vp in enumerate(v["paras"]):
            best_b = 0
            best_s = -1.0
            for bi, bt in enumerate(block_texts):
                r = difflib.SequenceMatcher(None, vp["text"], bt).ratio()
                # 补字符重叠分，解决长块 vs 短段 SequenceMatcher 偏低问题
                s_vp = set(vp["text"])
                s_bt = set(bt)
                ov = len(s_vp & s_bt) / max(len(s_vp), 1)
                score = r * 0.5 + ov * 0.5
                if score > best_s:
                    best_s = score
                    best_b = bi
            var_assign[v["id"]][best_b].append(vi)

    for bi, (bt, idxs) in enumerate(base_groups):
        out_blocks.append({
            "id": f"b{bi+1}",
            "title": bt,
            "base": idxs,
            "variants": {v["id"]: var_assign[v["id"]][bi] for v in variants},
        })
    return out_blocks


def build_sentence_pairs(base_paras: list[dict], base_idxs: list[int], var_paras: list[dict], var_idxs: list[int]) -> list[dict]:
    """在一个语义结构块内，把左侧原句与右侧改写句做 N:M 一一对齐（原 2 句合并 1 句 / 拆句 / 删句均显示清楚）。"""
    b_sents = []
    for bi in base_idxs:
        p = base_paras[bi]
        if p["kind"] in ("h2", "h3"):
            b_sents.append(f"[{p['text']}]")
        else:
            b_sents.extend(split_sentences(p["text"]))
    v_sents = []
    for vi in var_idxs:
        p = var_paras[vi]
        if p["kind"] in ("h2", "h3"):
            v_sents.append(f"[{p['text']}]")
        else:
            v_sents.extend(split_sentences(p["text"]))

    if not b_sents and not v_sents:
        return []
    if not v_sents:
        return [{"base": bs, "vars": [], "status": "del", "sim": 0.0} for bs in b_sents]
    if not b_sents:
        return [{"base": "", "vars": [vs], "status": "add", "sim": 0.0} for vs in v_sents]

    assigned: dict[int, list[str]] = {i: [] for i in range(len(b_sents))}
    extras: list[str] = []
    for vs in v_sents:
        best_i = 0
        best_r = 0.0
        for i, bs in enumerate(b_sents):
            r = difflib.SequenceMatcher(None, bs, vs).ratio()
            if r > best_r:
                best_r = r
                best_i = i
        if best_r >= 0.22:
            assigned[best_i].append(vs)
        else:
            extras.append(vs)

    pairs = []
    for i, bs in enumerate(b_sents):
        vs_list = assigned[i]
        if not vs_list:
            pairs.append({"base": bs, "vars": [], "status": "del", "sim": 0.0})
        else:
            joined = " ".join(vs_list)
            r = difflib.SequenceMatcher(None, bs, joined).ratio()
            st = "same" if r >= 0.90 else "mod"
            pairs.append({"base": bs, "vars": vs_list, "status": st, "sim": round(r, 2)})
    for ex in extras:
        pairs.append({"base": "", "vars": [ex], "status": "add", "sim": 0.0})
    return pairs


def build_html(title: str, subtitle: str, base_label: str, base_doc: dict, variants: list[dict], blocks: list[dict], store_key: str) -> str:
    # 预计算结构块内的逐句对齐结果
    sent_maps: dict[str, dict[str, list[dict]]] = {}
    for blk in blocks:
        sent_maps[blk["id"]] = {}
        for v in variants:
            v_idxs = blk["variants"].get(v["id"], [])
            sent_maps[blk["id"]][v["id"]] = build_sentence_pairs(base_doc["paras"], blk["base"], v["paras"], v_idxs)

    payload = {
        "title": title,
        "subtitle": subtitle,
        "storeKey": store_key,
        "baseLabel": base_label,
        "base": base_doc,
        "variants": variants,
        "blocks": blocks,
        "sentMaps": sent_maps,
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · lawyerh 改写对比工作台 v2</title>
<style>
  :root {{
    --bg: #f6f4ef; --card: #fff; --ink: #1e2328; --muted: #5c6670;
    --line: #dcd6ca; --accent: #b84a39; --sticky-bg: #fffdf8;
    --good-bg: #dcfce7; --good-ink: #166534;
    --tweak-bg: #fef3c7; --tweak-ink: #92400e;
    --drop-bg: #fee2e2; --drop-ink: #991b1b;
    --tb-h: 56px;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif; background:var(--bg); color:var(--ink); line-height:1.72; }}
  header {{ background:#1e2328; color:#fff; padding:13px 20px 11px; border-bottom:3px solid var(--accent); }}
  .hdr-row {{ display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; }}
  .brand {{ font-size:11px; color:#f59e0b; font-weight:700; letter-spacing:0.08em; }}
  h1 {{ margin:2px 0 3px; font-size:18.5px; }}
  .sub {{ font-size:12px; color:#cbd5e1; }}
  .sub a {{ color:#fde68a; text-decoration:none; border-bottom:1px dashed #fde68a; }}
  .toolbar {{
    position: sticky; top: 0; z-index: 40;
    background: rgba(246,244,239,0.97); backdrop-filter: blur(6px);
    border-bottom: 1px solid var(--line);
    padding: 8px 14px; display: flex; flex-wrap: wrap; gap: 6px;
    align-items: center; justify-content: space-between;
  }}
  .btn-group {{ display:flex; flex-wrap:wrap; gap:5px; align-items:center; }}
  button.ctrl {{
    border:1px solid var(--line); background:#fff; color:var(--ink);
    padding:5px 10px; border-radius:8px; font-size:12px; font-weight:600; cursor:pointer;
  }}
  button.ctrl:hover {{ border-color:#6b7280; }}
  button.ctrl.active {{ background:var(--ink); color:#fff; border-color:var(--ink); }}
  button.ctrl.primary {{ background:var(--accent); color:#fff; border-color:var(--accent); }}
  .chip {{
    font-size:11.5px; padding:2px 9px; border-radius:999px;
    border:1px solid var(--line); background:#fff; cursor:pointer;
  }}
  .chip.on {{ background:#1e2328; color:#fff; border-color:#1e2328; }}
  .mode-bar {{
    padding: 8px 14px 0; display:flex; flex-wrap:wrap; gap:8px; align-items:center;
    font-size:12.5px;
  }}
  .mode-pill {{
    padding:5px 12px; border-radius:999px; border:1px solid var(--line); background:#fff;
    cursor:pointer; font-weight:600; font-size:12.5px;
  }}
  .mode-pill.on {{ background:var(--accent); color:#fff; border-color:var(--accent); }}
  /* 表格容器：冻结首列 + 横向拖拽 */
  .sheet-wrap {{
    margin: 10px 14px 20px; background:var(--card); border:1px solid var(--line);
    border-radius:14px; overflow:auto; max-height:calc(100vh - 150px); box-shadow:0 2px 8px rgba(0,0,0,0.04); cursor:grab;
  }}
  .sheet-wrap.dragging {{ cursor:grabbing; user-select:none; }}
  .sheet-wrap::-webkit-scrollbar {{ height: 12px; }}
  .sheet-wrap::-webkit-scrollbar-track {{ background:#efeae0; border-radius:8px; }}
  .sheet-wrap::-webkit-scrollbar-thumb {{ background:#9ca3af; border-radius:8px; border:2px solid #efeae0; }}
  table.compare {{ border-collapse:separate; border-spacing:0; width:max-content; min-width:100%; table-layout:fixed; }}
  table.compare th, table.compare td {{
    vertical-align:top; border-right:1px solid var(--line); border-bottom:1px solid var(--line);
    padding:12px 14px; font-size:13.8px; width:430px; min-width:390px; max-width:460px; word-break:break-word;
  }}
  table.compare thead th {{
    position: sticky; top: 0; z-index: 25;
    background:#27303a; color:#fff; padding:10px 14px; font-size:13px; border-bottom:2px solid var(--accent);
  }}
  table.compare th.sticky-col, table.compare td.sticky-col {{
    position: sticky; left: 0; z-index: 20;
    background: var(--sticky-bg); box-shadow:4px 0 10px rgba(0,0,0,0.06);
    border-right:2px solid var(--accent); width:420px; min-width:380px;
  }}
  table.compare thead th.sticky-col {{ z-index:35; background:#1e2328; }}
  .col-hdr {{ display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap; }}
  .col-title {{ font-weight:700; font-size:13px; display:flex; align-items:center; gap:5px; flex-wrap:wrap; }}
  .freeze-tag {{ font-size:10px; padding:1px 6px; border-radius:999px; background:var(--accent); color:#fff; }}
  .w-tag {{ font-size:10.5px; padding:1px 6px; border-radius:999px; background:rgba(255,255,255,0.16); color:#fde68a; }}
  .hdr-btn {{
    border:1px solid rgba(255,255,255,0.32); background:transparent; color:#fff;
    font-size:10.5px; padding:2px 7px; border-radius:6px; cursor:pointer;
  }}
  .hdr-btn:hover {{ background:rgba(255,255,255,0.2); }}
  .blk-head {{
    background:#efeae0; color:#1e2328; padding:6px 10px; border-radius:8px;
    font-weight:700; font-size:12.5px; margin-bottom:8px;
    display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap;
  }}
  .nm-badge {{
    display:inline-block; font-size:10.5px; font-weight:700; padding:1px 7px; border-radius:999px;
    background:#dbeafe; color:#1e40af; margin-bottom:6px;
  }}
  .nm-badge.merge {{ background:#fef3c7; color:#92400e; }}
  .nm-badge.split {{ background:#e0e7ff; color:#3730a3; }}
  .nm-badge.same {{ background:#e2e8f0; color:#334155; }}
  .nm-badge.del {{ background:#fee2e2; color:#991b1b; }}
  .nm-badge.add {{ background:#dcfce7; color:#166534; }}
  .para-item {{ padding:6px 0; border-bottom:1px dashed #ebe5d8; }}
  .para-item:last-of-type {{ border-bottom:none; }}
  .para-tag {{ font-size:10px; color:#6b7280; background:#f3f4f6; padding:0 5px; border-radius:4px; margin-right:5px; }}
  .p-h2 {{ font-weight:700; font-size:14.5px; color:#111827; padding-left:7px; border-left:3px solid var(--accent); margin:2px 0; }}
  .diff-ins {{ background:#bbf7d0; color:#14532d; padding:0 2px; border-radius:3px; }}
  td.cell-del {{ background:#fff5f5; color:#991b1b; }}
  td.cell-add {{ background:#f2fdf5; }}
  .c-actions {{ display:flex; flex-wrap:wrap; gap:4px; margin-top:8px; align-items:center; }}
  .cbtn {{
    border:1px solid #d1d5db; background:#fff; color:#374151;
    font-size:11px; padding:2px 7px; border-radius:999px; cursor:pointer;
  }}
  .cbtn.on-good {{ background:var(--good-bg); border-color:#22c55e; color:var(--good-ink); font-weight:700; }}
  .cbtn.on-tweak {{ background:var(--tweak-bg); border-color:#f59e0b; color:var(--tweak-ink); font-weight:700; }}
  .cbtn.on-drop {{ background:var(--drop-bg); border-color:#ef4444; color:var(--drop-ink); font-weight:700; }}
  .cinput {{
    width:100%; margin-top:5px; padding:4px 8px; font-size:12px;
    border:1px solid #cbd5e1; border-radius:7px; background:#fff;
  }}
  /* 逐句精对模式 */
  .sent-wrap {{ margin:10px 14px 26px; display:flex; flex-direction:column; gap:14px; }}
  .sent-blk {{ background:#fff; border:1px solid var(--line); border-radius:14px; overflow:hidden; }}
  .sent-blk-hdr {{
    background:#27303a; color:#fff; padding:9px 14px; font-size:13.5px; font-weight:700;
    display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;
  }}
  .sent-tbl {{ width:100%; border-collapse:collapse; table-layout:fixed; }}
  .sent-tbl td {{ border-bottom:1px solid #ece7dc; padding:10px 13px; vertical-align:top; font-size:13.8px; width:50%; }}
  .sent-tbl td:first-child {{ background:#fffdf8; border-right:2px solid var(--accent); }}
  .sent-tbl tr:last-child td {{ border-bottom:none; }}
  footer {{ text-align:center; padding:10px 18px 26px; font-size:12px; color:var(--muted); }}
  #toast {{
    position:fixed; bottom:20px; right:20px; background:#1e2328; color:#fff;
    padding:8px 14px; border-radius:999px; font-size:12.5px; opacity:0;
    pointer-events:none; transition:opacity 0.2s; z-index:99;
  }}
  #toast.show {{ opacity:1; }}
</style>
</head>
<body>
<header>
  <div class="hdr-row">
    <div>
      <div class="brand">LAWYERH-REWRITE-WORKBENCH v2.0 · 结构块 N:M 对齐 + 逐句精对</div>
      <h1 id="pageTitle"></h1>
      <div class="sub">
        <span id="pageSub"></span> · 出品：<strong>黄泰瑜（懂点技术的黄律师 / LAWH）</strong> ·
        <a href="https://github.com/Terry0918/social-media-skill-LAWH" target="_blank">Terry0918/social-media-skill-LAWH</a>
      </div>
    </div>
    <div style="font-size:11.5px;color:#fde68a;text-align:right;" id="statsBadge"></div>
  </div>
</header>

<div class="toolbar" id="toolbar">
  <div class="btn-group">
    <button class="ctrl active" id="diffBtn" onclick="toggleDiff()">差异高亮：开</button>
    <button class="ctrl" onclick="scrollSheet(-440)">← 向左看</button>
    <button class="ctrl" onclick="scrollSheet(440)">向右看 →</button>
    <div id="colToggles" class="btn-group"></div>
  </div>
  <div class="btn-group">
    <button class="ctrl" onclick="exportJsonl()">导出评论 JSONL</button>
    <button class="ctrl primary" onclick="exportMd()">导出复盘 MD</button>
    <button class="ctrl" onclick="clearComments()">清空评论</button>
  </div>
</div>

<div class="mode-bar" id="modeBar"></div>
<div id="mainArea"></div>

<footer>
  <strong>lawyerh-rewrite-workbench v2.0</strong> · 结构块 N:M 合并对齐 + 冻结首列 + 逐句精对 · 作者：黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918） · 自定义 MIT（排除 Anthropic 与 Claude）
</footer>
<div id="toast"></div>

<script>
const DATA = {data_json};
const STORE_KEY = DATA.storeKey;
let showDiff = true;
let mode = "blocks"; // "blocks" or variant id for sentence-level pairing
let visibleCols = new Set(DATA.variants.map(v => v.id));
let state = {{ marks: {{}} }};
try {{ const s = JSON.parse(localStorage.getItem(STORE_KEY) || "null"); if (s && s.marks) state = s; }} catch (e) {{}}

function updateStickyOffset() {{
  const tb = document.getElementById("toolbar");
  if (tb) document.documentElement.style.setProperty("--tb-h", tb.getBoundingClientRect().height + "px");
}}
window.addEventListener("resize", updateStickyOffset);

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

function diffHtml(a, b) {{
  if (!showDiff || !a || a === b) return esc(b);
  let p = 0;
  while (p < a.length && p < b.length && a[p] === b[p]) p++;
  let sA = a.length - 1, sB = b.length - 1;
  while (sA >= p && sB >= p && a[sA] === b[sB]) {{ sA--; sB--; }}
  return esc(b.slice(0, p)) + (sB >= p ? `<span class="diff-ins">${{esc(b.slice(p, sB + 1))}}</span>` : "") + esc(b.slice(sB + 1));
}}

function setMark(key, label, mark) {{
  if (!state.marks[key]) state.marks[key] = {{ key, label, mark: "", comment: "" }};
  state.marks[key].mark = state.marks[key].mark === mark ? "" : mark;
  save(); render();
}}
function setComment(key, label, val) {{
  if (!state.marks[key]) state.marks[key] = {{ key, label, mark: "", comment: "" }};
  state.marks[key].comment = val;
  save();
}}
function clearComments() {{
  if (!confirm("确定清空所有结构块与句级标记/评论？")) return;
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
    if (visibleCols.size <= 1) {{ toast("至少保留 1 个对比栏"); return; }}
    visibleCols.delete(vid);
  }} else visibleCols.add(vid);
  render();
}}
function switchMode(m) {{ mode = m; render(); }}
function scrollSheet(dx) {{ const w = document.getElementById("sheetWrap"); if (w) w.scrollBy({{ left: dx, behavior: "smooth" }}); }}

function copyCol(kind, vid) {{
  let txt = "";
  if (kind === "base") txt = (DATA.base.title ? DATA.base.title + "\\n\\n" : "") + DATA.base.raw_body;
  else {{
    const v = DATA.variants.find(x => x.id === vid);
    if (!v) return;
    txt = (v.title ? v.title + "\\n\\n" : "") + v.raw_body;
  }}
  navigator.clipboard.writeText(txt).then(() => toast("已复制纯正文"));
}}

function actionsHtml(key, label, placeholder) {{
  const m = state.marks[key] || {{ mark: "", comment: "" }};
  return `<div class="c-actions">
    <button class="cbtn ${{m.mark==='good'?'on-good':''}}" onclick="setMark('${{key}}','${{esc(label)}}','good')">喜欢</button>
    <button class="cbtn ${{m.mark==='tweak'?'on-tweak':''}}" onclick="setMark('${{key}}','${{esc(label)}}','tweak')">微调</button>
    <button class="cbtn ${{m.mark==='drop'?'on-drop':''}}" onclick="setMark('${{key}}','${{esc(label)}}','drop')">删掉</button>
  </div>
  <input class="cinput" placeholder="${{esc(placeholder)}}" value="${{esc(m.comment||'')}}" oninput="setComment('${{key}}','${{esc(label)}}',this.value)">`;
}}

function nmBadge(bLen, vLen) {{
  if (vLen === 0) return `<span class="nm-badge del">本版未保留 / 已略去（原 ${{bLen}} 段 → 0）</span>`;
  if (bLen > vLen) return `<span class="nm-badge merge">合并压缩：原 ${{bLen}} 段 → 现 ${{vLen}} 段</span>`;
  if (vLen > bLen) return `<span class="nm-badge split">展开拆分：原 ${{bLen}} 段 → 现 ${{vLen}} 段</span>`;
  return `<span class="nm-badge same">段数对应：原 ${{bLen}} 段 ↔ 现 ${{vLen}} 段</span>`;
}}

function renderBlocksView() {{
  const activeVars = DATA.variants.filter(v => visibleCols.has(v.id));
  let html = `<div class="sheet-wrap" id="sheetWrap"><table class="compare"><thead><tr>`;
  html += `<th class="sticky-col"><div class="col-hdr"><div class="col-title"><span class="freeze-tag">固定</span><span>${{esc(DATA.baseLabel)}}</span><span class="w-tag">${{DATA.base.words}} 字</span></div><button class="hdr-btn" onclick="copyCol('base','')">复制</button></div></th>`;
  activeVars.forEach(v => {{
    html += `<th><div class="col-hdr"><div class="col-title"><span>${{esc(v.label)}}</span><span class="w-tag">${{v.words}} 字</span></div><div style="display:flex;gap:4px;"><button class="hdr-btn" onclick="switchMode('${{v.id}}')">逐句精对</button><button class="hdr-btn" onclick="copyCol('var','${{v.id}}')">复制</button></div></div></th>`;
  }});
  html += `</tr></thead><tbody>`;

  // 标题对照行
  html += `<tr><td class="sticky-col"><div class="blk-head"><span>标题对照</span></div><div class="p-h2">${{esc(DATA.base.title)}}</div></td>`;
  activeVars.forEach(v => {{
    const same = v.title === DATA.base.title;
    html += `<td><span class="nm-badge ${{same?'same':'merge'}}">${{same?'标题未改':'标题改写'}}</span><div class="p-h2">${{diffHtml(DATA.base.title, v.title)}}</div>${{actionsHtml(`blk::${{v.id}}::title`, `${{v.label}}·标题`, "喜欢这句标题改在哪 / 想怎么调")}}</td>`;
  }});
  html += `</tr>`;

  // N:M 结构块对照行（原多段 ↔ 改一段 稳稳放在同一个格子里！）
  DATA.blocks.forEach((blk, bi) => {{
    const bIdxs = blk.base || [];
    const bTextAll = bIdxs.map(i => DATA.base.paras[i].text).join("\\n");
    html += `<tr><td class="sticky-col"><div class="blk-head"><span>结构块 ${{bi+1}} · ${{esc(blk.title)}}</span><span style="font-size:10.5px;color:#5c6670;">原 ${{bIdxs.length}} 段</span></div>`;
    html += bIdxs.map(i => {{
      const bp = DATA.base.paras[i];
      return `<div class="para-item">${{bp.kind==='h2'?`<div class="p-h2">${{esc(bp.text)}}</div>`:`<div><span class="para-tag">原#${{i+1}}</span>${{esc(bp.text)}}</div>`}}</div>`;
    }}).join("");
    html += `</td>`;

    activeVars.forEach(v => {{
      const vIdxs = blk.variants[v.id] || [];
      if (!vIdxs.length) {{
        html += `<td class="cell-del">${{nmBadge(bIdxs.length, 0)}}<div style="font-size:12.5px;opacity:0.85;">该结构块在本版中被精简略去（例如短视频为控节奏未展开）。</div>${{actionsHtml(`blk::${{v.id}}::${{blk.id}}`, `${{v.label}}·${{blk.title}}`, "评论：这里该删还是该补一句？")}}</td>`;
      }} else {{
        html += `<td><div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">${{nmBadge(bIdxs.length, vIdxs.length)}}<button class="cbtn" onclick="switchMode('${{v.id}}')">切逐句精对 →</button></div>`;
        html += vIdxs.map(vi => {{
          const vp = v.paras[vi];
          const inner = vp.kind === "h2" ? `<div class="p-h2">${{esc(vp.text)}}</div>` : `<div><span class="para-tag">现#${{vi+1}}</span>${{diffHtml(bTextAll.length < 400 ? bTextAll : "", vp.text)}}</div>`;
          return `<div class="para-item">${{inner}}</div>`;
        }}).join("");
        html += actionsHtml(`blk::${{v.id}}::${{blk.id}}`, `${{v.label}}·${{blk.title}}`, "留评论：喜欢改在哪 / 不喜欢改在哪");
        html += `</td>`;
      }}
    }});
    html += `</tr>`;
  }});

  html += `</tbody></table></div>`;
  return html;
}}

function renderSentenceView(vid) {{
  const v = DATA.variants.find(x => x.id === vid);
  if (!v) return "";
  let html = `<div class="sent-wrap">`;
  DATA.blocks.forEach((blk, bi) => {{
    const pairs = (DATA.sentMaps[blk.id] && DATA.sentMaps[blk.id][vid]) || [];
    html += `<div class="sent-blk"><div class="sent-blk-hdr"><span>结构块 ${{bi+1}} · ${{esc(blk.title)}}（逐句精对：${{esc(DATA.baseLabel)}} ↔ ${{esc(v.label)}}）</span><span style="font-size:11.5px;color:#fde68a;">共 ${{pairs.length}} 组句子</span></div><table class="sent-tbl">`;
    pairs.forEach((pair, si) => {{
      const badge = pair.status === "same" ? '<span class="nm-badge same">未改</span>'
        : pair.status === "del" ? '<span class="nm-badge del">已删去</span>'
        : pair.status === "add" ? '<span class="nm-badge add">新增句</span>'
        : (pair.vars.length > 1 ? `<span class="nm-badge split">拆成 ${{pair.vars.length}} 句 · 相似度 ${{Math.round(pair.sim*100)}}%</span>`
          : `<span class="nm-badge merge">改写 · 相似度 ${{Math.round(pair.sim*100)}}%</span>`);
      const rightTxt = pair.vars.length ? pair.vars.map(s => `<div style="margin-bottom:4px;">${{diffHtml(pair.base, s)}}</div>`).join("") : `<div style="color:#991b1b;font-size:12.5px;">（本版未保留此句）</div>`;
      const key = `sent::${{vid}}::${{blk.id}}::${{si}}`;
      html += `<tr>
        <td>${{pair.base ? `<span class="para-tag">原句${{si+1}}</span>${{esc(pair.base)}}` : '<span style="color:#6b7280;font-size:12px;">（原稿无对应句）</span>'}}</td>
        <td class="${{pair.status==='del'?'cell-del':(pair.status==='add'?'cell-add':'')}}">${{badge}}${{rightTxt}}${{actionsHtml(key, `${{v.label}}·${{blk.title}}·句${{si+1}}`, "喜欢/不喜欢这句改在哪里？")}}</td>
      </tr>`;
    }});
    html += `</table></div>`;
  }});
  html += `</div>`;
  return html;
}}

function render() {{
  document.getElementById("pageTitle").textContent = DATA.title;
  document.getElementById("pageSub").textContent = DATA.subtitle;
  document.getElementById("colToggles").innerHTML = DATA.variants.map(v =>
    `<span class="chip ${{visibleCols.has(v.id)?'on':''}}" onclick="toggleCol('${{v.id}}')">${{esc(v.label)}}</span>`
  ).join("");
  document.getElementById("modeBar").innerHTML =
    `<span style="color:var(--muted);font-weight:600;">视图切换：</span>` +
    `<span class="mode-pill ${{mode==='blocks'?'on':''}}" onclick="switchMode('blocks')">Excel 冻结首列 · 结构块 N:M 对齐（全部版本）</span>` +
    DATA.variants.map(v => `<span class="mode-pill ${{mode===v.id?'on':''}}" onclick="switchMode('${{v.id}}')">逐句精对：${{esc(v.label)}}</span>`).join("");

  document.getElementById("mainArea").innerHTML = mode === "blocks" ? renderBlocksView() : renderSentenceView(mode);
  updateStickyOffset();
  updateStats();
  enableDragScroll();
}}

function enableDragScroll() {{
  const wrap = document.getElementById("sheetWrap");
  if (!wrap) return;
  let down = false, startX = 0, scrollL = 0;
  wrap.onmousedown = e => {{
    if (["INPUT","TEXTAREA","BUTTON"].includes(e.target.tagName)) return;
    if (window.getSelection && window.getSelection().toString()) return;
    down = true; startX = e.pageX - wrap.offsetLeft; scrollL = wrap.scrollLeft; wrap.classList.add("dragging");
  }};
  window.onmouseup = () => {{ down = false; if (wrap) wrap.classList.remove("dragging"); }};
  wrap.onmousemove = e => {{
    if (!down) return;
    e.preventDefault();
    wrap.scrollLeft = scrollL - (e.pageX - wrap.offsetLeft - startX) * 1.1;
  }};
}}

function exportJsonl() {{
  const lines = Object.values(state.marks).filter(x => x.mark || (x.comment||'').trim()).map(x => JSON.stringify({{
    schema: "lawyerh-rewrite-feedback-v2", workbench: DATA.title, ...x, ts: new Date().toISOString()
  }}));
  if (!lines.length) {{ toast("还没有标记或评论"); return; }}
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\\n") + "\\n"], {{ type: "application/jsonl;charset=utf-8" }}));
  a.download = "rewrite_feedback_v2.jsonl"; a.click();
  toast(`已导出 ${{lines.length}} 条 JSONL`);
}}
function exportMd() {{
  const items = Object.values(state.marks).filter(x => x.mark || (x.comment||'').trim());
  let md = `# ${{DATA.title}} — 结构与逐句复盘\\n\\n- 基准原稿：${{DATA.baseLabel}}（${{DATA.base.words}} 字）\\n- 标注条目：${{items.length}} 条\\n\\n`;
  items.forEach(x => {{ md += `- **[${{x.label}}]** 标记：${{x.mark || '仅评论'}}${{x.comment ? ' ｜ 评论：' + x.comment : ''}}\\n`; }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([md], {{ type: "text/markdown;charset=utf-8" }}));
  a.download = "rewrite_review_v2.md"; a.click();
  toast("已导出复盘 MD");
}}

render();
</script>
</body>
</html>"""


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 lawyerh-rewrite-workbench v2.0（结构块 N:M 对齐 + 逐句精对）")
    ap.add_argument("--base", required=True, help="基准原稿，格式 标签:文件路径 或 文件路径")
    ap.add_argument("--variant", action="append", required=True, help="改写稿（可多次传入），格式 标签:文件路径")
    ap.add_argument("--align-json", default="", help="可选：AI 生成的语义结构 N:M 对齐 JSON（不传则自动按标题与相似度聚类）")
    ap.add_argument("--title", default="lawyerh 改写对比工作台 v2.0")
    ap.add_argument("--subtitle", default="最左列冻结原始底稿，结构块支持 N:M 合并对齐（原多段↔改一段放同一空间），可一键切逐句精对")
    ap.add_argument("--store-key", default="lawyerh-rewrite-wb-v2")
    ap.add_argument("--out", required=True, help="输出 HTML 路径")
    args = ap.parse_args()

    b_label, b_path = parse_label_path(args.base)
    base_doc = split_blocks(b_path.read_text(encoding="utf-8"))

    variants = []
    for idx, spec in enumerate(args.variant, 1):
        vl, vp = parse_label_path(spec)
        doc = split_blocks(vp.read_text(encoding="utf-8"))
        variants.append({
            "id": f"v{idx}",
            "label": vl,
            "title": doc["title"],
            "words": doc["words"],
            "raw_body": doc["raw_body"],
            "paras": doc["paras"],
        })

    if args.align_json and Path(args.align_json).exists():
        amap = json.loads(Path(args.align_json).read_text(encoding="utf-8"))
        blocks = amap["blocks"]
        align_mode = f"align-json ({len(blocks)} blocks)"
    else:
        blocks = auto_structure_blocks(base_doc["paras"], variants)
        align_mode = f"auto ({len(blocks)} blocks)"

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(build_html(args.title, args.subtitle, b_label, base_doc, variants, blocks, args.store_key), encoding="utf-8")
    print(f"BUILT v2 WORKBENCH: {out_p} ({out_p.stat().st_size:,} bytes, {align_mode}, 1 base + {len(variants)} variants)")


if __name__ == "__main__":
    main()
