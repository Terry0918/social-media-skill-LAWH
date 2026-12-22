"""本地偏好库自动接收与静态预览服务器（仅绑定 127.0.0.1，零外部依赖）。

作用：
- 托管看板 HTML，方便直接在浏览器打开操作
- 监听 POST /api/save-pref，实时把用户的五档评分、好段、差段及原因标签、评语
  自动写入 local_db/preference_state.json 与 local_db/preference_db.jsonl，
  方便后续 AI 直接读取持续迭代自媒体写作 Skill！
"""
from __future__ import annotations

import argparse
import functools
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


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
            body = json.dumps({"ok": True, "count": len(recs)}).encode("utf-8")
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
    ap = argparse.ArgumentParser(description="启动黄律文案擂台本地预览与偏好库自动保存服务")
    ap.add_argument("--dir", default=".", help="托管目录（包含 HTML 文件）")
    ap.add_argument("--db-dir", default="local_db", help="偏好库 JSONL 输出目录")
    ap.add_argument("--port", type=int, default=8799, help="本地端口")
    args = ap.parse_args()

    serve_dir = str(Path(args.dir).resolve())
    db_dir = Path(args.db_dir).resolve()
    handler = functools.partial(ArenaHandler, directory=serve_dir, db_dir=db_dir)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Serving {serve_dir} at http://127.0.0.1:{args.port}/ (auto-save -> {db_dir / 'preference_db.jsonl'})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
