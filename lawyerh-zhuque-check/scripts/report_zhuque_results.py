"""将朱雀反 AI 检测回执 CSV 汇总生成独立 HTML 对比看板与 Markdown 报告（严禁伪造未测分数）。"""
from __future__ import annotations

import argparse
import csv
import html
import json
from collections import defaultdict
from pathlib import Path


def parse_float(val: str) -> float | None:
    s = (val or "").strip().rstrip("%")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description="生成朱雀反 AI 检测结果对比报告")
    ap.add_argument("--csv", required=True, help="已回填（或含未测空行）的 CSV 路径")
    ap.add_argument("--out-html", required=True, help="输出 HTML 看板路径")
    ap.add_argument("--out-md", required=True, help="输出 Markdown 报告路径")
    args = ap.parse_args()

    rows = list(csv.DictReader(Path(args.csv).open("r", encoding="utf-8-sig")))
    by_group: dict[str, list[dict]] = defaultdict(list)
    tested_cnt = 0
    for r in rows:
        ai = parse_float(r.get("ai_prob", ""))
        hu = parse_float(r.get("human_prob", ""))
        if ai is not None or hu is not None or (r.get("verdict") or "").strip():
            tested_cnt += 1
        r["_ai"] = ai
        r["_hu"] = hu
        by_group[r["group"]].append(r)

    summary = []
    for g, items in sorted(by_group.items()):
        ais = [x["_ai"] for x in items if x["_ai"] is not None]
        hus = [x["_hu"] for x in items if x["_hu"] is not None]
        summary.append({
            "group": g,
            "total": len(items),
            "tested": sum(1 for x in items if x["_ai"] is not None or x["_hu"] is not None or (x.get("verdict") or "").strip()),
            "avg_ai": round(sum(ais) / len(ais), 2) if ais else None,
            "avg_hu": round(sum(hus) / len(hus), 2) if hus else None,
        })
    summary.sort(key=lambda x: (x["avg_ai"] is None, x["avg_ai"] if x["avg_ai"] is not None else 999))

    # Markdown
    md = [
        "# 朱雀反 AI 检测独立汇总报告",
        "",
        f"- 队列总数：**{len(rows)}** 篇 ｜ 已实测回填：**{tested_cnt}** 篇 ｜ 未测：**{len(rows) - tested_cnt}** 篇",
        "- 口径说明：未填入检测回执的条目明确标为 `未测`，不作估算或补零。",
        "",
        "## 各组汇总",
        "",
        "| 组别 | 已测/总数 | 平均 AI 率(%) | 平均人类率(%) |",
        "|---|---:|---:|---:|",
    ]
    for s in summary:
        ai_s = f"{s['avg_ai']}%" if s["avg_ai"] is not None else "未测"
        hu_s = f"{s['avg_hu']}%" if s["avg_hu"] is not None else "未测"
        md.append(f"| `{s['group']}` | {s['tested']}/{s['total']} | {ai_s} | {hu_s} |")
    md += ["", "## 逐篇明细", "", "| ID | 组别 | 体裁 | 字数 | SHA | AI率 | 人类率 | 结论 | 备注 |", "|---|---|---|---:|---|---:|---:|---|---|"]
    for r in rows:
        md.append(f"| {r['id']} | `{r['group']}` | {r['kind']} | {r['words']} | `{r['sha12']}` | {r['ai_prob'] or '未测'} | {r['human_prob'] or '未测'} | {r['verdict'] or '未测'} | {r['source_note'] or ''} |")

    out_md = Path(args.out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")

    # HTML
    sum_rows = "".join(
        f"<tr><td><code>{html.escape(s['group'])}</code></td><td>{s['tested']}/{s['total']}</td>"
        f"<td>{(str(s['avg_ai'])+'%') if s['avg_ai'] is not None else '<span class=\"muted\">未测</span>'}</td>"
        f"<td>{(str(s['avg_hu'])+'%') if s['avg_hu'] is not None else '<span class=\"muted\">未测</span>'}</td></tr>"
        for s in summary
    )
    det_rows = "".join(
        f"<tr><td>{html.escape(r['id'])}</td><td><code>{html.escape(r['group'])}</code></td><td>{html.escape(r['kind'])}</td>"
        f"<td>{html.escape(str(r['words']))}</td><td><code>{html.escape(r['sha12'])}</code></td>"
        f"<td>{html.escape(r['ai_prob'] or '未测')}</td><td>{html.escape(r['human_prob'] or '未测')}</td>"
        f"<td>{html.escape(r['verdict'] or '未测')}</td><td>{html.escape(r['source_note'] or '')}</td></tr>"
        for r in rows
    )
    out_html = Path(args.out_html)
    out_html.write_text(f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>朱雀反 AI 检测独立汇总报告</title>
<style>
body{{margin:0;background:#f6f4ef;color:#1e2328;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;line-height:1.6;padding:20px}}
.wrap{{max-width:1180px;margin:0 auto}}.card{{background:#fff;border:1px solid #e2ddd3;border-radius:12px;padding:18px;margin-bottom:14px}}
.muted{{color:#6b7280}}table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{padding:8px;border-bottom:1px solid #e2ddd3;text-align:left}}
th{{background:#faf9f5;white-space:nowrap}}.tw{{overflow-x:auto}}
.note{{background:#fffbeb;border:1px solid #fcd34d;padding:10px 12px;border-radius:8px;font-size:13px;margin-bottom:12px}}
</style></head><body><div class="wrap">
<div class="card"><h1 style="margin:0 0 6px;font-size:20px;">朱雀反 AI 检测独立汇总看板</h1>
<div class="note">队列总数：<b>{len(rows)}</b> 篇 ｜ 已实测回填：<b>{tested_cnt}</b> 篇 ｜ 未测：<b>{len(rows)-tested_cnt}</b> 篇。未实测条目严格标为“未测”，不作估算。</div>
<h3 style="margin:8px 0">各组汇总</h3><div class="tw"><table><thead><tr><th>组别</th><th>已测/总数</th><th>平均 AI 率</th><th>平均人类率</th></tr></thead><tbody>{sum_rows}</tbody></table></div></div>
<div class="card"><h3 style="margin-top:0">逐篇待测 / 回执明细</h3><div class="tw"><table><thead><tr><th>ID</th><th>组别</th><th>体裁</th><th>字数</th><th>SHA</th><th>AI率</th><th>人类率</th><th>结论</th><th>备注</th></tr></thead><tbody>{det_rows}</tbody></table></div></div>
</div></body></html>""", encoding="utf-8")
    print(f"REPORTED: {out_html} & {out_md} (tested={tested_cnt}/{len(rows)})")


if __name__ == "__main__":
    main()
