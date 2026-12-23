"""本地偏好库自动接收、MD 自动导出与静态预览服务器（仅绑定 127.0.0.1，零外部依赖）。

每次浏览器打分/标好差段/填评语触发 POST /api/save-pref 时，自动同步落盘 3 份文件：
1. local_db/preference_state.json       （完整界面状态，方便回读恢复）
2. local_db/preference_db.jsonl         （标准化结构化偏好库，方便 AI 直接学习）
3. local_db/evaluation_report_latest.md （人类可读最新 Markdown 评价报告，方便会话直接引用）
"""
from __future__ import annotations

import argparse
import functools
import json
from datetime import datetime, timezone, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TZ_CN = timezone(timedelta(hours=8))
TIER_LABEL = {5: "最好", 4: "很好", 3: "一般", 2: "较差", 1: "差"}


def write_latest_md(db_dir: Path, payload: dict) -> Path:
    state = payload.get("state", {})
    recs = payload.get("records", [])
    tiers = state.get("tiers", {})
    good = list((state.get("good") or {}).values())
    bad = list((state.get("bad") or {}).values())
    notes = state.get("notes") or {}

    lines = [
        "# 最新五档盲选评价报告（自动同步）",
        "",
        f"- 同步时间：{datetime.now(TZ_CN).strftime('%Y-%m-%d %H:%M:%S')}（Asia/Shanghai）",
        f"- 统计：已评 **{len(tiers)}** 篇 ｜ 好段 **{len(good)}** 条 ｜ 差段 **{len(bad)}** 条 ｜ 偏好记录 **{len(recs)}** 条",
        "",
        "## 一、逐篇五档评分",
        "",
    ]
    for k, lv in sorted(tiers.items()):
        tid, letter = k.split("::", 1) if "::" in k else (k, "")
        note = (notes.get(k) or "").strip()
        lines.append(f"- [{tid} · {letter}] **{TIER_LABEL.get(lv, lv)} ({lv}分)**" + (f" ｜ 评语：{note}" if note else ""))
    lines += ["", f"## 二、好段收藏（{len(good)} 条）", ""]
    for x in good:
        gtags = list(x.get("tags") or [])
        gcom = (x.get("comment") or "").strip()
        if gcom:
            gtags.append(f"评论:{gcom}")
        gmeta = f" ｜ 亮点/建议：{'、'.join(gtags)}" if gtags else ""
        lines.append(f"- [{x.get('label','')} · {x.get('letter','')} · 第{int(x.get('idx',0))+1}段{gmeta}] {x.get('text','')}")
    lines += ["", f"## 三、差段标注与原因（{len(bad)} 条）", ""]
    for x in bad:
        tags = list(x.get("tags") or [])
        other = (x.get("other_reason") or "").strip()
        if other:
            tags.append(f"其他:{other}")
        lines.append(f"- [{x.get('label','')} · {x.get('letter','')} · 第{int(x.get('idx',0))+1}段 ｜ 原因：{'、'.join(tags) or '未填'}] {x.get('text','')}")

    md_path = db_dir / "evaluation_report_latest.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (db_dir / "session_index.json").write_text(
        json.dumps({
            "updated_at": datetime.now(TZ_CN).isoformat(),
            "state_json": str(db_dir / "preference_state.json"),
            "pref_jsonl": str(db_dir / "preference_db.jsonl"),
            "report_md": str(md_path),
            "counts": {"tiers": len(tiers), "good": len(good), "bad": len(bad), "records": len(recs)},
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return md_path


class ArenaHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, db_dir: Path, **kwargs):
        self.db_dir = db_dir
        super().__init__(*args, **kwargs)

    def do_POST(self):
        if self.path != "/api/save-pref":
            self.send_response(404)
            self.end_headers()
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            self.db_dir.mkdir(parents=True, exist_ok=True)
            (self.db_dir / "preference_state.json").write_text(
                json.dumps(payload.get("state", {}), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            recs = payload.get("records", [])
            (self.db_dir / "preference_db.jsonl").write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in recs) + ("\n" if recs else ""),
                encoding="utf-8",
            )
            md_path = write_latest_md(self.db_dir, payload)
            body = json.dumps({"ok": True, "count": len(recs), "report_md": md_path.name}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            err = json.dumps({"ok": False, "error": str(e)}).encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(err)))
            self.end_headers()
            self.wfile.write(err)

    def log_message(self, fmt, *args):
        pass


def main() -> None:
    ap = argparse.ArgumentParser(description="启动黄律文案擂台本地预览与偏好库自动同步服务")
    ap.add_argument("--dir", default=".", help="托管目录（包含 HTML 文件）")
    ap.add_argument("--db-dir", default="local_db", help="偏好库与自动 MD 报告输出目录")
    ap.add_argument("--port", type=int, default=8811, help="本地端口")
    args = ap.parse_args()

    serve_dir = str(Path(args.dir).resolve())
    db_dir = Path(args.db_dir).resolve()
    handler = functools.partial(ArenaHandler, directory=serve_dir, db_dir=db_dir)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Serving {serve_dir} at http://127.0.0.1:{args.port}/ (auto-save JSONL + MD -> {db_dir})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
