#!/usr/bin/env python3
"""radar_server.py — 标准本地热点监控工作台服务（纯标准库，零第三方依赖）

特点：
- 固定前端壳（app/），永不随内容重新生成 HTML；
- 真实读写本地 JSON/JSONL 数据目录：channels.json / items.json / dispatches.jsonl；
- 支持用户自定义任意监控频道与关键词、手动新增/导入热点、状态流转（热点池 → 预备题 → 生成中 → 已成稿）、记录派单。

用法：
  python scripts/radar_server.py --data-dir ./local_radar_data --port 8822
"""
from __future__ import annotations

import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

APP_DIR = Path(__file__).resolve().parent.parent / "app"
SEED_FILE = Path(__file__).resolve().parent.parent / "examples" / "sample_radar" / "radar_sample.json"


class RadarStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.channels_p = data_dir / "channels.json"
        self.items_p = data_dir / "items.json"
        self.dispatches_p = data_dir / "dispatches.jsonl"
        self._ensure_init()

    def _ensure_init(self) -> None:
        if not self.channels_p.exists() or not self.items_p.exists():
            seed = json.loads(SEED_FILE.read_text(encoding="utf-8")) if SEED_FILE.exists() else {}
            if not self.channels_p.exists():
                chs = seed.get("channels") or [
                    {"id": f"ch_{i+1}", "name": name, "keywords": [name], "enabled": True}
                    for i, name in enumerate(seed.get("watchlist", ["综合"]))
                ]
                self.channels_p.write_text(json.dumps(chs, ensure_ascii=False, indent=2), encoding="utf-8")
            if not self.items_p.exists():
                items = []
                for i, raw in enumerate(seed.get("items", []), 1):
                    it = dict(raw)
                    it.setdefault("id", f"H-{i:02d}")
                    it["channel"] = it.get("channel") or it.get("category") or "综合"
                    it["status"] = "new"
                    items.append(it)
                self.items_p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    def state(self) -> dict:
        channels = json.loads(self.channels_p.read_text(encoding="utf-8"))
        items = json.loads(self.items_p.read_text(encoding="utf-8"))
        dispatches = []
        if self.dispatches_p.exists():
            for line in self.dispatches_p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        dispatches.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        return {"channels": channels, "items": items, "dispatches": dispatches}

    def save_channels(self, channels: list) -> dict:
        self.channels_p.write_text(json.dumps(channels, ensure_ascii=False, indent=2), encoding="utf-8")
        return self.state()

    def set_item_status(self, item_id: str, status: str) -> dict:
        items = json.loads(self.items_p.read_text(encoding="utf-8"))
        for it in items:
            if it.get("id") == item_id:
                it["status"] = status
                break
        self.items_p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        return self.state()

    def add_item(self, item: dict) -> dict:
        items = json.loads(self.items_p.read_text(encoding="utf-8"))
        items.insert(0, item)
        self.items_p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        return self.state()

    def import_items(self, incoming: list) -> dict:
        items = json.loads(self.items_p.read_text(encoding="utf-8"))
        exist = {it.get("id") for it in items}
        fresh = [it for it in incoming if it.get("id") not in exist]
        items = fresh + items
        self.items_p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        return self.state()

    def add_dispatch(self, rec: dict) -> dict:
        with self.dispatches_p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if rec.get("item_id"):
            return self.set_item_status(rec["item_id"], "generating")
        return self.state()


def make_handler(store: RadarStore):
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, obj: dict, code: int = 200) -> None:
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_body(self) -> dict:
            n = int(self.headers.get("Content-Length", "0") or 0)
            if not n:
                return {}
            return json.loads(self.rfile.read(n).decode("utf-8"))

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/api/state":
                return self._send_json(store.state())
            if path in ("/", "/index.html"):
                fp = APP_DIR / "index.html"
            elif path.startswith("/examples/"):
                fp = (APP_DIR.parent / path.lstrip("/")).resolve()
                if not str(fp).startswith(str((APP_DIR.parent / "examples").resolve())):
                    return self.send_error(403)
            else:
                fp = (APP_DIR / path.lstrip("/")).resolve()
                if not str(fp).startswith(str(APP_DIR.resolve())):
                    return self.send_error(403)
            if not fp.is_file():
                return self.send_error(404)
            data = fp.read_bytes()
            ctype = mimetypes.guess_type(str(fp))[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype == "application/javascript":
                ctype += "; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            body = self._read_body()
            if path == "/api/channels/save":
                return self._send_json(store.save_channels(body.get("channels", [])))
            if path == "/api/items/status":
                return self._send_json(store.set_item_status(body.get("id", ""), body.get("status", "new")))
            if path == "/api/items/add":
                return self._send_json(store.add_item(body.get("item", {})))
            if path == "/api/items/import":
                return self._send_json(store.import_items(body.get("items", [])))
            if path == "/api/dispatch":
                return self._send_json(store.add_dispatch(body))
            self.send_error(404)

        def log_message(self, fmt: str, *args) -> None:
            return

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(description="启动标准本地热点监控工作台服务")
    ap.add_argument("--data-dir", required=True, help="本地数据持久化目录（建议放在项目外部私有目录）")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8822)
    args = ap.parse_args()

    store = RadarStore(Path(args.data_dir))
    srv = ThreadingHTTPServer((args.host, args.port), make_handler(store))
    print(f"RADAR WORKBENCH RUNNING: http://{args.host}:{args.port}/ (data={args.data_dir})", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
