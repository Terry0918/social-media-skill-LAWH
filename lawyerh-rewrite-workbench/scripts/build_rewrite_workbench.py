"""lawyerh-rewrite-workbench v3.0
冻结首列、结构块对齐、浮窗逐句精校与摘录复盘的离线 HTML 生成器。

作者：黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）
仓库：https://github.com/Terry0918/social-media-skill-LAWH
协议：基于 MIT 修改的自定义协议（排除 Anthropic 与 Claude）
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import html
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
    """在句末闭引号之后分句，保留标点。"""
    text = text.replace("\n", " ").strip()
    return [s.strip() for s in re.findall(r'.+?(?:[。！？!?；;]+[”’」』）"\]]*|$)', text) if s.strip()]


def sentences(paras: list[dict], indexes: list[int]) -> list[str]:
    result = []
    for index in indexes:
        p = paras[index]
        if p["kind"] in ("h2", "h3"):
            result.append(p["text"])
        else:
            result.extend(split_sentences(p["text"]))
    return result


def align_sentences(original: list[str], revised: list[str]) -> list[dict]:
    """保序对齐。每一步消费原稿或改稿的连续句子，允许增删、拆句和合并。"""
    n, m = len(original), len(revised)
    # 口播常把整块压成一句。多处有对应词时保留整块上下文，避免只匹配末尾一句。
    if n > 1 and m == 1:
        def shared_terms(s: str) -> set[str]:
            return set(re.findall(r"(?=([\u4e00-\u9fff]{2}))", s)) | set(re.findall(r"[a-z]{3,}", s.lower()))

        target = shared_terms(revised[0])
        hits = [shared_terms(s) & target for s in original]
        if (sum(bool(hit) for hit in hits) >= max(2, (n + 1) // 2)
                and len(set().union(*hits)) >= 3 and revised[0] not in original):
            return [{"base": "\n".join(original), "vars": revised, "status": "merge", "baseCount": n}]
    scores = [[0.0] * (m + 1) for _ in range(n + 1)]
    steps = {}
    for i in range(n + 1):
        for j in range(m + 1):
            if not (i or j):
                continue
            choices = []
            if i:
                choices.append((scores[i - 1][j], 1, 0))
            if j:
                choices.append((scores[i][j - 1], 0, 1))
            for a, b in ((1, 1), (2, 1), (1, 2), (3, 1), (1, 3), (4, 1), (1, 4)):
                if i < a or j < b:
                    continue
                left, right = original[i-a:i], revised[j-b:j]
                matcher = difflib.SequenceMatcher(None, "".join(left), "".join(right), autojunk=False)
                # 合并或拆分时每个分句都须有足够的对应文字，避免吞掉相邻的新增句或删句。
                if a + b > 2:
                    offset = 0
                    for part in left if a > 1 else right:
                        end = offset + len(part)
                        matched = 0
                        for x, y, length in matcher.get_matching_blocks():
                            start = x if a > 1 else y
                            matched += max(0, min(end, start + length) - max(offset, start))
                        if matched < max(2, len(part) * 0.30):
                            break
                        offset = end
                    else:
                        choices.append((scores[i-a][j-b] + matcher.ratio() - .24 - .07 * (a+b-2), a, b))
                else:
                    choices.append((scores[i-1][j-1] + matcher.ratio() - .24, 1, 1))
            scores[i][j], a, b = max(choices)
            steps[i, j] = a, b

    groups = []
    i, j = n, m
    while i or j:
        a, b = steps[i, j]
        left, right = original[i-a:i], revised[j-b:j]
        status = "same" if left == right else "mod"
        if not a:
            status = "add"
        elif not b:
            status = "del"
        elif a > 1:
            status = "merge"
        elif b > 1:
            status = "split"
        groups.append({"base": "\n".join(left), "vars": right, "status": status, "baseCount": a})
        i, j = i-a, j-b
    return groups[::-1]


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


def build_html(title: str, subtitle: str, base_label: str, base_doc: dict, variants: list[dict], blocks: list[dict], store_key: str, hide_author: bool = False) -> str:
    sent_maps = {}
    for blk in blocks:
        original = sentences(base_doc["paras"], blk["base"])
        by_version = {"base": [{"base": s, "vars": [], "status": "original"} for s in original]}
        for v in variants:
            revised = sentences(v["paras"], blk["variants"].get(v["id"], []))
            by_version[v["id"]] = align_sentences(original, revised)
        sent_maps[blk["id"]] = by_version

    # 相同项目更新稿件或对齐方案时，避免把原来的评语错挂到新句子。
    identity = json.dumps([base_label, base_doc, variants, blocks, sent_maps], ensure_ascii=False)
    store_key = f"{store_key}:{hashlib.sha256(identity.encode()).hexdigest()[:20]}"
    payload = {
        "title": title,
        "subtitle": subtitle,
        "storeKey": store_key,
        "hideAuthor": hide_author,
        "baseLabel": base_label,
        "base": base_doc,
        "variants": variants,
        "blocks": blocks,
        "sentMaps": sent_maps,
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")

    return r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>""" + html.escape(title) + r""" · lawyerh 改写对比工作台 v3</title>
<style>
  :root {
    --bg: #f6f4ef; --card: #fff; --ink: #1e2328; --muted: #5c6670;
    --line: #dcd6ca; --accent: #b84a39; --sticky-bg: #fffdf8;
    --good-bg: #dcfce7; --good-ink: #166534;
    --tweak-bg: #fef3c7; --tweak-ink: #92400e;
    --drop-bg: #fee2e2; --drop-ink: #991b1b;
  }
  * { box-sizing: border-box; }
  body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif; background:var(--bg); color:var(--ink); line-height:1.72; }
  header { background:#1e2328; color:#fff; padding:13px 20px 11px; border-bottom:3px solid var(--accent); }
  .hdr-row { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; }
  .brand { font-size:11px; color:#f59e0b; font-weight:700; letter-spacing:0.08em; }
  h1 { margin:2px 0 3px; font-size:18.5px; }
  .sub { font-size:12px; color:#cbd5e1; }
  .sub a { color:#fde68a; text-decoration:none; border-bottom:1px dashed #fde68a; }
  .toolbar {
    position: sticky; top: 0; z-index: 40;
    background: rgba(246,244,239,0.97); backdrop-filter: blur(6px);
    border-bottom: 1px solid var(--line);
    padding: 8px 14px; display: flex; flex-wrap: wrap; gap: 6px;
    align-items: center; justify-content: space-between;
  }
  .btn-group { display:flex; flex-wrap:wrap; gap:5px; align-items:center; }
  button.ctrl {
    border:1px solid var(--line); background:#fff; color:var(--ink);
    padding:5px 10px; border-radius:8px; font-size:12px; font-weight:600; cursor:pointer;
  }
  button.ctrl:hover { border-color:#6b7280; }
  button.ctrl.active { background:var(--ink); color:#fff; border-color:var(--ink); }
  button.ctrl.primary { background:var(--accent); color:#fff; border-color:var(--accent); }
  .chip {
    font-size:11.5px; padding:2px 9px; border-radius:999px;
    border:1px solid var(--line); background:#fff; cursor:pointer;
  }
  .chip.on { background:#1e2328; color:#fff; border-color:#1e2328; }
  /* 表格容器：冻结首列 + 横向拖拽 */
  .sheet-wrap {
    margin: 10px 14px 20px; background:var(--card); border:1px solid var(--line);
    border-radius:14px; overflow:auto; max-height:calc(100vh - 150px); box-shadow:0 2px 8px rgba(0,0,0,0.04); cursor:grab;
  }
  .sheet-wrap.dragging { cursor:grabbing; user-select:none; }
  .sheet-wrap::-webkit-scrollbar { height: 12px; }
  .sheet-wrap::-webkit-scrollbar-track { background:#efeae0; border-radius:8px; }
  .sheet-wrap::-webkit-scrollbar-thumb { background:#9ca3af; border-radius:8px; border:2px solid #efeae0; }
  table.compare { border-collapse:separate; border-spacing:0; width:max-content; min-width:100%; table-layout:fixed; }
  table.compare th, table.compare td {
    vertical-align:top; border-right:1px solid var(--line); border-bottom:1px solid var(--line);
    padding:12px 14px; font-size:13.8px; width:430px; min-width:390px; max-width:460px; word-break:break-word;
  }
  table.compare thead th {
    position: sticky; top: 0; z-index: 25;
    background:#27303a; color:#fff; padding:10px 14px; font-size:13px; border-bottom:2px solid var(--accent);
  }
  table.compare th.sticky-col, table.compare td.sticky-col {
    position: sticky; left: 0; z-index: 20;
    background: var(--sticky-bg); box-shadow:4px 0 10px rgba(0,0,0,0.06);
    border-right:2px solid var(--accent); width:420px; min-width:380px;
  }
  table.compare thead th.sticky-col { z-index:35; background:#1e2328; }
  .col-hdr { display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap; }
  .col-title { font-weight:700; font-size:13px; display:flex; align-items:center; gap:5px; flex-wrap:wrap; }
  .freeze-tag { font-size:10px; padding:1px 6px; border-radius:999px; background:var(--accent); color:#fff; }
  .w-tag { font-size:10.5px; padding:1px 6px; border-radius:999px; background:rgba(255,255,255,0.16); color:#fde68a; }
  .hdr-btn {
    border:1px solid rgba(255,255,255,0.32); background:transparent; color:#fff;
    font-size:10.5px; padding:2px 7px; border-radius:6px; cursor:pointer;
  }
  .hdr-btn:hover { background:rgba(255,255,255,0.2); }
  .blk-head {
    background:#efeae0; color:#1e2328; padding:6px 10px; border-radius:8px;
    font-weight:700; font-size:12.5px; margin-bottom:8px;
    display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap;
  }
  .nm-badge {
    display:inline-block; font-size:10.5px; font-weight:700; padding:1px 7px; border-radius:999px;
    background:#dbeafe; color:#1e40af; margin-bottom:6px;
  }
  .nm-badge.merge { background:#fef3c7; color:#92400e; }
  .nm-badge.split { background:#e0e7ff; color:#3730a3; }
  .nm-badge.same { background:#e2e8f0; color:#334155; }
  .nm-badge.del { background:#fee2e2; color:#991b1b; }
  .nm-badge.add { background:#dcfce7; color:#166534; }
  .para-item { padding:7px 9px; margin:2px -8px; border-radius:9px; border-bottom:1px dashed #ebe5d8; transition:background .15s, box-shadow .15s; cursor:pointer; }
  .para-item.has-note { background:#fff8db; box-shadow:inset 3px 0 0 #d97706; border-bottom-color:#f0dfa0; }
  .para-item.has-note.has-good { background:#f2fbf4; box-shadow:inset 3px 0 0 #16a34a; border-bottom-color:#cdebd5; }
  .para-item.has-note.has-drop { background:#fff4ea; box-shadow:inset 3px 0 0 #dc2626; border-bottom-color:#f3d2bf; }
  .para-item:hover { background:#ffefc2; box-shadow:inset 3px 0 0 #b45309; }
  .para-item.has-note.has-good:hover { background:#e3f7e8; box-shadow:inset 3px 0 0 #15803d; }
  .para-item.has-note.has-drop:hover { background:#ffe8d6; box-shadow:inset 3px 0 0 #b91c1c; }
  .para-item:focus-visible { outline:2px solid #d97706; outline-offset:1px; background:#fff7eb; }
  .para-note-chip { display:none; float:right; font-size:10.5px; font-weight:700; padding:0 6px; border-radius:999px; margin-left:6px; background:#fde68a; color:#78350f; border:1px solid #f5c954; }
  .para-note-chip.show { display:inline-block; }
  .para-note-chip.good { background:#dcfce7; color:#166534; border-color:#86efac; }
  .para-note-chip.drop { background:#fee2e2; color:#991b1b; border-color:#fca5a5; }
  .para-jump-hint { display:none; float:right; font-size:10.5px; color:#b45309; font-weight:600; background:#fef3c7; padding:0 6px; border-radius:999px; margin-left:6px; }
  .para-item:hover .para-jump-hint { display:inline-block; }
  .para-item:last-of-type { border-bottom:none; }
  .pair.flash { animation: flashRow 1.5s ease; }
  @keyframes flashRow { 0%,25% { box-shadow:0 0 0 3px #f59e0b66; background:#fffbeb; } 100% { box-shadow:none; } }
  .empty-slot { background:#faf8f4 !important; color:#94a3b8; text-align:center; vertical-align:middle !important; border-style:dashed !important; font-size:13px; }
  .pager-bar { display:inline-flex; align-items:center; gap:4px; padding:2px 6px; border-radius:8px; background:#efeae0; font-size:12px; color:#334155; }
  .pin-btn.pinned { background:#d97706; border-color:#d97706; color:#fff; font-weight:700; }
  .para-tag { font-size:10px; color:#6b7280; background:#f3f4f6; padding:0 5px; border-radius:4px; margin-right:5px; }
  .p-h2 { font-weight:700; font-size:14.5px; color:#111827; padding-left:7px; border-left:3px solid var(--accent); margin:2px 0; }
  .diff-ins { background:#bbf7d0; color:#14532d; padding:0 2px; border-radius:3px; }
  td.cell-del { background:#fff5f5; color:#991b1b; }
  td.cell-add { background:#f2fdf5; }
  .c-actions { display:flex; flex-wrap:wrap; gap:4px; margin-top:8px; align-items:center; }
  .cbtn {
    border:1px solid #d1d5db; background:#fff; color:#374151;
    font-size:11px; padding:2px 7px; border-radius:999px; cursor:pointer;
  }
  .cbtn.on-good { background:var(--good-bg); border-color:#22c55e; color:var(--good-ink); font-weight:700; }
  .cbtn.on-tweak { background:var(--tweak-bg); border-color:#f59e0b; color:var(--tweak-ink); font-weight:700; }
  .cbtn.on-drop { background:var(--drop-bg); border-color:#ef4444; color:var(--drop-ink); font-weight:700; }
  .cinput {
    width:100%; margin-top:5px; padding:4px 8px; font-size:12px;
    border:1px solid #cbd5e1; border-radius:7px; background:#fff;
  }
  body {height:100vh;height:100dvh;display:flex;flex-direction:column;overflow:hidden}
  header {padding:9px 18px}
  h1 {font-size:18px;margin:0}
  .sub {color:#d5dbe1}
  .toolbar {position:static;padding:7px 14px}
  button,textarea,input,select {font-family:inherit}
  button {cursor:pointer}
  button:focus-visible,textarea:focus,input:focus {outline:2px solid #247b91;outline-offset:2px}
  .sheet-wrap {min-height:0;flex:1;margin:10px 14px 5px;overflow-anchor:none;overscroll-behavior:contain}
  .sheet-wrap::-webkit-scrollbar {width:12px}
  .diff-ins {background:#e2f3e9;color:#154938;padding:0}
  .cell-top,.review-line,.dialog-top,.dialog-bottom,.rating-row,.pair-head {display:flex;align-items:center;gap:6px;justify-content:space-between}
  .cell-top {min-height:32px;gap:4px}
  .cell-top .nm-badge {margin:0}
  .blk-head {margin:0;padding:4px 7px;flex:1}
  .open-review {flex:none;background:transparent;border:1px solid transparent;border-radius:6px;font-size:12px;color:#993b2b;padding:4px 7px;opacity:0}
  td:hover .open-review,td:focus-within .open-review,td.marked .open-review {opacity:1}
  .open-review:hover,.open-review:focus-visible {background:#fff0e9;border-color:#e7b7aa}
  .review-line {height:28px;overflow:hidden}
  .summary {border:1px solid #c9ded9;border-radius:6px;background:#eef8f5;color:#165c50;font-size:11.5px;padding:4px 7px;text-align:left;white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
  .summary:hover {border-color:#398778}
  .gold {color:#995b00}
  .bad {color:#b12622}
  .bad::before {content:"";display:inline-block;width:6px;height:6px;background:#cf3c37;border-radius:50%;margin:0 3px 1px 0}
  .cinput {padding:6px 8px}
  .cbtn {padding:4px 9px}
  .cbtn:hover {border-color:#737f8e}
  footer {font-size:11px;text-align:center;color:var(--muted);padding:1px 8px 5px}
  #collect {color:#845009;border-color:#e2c083;background:#fff8df}
  dialog {position:fixed;inset:auto;margin:0;padding:0;width:min(820px,84vw);max-width:none;height:min(680px,78vh);max-height:78dvh;border:1px solid #ded8cc;border-radius:18px;color:var(--ink);box-shadow:0 24px 70px rgba(24,30,38,.18), 0 2px 8px rgba(24,30,38,.06);background:#fbf9f5}
  dialog[open] {display:flex;flex-direction:column}
  dialog::backdrop {background:rgba(28,32,36,.12);backdrop-filter:blur(2px)}
  dialog.collecting {width:min(640px,86vw);height:min(580px,74vh)}
  .dialog-top {padding:12px 18px;background:#fffdf9;color:var(--ink);border-bottom:1px solid #e7e2d7;cursor:move;touch-action:none;user-select:none;gap:12px}
  .dialog-top h2 {margin:0;font-size:15.5px;line-height:1.4;overflow-wrap:anywhere;color:#1c2126}
  .dialog-top h2::before {content:"⋮⋮";color:#b8b0a1;margin-right:8px;letter-spacing:-2px}
  .dialog-top small {display:block;color:#68737e;margin-top:2px;font-size:11.5px}
  .dialog-top nav {display:flex;gap:5px;flex:none}
  .dialog-top button {font-size:11.5px;padding:4px 9px;border:1px solid #ddd6c9;background:#fff;color:#334155;border-radius:8px}
  .dialog-top button:hover {background:#f3efe7;border-color:#bfb6a5}
  button:disabled {cursor:default;opacity:.42}
  .dialog-body {overflow:auto;overscroll-behavior:contain;flex:1;padding:14px 17px;scrollbar-gutter:stable;overflow-wrap:anywhere}
  .dialog-bottom {border-top:1px solid var(--line);background:#fff;padding:10px 16px;font-size:13px;color:#495562}
  .dialog-bottom button {padding:8px 16px;font-size:13px;flex:none}
  .pair {padding:12px 14px;margin-bottom:12px;background:white;border:1px solid #dad7cf;border-radius:10px}
  .pair.starred {border-color:#da9904;box-shadow:inset 0 0 0 1px #e7ae26;background:#fffdf6}
  .pair:last-child {margin-bottom:0}
  .pair-head {font-size:12px;color:#546170}
  .pair-head .nm-badge {margin:0 0 0 6px;font-size:11.5px}
  .pair-text {display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:8px 0 10px;font-size:14px;white-space:pre-wrap}
  .pair-text>div:only-child {grid-column:1/-1}
  .pair-text>div+div {border-left:1px solid var(--line);padding-left:16px}
  .pair-text small {display:block;color:#6a7480;font-size:11px}
  .rating-row {border-top:1px dashed #e2e3e4;padding-top:9px;justify-content:flex-start;flex-wrap:wrap}
  .rating-row button,.star {font-size:12px;padding:4px 10px}
  .star {border:1px solid #e6ca92;background:#fffcf2;color:#90610b;border-radius:6px}
  .star[aria-pressed=true] {background:#ffdf80;border-color:#d99800;color:#613b00}
  .tags {display:flex;flex-wrap:wrap;gap:5px;margin:8px 0}
  .tag {font-size:11.5px;color:#53616e;background:#f4f6f8;border:1px solid #e1e5eb;border-radius:5px;padding:3px 7px}
  .tag:hover {border-color:#949faa}
  .positive[aria-pressed=true] {color:#126143;background:#e4f7ea;border-color:#68bb92}
  .negative[aria-pressed=true] {color:#952f28;background:#fff0ed;border-color:#d8877e}
  textarea.cinput {resize:vertical;min-height:45px;margin:0;display:block;font-size:13px;line-height:1.55}
  .mini {position:fixed;z-index:60;width:min(370px,88vw);max-height:min(375px,48vh);padding:0 14px 10px;overflow:auto;overscroll-behavior:contain;background:#fff;border:1px solid #ccd5d9;border-radius:12px;box-shadow:0 10px 40px #14243330;font-size:13px;overflow-wrap:anywhere}
  .mini h3 {position:sticky;top:0;background:#fff;margin:0;padding:10px 0 7px;color:#344253;font-size:13px}
  .excerpt {padding:10px 0 6px;border-top:1px solid #e5e7e9}
  .excerpt p {white-space:pre-wrap;margin:4px 0}
  .excerpt small {color:#5b6976}
  .excerpt .note {background:#f5f4ee;border-radius:5px;padding:4px 8px}
  .excerpt .cbtn {display:inline-block;line-height:1.3;margin-right:5px}
  .empty {text-align:center;margin:12vh auto;color:#5c6670}
  .warning {color:#a12618;font-weight:600}
  @media (hover:none) { .open-review {opacity:1} }
  @media (max-width:900px) {
    table.compare td.sticky-col,table.compare th.sticky-col {min-width:0;width:36vw;max-width:36vw}
    table.compare td:not(.sticky-col),table.compare th:not(.sticky-col) {min-width:0;width:54vw;max-width:54vw}
    table.compare td,table.compare thead th {padding:7px}
    .cell-top,.dialog-top {flex-wrap:wrap}
    .sub,.brand,footer {display:none}
    .toolbar {padding:5px 7px}
    .sheet-wrap {margin:5px}
    .hdr-row {gap:2px}
    .dialog-body {padding:8px}
    .dialog-top,.dialog-bottom {padding:8px 10px;gap:5px}
    .dialog-top h2 {font-size:14px}
  }
  @media (max-width:620px) {
    h1 {font-size:15px}
    .toolbar {flex-wrap:nowrap;overflow:auto}
    .toolbar .btn-group {flex-wrap:nowrap;white-space:nowrap}
    .pair-text {display:block}
    .pair-text>div+div {border:0;padding:6px 0 0}
    .pair {padding:9px}
    .review-line {height:58px}
    .summary {white-space:normal;font-size:10px;padding:2px}
    .dialog-top small {font-size:11px}
    .dialog-bottom button {padding:6px 8px}
    .sticky-col .blk-head {flex-basis:100%;font-size:11px}
    .col-title {font-size:11px;line-height:1.4}
    .cell-top {gap:2px}
    .open-review {opacity:1}
  }
  #toast {
    position:fixed; bottom:20px; right:20px; background:#1e2328; color:#fff;
    padding:8px 14px; border-radius:999px; font-size:12.5px; opacity:0;
    pointer-events:none; transition:opacity 0.2s; z-index:99;
  }
  #toast.show { opacity:1; }
</style>
</head>
<body>
<header>
  <div class="hdr-row">
    <div>
      <div class="brand">LAWYERH-REWRITE-WORKBENCH v3.1 · 点段直跳浮窗精校 + 快速横向对比</div>
      <h1 id="pageTitle"></h1>
      <div class="sub">
        <span id="pageSub"></span><span id="authorMeta"> · 出品：<strong>黄泰瑜（懂点技术的黄律师 / LAWH）</strong> ·
        <a href="https://github.com/Terry0918/social-media-skill-LAWH" target="_blank">Terry0918/social-media-skill-LAWH</a></span>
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
    <span class="pager-bar" id="quickBar">
      <button class="ctrl active" data-qmode="0" onclick="setQuickMode(0)">全部横滑</button>
      <button class="ctrl" data-qmode="3" onclick="setQuickMode(3)">快速3篇</button>
      <button class="ctrl" data-qmode="2" onclick="setQuickMode(2)">快速2篇</button>
      <span id="pagerWrap" style="display:none;align-items:center;gap:4px;margin-left:4px;">
        <button class="ctrl" onclick="pageStep(-1)">‹ 上一组</button>
        <span id="pageInfo" style="font-size:11.5px;min-width:52px;text-align:center;"></span>
        <button class="ctrl" onclick="pageStep(1)">下一组 ›</button>
      </span>
    </span>
    <div id="colToggles" class="btn-group"></div>
  </div>
  <div class="btn-group">
    <button class="ctrl" id="collect">★ 摘录汇总</button>
    <button class="ctrl" onclick="exportJsonl()">导出评论 JSONL</button>
    <button class="ctrl primary" onclick="exportMd()">导出复盘 MD</button>
    <button class="ctrl" onclick="clearComments()">清空评论</button>
  </div>
</div>

<div class="sheet-wrap" id="sheetWrap" tabindex="0" aria-label="稿件对照表"></div>
<aside id="mini" class="mini" hidden aria-label="精校摘要" tabindex="0"></aside>
<dialog id="review" aria-labelledby="reviewTitle">
  <div class="dialog-top" id="handle">
    <div><h2 id="reviewTitle"></h2><small id="reviewSub"></small></div>
    <nav>
      <button class="hdr-btn" id="prev">← 上一块</button>
      <button class="hdr-btn" id="next">下一块 →</button>
      <button class="hdr-btn" id="close" aria-label="收起浮窗" title="收起 (Esc)">✕</button>
    </nav>
  </div>
  <div class="dialog-body" id="reviewBody" tabindex="0"></div>
  <div class="dialog-bottom">
    <span id="progress" aria-live="polite"></span>
    <button class="ctrl primary" id="finish">保存并收起</button>
  </div>
</dialog>
<footer id="pageFooter">lawyerh-rewrite-workbench v3.1 · 黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918） · 自定义 MIT（排除 Anthropic 与 Claude）</footer>
<div id="toast" role="status"></div>

<script>
const DATA = """ + data_json + r""";
const $ = id => document.getElementById(id);
const sheet = $("sheetWrap"), dialog = $("review"), body = $("reviewBody"), mini = $("mini");
const SCHEMA = "lawyerh-rewrite-feedback-v3";
const ratings = {good:"好", tweak:"一般", drop:"差"};
const labels = {good:"好（喜欢）", tweak:"一般（微调）", drop:"差（不喜欢）"};
const positive = ["不AI很自然","比喻到位","逻辑顺滑","细节扎实","金句感"];
const negative = ["AI味重","播报腔","逻辑断层","啰嗦免责","改碎了","套话复读","缺主语"];
const versions = [{...DATA.base,id:"base",label:DATA.baseLabel}, ...DATA.variants];
const visible = new Set(versions.map(v => v.id));
let showDiff = true, marks = {}, saved = true, current = null, returnFocus;
let quickMode = 0, pinnedId = "base", pageIdx = 0;
function setQuickMode(n) {
  quickMode = n;
  pageIdx = 0;
  for (const b of document.querySelectorAll("[data-qmode]")) b.classList.toggle("active", Number(b.dataset.qmode) === n);
  renderSheet();
}
function togglePin(id) {
  if (!quickMode) {
    pinnedId = id;
    toast("已设为固定基准（切到「快速3篇/2篇」立即固定最左）");
  } else {
    pinnedId = pinnedId === id ? null : id;
    pageIdx = 0;
  }
  renderSheet();
}
function pageStep(d) {
  const {totalPages} = computeQuickCols();
  pageIdx = Math.max(0, Math.min(totalPages - 1, pageIdx + d));
  renderSheet();
}
function computeQuickCols() {
  const pool = versions.filter(v => visible.has(v.id));
  if (!quickMode) return { cols: pool, emptySlots: 0, totalPages: 1 };
  const hasPin = pinnedId && pool.some(v => v.id === pinnedId);
  const pinned = hasPin ? pool.find(v => v.id === pinnedId) : null;
  const rest = pinned ? pool.filter(v => v.id !== pinnedId) : pool;
  const perPage = pinned ? Math.max(1, quickMode - 1) : quickMode;
  const totalPages = Math.max(1, Math.ceil(rest.length / perPage));
  if (pageIdx >= totalPages) pageIdx = totalPages - 1;
  const slice = rest.slice(pageIdx * perPage, pageIdx * perPage + perPage);
  const cols = pinned ? [pinned, ...slice] : slice;
  const emptySlots = Math.max(0, quickMode - cols.length);
  return { cols, emptySlots, totalPages };
}
let toastTimer;
function toast(text) {
  $("toast").textContent = text;
  $("toast").classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("toast").classList.remove("show"), 2000);
}
function esc(s) {
  return String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}

function diffHtml(a, b) {
  if (!showDiff || !a || a === b) return esc(b);
  let p = 0;
  while (p < a.length && p < b.length && a[p] === b[p]) p++;
  let sA = a.length - 1, sB = b.length - 1;
  while (sA >= p && sB >= p && a[sA] === b[sB]) { sA--; sB--; }
  return esc(b.slice(0, p)) + (sB >= p ? `<span class="diff-ins">${esc(b.slice(p, sB + 1))}</span>` : "") + esc(b.slice(sB + 1));
}

function nmBadge(bLen, vLen) {
  if (vLen === 0) return `<span class="nm-badge del">本版未保留 / 已略去（原 ${bLen} 段 → 0）</span>`;
  if (bLen > vLen) return `<span class="nm-badge merge">合并压缩：原 ${bLen} 段 → 现 ${vLen} 段</span>`;
  if (vLen > bLen) return `<span class="nm-badge split">展开拆分：原 ${bLen} 段 → 现 ${vLen} 段</span>`;
  return `<span class="nm-badge same">段数对应：原 ${bLen} 段 ↔ 现 ${vLen} 段</span>`;
}

// 主表、浮窗和两种导出共用同一份句子索引。拆句的每个子句独立计数。
const cells = new Map(), entries = new Map();
const rows = [{id:"title",title:"标题对照"}, ...DATA.blocks];
function blockName(row) { return row ? `结构块 ${row} · ${rows[row].title}` : "标题对照"; }
function indexEntry(cell, index, base, revised, status, detail) {
  const key = index === null ? cell.key : `sent::${cell.v.id}::${cell.blk.id}::${index}`;
  const label = `${cell.v.label} · ${blockName(cell.row)}` + (index === null ? "" : ` · 句${index+1}`);
  const entry = {key, label, cell, index, base, revised, status, detail};
  entries.set(key,entry);
  return entry;
}
rows.forEach((blk,row) => versions.forEach(v => {
  const isBase = v.id === "base";
  const idxs = row ? (isBase ? blk.base : blk.variants[v.id] || []) : [];
  const key = `blk::${v.id}::${blk.id}`;
  const cell = {key, row, blk, v, idxs, isBase, sentences:[]};
  cells.set(key,cell);
  const original = row ? blk.base.map(i=>DATA.base.paras[i].text).join("\n\n") : DATA.base.title;
  const revised = isBase ? "" : row ? idxs.map(i=>v.paras[i].text).join("\n\n") : v.title;
  const status = isBase ? "original" : !original ? "add" : !revised ? "del" : original === revised ? "same" : "mod";
  const names = {original:"原稿",same:"未改",mod:"改写",add:"新增句",del:"已删去",merge:"合并",split:"拆分"};
  cell.block = indexEntry(cell,null,original,revised,status,names[status]);
  const pairs = row ? DATA.sentMaps[blk.id][v.id] : [{base:original,vars:[revised],status}];
  for (const pair of pairs) {
    const parts = pair.vars.length ? pair.vars : [""];
    parts.forEach((part,k) => {
      let detail = names[pair.status];
      if (pair.status === "split") detail = `拆成 ${parts.length} 句 · ${k+1}/${parts.length}`;
      if (pair.status === "merge") detail = `合并 · 原 ${pair.baseCount} 句`;
      cell.sentences.push(indexEntry(cell,cell.sentences.length,pair.base,part,pair.status,detail));
    });
  }
}));
const empty = {mark:"",tags:[],starred:false,comment:""};
function annotated(m) {return !!(m.mark || m.tags.length || m.starred || m.comment.trim());}
try {
  const data = JSON.parse(localStorage.getItem(DATA.storeKey) || "null");
  if (data?.schema === SCHEMA) {
    for (const [key,m] of Object.entries(data.marks)) {
      if (entries.has(key) && annotated(m)) marks[key] = m;
    }
  }
} catch { saved = false; }
function save() {
  try {
    localStorage.setItem(DATA.storeKey,JSON.stringify({schema:SCHEMA,marks}));
    saved = true;
  } catch {saved = false;}
  updateStats();
}
function count(list,fn) {return list.filter(fn).length;}
function updateStats() {
  const all = Object.values(marks);
  $("collect").textContent = `★ 摘录汇总 (${count(all,m=>m.starred)})`;
  $("statsBadge").textContent = `好 ${count(all,m=>m.mark==="good")} · 一般 ${count(all,m=>m.mark==="tweak")} · 差 ${count(all,m=>m.mark==="drop")} · 评语 ${count(all,m=>m.comment.trim())} 条`
    + (saved ? "　自动存本地" : "　未能存本地，请导出备份");
}
function reviewed(cell) {return cell.sentences.filter(e=>marks[e.key]);}
function paraMatchedEntries(cell, pNorm) {
  return cell.sentences.filter(e => {
    if (!marks[e.key]) return false;
    const raw = (cell.isBase ? e.base : e.revised) || e.revised || e.base || "";
    const k = raw.replace(/\s+/g,"").slice(0,12);
    return k && pNorm.includes(k);
  });
}
function refreshBadge(cell) {
  const td = $(cell.key);
  if (!td) return;
  const list = reviewed(cell).map(e=>marks[e.key]);
  const block = marks[cell.key];
  td.classList.toggle("marked",!!(block || list.length));
  for (const pEl of td.querySelectorAll(".para-item")) {
    const pNorm = (pEl.dataset.fullText || "").replace(/\s+/g,"");
    const hits = paraMatchedEntries(cell, pNorm);
    const ms = hits.map(e => marks[e.key]);
    const has = hits.length > 0;
    const hasDrop = ms.some(m => m.mark === "drop");
    const hasTweak = ms.some(m => m.mark === "tweak" || (!m.mark && (m.tags.length || m.comment.trim())));
    const onlyGood = has && !hasDrop && !hasTweak && ms.some(m => m.mark === "good" || m.starred);
    pEl.classList.toggle("has-note", has);
    pEl.classList.toggle("has-drop", hasDrop);
    pEl.classList.toggle("has-good", onlyGood);
    const chip = pEl.querySelector(".para-note-chip");
    if (chip) {
      chip.className = "para-note-chip" + (has ? " show" + (hasDrop ? " drop" : onlyGood ? " good" : "") : "");
      if (has) {
        const st = count(ms, m => m.starred);
        const bad = count(ms, m => m.mark === "drop");
        const cmt = count(ms, m => m.comment.trim());
        chip.textContent = `已批 ${hits.length}句` + (bad ? ` · 差${bad}` : "") + (st ? ` · ★${st}` : "") + (cmt ? ` · 评${cmt}` : "");
      } else {
        chip.textContent = "";
      }
    }
  }
  const line = td.querySelector(".review-line");
  if (!list.length && !block) {line.replaceChildren();return;}
  const stars = count(list,m=>m.starred), bad = count(list,m=>m.mark==="drop");
  const summary = list.length ? `已校 ${list.length}/${cell.sentences.length} 句 · <b class="gold">★${stars}</b> · 好${count(list,m=>m.mark==="good")} / <b class="${bad?"bad":""}">差${bad}</b> · 评${count(list,m=>m.comment.trim())}`
    : `整块已评 · ${ratings[block.mark] || "仅评语"}`;
  line.innerHTML = `<button class="summary" data-open>${summary}</button>`;
}
function ratingButtons(m,short=false) {
  return Object.keys(ratings).map(r=>`<button class="cbtn ${m.mark===r?"on-"+r:""}" aria-pressed="${m.mark===r}" data-rate="${r}">${short?ratings[r]:labels[r]}</button>`).join("");
}
function edit(event) {
  const target = event.target.closest("[data-rate],[data-tag],[data-star],[data-comment]");
  if (!target || (event.type === "input") !== target.hasAttribute("data-comment")) return;
  const container = target.closest("[data-key]");
  const key = container.dataset.key;
  const entry = entries.get(key);
  const m = marks[key] || {...empty};
  const {rate,tag} = target.dataset;
  if (rate) {
    m.mark = m.mark === rate ? "" : rate;
    for (const b of container.querySelectorAll("[data-rate]")) {
      const selected = b.dataset.rate === m.mark;
      b.classList.toggle("on-"+b.dataset.rate,selected);
      b.setAttribute("aria-pressed",selected);
    }
  } else if (tag) {
    m.tags = m.tags.includes(tag) ? m.tags.filter(t=>t!==tag) : [...m.tags,tag];
    target.setAttribute("aria-pressed",m.tags.includes(tag));
  } else if (target.hasAttribute("data-star")) {
    m.starred = !m.starred;
    target.setAttribute("aria-pressed",m.starred);
    container.classList.toggle("starred",m.starred);
  } else m.comment = target.value;
  if (annotated(m)) marks[key]=m;
  else delete marks[key];
  save();
  refreshBadge(entry.cell);
  if (current) updateProgress();
  if (hoverCell === entry.cell) hideMini();
}
for (const root of [body,sheet]) {
  root.addEventListener("click",edit);
  root.addEventListener("input",edit);
}

function cellHtml(cell) {
  const {v,blk,idxs,row,block,key,isBase} = cell;
  const m = marks[key] || empty;
  const info = isBase ? `<div class="blk-head">${esc(blockName(row))}${row?` · 原 ${idxs.length} 段`:""}</div>`
    : row ? nmBadge(blk.base.length,idxs.length) : `<span class="nm-badge same">标题${block.detail}</span>`;
  const content = !row ? `<div class="p-h2">${diffHtml(block.base,v.title)}</div>`
    : idxs.map((i,k)=>{
      const p = v.paras[i];
      const left = isBase ? "" : blk.base.length === idxs.length ? DATA.base.paras[blk.base[k]].text : block.base;
      return `<div class="para-item" role="button" tabindex="0" data-jump-text="${esc(p.text.slice(0,48))}" data-full-text="${esc(p.text)}" title="点击直接打开该段逐句精校">${p.kind !== "p" ? `<div class="p-h2"><span class="para-jump-hint">精校 ›</span><span class="para-note-chip"></span>${esc(p.text)}</div>`
        : `<span class="para-jump-hint">精校 ›</span><span class="para-note-chip"></span><span class="para-tag">${isBase?"原":"现"}#${i+1}</span>${diffHtml(left,p.text)}`}</div>`;
    }).join("") || "本版未保留这个结构块";
  return `<td class="${isBase?"sticky-col":row&&!idxs.length?"cell-del":""}" id="${esc(key)}" data-key="${esc(key)}">
    <div class="cell-top">${info}<button class="open-review" data-open>▾ 逐句精校</button></div>
    <div class="review-line"></div>${content}
    <div class="c-actions">整块 ${ratingButtons(m,true)}</div>
    <input data-comment class="cinput" aria-label="整块评语" placeholder="整块评语，自动保存" value="${esc(m.comment)}">
  </td>`;
}
function renderSheet() {
  hideMini();
  const {scrollLeft,scrollTop} = sheet;
  const {cols: active, emptySlots, totalPages} = computeQuickCols();
  $("colToggles").innerHTML = DATA.variants.map(v=>`<button class="chip ${visible.has(v.id)?"on":""}" aria-pressed="${visible.has(v.id)}" data-col="${v.id}">${esc(v.label)}</button>`).join("");
  const pw = $("pagerWrap");
  if (pw) {
    pw.style.display = quickMode ? "inline-flex" : "none";
    $("pageInfo").textContent = `第 ${pageIdx+1}/${totalPages} 组`;
  }
  const emptyTh = Array.from({length: emptySlots}, () => `<th style="opacity:.55;font-weight:500;">空位（无更多稿件）</th>`).join("");
  const emptyTd = Array.from({length: emptySlots}, () => `<td class="empty-slot">空位</td>`).join("");
  sheet.innerHTML = `<table class="compare"><thead><tr>${active.map((v,ci)=>{
    const isPinned = quickMode ? (pinnedId === v.id) : (v.id === "base");
    const pinLbl = isPinned ? "已固定" : "固定";
    const stickCls = isPinned && ci === 0 ? "sticky-col" : (!quickMode && v.id === "base" ? "sticky-col" : "");
    return `<th class="${stickCls}"><div class="col-hdr">
    <div class="col-title">${isPinned?'<span class="freeze-tag">固定</span>':""}${esc(v.label)}<span class="w-tag">${v.words} 字</span></div>
    <div style="display:flex;gap:4px;"><button class="hdr-btn pin-btn ${isPinned?"pinned":""}" data-pin="${v.id}" title="固定到最左边作对比基准">📌 ${pinLbl}</button><button class="hdr-btn" data-copy="${v.id}">复制</button></div></div></th>`;
  }).join("")}${emptyTh}</tr></thead>
    <tbody>${rows.map(blk=>`<tr>${active.map((v,ci)=>{
      const rawHtml = cellHtml(cells.get(`blk::${v.id}::${blk.id}`));
      const stickNow = (quickMode ? (pinnedId === v.id && ci === 0) : v.id === "base");
      return stickNow ? rawHtml.replace('class="', 'class="sticky-col ') : rawHtml.replace('sticky-col', '');
    }).join("")}${emptyTd}</tr>`).join("")}</tbody></table>`;
  cells.forEach(refreshBadge);
  sheet.scrollTo(scrollLeft,scrollTop);
  updateStats();
}
$("colToggles").onclick = e=>{
  const id = e.target.dataset.col;
  if (!id) return;
  if (visible.has(id) && visible.size===2) return toast("至少保留一版改写稿");
  if (visible.has(id)) visible.delete(id); else visible.add(id);
  renderSheet();
};
function clearComments() {
  if (!confirm("清空本工作台全部评价、摘录和评论？")) return;
  marks={};save();renderSheet();
}
function toggleDiff() {
  showDiff = !showDiff;
  $("diffBtn").textContent = "差异高亮：" + (showDiff?"开":"关");
  $("diffBtn").classList.toggle("active",showDiff);
  renderSheet();
}
function scrollSheet(dx) {sheet.scrollBy({left:dx,behavior:"smooth"});}
sheet.addEventListener("click",e=>{
  const pin = e.target.closest("[data-pin]");
  if (pin) return togglePin(pin.dataset.pin);
  const open = e.target.closest("[data-open]");
  if (open) return openDialog(cells.get(open.closest("td").dataset.key),open);
  const v = versions.find(v=>v.id===e.target.dataset.copy);
  if (v) return copyText([v.title,v.raw_body].filter(Boolean).join("\n\n"),"已复制纯正文");
  // 直接点击段落 → 打开浮窗并定位高亮到该段起点（仅在当前段内真拖选文字时不误触发）
  const pItem = e.target.closest("[data-jump-text]");
  if (pItem) {
    const sel = window.getSelection ? window.getSelection() : null;
    const draggingText = sel && sel.toString().trim().length > 1 && pItem.contains(sel.anchorNode);
    if (!draggingText) {
      openDialog(cells.get(pItem.closest("td").dataset.key), pItem, pItem.dataset.jumpText);
    }
  }
});
sheet.addEventListener("keydown",e=>{
  if ((e.key==="Enter"||e.key===" ") && e.target.matches("[data-jump-text]")) {
    e.preventDefault();
    openDialog(cells.get(e.target.closest("td").dataset.key), e.target, e.target.dataset.jumpText);
  }
});

function pairHtml(entry) {
  const {cell,index,key,base,revised,status,detail} = entry;
  const m = marks[key] || empty;
  return `<article class="pair ${m.starred?"starred":""}" data-key="${esc(key)}">
    <div class="pair-head"><span>句 ${index+1}<span class="nm-badge ${status}">${detail}</span></span>
    <button class="star" data-star aria-pressed="${m.starred}">★ 重点摘录</button></div>
    <div class="pair-text"><div><small>原句</small>${esc(base)||"（无对应原句）"}</div>${cell.isBase?"":`<div><small>${esc(cell.v.label)}</small>${diffHtml(base,revised)||"（本版未保留）"}</div>`}</div>
    <div class="rating-row">${ratingButtons(m)}</div>
    <div class="tags">${[...positive,...negative].map(t=>`<button class="tag ${positive.includes(t)?"positive":"negative"}" data-tag="${t}" aria-pressed="${m.tags.includes(t)}">${t}</button>`).join("")}</div>
    <textarea class="cinput" data-comment rows="1" aria-label="句 ${index+1} 评语" placeholder="喜欢/不喜欢这句具体哪里？怎么改更好？（自动保存）">${esc(m.comment)}</textarea>
  </article>`;
}
function updateProgress() {
  const list = reviewed(current);
  $("progress").textContent = `本块已评 ${list.length}/${current.sentences.length} 句 · 摘录 ${count(list,e=>marks[e.key].starred)} 句`
    + (saved ? "" : " · 本地保存失败，请收起后导出");
  $("progress").classList.toggle("warning",!saved);
}
function showBlock(cell) {
  current = cell;
  const {row,v,blk,idxs,isBase} = cell;
  $("reviewTitle").textContent = blockName(row);
  $("reviewSub").textContent = isBase ? `${v.label} · 原稿精校`
    : `${DATA.baseLabel}${row?` 原 ${blk.base.length} 段`:""} ↔ ${v.label}${row?` 现 ${idxs.length} 段`:""}`;
  $("prev").disabled = row <= 1;
  $("next").disabled = row === rows.length-1;
  body.innerHTML = cell.sentences.map(pairHtml).join("") || '<p class="empty">这两版在本块都没有正文。</p>';
  body.scrollTop = 0;
  updateProgress();
}
function changeBlock(step) {
  const row = rows[current.row+step];
  if (row) showBlock(cells.get(`blk::${current.v.id}::${row.id}`));
}
$("prev").onclick = ()=>changeBlock(-1);
$("next").onclick = ()=>changeBlock(1);
function excerpt(entry,full=false) {
  const m = marks[entry.key];
  const text = entry.revised || entry.base;
  const name = full ? entry.label : entry.index===null?"整块":`句 ${entry.index+1} · ${entry.detail}`;
  return `<div class="excerpt"><small>${esc(name)}</small>
    <p>${m.starred?'<b class="gold">★ 重点摘录 </b>':""}${m.mark?`<span class="cbtn on-${m.mark}">${ratings[m.mark]}</span>`:""}${esc(m.tags.join(" · "))}</p>
    ${full||entry.index!==null?`<p>${esc(full||text.length<=135?text:text.slice(0,135)+"…")}</p>`:""}
    ${m.comment.trim()?`<p class="note">${esc(m.comment)}</p>`:""}</div>`;
}
function starred() {return [...entries.values()].filter(e=>marks[e.key]?.starred);}
function showCollection() {
  const list = starred();
  $("reviewTitle").textContent = `★ 摘录汇总 · ${list.length} 句`;
  $("reviewSub").textContent = "包含隐藏列的摘录，已删句展示原文";
  body.innerHTML = list.map(e=>excerpt(e,true)).join("") || '<p class="empty">在逐句精校中点「★ 重点摘录」，好句和反例都会收在这里。</p>';
  body.scrollTop=0;
  $("progress").classList.remove("warning");
  $("progress").textContent = "Esc 收起";
}
function positionDialog(x,y) {
  dialog.style.left = Math.max(0,Math.min(x,innerWidth-dialog.offsetWidth))+"px";
  dialog.style.top = Math.max(0,Math.min(y,innerHeight-dialog.offsetHeight))+"px";
}
function openDialog(cell,trigger,jumpText) {
  hideMini();
  returnFocus = {node:trigger,td:trigger.closest("td"),x:sheet.scrollLeft,y:sheet.scrollTop};
  dialog.classList.toggle("collecting",!cell);
  $("prev").hidden = $("next").hidden = !cell;
  $("finish").textContent = cell?"保存并收起":"复制全部摘录";
  $("finish").disabled = !cell && !starred().length;
  if (cell) showBlock(cell); else showCollection();
  dialog.showModal();
  positionDialog((innerWidth-dialog.offsetWidth)/2,(innerHeight-dialog.offsetHeight)/2);
  if (cell && jumpText) {
    const keyPart = jumpText.replace(/\s+/g,"").slice(0,12);
    const targetEntry = cell.sentences.find(s => ((s.revised||"")+(s.base||"")).replace(/\s+/g,"").includes(keyPart));
    if (targetEntry) {
      const card = [...body.querySelectorAll(".pair")].find(el => el.dataset.key === targetEntry.key);
      if (card) { card.scrollIntoView({block:"center"}); card.classList.add("flash"); }
    }
  }
  body.focus({preventScroll:true});
}
function closeDialog() {
  if (current) save();
  current=null;
  dialog.close();
  const {node,td,x,y} = returnFocus;
  (node.isConnected?node:td.querySelector("[data-open]")).focus({preventScroll:true});
  sheet.scrollTo(x,y);
  if (!saved) toast("本地保存失败，离开前请导出备份");
}
dialog.oncancel = e=>{e.preventDefault();closeDialog();};
$("close").onclick = closeDialog;
$("collect").onclick = e=>openDialog(null,e.currentTarget);
$("finish").onclick = ()=>{
  if (current) return closeDialog();
  const text = starred().map(e=>{
    const m = marks[e.key];
    return [e.label, e.revised||e.base, [ratings[m.mark],...m.tags].filter(Boolean).join(" · "),m.comment].filter(Boolean).join("\n");
  }).join("\n\n");
  copyText(text,`已复制 ${starred().length} 句`);
};
async function copyText(text,message) {
  const notify = s=>{if(dialog.open) $("progress").textContent=s;else toast(s);};
  try {
    await navigator.clipboard.writeText(text);
    notify(message);
  } catch {
    const field=document.createElement("textarea");
    field.value=text;
    field.style.cssText="position:fixed;top:0;left:0;opacity:0";
    (dialog.open?dialog:document.body).append(field);
    field.select();
    try {notify(document.execCommand("copy")?message:"复制失败，请手动选择正文");}
    catch {notify("复制失败，请手动选择正文");}
    finally {field.remove();}
  }
}

// 浮窗拖动和主表横拖的事件分别绑定，输入控件不参与拖动。
function enableDrag(el,start,move) {
  let origin, captured=false, sx=0, sy=0;
  el.onpointerdown=e=>{
    if (!e.isPrimary || e.button!==0 || e.target.closest("button,input,textarea,a")) return;
    origin=start(e);
    if (!origin) return;
    captured=false; sx=e.clientX; sy=e.clientY;
    // 只有真正拖动超过 6px 才 capture 指针，避免吞掉段落上的左键单击
  };
  el.onpointermove=e=>{
    if (!origin) return;
    if (!captured) {
      if (Math.hypot(e.clientX-sx, e.clientY-sy) < 6) return;
      el.setPointerCapture(e.pointerId);
      el.classList.add("dragging");
      captured=true;
    }
    if (el.hasPointerCapture(e.pointerId)) move(e,origin);
  };
  el.onpointerup=()=>{origin=null;captured=false;el.classList.remove("dragging");};
  el.onlostpointercapture=()=>{origin=null;captured=false;el.classList.remove("dragging");};
}
enableDrag($("handle"),e=>[e.clientX-dialog.offsetLeft,e.clientY-dialog.offsetTop],
  (e,[x,y])=>positionDialog(e.clientX-x,e.clientY-y));
enableDrag(sheet,e=>{
  if (e.pointerType!=="mouse" || e.target===sheet) return;
  hideMini();
  return [e.clientX,sheet.scrollLeft];
},(e,[x,left])=>{sheet.scrollLeft=left+x-e.clientX;});

let hoverCell, hideTimer;
function hideMini() {
  clearTimeout(hideTimer);
  mini.hidden=true;
  hoverCell=null;
}
function delayHide() {
  clearTimeout(hideTimer);
  hideTimer=setTimeout(hideMini,240);
}
let hoverScopeKey = "";
function preview(td,y,pEl) {
  clearTimeout(hideTimer);
  const cell = cells.get(td.dataset.key);
  const pHits = pEl ? paraMatchedEntries(cell, (pEl.dataset.fullText||"").replace(/\s+/g,"")) : [];
  const scopeKey = pHits.length ? `${cell.key}::${pEl.dataset.jumpText}` : cell.key;
  if (hoverCell===cell && hoverScopeKey===scopeKey) return;
  hoverCell=cell; hoverScopeKey=scopeKey;
  const list = pHits.length ? pHits : reviewed(cell);
  if (!pHits.length && marks[cell.key]) list.unshift(cell.block);
  const head = pHits.length ? `${esc(cell.v.label)} · 本段已批 ${pHits.length} 句（点击直接改）` : `${esc(cell.v.label)} · ${cell.row?"结构块 "+cell.row:"标题"} · 精校摘要`;
  mini.innerHTML = `<h3>${head}</h3>`+list.map(e=>excerpt(e)).join("");
  mini.hidden=false;
  mini.scrollTop=0;
  const r=(pHits.length ? pEl : td).getBoundingClientRect(), w=mini.offsetWidth, h=mini.offsetHeight;
  // 紧贴目标段落或单元格，鼠标移上去即可速览批注情况。
  let x = r.right+w+8<=innerWidth ? r.right-1 : r.left-w+1;
  let top = y-24;
  if (x<6) {
    const anchorEl = td.querySelector(".summary") || r;
    const badge = anchorEl.getBoundingClientRect ? anchorEl.getBoundingClientRect() : r;
    x = r.left;
    const anchor = Math.max(badge.bottom,y);
    top = anchor+h+8<=innerHeight ? anchor+2 : Math.min(badge.top,y)-h-2;
  }
  mini.style.left = Math.max(6,Math.min(innerWidth-w-6,x))+"px";
  mini.style.top = Math.max(6,Math.min(innerHeight-h-6,top))+"px";
}
sheet.addEventListener("mouseover",e=>{
  if (dialog.open || sheet.classList.contains("dragging") || !matchMedia("(hover:hover)").matches) return;
  const pEl=e.target.closest(".para-item.has-note");
  const td=e.target.closest("td.marked");
  if (pEl && td) preview(td,e.clientY,pEl);
  else if (td) preview(td,e.clientY,null);
});
sheet.addEventListener("mouseout",e=>{
  const td=e.target.closest("td.marked");
  if (td && !td.contains(e.relatedTarget)) { hoverScopeKey=""; delayHide(); }
});
mini.onmouseenter=()=>clearTimeout(hideTimer);
mini.onmouseleave=delayHide;
sheet.addEventListener("scroll",hideMini);
window.addEventListener("resize",()=>{
  hideMini();
  if(dialog.open) positionDialog(dialog.offsetLeft,dialog.offsetTop);
});
window.addEventListener("keydown",e=>{if(e.key==="Escape") hideMini();});

function records() {
  const ts = new Date().toISOString();
  return [...entries.values()].filter(e=>marks[e.key]).map(e=>{
    const {key,label,cell,index,base,revised,status,detail} = e;
    const m=marks[key];
    return {schema:SCHEMA,workbench:DATA.title,ts,key,label,level:index===null?"block":"sentence",
      baseLabel:DATA.baseLabel,variantId:cell.v.id,variant:cell.v.label,blockId:cell.blk.id,
      blockTitle:cell.blk.title,sentence:index===null?null:index+1,base,revised,status,detail,
      ...m,rating:ratings[m.mark]||""};
  });
}
function download(name,type,text) {
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([text],{type:type+";charset=utf-8"}));
  a.download=name;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
function exportJsonl() {
  const list=records();
  if (!list.length) return toast("还没有标注");
  download("rewrite_feedback_v3.jsonl","application/jsonl",list.map(x=>JSON.stringify(x)).join("\n")+"\n");
  toast(`已导出 ${list.length} 条 JSONL`);
}
function exportMd() {
  const list=records();
  if (!list.length) return toast("还没有标注");
  const quote = text=>text.replace(/^/gm,"> ");
  let md=`# ${DATA.title} · 改写复盘\n\n${SCHEMA}\n\n基准原稿　${DATA.baseLabel} · 共 ${list.length} 条标注\n`;
  for (const x of list) {
    md+=`\n## ${x.label}\n\n${x.level==="block"?"块级":"句级"} · ${x.detail} · ${x.rating||"未评级"} · ${x.starred?"★ 重点摘录":"未摘录"}\n\n`;
    md+=`标签　${x.tags.join("、")||"无"}\n\n原文\n\n${quote(x.base||"（无对应原文）")}\n\n改文\n\n${quote(x.revised||(x.variantId==="base"?"（原稿精校）":"（本版未保留）"))}\n\n具体建议\n\n${quote(x.comment||"（无）")}\n`;
  }
  download("rewrite_review_v3.md","text/markdown",md);
  toast("已导出复盘 MD");
}
$("pageTitle").textContent=DATA.title;
$("pageSub").textContent=DATA.subtitle;
if (DATA.hideAuthor) {
  const am=$("authorMeta"); if (am) am.style.display="none";
  const pf=$("pageFooter"); if (pf) pf.textContent="rewrite-workbench v3.1 · 纯净示例演示页（可替换为任意原稿与改写稿）";
}
renderSheet();
</script>
</body>
</html>"""


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 lawyerh-rewrite-workbench v3.0（浮窗逐句精校）")
    ap.add_argument("--base", required=True, help="基准原稿，格式 标签:文件路径 或 文件路径")
    ap.add_argument("--variant", action="append", required=True, help="改写稿（可多次传入），格式 标签:文件路径")
    ap.add_argument("--align-json", default="", help="可选：AI 生成的语义结构 N:M 对齐 JSON（不传则自动按标题与相似度聚类）")
    ap.add_argument("--title", default="lawyerh 改写对比工作台 v3.0")
    ap.add_argument("--subtitle", default="悬停单元格点 ▾ 逐句精校，悬停已校格查看评语")
    ap.add_argument("--store-key", default="lawyerh-rewrite-wb-v3")
    ap.add_argument("--no-author", action="store_true", help="生成不含个人署名的纯净示例演示页")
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

    if args.align_json:
        amap = json.loads(Path(args.align_json).read_text(encoding="utf-8"))
        blocks = amap["blocks"]
        align_mode = f"align-json ({len(blocks)} blocks)"
    else:
        blocks = auto_structure_blocks(base_doc["paras"], variants)
        align_mode = f"auto ({len(blocks)} blocks)"

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(build_html(args.title, args.subtitle, b_label, base_doc, variants, blocks, args.store_key, hide_author=args.no_author), encoding="utf-8")
    print(f"BUILT v3 WORKBENCH: {out_p} ({out_p.stat().st_size:,} bytes, {align_mode}, 1 base + {len(variants)} variants)")


if __name__ == "__main__":
    main()
