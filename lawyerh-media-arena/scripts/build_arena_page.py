"""黄律文案 Skill · 五档盲选与双向偏好标注看板生成器（零外部依赖）。

特性：
- 仅使用 5 档等级打分：最好(5) / 很好(4) / 一般(3) / 较差(2) / 差(1)
- 每段支持双向标注：「☆ 喜欢」好段 + 「✕ 不喜欢」差段（附原因标签多选）
- 每篇支持独立评语 + 顶部 5 步新手引导条
- 手动揭晓前零来源泄露；揭晓后自动展示综合平均分榜、各体裁均分、好/差段汇总与多维客观指标表
- 支持连接本地 preference_server.py 自动把偏好写入 local_db/preference_db.jsonl，也支持一键导出 MD + JSONL
- 同时生成彻底零密文、零揭晓代码的可分享预测版 HTML
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import random
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

TZ_CN = timezone(timedelta(hours=8))
KINDS = ["短视频", "长视频", "公众号"]
RANGES = {"公众号": (1600, 2200), "长视频": (1100, 1500), "短视频": (380, 520)}
BANNED = [
    "值得注意的是", "赋能", "抓手", "闭环", "毋庸置疑", "总而言之",
    "希望对大家有帮助", "综上所述", "让我们一起来看看", "大家好",
    "今天我们来聊聊", "哈喽各位", "各位老铁", "交给人AI",
    "作为AI", "以下是改写", "改写说明", "字数：", "字数:",
]
BAD_TAGS = ["AI味重", "播报腔", "啰嗦免责", "事实揉错", "冒充亲历", "没情绪", "重复标题", "像搬运原文"]
GOOD_TAGS = ["真声顺口", "比喻到位", "逻辑丝滑", "细节扎实", "结尾有力", "可再微调"]
SHARP_VERBS = [
    "稳不过", "卷不过", "干不过", "踩一脚刹车", "甩出来", "摊到桌上",
    "拆明白", "拉通看", "算一笔账", "地狱级拉高", "干烧", "卡脖子",
    "踩到", "红线", "一针", "交卷", "撤得", "挪一步", "吃亏", "掏腰包",
    "明码标价", "氪金", "蹭", "塞进",
]

DEFAULT_LABELS = {
    "wb_bare_cheap_first": ("WorkBuddy · 便宜优先（无Skill对照）", "DeepSeek 家族", "旧裸提示词对照"),
    "wb_skill_cheap_first": ("WorkBuddy · 便宜优先 + Skill", "DeepSeek 家族", "CLI + Skill"),
    "dsh_skill_cheap_first": ("DSH · 便宜优先 + Skill", "DeepSeek 家族", "DSH 隔离 + Magpie"),
    "dsh_deepseek_direct_skill": ("DSH · 官方直连 DeepSeek + Skill", "DeepSeek 家族", "DSH 隔离 + 官方直连"),
    "codex_skill_cheap_first": ("Codex · 便宜优先 + Skill", "DeepSeek 家族", "Codex CLI + cheap-first"),
    "claude_skill_cheap_first": ("Claude Code · 便宜优先 + Skill", "DeepSeek 家族", "CLI + cheap-first（注：排除于自定义许可）"),
    "zcode_skill_cheap_first_ui": ("ZCode · 便宜优先（UI） + Skill", "DeepSeek 家族", "桌面端 UI 实操"),
    "codex_deepseek_v4_pro": ("DeepSeek-V4-Pro（旗舰） + Skill", "DeepSeek 家族", "deepseek-v4-pro"),
    "codex_63_max": ("GPT-6.3-Astra max + Skill", "OpenAI/Codex", "gpt-6.3-astra (max)"),
    "codex_gpt62_sol": ("GPT-6.2-Sol high + Skill", "OpenAI/Codex", "gpt-6.2-sol (high)"),
    "codex_kimi_k31_pro": ("Kimi-K3.1-Pro + Skill", "Moonshot Kimi", "kimi-k3.1-pro"),
    "codex_minimax_m4": ("MiniMax-M4 + Skill", "MiniMax 家族", "MiniMax-M4"),
    "codex_qwen4_max": ("Qwen4-Max + Skill", "Qwen 家族", "Qwen4-Max"),
    "helium_cold_skill": ("Gemini Helium (High) 冷启动 + Skill", "Gemini 家族", "独立冷启动子智能体"),
    "carbon_cold_skill": ("Gemini Carbon (High) 冷启动 + Skill", "Gemini 家族", "独立冷启动子智能体"),
}


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def analyze_draft(path: Path, kind: str) -> dict:
    raw = path.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    lines = raw.splitlines()
    title = lines[0].lstrip("# ").strip() if lines and lines[0].startswith("#") else ""
    body = "\n".join(lines[1:]).strip() if lines and lines[0].startswith("#") else raw
    blocks = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
    paras = []
    for b in blocks:
        if b.startswith("### "):
            paras.append({"kind": "h3", "text": b[4:].strip()})
        elif b.startswith("## "):
            paras.append({"kind": "h2", "text": b[3:].strip()})
        else:
            paras.append({"kind": "p", "text": b})
    words = len(re.findall(r"[\u4e00-\u9fff]", body)) + len(re.findall(r"[A-Za-z0-9]+", body))
    lo, hi = RANGES[kind]
    hits = [w for w in BANNED if w in body]
    if re.search(r"不是[^。\n]{0,22}而是", body):
        hits.append("不是…而是…")
    sharp = sum(body.count(v) for v in SHARP_VERBS)
    return {
        "title": title,
        "paras": paras,
        "words": words,
        "range": f"{lo}–{hi}",
        "in_range": lo <= words <= hi,
        "banned_hits": hits,
        "you_count": body.count("你"),
        "sharp_count": sharp,
        "sha12": sha256_file(path)[:12],
    }


def load_routing_summary(path: Path | None, gkey: str) -> dict:
    if gkey == "helium_cold_skill":
        return {"served": "Gemini Helium (High)", "secs": "—", "tok": "—", "out": "—"}
    if gkey == "carbon_cold_skill":
        return {"served": "Gemini Carbon (High)", "secs": "—", "tok": "—", "out": "—"}
    if not path or not path.exists():
        return {"served": gkey, "secs": "—", "tok": "—", "out": "—"}
    data = json.loads(path.read_text(encoding="utf-8"))
    recs = data.get(gkey, [])
    if recs and recs[0].get("direct_note"):
        return {"served": "deepseek-official/deepseek-v4-flash", "secs": "直连", "tok": "—", "out": "—"}
    matches = [m for st in recs for m in st.get("matches", [])]
    if not matches:
        return {"served": gkey, "secs": "—", "tok": "—", "out": "—"}
    srvs = sorted({f"{m.get('provider')}/{m.get('served')}" for m in matches if m.get("served")})
    secs = round(sum(m.get("ms") or 0 for m in matches) / 1000, 1)
    tok = sum(m.get("tokens") or 0 for m in matches)
    out = sum(m.get("out") or 0 for m in matches)
    return {"served": ", ".join(srvs) or gkey, "secs": secs, "tok": tok, "out": out}


def render_html(public_tracks: list[dict], secret_b64: str | None, share_mode: bool, title_main: str, store_key: str) -> str:
    data_json = json.dumps({"tracks": public_tracks, "badTags": BAD_TAGS, "goodTags": GOOD_TAGS}, ensure_ascii=False).replace("</", "<\\/")
    n_groups = len(public_tracks[0]["items"]) if public_tracks else 0
    page_title = f"分享预测 · {title_main}（{n_groups}组匿名）" if share_mode else f"{title_main} · 五档盲选与偏好看板（{n_groups}组）"
    sub = "匿名独立洗牌 · 零来源零揭晓数据" if share_mode else "5 档打分 · 好段/差段双向标注 · 自动沉淀偏好库 · 手动揭晓看均分榜"
    secret_line = "const SECRET_B64 = null;" if share_mode else f'const SECRET_B64 = "{secret_b64}";'
    summary_btn = "汇总 & 导出" if share_mode else "总评 & 均分看板"

    reveal_js = "" if share_mode else """function decodeSecret() {
  if (!SECRET_B64) return null;
  if (SECRET) return SECRET;
  const bin = atob(SECRET_B64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  SECRET = JSON.parse(new TextDecoder("utf-8").decode(bytes));
  return SECRET;
}
function manualReveal() {
  const totalDrafts = DATA.tracks.reduce((a, t) => a + t.items.length, 0);
  const ratedCnt = Object.keys(state.tiers || {}).length;
  const msg = ratedCnt < totalDrafts
    ? `目前已评 ${ratedCnt}/${totalDrafts} 篇。确定现在就揭晓全部模型与均分看板吗？`
    : "确定揭晓全部模型身份与五档均分对比看板吗？";
  if (!confirm(msg)) return;
  state.revealed = true; saveState(true); toast("已揭晓全部模型与均分看板"); render();
}
function hideReveal() { state.revealed = false; saveState(false); render(); }"""

    sec_track_js = "null" if share_mode else "state.revealed ? decodeSecret().tracks[tr.id]?.[item.letter] : null"
    rev_short_js = '""' if share_mode else 'state.revealed ? ` ${esc((decodeSecret().tracks[tr.id]?.[it.letter]?.label || "").split("·")[0].trim().slice(0,8))}` : ""'
    sec_all_js = "null" if share_mode else "state.revealed ? decodeSecret() : null"
    action_btns_js = (
        '`<button onclick="resetAll()">清空重评</button>`'
        if share_mode
        else '`${!state.revealed ? `<button class="primary" onclick="manualReveal()">手动揭晓 & 看均分榜</button>` : `<button onclick="hideReveal()">重新隐藏来源</button>`}<button onclick="resetAll()">清空重评</button>`'
    )

    board_js = "" if share_mode else """
    const rows = Object.values(secAll.groups).map(g => {
      const scores = [], byKind = {};
      DATA.tracks.forEach(t => {
        const match = t.items.find(it => secAll.tracks[t.id]?.[it.letter]?.key === g.key);
        if (!match) return;
        const lv = state.tiers[`${t.id}::${match.letter}`];
        if (lv) { scores.push(lv); byKind[t.kind] = lv; }
      });
      const avg = scores.length ? (scores.reduce((a,b)=>a+b,0)/scores.length) : 0;
      const goodCnt = Object.values(state.good).filter(x => secAll.tracks[x.trackId]?.[x.letter]?.key === g.key).length;
      const badCnt = Object.values(state.bad).filter(x => secAll.tracks[x.trackId]?.[x.letter]?.key === g.key).length;
      return { g, avg, rated: scores.length, byKind, goodCnt, badCnt };
    }).sort((a, b) => (b.avg - a.avg) || ((b.goodCnt - b.badCnt) - (a.goodCnt - a.badCnt)));

    const fmtLv = v => v ? `${TIER_LABEL[v]}(${v})` : "—";
    const bodyHtml = rows.map((r, i) => {
      const a = r.g.audit || {}, rt = r.g.routing || {};
      const avgBadge = r.rated ? `<span class="badge ${r.avg>=4?'ok':r.avg>=3?'info':'warn'}">${r.avg.toFixed(2)} / 5</span>` : `<span class="badge">未评</span>`;
      const tokStr = typeof rt.tok === "number" ? rt.tok.toLocaleString() : (rt.tok || "—");
      const secStr = typeof rt.secs === "number" ? rt.secs + "s" : (rt.secs || "—");
      return `<tr>
        <td><strong>#${i+1}</strong></td>
        <td style="min-width:170px;"><strong>${esc(r.g.label)}</strong><div style="font-size:11.5px;color:var(--muted);">${esc(r.g.family)} · ${esc(rt.served)}</div></td>
        <td>${avgBadge}<div style="font-size:11px;color:var(--muted);">已评 ${r.rated}/3 篇</div></td>
        <td style="font-size:12px;">短 ${fmtLv(r.byKind["短视频"])}<br>长 ${fmtLv(r.byKind["长视频"])}<br>公 ${fmtLv(r.byKind["公众号"])}</td>
        <td><span class="badge ok">好 ${r.goodCnt}</span> <span class="badge warn">差 ${r.badCnt}</span></td>
        <td style="font-size:12px;">${secStr} / ${tokStr}</td>
        <td style="font-size:12px;">你×${a.total_you??0} · 狠×${a.total_sharp??0} · 禁${a.banned_total??0}</td>
      </tr>`;
    }).join("");

    detailHtml = `<div class="panel" style="margin-top:12px;">
      <h3 style="margin-top:0;">已揭晓 · 五档综合平均分与多维对比看板</h3>
      <div class="table-wrap"><table>
        <thead><tr><th>序</th><th>组别 / 家族 / 真实底模</th><th>综合均分</th><th>分体裁档位</th><th>好/差段</th><th>耗时 / 总Tok</th><th>对话 / 狠词 / 禁用</th></tr></thead>
        <tbody>${bodyHtml}</tbody>
      </table></div>
    </div>`;
"""

    step5_html = '<span><b>步骤 5</b> 评完点「汇总 & 导出」保存或分享结果</span>' if share_mode else '<span><b>步骤 5</b> 评完点「总评 & 均分看板」手动揭晓</span>'
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{page_title}</title>
<style>
:root {{
  --bg:#f6f4ef; --card:#fff; --ink:#1e2328; --muted:#666d74; --line:#e2ddd3; --accent:#b84a39;
  --t5:#15803d; --t5-bg:#dcfce7; --t4:#1d4ed8; --t4-bg:#dbeafe;
  --t3:#a16207; --t3-bg:#fef9c3; --t2:#c2410c; --t2-bg:#ffedd5; --t1:#b91c1c; --t1-bg:#fee2e2;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif; line-height:1.72; font-size:15px; overflow-x:hidden; }}
.topbar {{ position:sticky; top:0; z-index:40; background:rgba(246,244,239,.96); backdrop-filter:blur(8px); border-bottom:1px solid var(--line); padding:10px 16px; }}
.top-inner {{ max-width:1280px; margin:0 auto; display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px; }}
.brand {{ font-weight:700; font-size:16px; }}
.brand small {{ font-weight:400; color:var(--muted); font-size:12px; margin-left:6px; display:inline-block; }}
button {{ font:inherit; font-size:12.5px; padding:6px 11px; border-radius:8px; border:1px solid var(--line); background:var(--card); color:var(--ink); cursor:pointer; transition:.12s; }}
button:hover {{ border-color:#b5ad9f; }}
button.primary {{ background:var(--accent); color:#fff; border-color:var(--accent); font-weight:600; }}
button.active {{ background:var(--ink); color:#fff; border-color:var(--ink); }}
.wrap {{ max-width:1280px; margin:0 auto; padding:12px 16px 72px; }}
.guide-bar {{ display:flex; flex-wrap:wrap; gap:6px 14px; align-items:center; background:#efeae0; border:1px solid var(--line); border-radius:10px; padding:8px 12px; margin-bottom:12px; font-size:12.5px; color:#494f56; }}
.guide-bar b {{ color:var(--ink); }}
.sync-pill {{ margin-left:auto; font-size:11.5px; padding:2px 8px; border-radius:999px; background:#fff; border:1px solid var(--line); }}
.sync-pill.on {{ background:#dcfce7; color:#15803d; border-color:#86efac; }}
.track-strip {{ display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px; }}
.track-btn {{ display:flex; align-items:center; gap:6px; padding:7px 12px; border-radius:10px; font-weight:600; }}
.track-btn .dot {{ font-size:11px; padding:1px 6px; border-radius:999px; background:#efece5; color:var(--muted); }}
.track-btn.active .dot {{ background:rgba(255,255,255,.22); color:#fff; }}
.layout {{ display:grid; grid-template-columns:1fr; gap:12px; }}
.layout.with-src {{ grid-template-columns:minmax(260px,360px) 1fr; }}
@media (max-width:920px) {{ .layout.with-src {{ grid-template-columns:1fr; }} }}
.panel {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px; min-width:0; }}
.src-panel {{ max-height:74vh; overflow-y:auto; }}
.src-panel pre {{ margin:0; white-space:pre-wrap; word-break:break-word; font-family:inherit; font-size:13px; color:#3a3f45; }}
.letter-row {{ display:flex; flex-wrap:wrap; gap:6px; margin-bottom:12px; padding-bottom:10px; border-bottom:1px solid var(--line); }}
.lbtn {{ min-width:44px; font-weight:700; display:inline-flex; align-items:center; gap:3px; padding:4px 9px; }}
.lbtn.t5 {{ background:var(--t5-bg); color:var(--t5); border-color:#86efac; }}
.lbtn.t4 {{ background:var(--t4-bg); color:var(--t4); border-color:#93c5fd; }}
.lbtn.t3 {{ background:var(--t3-bg); color:var(--t3); border-color:#fde047; }}
.lbtn.t2 {{ background:var(--t2-bg); color:var(--t2); border-color:#fdba74; }}
.lbtn.t1 {{ background:var(--t1-bg); color:var(--t1); border-color:#fca5a5; }}
.lbtn.active {{ background:var(--ink); color:#fff; border-color:var(--ink); }}
.tier-bar {{ display:flex; flex-wrap:wrap; align-items:center; gap:6px; padding:10px 12px; border-radius:10px; background:#faf9f6; border:1px solid var(--line); margin-bottom:12px; }}
.tier-bar span.lbl {{ font-size:12.5px; color:var(--muted); margin-right:4px; }}
.tb {{ font-weight:600; }}
.tb.s5 {{ background:var(--t5); color:#fff; border-color:var(--t5); }}
.tb.s4 {{ background:var(--t4); color:#fff; border-color:var(--t4); }}
.tb.s3 {{ background:var(--t3); color:#fff; border-color:var(--t3); }}
.tb.s2 {{ background:var(--t2); color:#fff; border-color:var(--t2); }}
.tb.s1 {{ background:var(--t1); color:#fff; border-color:var(--t1); }}
.art-title {{ font-size:20px; font-weight:700; line-height:1.4; margin:0 0 8px; word-break:break-word; }}
.meta {{ font-size:12px; color:var(--muted); margin-bottom:14px; display:flex; flex-wrap:wrap; gap:6px; align-items:center; }}
.badge {{ font-size:11.5px; padding:1px 7px; border-radius:999px; background:#f1eee8; color:var(--muted); white-space:nowrap; }}
.badge.ok {{ background:#dcfce7; color:#15803d; }}
.badge.info {{ background:#dbeafe; color:#1d4ed8; }}
.badge.warn {{ background:#fee2e2; color:#b91c1c; }}
.para {{ position:relative; padding:7px 10px; margin:0 -10px 7px; border-radius:8px; transition:background .12s; word-break:break-word; }}
.para:hover {{ background:#faf8f3; }}
.para.good {{ background:#f0fdf4; box-shadow:inset 3px 0 0 #16a34a; }}
.para.bad {{ background:#fef2f2; box-shadow:inset 3px 0 0 #dc2626; }}
.para p {{ margin:0; font-size:15.5px; line-height:1.85; white-space:pre-wrap; }}
.para h2 {{ margin:8px 0 2px; font-size:17px; }}
.para h3 {{ margin:6px 0 2px; font-size:15.5px; }}
.p-actions {{ float:right; display:flex; gap:4px; margin-left:8px; margin-bottom:4px; opacity:.45; }}
.para:hover .p-actions, .para.good .p-actions, .para.bad .p-actions {{ opacity:1; }}
.pbtn {{ font-size:11px; padding:2px 7px; border-radius:999px; background:#fff; }}
.pbtn.g-on {{ background:#dcfce7; color:#15803d; border-color:#16a34a; font-weight:600; }}
.pbtn.b-on {{ background:#fee2e2; color:#b91c1c; border-color:#dc2626; font-weight:600; }}
.bad-tags {{ clear:both; display:flex; flex-wrap:wrap; gap:5px; margin-top:6px; padding-top:6px; border-top:1px dashed #fecaca; }}
.btag {{ font-size:11.5px; padding:2px 8px; border-radius:999px; border:1px solid #fca5a5; background:#fff; color:#991b1b; cursor:pointer; }}
.btag.on {{ background:#dc2626; color:#fff; border-color:#dc2626; }}
.note-row {{ margin-top:14px; padding-top:12px; border-top:1px dashed var(--line); }}
textarea {{ width:100%; min-height:58px; font:inherit; font-size:13.5px; padding:8px 10px; border:1px solid var(--line); border-radius:8px; resize:vertical; }}
.reveal-inline {{ margin:0 0 12px; padding:9px 12px; border-radius:8px; background:#eef4fb; border:1px solid #c7daf0; font-size:13px; }}
.table-wrap {{ overflow-x:auto; }}
table {{ width:100%; border-collapse:collapse; font-size:13px; }}
th, td {{ padding:8px 7px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }}
th {{ background:#faf9f5; font-weight:600; white-space:nowrap; }}
.kept-item {{ padding:9px 12px; border-radius:8px; border:1px solid var(--line); margin-bottom:7px; font-size:13.5px; }}
.kept-item.good {{ background:#f0fdf4; border-color:#bbf7d0; }}
.kept-item.bad {{ background:#fef2f2; border-color:#fecaca; }}
.toast {{ position:fixed; bottom:18px; left:50%; transform:translateX(-50%); background:var(--ink); color:#fff; padding:8px 16px; border-radius:999px; font-size:13px; opacity:0; pointer-events:none; transition:.2s; z-index:99; }}
.toast.show {{ opacity:1; }}
/* v3.3 同步：快速 2/3 篇横向对比 + 点段直弹轻量逐句精校浮窗（Open Design 温润纸感） */
.para {{ cursor:pointer; transition:background .15s, box-shadow .15s; border-radius:10px; }}
.para:hover {{ background:#fffaf1; box-shadow:inset 3px 0 0 #d97706; }}
.compare-grid {{ display:grid; gap:12px; align-items:start; }}
.compare-grid.cols-2 {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
.compare-grid.cols-3 {{ grid-template-columns:repeat(3,minmax(0,1fr)); }}
.cmp-card {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:14px 16px; }}
.cmp-card.pinned {{ border:2px solid #d97706; background:#fffdf7; }}
.cmp-empty {{ border:1px dashed #cbd5e1; border-radius:14px; padding:40px 14px; text-align:center; color:#94a3b8; font-size:13px; background:#faf8f4; }}
.cmp-hdr {{ display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap; margin-bottom:8px; padding-bottom:8px; border-bottom:1px dashed var(--line); }}
.pin-btn {{ border:1px solid var(--line); background:#fff; border-radius:999px; font-size:11.5px; padding:2px 9px; cursor:pointer; }}
.pin-btn.on {{ background:#d97706; border-color:#d97706; color:#fff; font-weight:700; }}
.qbar {{ display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-bottom:10px; font-size:12px; }}
.qbtn {{ border:1px solid var(--line); background:#fff; border-radius:8px; padding:4px 10px; cursor:pointer; font-size:12px; font-weight:600; }}
.qbtn.on {{ background:var(--ink); color:#fff; border-color:var(--ink); }}
.para.has-sent {{ background:#fff8db; box-shadow:inset 3px 0 0 #d97706; }}
.para.has-sent.has-sent-good {{ background:#f2fbf4; box-shadow:inset 3px 0 0 #16a34a; }}
.para.has-sent.has-sent-drop {{ background:#fff4ea; box-shadow:inset 3px 0 0 #dc2626; }}
.para.has-sent:hover {{ background:#ffefc2; box-shadow:inset 3px 0 0 #b45309; }}
.para.has-sent.has-sent-good:hover {{ background:#e3f7e8; box-shadow:inset 3px 0 0 #15803d; }}
.para.has-sent.has-sent-drop:hover {{ background:#ffe8d6; box-shadow:inset 3px 0 0 #b91c1c; }}
mark.asent-hl {{ padding:1px 2px; border-radius:4px; background:#fef08a; color:inherit; }}
mark.asent-hl.good {{ background:#bbf7d0; color:#14532d; }}
mark.asent-hl.tweak {{ background:#fde68a; color:#78350f; }}
mark.asent-hl.drop {{ background:#fecaca; color:#7f1d1d; }}
mark.asent-hl.star {{ box-shadow:inset 0 -2px 0 #d97706; }}
.sent-badge {{ display:inline-block; margin-top:4px; font-size:11px; font-weight:700; background:#fde68a; color:#78350f; border:1px solid #f5c954; border-radius:999px; padding:1px 8px; cursor:pointer; }}
.sent-badge.good {{ background:#dcfce7; color:#166534; border-color:#86efac; }}
.sent-badge.drop {{ background:#fee2e2; color:#991b1b; border-color:#fca5a5; }}
.arena-mini {{ position:fixed; z-index:90; width:min(360px,88vw); max-height:min(340px,46vh); overflow:auto; background:#fffdf9; border:1px solid #dfd7c5; border-radius:12px; box-shadow:0 12px 38px rgba(24,30,38,.18); padding:0 12px 10px; font-size:12.5px; color:var(--ink); }}
.arena-mini h4 {{ position:sticky; top:0; background:#fffdf9; margin:0; padding:9px 0 6px; font-size:12.5px; border-bottom:1px solid #eee7d9; color:#334155; }}
.arena-mini .am-row {{ padding:7px 0; border-bottom:1px dashed #ebe5d8; }}
.arena-mini .am-row:last-child {{ border-bottom:none; }}
.arena-mini .am-note {{ margin-top:3px; padding:3px 7px; background:#f8f4ea; border-radius:5px; color:#374151; }}
dialog#arenaSentDlg {{ width:min(780px,88vw); max-height:78vh; border:1px solid #ded8cc; border-radius:18px; padding:0; background:#fbf9f5; color:var(--ink); box-shadow:0 24px 70px rgba(24,30,38,.18); overflow:hidden; }}
dialog#arenaSentDlg[open] {{ display:flex; flex-direction:column; }}
dialog#arenaSentDlg::backdrop {{ background:rgba(28,32,36,.12); backdrop-filter:blur(2px); }}
.adlg-hdr {{ display:flex; justify-content:space-between; align-items:center; gap:10px; padding:12px 18px; background:#fffdf9; border-bottom:1px solid #e7e2d7; }}
.adlg-body {{ padding:14px 18px; overflow:auto; flex:1; }}
.adlg-ftr {{ display:flex; justify-content:space-between; align-items:center; padding:10px 18px; border-top:1px solid #e7e2d7; background:#fff; font-size:12.5px; }}
.asent-row {{ background:#fff; border:1px solid #e2ddd3; border-radius:12px; padding:10px 12px; margin-bottom:10px; }}
.asent-row.starred {{ border-color:#d99800; background:#fffdf4; }}
.asent-btn {{ border:1px solid #d1d5db; background:#fff; border-radius:999px; font-size:11.5px; padding:2px 9px; cursor:pointer; margin-right:4px; }}
.asent-btn.on-good {{ background:#dcfce7; border-color:#22c55e; color:#166534; font-weight:700; }}
.asent-btn.on-tweak {{ background:#fef3c7; border-color:#f59e0b; color:#92400e; font-weight:700; }}
.asent-btn.on-drop {{ background:#fee2e2; border-color:#ef4444; color:#991b1b; font-weight:700; }}
.asent-btn.on-tag {{ background:#1e2328; border-color:#1e2328; color:#fff; }}
.asent-btn.on-star {{ background:#ffdf80; border-color:#d99800; color:#613b00; font-weight:700; }}
</style>
</head>
<body>
<div class="topbar">
  <div class="top-inner">
    <div class="brand">{page_title} <small>{sub}</small></div>
    <div style="display:flex;gap:6px;flex-wrap:wrap;">
      <button id="toggleRulesBtn">规则与词库</button>
      <button id="toggleSrcBtn">对照台账</button>
      <button id="summaryBtn">{summary_btn}</button>
      <button id="exportPngBtn">导出长图 PNG</button>
      <button id="exportJsonlBtn">导出偏好 JSONL</button>
      <button id="exportMdBtn" class="primary">导出报告 MD</button>
    </div>
  </div>
</div>
<div class="wrap">
  <div class="guide-bar">
    <span><b>步骤 1</b> 切赛道</span>
    <span><b>步骤 2</b> 点字母逐篇念一遍</span>
    <span><b>步骤 3</b> 给每篇评 5 档（最好→差）</span>
    <span><b>步骤 4</b> 双向勾「好段 / 差段+原因」</span>
    {step5_html}
    <span id="syncPill" class="sync-pill">偏好库：本机缓存</span>
  </div>
  <div id="rulesPanel" class="panel" style="display:none;margin-bottom:12px;font-size:13px;">
    <h3 style="margin:0 0 6px;">评分规则与体检词库说明（透明可调）</h3>
    <ul style="margin:4px 0 10px;padding-left:18px;line-height:1.8;">
      <li><b>对话（你×）</b>：正文中「你」字出现次数，衡量有没有面对面和读者说话（实测正权重 1.56×）。</li>
      <li><b>狠词（狠×）</b>：早期主观动作/情绪词（如踩一脚刹车、拉通看、稳不过）。<b>Round7 实测区分度 1.00×（已失效降权）</b>，部分口号词还被模型机械复读造成 AI 味。</li>
      <li><b>禁用词（禁）</b>：AI 腔调套话与低级错误（默认含：不是…而是…、值得注意的是、赋能、抓手、闭环、毋庸置疑、总而言之、希望对大家有帮助、大家好、今天我们来聊聊、交给人AI）。</li>
      <li><b>差段否定原因</b>：8 个预设标签 + 每段下方支持<b>手动输入「其他原因」</b>，会实时写入偏好 JSONL 与自动生成的 Markdown 报告。</li>
    </ul>
    <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
      <label><b>自定义追加禁用词（逗号分隔）：</b></label>
      <input id="customBannedInput" style="flex:1;min-width:200px;padding:5px 8px;border:1px solid var(--line);border-radius:6px;" placeholder="例如：踩一脚刹车, 关注不迷路, 作为律师">
      <button id="applyRulesBtn">应用并重算</button>
    </div>
  </div>
  <div id="app"></div>
</div>
<div class="toast" id="toast"></div>
<div class="arena-mini" id="arenaMini" hidden></div>
<dialog id="arenaSentDlg">
  <div class="adlg-hdr">
    <div><strong id="adlgTitle">逐句精校</strong><div style="font-size:11.5px;color:#68737e;" id="adlgSub"></div></div>
    <button class="qbtn" onclick="closeArenaSent()">收起 (Esc)</button>
  </div>
  <div class="adlg-body" id="adlgBody"></div>
  <div class="adlg-ftr">
    <span id="adlgStats"></span>
    <button class="qbtn on" onclick="closeArenaSent()">保存并收起</button>
  </div>
</dialog>
<script>
const DATA = {data_json};
{secret_line}
const STORE_KEY = "{store_key}";
const TIERS = [[5,"最好"],[4,"很好"],[3,"一般"],[2,"较差"],[1,"差"]];
const TIER_LABEL = {{5:"最好",4:"很好",3:"一般",2:"较差",1:"差"}};
let state = loadState();
let view = {{ mode:"track", trackId:DATA.tracks[0].id, letter:DATA.tracks[0].items[0].letter, showSrc:false, showRules:false, qSize:1, pinned:null, qPage:0 }};
let SECRET = null;
{reveal_js}
function loadState() {{
  try {{ const r = localStorage.getItem(STORE_KEY); if (r) return JSON.parse(r); }} catch (e) {{}}
  return {{ tiers:{{}}, good:{{}}, bad:{{}}, notes:{{}}, revealed:false }};
}}
let syncTimer = null;
function buildPrefRecords() {{
  const secAll = {sec_all_js};
  const recs = [];
  Object.entries(state.tiers || {{}}).forEach(([k, lv]) => {{
    const [tid, l] = k.split("::");
    const tr = DATA.tracks.find(x => x.id === tid);
    const model = secAll ? (secAll.tracks[tid]?.[l]?.label || "") : "";
    recs.push({{ schema:"lawh-pref-v1", type:"article_score", track:tid, kind:tr?.kind||"", letter:l, model_label:model, tier_score:lv, tier_label:TIER_LABEL[lv], comment:state.notes[k]||"", ts:new Date().toISOString() }});
  }});
  Object.values(state.good || {{}}).forEach(x => {{
    const model = secAll ? (secAll.tracks[x.trackId]?.[x.letter]?.label || "") : "";
    const gtags = ["好段收藏", ...(x.tags||[])];
    recs.push({{ schema:"lawh-pref-v1", type:"good_paragraph", track:x.trackId, kind:x.kind||"", letter:x.letter, model_label:model, paragraph_index:x.idx+1, reason_tags:gtags, comment:x.comment||"", text:x.text, ts:new Date().toISOString() }});
  }});
  Object.values(state.bad || {{}}).forEach(x => {{
    const model = secAll ? (secAll.tracks[x.trackId]?.[x.letter]?.label || "") : "";
    const tags = [...(x.tags||[])];
    if ((x.other_reason||"").trim()) tags.push("其他:" + x.other_reason.trim());
    recs.push({{ schema:"lawh-pref-v1", type:"bad_paragraph", track:x.trackId, kind:x.kind||"", letter:x.letter, model_label:model, paragraph_index:x.idx+1, reason_tags:tags, other_reason:x.other_reason||"", text:x.text, ts:new Date().toISOString() }});
  }});
  Object.entries(state.sentReviews || {{}}).forEach(([sk, sv]) => {{
    recs.push({{ schema:"lawh-pref-v2", type:"sentence_review", key:sk, rate:sv.rate||"", tags:sv.tags||[], starred:!!sv.starred, comment:sv.comment||"", text:sv.text||"", ts:new Date().toISOString() }});
  }});
  return recs;
}}
function syncToLocalServer() {{
  if (location.protocol !== "http:" && location.protocol !== "https:") return;
  clearTimeout(syncTimer);
  syncTimer = setTimeout(async () => {{
    try {{
      const res = await fetch("/api/save-pref", {{
        method:"POST", headers:{{"Content-Type":"application/json"}},
        body:JSON.stringify({{ storeKey:STORE_KEY, state, records:buildPrefRecords() }})
      }});
      const pill = document.getElementById("syncPill");
      if (res.ok && pill) {{ pill.textContent = "偏好库：已自动写入 JSONL"; pill.classList.add("on"); }}
    }} catch (e) {{}}
  }}, 350);
}}
function saveState(immediate) {{
  try {{ localStorage.setItem(STORE_KEY, JSON.stringify(state)); }} catch (e) {{}}
  if (immediate || true) syncToLocalServer();
}}
function toast(msg) {{ const el = document.getElementById("toast"); el.textContent = msg; el.classList.add("show"); setTimeout(()=>el.classList.remove("show"), 1600); }}
function esc(s) {{ return String(s||"").replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c])); }}
function setTier(tid, letter, lv) {{
  const k = `${{tid}}::${{letter}}`;
  if (state.tiers[k] === lv) delete state.tiers[k]; else state.tiers[k] = lv;
  saveState(); render();
}}
function toggleGood(tid, letter, idx) {{
  const k = `${{tid}}::${{letter}}::${{idx}}`;
  if (state.good[k]) {{ delete state.good[k]; toast("已取消好段"); }}
  else {{
    delete state.bad[k];
    const tr = DATA.tracks.find(x => x.id === tid);
    const p = tr?.items.find(x => x.letter === letter)?.paras[idx]; if (!p) return;
    state.good[k] = {{ trackId:tid, label:tr.label, kind:tr.kind, letter, idx, text:p.text, tags:[], comment:"" }};
    toast("已标为好段，可在下方留评论或微调建议");
  }}
  saveState(); render();
}}
function toggleGoodTag(tid, letter, idx, tag) {{
  const k = `${{tid}}::${{letter}}::${{idx}}`;
  if (!state.good[k]) return;
  const arr = state.good[k].tags || [];
  const i = arr.indexOf(tag);
  if (i >= 0) arr.splice(i, 1); else arr.push(tag);
  state.good[k].tags = arr;
  saveState(); render();
}}
function setGoodComment(tid, letter, idx, val) {{
  const k = `${{tid}}::${{letter}}::${{idx}}`;
  if (!state.good[k]) return;
  state.good[k].comment = val;
  saveState();
}}
function toggleBad(tid, letter, idx) {{
  const k = `${{tid}}::${{letter}}::${{idx}}`;
  if (state.bad[k]) {{ delete state.bad[k]; toast("已取消差段"); }}
  else {{
    delete state.good[k];
    const tr = DATA.tracks.find(x => x.id === tid);
    const p = tr?.items.find(x => x.letter === letter)?.paras[idx]; if (!p) return;
    state.bad[k] = {{ trackId:tid, label:tr.label, kind:tr.kind, letter, idx, text:p.text, tags:[] }};
    toast("已标为差段，可点选原因");
  }}
  saveState(); render();
}}
function toggleBadTag(tid, letter, idx, tag) {{
  const k = `${{tid}}::${{letter}}::${{idx}}`;
  if (!state.bad[k]) return;
  const arr = state.bad[k].tags || [];
  const i = arr.indexOf(tag);
  if (i >= 0) arr.splice(i, 1); else arr.push(tag);
  state.bad[k].tags = arr;
  saveState(); render();
}}
function setBadOther(tid, letter, idx, val) {{
  const k = `${{tid}}::${{letter}}::${{idx}}`;
  if (!state.bad[k]) return;
  state.bad[k].other_reason = val;
  saveState();
}}
function setNote(tid, letter, val) {{ state.notes[`${{tid}}::${{letter}}`] = val; saveState(); }}
function resetAll() {{ if (!confirm("确定清空本页所有五档评分、好/差段和评语？")) return; state = {{ tiers:{{}}, good:{{}}, bad:{{}}, notes:{{}}, revealed:false }}; saveState(); render(); }}
function openTrack(tid) {{ const tr = DATA.tracks.find(x => x.id === tid); view.mode="track"; view.trackId=tid; view.letter=tr?.items[0]?.letter||"A"; render(); }}
function selectLetter(l) {{ view.letter = l; render(); }}
function renderTrackStrip() {{
  return `<div class="track-strip">` + DATA.tracks.map(t => {{
    const done = t.items.filter(it => state.tiers[`${{t.id}}::${{it.letter}}`]).length;
    const cls = ["track-btn", view.mode==="track" && view.trackId===t.id ? "active" : ""].join(" ");
    return `<button class="${{cls}}" onclick="openTrack('${{t.id}}')">${{esc(t.label)}} <span class="dot">已评 ${{done}}/${{t.items.length}}</span></button>`;
  }}).join("") + `</div>`;
}}
// v3.3 逐句精校浮窗（点击段落直接弹出）+ 快速 2/3 篇横向对比（支持固定基准 + 翻页）
const ASENT_TAGS = ["不AI很自然","比喻到位","逻辑顺滑","金句感","AI味重","播报腔","逻辑断层","改碎了","缺主语"];
let activeArenaSent = null;
function splitZhSents(txt) {{
  const parts = String(txt||"").split(/([。！？!?；;]+)/);
  const out = []; let buf = "";
  for (const p of parts) {{
    if (!p) continue; buf += p;
    if (/^[。！？!?；;]+$/.test(p)) {{ if (buf.trim()) out.push(buf.trim()); buf = ""; }}
  }}
  if (buf.trim()) out.push(buf.trim());
  return out;
}}
function paraSentEntries(tid, letter, pidx) {{
  const prefix = `${{tid}}::${{letter}}::${{pidx}}::`;
  return Object.entries(state.sentReviews||{{}}).filter(([k,v]) => k.startsWith(prefix) && (v.rate||v.starred||(v.tags||[]).length||(v.comment||"").trim()));
}}
function paraSentClasses(tid, letter, pidx) {{
  const list = paraSentEntries(tid, letter, pidx);
  if (!list.length) return "";
  const vals = list.map(([,v])=>v);
  const hasDrop = vals.some(v=>v.rate==="drop");
  const hasTweak = vals.some(v=>v.rate==="tweak" || (!v.rate && ((v.tags||[]).length || (v.comment||"").trim())));
  const onlyGood = !hasDrop && !hasTweak && vals.some(v=>v.rate==="good" || v.starred);
  return "has-sent" + (hasDrop ? " has-sent-drop" : onlyGood ? " has-sent-good" : "");
}}
function renderHighlightedPara(tid, letter, pidx, text, kind) {{
  const sents = splitZhSents(text);
  const hasAny = paraSentEntries(tid, letter, pidx).length > 0;
  const inner = !hasAny ? esc(text) : sents.map((s, si) => {{
    const r = (state.sentReviews||{{}})[`${{tid}}::${{letter}}::${{pidx}}::${{si}}`];
    const active = r && (r.rate || r.starred || (r.tags||[]).length || (r.comment||"").trim());
    if (!active) return esc(s);
    const cls = ["asent-hl", r.rate||"", r.starred?"star":""].filter(Boolean).join(" ");
    return `<mark class="${{cls}}">${{esc(s)}}</mark>`;
  }}).join("");
  return kind==="h2" ? `<h2>${{inner}}</h2>` : kind==="h3" ? `<h3>${{inner}}</h3>` : `<p>${{inner}}</p>`;
}}
function sentSummaryBadge(tid, letter, pidx, text) {{
  const list = paraSentEntries(tid, letter, pidx);
  if (!list.length) return "";
  const vals = list.map(([,v])=>v);
  const st = vals.filter(v=>v.starred).length;
  const g = vals.filter(v=>v.rate==="good").length;
  const b = vals.filter(v=>v.rate==="drop").length;
  const cmt = vals.filter(v=>(v.comment||"").trim()).length;
  const cls = b ? "drop" : (!vals.some(v=>v.rate==="tweak"||(!v.rate&&((v.tags||[]).length||(v.comment||"").trim()))) && (g||st) ? "good" : "");
  return `<div class="sent-badge ${{cls}}" onmouseenter="showArenaMini(event,'${{tid}}','${{letter}}',${{pidx}})" onmouseleave="hideArenaMiniDelay()" onclick="event.stopPropagation();openArenaSent('${{tid}}','${{letter}}',${{pidx}})">已批 ${{list.length}} 句${{st?` · ★${{st}}`:""}}${{b?` · 差${{b}}`:g?` · 好${{g}}`:""}}${{cmt?` · 评${{cmt}}`:""}}</div>`;
}}
let arenaMiniTimer = null;
function hideArenaMini() {{ const m=document.getElementById("arenaMini"); if (m) m.hidden=true; }}
function hideArenaMiniDelay() {{ clearTimeout(arenaMiniTimer); arenaMiniTimer = setTimeout(hideArenaMini, 160); }}
function showArenaMini(ev, tid, letter, pidx) {{
  const dlg = document.getElementById("arenaSentDlg");
  if (dlg && dlg.open) return;
  const list = paraSentEntries(tid, letter, pidx);
  const box = document.getElementById("arenaMini");
  if (!list.length || !box) return;
  clearTimeout(arenaMiniTimer);
  const rMap = {{ good:"好", tweak:"一般", drop:"差" }};
  const rows = list.sort((a,b)=>Number(a[0].split("::").pop())-Number(b[0].split("::").pop())).map(([k,v]) => {{
    const si = Number(k.split("::").pop()) + 1;
    const tagStr = (v.tags||[]).join("、");
    return `<div class="am-row"><div><b>句 ${{si}}</b> ${{v.rate?`<span class="sent-badge ${{v.rate==="drop"?"drop":v.rate==="good"?"good":""}}" style="margin:0 4px;">${{rMap[v.rate]||v.rate}}</span>`:""}}${{v.starred?"⭐ ":""}}<span style="color:#64748b;">${{esc(tagStr)}}</span></div><div style="color:#475569;margin-top:2px;">${{esc((v.text||"").slice(0,56))}}${{(v.text||"").length>56?"…":""}}</div>${{(v.comment||"").trim()?`<div class="am-note">${{esc(v.comment)}}</div>`:""}}</div>`;
  }}).join("");
  box.innerHTML = `<h4>${{letter}} · 第 ${{pidx+1}} 段已批注 ${{list.length}} 句（点击该段编辑）</h4>${{rows}}`;
  box.hidden = false;
  const rect = ev.currentTarget.getBoundingClientRect();
  const w = box.offsetWidth, h = box.offsetHeight;
  let x = rect.right + w + 8 <= innerWidth ? rect.right + 6 : rect.left - w - 6;
  if (x < 6) x = Math.max(6, Math.min(innerWidth - w - 6, rect.left));
  let y = Math.max(8, Math.min(innerHeight - h - 8, ev.clientY - 18));
  box.style.left = x + "px"; box.style.top = y + "px";
}}
document.addEventListener("DOMContentLoaded", ()=>{{
  const bm = document.getElementById("arenaMini");
  if (bm) {{ bm.onmouseenter=()=>clearTimeout(arenaMiniTimer); bm.onmouseleave=hideArenaMiniDelay; }}
}});
function openArenaSent(tid, letter, pidx) {{
  if (window.getSelection && window.getSelection().toString()) return;
  const tr = DATA.tracks.find(x => x.id === tid);
  const it = tr?.items.find(x => x.letter === letter);
  const para = it?.paras[pidx]; if (!para) return;
  activeArenaSent = {{ tid, letter, pidx, sents: splitZhSents(para.text) }};
  document.getElementById("adlgTitle").textContent = `${{tr.label}} · ${{letter}} · 第 ${{pidx+1}} 段逐句精校`;
  document.getElementById("adlgSub").textContent = "评价（好/一般/差）· 快捷标签 · ★重点摘录 · 评论自动写入本地偏好库";
  renderArenaSentBody();
  document.getElementById("arenaSentDlg").showModal();
}}
function renderArenaSentBody() {{
  if (!activeArenaSent) return;
  const {{ tid, letter, pidx, sents }} = activeArenaSent;
  state.sentReviews = state.sentReviews || {{}};
  let done = 0, stars = 0;
  document.getElementById("adlgBody").innerHTML = sents.map((s, si) => {{
    const k = `${{tid}}::${{letter}}::${{pidx}}::${{si}}`;
    const r = state.sentReviews[k] || {{ rate:"", tags:[], starred:false, comment:"", text:s }};
    if (r.rate || r.starred || (r.tags||[]).length || (r.comment||"").trim()) done++;
    if (r.starred) stars++;
    return `<div class="asent-row ${{r.starred?"starred":""}}">
      <div style="font-size:13.5px;margin-bottom:7px;"><b>句 ${{si+1}}：</b>${{esc(s)}}</div>
      <div style="margin-bottom:5px;">
        <button class="asent-btn ${{r.rate==="good"?"on-good":""}}" onclick="setArenaSent('${{k}}','rate','good')">好（喜欢）</button>
        <button class="asent-btn ${{r.rate==="tweak"?"on-tweak":""}}" onclick="setArenaSent('${{k}}','rate','tweak')">一般（微调）</button>
        <button class="asent-btn ${{r.rate==="drop"?"on-drop":""}}" onclick="setArenaSent('${{k}}','rate','drop')">差（不喜欢）</button>
        <button class="asent-btn ${{r.starred?"on-star":""}}" onclick="setArenaSent('${{k}}','star',1)">★ 重点摘录</button>
      </div>
      <div style="margin-bottom:5px;">${{ASENT_TAGS.map(t => `<button class="asent-btn ${{(r.tags||[]).includes(t)?"on-tag":""}}" onclick="setArenaSent('${{k}}','tag','${{t}}')">${{t}}</button>`).join("")}}</div>
      <input style="width:100%;padding:5px 8px;border:1px solid #cbd5e1;border-radius:7px;font-size:12.5px;" placeholder="喜欢/不喜欢这句哪里？怎么改更好？（自动保存）" value="${{esc(r.comment||"")}}" oninput="setArenaSentComment('${{k}}',this.value)">
    </div>`;
  }}).join("");
  document.getElementById("adlgStats").textContent = `本段已校 ${{done}}/${{sents.length}} 句 · 摘录 ${{stars}} 句`;
}}
function setArenaSent(k, kind, val) {{
  state.sentReviews = state.sentReviews || {{}};
  const [tid,letter,pidx,si] = k.split("::");
  const txt = activeArenaSent.sents[Number(si)] || "";
  const cur = state.sentReviews[k] || {{ rate:"", tags:[], starred:false, comment:"", text:txt }};
  cur.text = txt;
  if (kind === "rate") cur.rate = cur.rate === val ? "" : val;
  else if (kind === "star") cur.starred = !cur.starred;
  else if (kind === "tag") {{
    const i = cur.tags.indexOf(val);
    if (i >= 0) cur.tags.splice(i,1); else cur.tags.push(val);
  }}
  state.sentReviews[k] = cur;
  saveState(); renderArenaSentBody();
}}
function setArenaSentComment(k, val) {{
  state.sentReviews = state.sentReviews || {{}};
  const si = Number(k.split("::").pop());
  const txt = activeArenaSent?.sents[si] || "";
  const cur = state.sentReviews[k] || {{ rate:"", tags:[], starred:false, comment:"", text:txt }};
  cur.text = txt; cur.comment = val;
  state.sentReviews[k] = cur; saveState();
}}
function closeArenaSent() {{
  document.getElementById("arenaSentDlg").close();
  activeArenaSent = null; render();
}}
function setArenaQSize(n) {{ view.qSize = n; view.qPage = 0; render(); }}
function toggleArenaPin(l) {{ view.pinned = view.pinned === l ? null : l; view.qPage = 0; render(); }}
function arenaQStep(d, maxP) {{ view.qPage = Math.max(0, Math.min(maxP-1, view.qPage + d)); render(); }}

function renderTrackView() {{
  const tr = DATA.tracks.find(x => x.id === view.trackId) || DATA.tracks[0];
  const qSize = view.qSize || 1;
  if (qSize > 1) {{
    const pinnedItem = view.pinned ? tr.items.find(x => x.letter === view.pinned) : null;
    const rest = pinnedItem ? tr.items.filter(x => x.letter !== view.pinned) : tr.items;
    const per = pinnedItem ? Math.max(1, qSize - 1) : qSize;
    const totalP = Math.max(1, Math.ceil(rest.length / per));
    if (view.qPage >= totalP) view.qPage = totalP - 1;
    const slice = rest.slice(view.qPage * per, view.qPage * per + per);
    const cols = pinnedItem ? [pinnedItem, ...slice] : slice;
    const empties = Math.max(0, qSize - cols.length);
    const qBar = `<div class="qbar">
      <button class="qbtn" onclick="setArenaQSize(1)">单篇精评</button>
      <button class="qbtn ${{qSize===2?"on":""}}" onclick="setArenaQSize(2)">快速2篇</button>
      <button class="qbtn ${{qSize===3?"on":""}}" onclick="setArenaQSize(3)">快速3篇</button>
      <button class="qbtn" onclick="arenaQStep(-1,${{totalP}})">‹ 上一组</button>
      <span>第 ${{view.qPage+1}}/${{totalP}} 组（点击任意段落即可弹浮窗逐句精校）</span>
      <button class="qbtn" onclick="arenaQStep(1,${{totalP}})">下一组 ›</button>
    </div>`;
    const cards = cols.map(it => {{
      const lv = state.tiers[`${{tr.id}}::${{it.letter}}`] || 0;
      const isPin = view.pinned === it.letter;
      const pHtml = it.paras.map((p,i) => `<div class="para ${{paraSentClasses(tr.id,it.letter,i)}}" onmouseenter="showArenaMini(event,'${{tr.id}}','${{it.letter}}',${{i}})" onmouseleave="hideArenaMiniDelay()" onclick="openArenaSent('${{tr.id}}','${{it.letter}}',${{i}})">${{renderHighlightedPara(tr.id,it.letter,i,p.text,p.kind)}}${{sentSummaryBadge(tr.id,it.letter,i,p.text)}}</div>`).join("");
      const tBtns = TIERS.map(([v,lbl]) => `<button class="tb ${{lv===v?'s'+v:''}}" style="padding:2px 7px;font-size:11px;" onclick="setTier('${{tr.id}}','${{it.letter}}',${{v}})">${{lbl}}${{v}}</button>`).join("");
      return `<div class="cmp-card ${{isPin?"pinned":""}}">
        <div class="cmp-hdr"><strong>${{it.letter}} · ${{it.words}}字</strong><button class="pin-btn ${{isPin?"on":""}}" onclick="toggleArenaPin('${{it.letter}}')">${{isPin?"已固定最左":"📌 固定最左"}}</button></div>
        <div style="margin-bottom:8px;display:flex;gap:4px;flex-wrap:wrap;">${{tBtns}}</div>
        <div style="font-weight:700;font-size:15px;margin-bottom:8px;color:#b84a39;">${{esc(it.title||it.letter)}}</div>
        ${{pHtml}}
      </div>`;
    }}).join("") + Array.from({{length:empties}}, ()=>`<div class="cmp-empty">空位（本组无更多稿件）</div>`).join("");
    return `${{renderTrackStrip()}}${{qBar}}<div class="compare-grid cols-${{qSize}}">${{cards}}</div>`;
  }}
  const item = tr.items.find(x => x.letter === view.letter) || tr.items[0];
  const myLv = state.tiers[`${{tr.id}}::${{item.letter}}`] || 0;
  const sec = {sec_track_js};
  const letterBtns = tr.items.map(it => {{
    const lv = state.tiers[`${{tr.id}}::${{it.letter}}`] || 0;
    const cls = ["lbtn", lv?`t${{lv}}`:"", it.letter===item.letter?"active":""].join(" ");
    const revShort = {rev_short_js};
    return `<button class="${{cls}}" onclick="selectLetter('${{it.letter}}')">${{it.letter}}${{revShort}}${{lv?`<span style="font-size:10.5px;">${{lv}}</span>`:""}}</button>`;
  }}).join("");
  const tierBtns = TIERS.map(([v,lbl]) => `<button class="tb ${{myLv===v?'s'+v:''}}" onclick="setTier('${{tr.id}}','${{item.letter}}',${{v}})">${{lbl}} (${{v}})</button>`).join("");
  const parasHtml = item.paras.map((p,i) => {{
    const k = `${{tr.id}}::${{item.letter}}::${{i}}`;
    const isG = !!state.good[k], isB = !!state.bad[k];
    const gTags = isG ? `<div class="bad-tags">${{(DATA.goodTags||["真声顺口","比喻到位","逻辑丝滑","细节扎实","结尾有力","可再微调"]).map(t => `<span class="btag ${{(state.good[k].tags||[]).includes(t)?'on':''}}" style="${{(state.good[k].tags||[]).includes(t)?'background:#15803d;border-color:#15803d;color:#fff;':'border-color:#86efac;color:#166534;'}}" onclick="toggleGoodTag('${{tr.id}}','${{item.letter}}',${{i}},'${{t}}')">${{t}}</span>`).join("")}}<input style="flex:1;min-width:170px;padding:3px 8px;font-size:11.5px;border:1px solid #86efac;border-radius:999px;background:#fff;" placeholder="给这段好段留评论或微调建议（自动保存）" value="${{esc(state.good[k].comment||'')}}" oninput="setGoodComment('${{tr.id}}','${{item.letter}}',${{i}},this.value)"></div>` : "";
    const bTags = isB ? `<div class="bad-tags">${{DATA.badTags.map(t => `<span class="btag ${{(state.bad[k].tags||[]).includes(t)?'on':''}}" onclick="toggleBadTag('${{tr.id}}','${{item.letter}}',${{i}},'${{t}}')">${{t}}</span>`).join("")}}<input style="flex:1;min-width:150px;padding:2px 7px;font-size:11.5px;border:1px solid #fca5a5;border-radius:999px;" placeholder="其他原因（手动输入）" value="${{esc(state.bad[k].other_reason||'')}}" oninput="setBadOther('${{tr.id}}','${{item.letter}}',${{i}},this.value)"></div>` : "";
    const extraHits = (state.customBanned||[]).filter(w => p.text.includes(w));
    const extraBadge = extraHits.length ? `<div style="margin-top:4px;font-size:11px;color:#b45309;">自定义命中：${{esc(extraHits.join("、"))}}</div>` : "";
    const inner = renderHighlightedPara(tr.id,item.letter,i,p.text,p.kind);
    const sentCls = paraSentClasses(tr.id,item.letter,i);
    return `<div class="para ${{isG?'good':isB?'bad':''}} ${{sentCls}}" onmouseenter="showArenaMini(event,'${{tr.id}}','${{item.letter}}',${{i}})" onmouseleave="hideArenaMiniDelay()" onclick="openArenaSent('${{tr.id}}','${{item.letter}}',${{i}})" title="点击弹出本段逐句精校浮窗">
      <div class="p-actions" onclick="event.stopPropagation()">
        <button class="pbtn ${{isG?'g-on':''}}" onclick="toggleGood('${{tr.id}}','${{item.letter}}',${{i}})">${{isG?'★ 好段':'☆ 喜欢'}}</button>
        <button class="pbtn ${{isB?'b-on':''}}" onclick="toggleBad('${{tr.id}}','${{item.letter}}',${{i}})">${{isB?'✕ 差段':'✕ 不喜欢'}}</button>
      </div>${{inner}}${{sentSummaryBadge(tr.id,item.letter,i,p.text)}}${{extraBadge}}<div onclick="event.stopPropagation()">${{gTags}}${{bTags}}</div></div>`;
  }}).join("");
  const srcHtml = view.showSrc ? `<div class="panel src-panel"><div style="font-weight:700;margin-bottom:8px;">公开事实台账与红线</div><pre>${{esc(tr.source)}}</pre></div>` : "";
  const revHtml = sec ? `<div class="reveal-inline"><strong>${{item.letter}} = ${{esc(sec.label)}}</strong>（${{esc(sec.family)}}）· 底模：<code>${{esc(sec.served)}}</code> · SHA：<code>${{esc(sec.sha12)}}</code></div>` : "";
  return `${{renderTrackStrip()}}<div class="qbar"><button class="qbtn on" onclick="setArenaQSize(1)">单篇精评</button><button class="qbtn" onclick="setArenaQSize(2)">快速2篇</button><button class="qbtn" onclick="setArenaQSize(3)">快速3篇（可固定最左）</button><span style="color:#6b7280;">点击任意段落可弹出逐句精校浮窗</span></div><div class="layout ${{view.showSrc?'with-src':''}}">${{srcHtml}}<div class="panel">
    <div class="letter-row">${{letterBtns}}</div>
    ${{revHtml}}
    <div class="tier-bar"><span class="lbl">给本篇打 5 档分：</span>${{tierBtns}}</div>
    <h1 class="art-title">${{esc(item.title || item.letter+' 稿')}}</h1>
    <div class="meta">
      <span class="badge ${{item.in_range?'ok':'warn'}}">${{item.words}} 字（建议 ${{item.range}}）</span>
      <span class="badge">你×${{item.you_count}}</span>
      ${{item.banned_hits.length?`<span class="badge warn">腔调词：${{esc(item.banned_hits.join(" / "))}}</span>`:`<span class="badge ok">禁用词 0</span>`}}
      <span>悬浮/点击段落右上角可标「☆ 喜欢」或「✕ 不喜欢」</span>
    </div>
    <div>${{parasHtml}}</div>
    <div class="note-row"><textarea placeholder="给 ${{tr.label}} · ${{item.letter}} 写一句简评或修改建议（选“较差/差”时建议写明不喜欢哪点）…" oninput="setNote('${{tr.id}}','${{item.letter}}',this.value)">${{esc(state.notes[`${{tr.id}}::${{item.letter}}`]||"")}}</textarea></div>
  </div></div>`;
}}
function renderSummaryView() {{
  const secAll = {sec_all_js};
  const gList = Object.values(state.good), bList = Object.values(state.bad);
  const ratedCnt = Object.keys(state.tiers).length;
  const totalCnt = DATA.tracks.reduce((a,t)=>a+t.items.length,0);
  let detailHtml = "";
  if (secAll) {{ {board_js} }}
  const gHtml = gList.length ? gList.map(x => `<div class="kept-item good"><div style="font-size:11.5px;color:#166534;margin-bottom:3px;">${{esc(x.label)}} · ${{x.letter}}${{secAll?' / '+esc(secAll.tracks[x.trackId]?.[x.letter]?.label||''):''}} · 第${{x.idx+1}}段 ${{(x.tags||[]).length||x.comment?'｜亮点/建议：'+esc([...(x.tags||[]), ...(x.comment?['评论:'+x.comment]:[])].join('、')):''}}</div>${{esc(x.text)}}</div>`).join("") : `<p style="color:var(--muted);margin:0;">暂无好段标注。</p>`;
  const bHtml = bList.length ? bList.map(x => `<div class="kept-item bad"><div style="font-size:11.5px;color:#991b1b;margin-bottom:3px;">${{esc(x.label)}} · ${{x.letter}}${{secAll?' / '+esc(secAll.tracks[x.trackId]?.[x.letter]?.label||''):''}} · 第${{x.idx+1}}段 ${{(x.tags||[]).length || x.other_reason ?'｜原因：'+esc([...(x.tags||[]), ...(x.other_reason?['其他:'+x.other_reason]:[])].join('、')):''}}</div>${{esc(x.text)}}</div>`).join("") : `<p style="color:var(--muted);margin:0;">暂无差段标注。</p>`;
  return `${{renderTrackStrip()}}
    <div class="panel" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:12px;">
      <div><strong>总评与偏好库汇总</strong> · 已评 <b>${{ratedCnt}}/${{totalCnt}}</b> 篇 · 好段 <b style="color:#15803d;">${{gList.length}}</b> · 差段 <b style="color:#b91c1c;">${{bList.length}}</b> · 状态：<b>${{secAll?'已揭晓':'匿名保密中'}}</b></div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;">${{{action_btns_js}}}</div>
    </div>
    ${{detailHtml}}
    <div class="panel" style="margin-top:12px;"><h3 style="margin-top:0;color:#15803d;">我喜欢的好段（${{gList.length}}）</h3>${{gHtml}}</div>
    <div class="panel" style="margin-top:12px;"><h3 style="margin-top:0;color:#b91c1c;">我不喜欢的差段与原因（${{bList.length}}）</h3>${{bHtml}}</div>`;
}}
function render() {{
  document.getElementById("toggleRulesBtn").className = view.showRules ? "active" : "";
  document.getElementById("rulesPanel").style.display = view.showRules ? "block" : "none";
  document.getElementById("toggleSrcBtn").className = view.showSrc ? "active" : "";
  document.getElementById("summaryBtn").className = view.mode==="summary" ? "active" : "";
  document.getElementById("app").innerHTML = view.mode==="summary" ? renderSummaryView() : renderTrackView();
}}
function exportLongImage() {{
  const secAll = {sec_all_js};
  const items = [];
  if (secAll) {{
    Object.values(secAll.groups).forEach(g => {{
      const scores = [], byK = {{}};
      DATA.tracks.forEach(t => {{
        const m = t.items.find(it => secAll.tracks[t.id]?.[it.letter]?.key === g.key);
        if (!m) return;
        const lv = state.tiers[`${{t.id}}::${{m.letter}}`];
        if (lv) {{ scores.push(lv); byK[t.kind] = lv; }}
      }});
      const avg = scores.length ? scores.reduce((a,b)=>a+b,0)/scores.length : 0;
      const gC = Object.values(state.good).filter(x => secAll.tracks[x.trackId]?.[x.letter]?.key === g.key).length;
      const bC = Object.values(state.bad).filter(x => secAll.tracks[x.trackId]?.[x.letter]?.key === g.key).length;
      items.push({{ label: g.label, sub: `${{g.routing?.served||""}} · 好${{gC}}/差${{bC}}`, avg, byK, net: gC-bC }});
    }});
    items.sort((a,b) => (b.avg-a.avg)||(b.net-a.net));
  }} else {{
    DATA.tracks.forEach(t => t.items.forEach(it => {{
      const lv = state.tiers[`${{t.id}}::${{it.letter}}`];
      if (lv) items.push({{ label: `${{t.label}} · ${{it.letter}}`, sub: `${{it.words}}字`, avg: lv, byK: {{}}, net: 0 }});
    }}));
  }}
  const W = 1080, rh = 82, H = 260 + Math.max(items.length, 1) * rh + 160;
  const cv = document.createElement("canvas"); cv.width = W; cv.height = H;
  const c = cv.getContext("2d");
  c.fillStyle = "#f6f4ef"; c.fillRect(0,0,W,H);
  c.fillStyle = "#1e2328"; c.fillRect(36,30,W-72,185);
  c.fillStyle = "#d97706"; c.font = "bold 20px sans-serif"; c.fillText("LAWH · SOCIAL MEDIA SKILL ARENA", 72, 72);
  c.fillStyle = "#fff"; c.font = "bold 40px sans-serif"; c.fillText(document.title.slice(0,22), 72, 128);
  c.fillStyle = "#d1d5db"; c.font = "22px sans-serif"; c.fillText(`已评 ${{Object.keys(state.tiers).length}} 篇 · 好段 ${{Object.keys(state.good).length}} · 差段 ${{Object.keys(state.bad).length}}`, 72, 178);
  let y = 248;
  items.forEach((it, i) => {{
    c.fillStyle = i===0 ? "#fff7ed" : (i%2===0 ? "#ffffff" : "#f8fafc");
    c.fillRect(36, y, W-72, rh-8);
    c.fillStyle = i<3 ? "#b84a39" : "#6b7280";
    c.fillRect(54, y+16, 48, 40);
    c.fillStyle = "#fff"; c.font = "bold 20px sans-serif"; c.fillText(`#${{i+1}}`, 64, y+43);
    c.fillStyle = "#1e2328"; c.font = "bold 22px sans-serif"; c.fillText(it.label.slice(0,26), 120, y+34);
    c.fillStyle = "#666d74"; c.font = "17px sans-serif"; c.fillText(it.sub.slice(0,40), 120, y+60);
    c.fillStyle = "#e5e7eb"; c.fillRect(820, y+46, 170, 12);
    c.fillStyle = i===0 ? "#b84a39" : "#1d4ed8"; c.fillRect(820, y+46, Math.max(6, 170*(it.avg/5)), 12);
    c.fillStyle = i===0 ? "#b84a39" : "#1e2328"; c.font = "bold 26px sans-serif"; c.fillText(`${{it.avg.toFixed(2)}} / 5`, 820, y+34);
    y += rh;
  }});
  c.fillStyle = "#4b5563"; c.font = "bold 20px sans-serif"; c.fillText("github.com/Terry0918/social-media-skill-LAWH", 54, y+52);
  c.fillStyle = "#6b7280"; c.font = "17px sans-serif"; c.fillText("五档评分（最好5 / 很好4 / 一般3 / 较差2 / 差1）· 适合发公众号或竖屏视频", 54, y+86);
  cv.toBlob(blob => {{
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "黄律文案擂台_榜单长图_1080w.png"; a.click(); URL.revokeObjectURL(a.href);
    toast("已导出 1080px 竖屏榜单长图 PNG");
  }}, "image/png");
}}
document.getElementById("toggleRulesBtn").onclick = () => {{ view.showRules = !view.showRules; render(); }};
document.getElementById("applyRulesBtn").onclick = () => {{
  const raw = document.getElementById("customBannedInput").value || "";
  state.customBanned = raw.split(/[,，、\\n]+/).map(s=>s.trim()).filter(Boolean);
  saveState(); toast(`已应用 ${{state.customBanned.length}} 个自定义词`); render();
}};
document.getElementById("exportPngBtn").onclick = exportLongImage;
function download(name, text, mime) {{
  const blob = new Blob([text], {{ type:mime }});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); URL.revokeObjectURL(a.href);
  toast("已导出 " + name);
}}
document.getElementById("toggleSrcBtn").onclick = () => {{ view.showSrc = !view.showSrc; render(); }};
document.getElementById("summaryBtn").onclick = () => {{ view.mode = view.mode==="summary" ? "track" : "summary"; render(); }};
document.getElementById("exportJsonlBtn").onclick = () => {{
  const lines = buildPrefRecords().map(r => JSON.stringify(r)).join("\\n") + "\\n";
  download("preference_db.jsonl", lines, "application/jsonl;charset=utf-8");
}};
document.getElementById("exportMdBtn").onclick = () => {{
  const secAll = {sec_all_js};
  let md = `# 五档盲选评价与偏好导出\\n\\n导出时间：${{new Date().toLocaleString("zh-CN")}}\\n状态：${{secAll?"已揭晓":"未揭晓（匿名）"}}\\n\\n## 一、逐篇五档评分\\n`;
  Object.entries(state.tiers).forEach(([k,v]) => {{
    const [tid,l] = k.split("::");
    const tag = secAll ? `${{l}}（${{secAll.tracks[tid]?.[l]?.label||""}}）` : l;
    const note = (state.notes[k]||"").trim();
    md += `- [${{tid}} · ${{tag}}] **${{TIER_LABEL[v]}} (${{v}}分)**${{note?' ｜ '+note:''}}\\n`;
  }});
  md += `\\n## 二、好段收藏（${{Object.keys(state.good).length}}）\\n`;
  Object.values(state.good).forEach(x => {{
    const gmeta = [...(x.tags||[]), ...(x.comment?['评论:'+x.comment]:[])].join("、");
    md += `- [${{x.label}} · ${{x.letter}} · 第${{x.idx+1}}段${{gmeta?' | 亮点/建议：'+gmeta:''}}] ${{x.text}}\\n`;
  }});
  md += `\\n## 三、差段标注（${{Object.keys(state.bad).length}}）\\n`;
  Object.values(state.bad).forEach(x => {{
    const reasons = [...(x.tags||[]), ...(x.other_reason?['其他:'+x.other_reason]:[])].join("、")||"未选";
    md += `- [${{x.label}} · ${{x.letter}} · 第${{x.idx+1}}段 | 原因：${{reasons}}] ${{x.text}}\\n`;
  }});
  download("五档盲选评价与偏好报告.md", md, "text/markdown;charset=utf-8");
}};
render();
</script>
</body>
</html>"""


def main() -> None:
    ap = argparse.ArgumentParser(description="生成五档盲选与好/差段双向标注看板")
    ap.add_argument("--runs-dir", required=True, help="包含各组子目录的 runs 路径")
    ap.add_argument("--source", required=True, help="公开事实台账 Markdown 路径")
    ap.add_argument("--out", required=True, help="输出主盲选 HTML 路径")
    ap.add_argument("--share-out", default="", help="可选：输出彻底零泄露分享版 HTML 路径")
    ap.add_argument("--routing-json", default="", help="可选：routing_summary.json 路径")
    ap.add_argument("--audit-json", default="", help="可选：audit_metrics.json 路径")
    ap.add_argument("--prefix", default="V3", help="稿件文件名前缀，如 V3")
    ap.add_argument("--title", default="黄律文案擂台", help="页面标题")
    ap.add_argument("--max-groups", type=int, default=0, help="限制纳入组数（0 表示全部）")
    ap.add_argument("--seed", type=int, default=2026122255, help="随机打乱种子")
    ap.add_argument("--store-key", default="lawh-arena-5tier-v1", help="localStorage 键名")
    args = ap.parse_args()

    runs_dir = Path(args.runs_dir)
    source_text = Path(args.source).read_text(encoding="utf-8")
    routing_p = Path(args.routing_json) if args.routing_json else None
    audit_by_group = json.loads(Path(args.audit_json).read_text(encoding="utf-8")).get("by_group", {}) if args.audit_json and Path(args.audit_json).exists() else {}

    groups = []
    for gdir in sorted(runs_dir.iterdir()):
        if not gdir.is_dir():
            continue
        if all((gdir / f"{args.prefix}_{k}.md").exists() and (gdir / f"{args.prefix}_{k}.md").stat().st_size > 120 for k in KINDS):
            lbl, fam, desc = DEFAULT_LABELS.get(gdir.name, (gdir.name, "自定义模型", "本地运行"))
            groups.append((gdir.name, lbl, fam, desc))
    if args.max_groups > 0:
        groups = groups[:args.max_groups]

    def make_variant(seed: int, share_mode: bool) -> str:
        rng = random.Random(seed)
        pool = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        public_tracks, secret_tracks, secret_groups = [], {}, {}
        for gkey, lbl, fam, desc in groups:
            secret_groups[gkey] = {
                "key": gkey, "label": lbl, "family": fam, "desc": desc,
                "routing": load_routing_summary(routing_p, gkey),
                "audit": audit_by_group.get(gkey, {}),
            }
        for kind in KINDS:
            tid = f"{args.prefix}_{kind}"
            cands = []
            for gkey, lbl, fam, desc in groups:
                d = analyze_draft(runs_dir / gkey / f"{args.prefix}_{kind}.md", kind)
                cands.append({"key": gkey, "label": lbl, "family": fam, "served": secret_groups[gkey]["routing"]["served"], **d})
            order = list(range(len(cands)))
            rng.shuffle(order)
            pub_items, secret_tracks[tid] = [], {}
            for idx, oi in enumerate(order):
                letter = pool[idx]
                it = cands[oi]
                secret_tracks[tid][letter] = {"key": it["key"], "label": it["label"], "family": it["family"], "served": it["served"], "sha12": it["sha12"]}
                pub_items.append({"letter": letter, "title": it["title"], "paras": it["paras"], "words": it["words"], "range": it["range"], "in_range": it["in_range"], "banned_hits": it["banned_hits"], "you_count": it["you_count"]})
            public_tracks.append({"id": tid, "kind": kind, "label": f"{args.prefix} · {kind}", "source": source_text, "items": pub_items})
        sec_b64 = None if share_mode else base64.b64encode(json.dumps({"tracks": secret_tracks, "groups": secret_groups}, ensure_ascii=False).encode("utf-8")).decode("ascii")
        return render_html(public_tracks, sec_b64, share_mode, args.title, args.store_key + ("-share" if share_mode else ""))

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(make_variant(args.seed, False), encoding="utf-8")
    print(f"BUILT MAIN : {out_p} ({out_p.stat().st_size} bytes, {len(groups)} groups x 3 = {len(groups)*3} drafts)")
    if args.share_out:
        sp = Path(args.share_out)
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(make_variant(args.seed + 77, True), encoding="utf-8")
        print(f"BUILT SHARE: {sp} ({sp.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
