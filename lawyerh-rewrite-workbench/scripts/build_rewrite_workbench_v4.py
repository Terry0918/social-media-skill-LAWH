"""Build the fixed-template v4 workbench: shell HTML + separate board data file.

Template (never changes with content): scripts/v4/{page.html,style.css,model.js,storage.js,workbench.js}
Data (per batch): a single `window.BOARD_DATA = {...};` file loaded by the shell; swap only this file.

Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import tempfile
from pathlib import Path

ASSETS = Path(__file__).with_name("v4")
REPO = "https://github.com/Terry0918/social-media-skill-LAWH"
AUTHOR = "黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）"
LICENSE = "Custom MIT with Anthropic/Claude Restriction"
VERSION = "4.0.0"
VERSION_TAG = "v4"
APP_TITLE = "改写对比工作台"
PALETTE = ["claude", "dsh_direct", "dsh_cheap", "wb", "zcode", "m0", "m1", "m2", "m3"]
LEGACY_MODELS = {
    "claude": {"tag": "Claude · 便宜优先", "short": "Claude", "sub": "便宜优先"},
    "dsh_direct": {"tag": "DSH · DeepSeek 直连", "short": "DSH直连", "sub": "DeepSeek 直连"},
    "dsh_cheap": {"tag": "DSH · 便宜优先", "short": "DSH便宜", "sub": "便宜优先"},
    "wb": {"tag": "WorkBuddy · 便宜优先", "short": "WorkBuddy", "sub": "便宜优先"},
    "zcode": {"tag": "ZCode · 便宜优先", "short": "ZCode", "sub": "便宜优先"},
    "m0": {"tag": "改写 6", "short": "改写6", "sub": ""},
    "m1": {"tag": "改写 7", "short": "改写7", "sub": ""},
    "m2": {"tag": "改写 8", "short": "改写8", "sub": ""},
    "m3": {"tag": "改写 9", "short": "改写9", "sub": ""},
}
SENTENCE = re.compile(r"[^。！？!?；;\n]+(?:[。！？!?；;]+[”’」』）)]*)?|[。！？!?；;]+[”’」』）)]*")


# --------------------------------------------------------------------------- parsing (same rules as the v3 board)
def split_em(text: str) -> list[dict]:
    """Split a paragraph at **bold** spans into independent em blocks."""
    if "**" not in text:
        return [{"p": text}]
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    out = []
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append({"em": part[2:-2].strip()})
        else:
            out.append({"p": part})
    return out or [{"p": text}]


def parse_document(md: str) -> tuple[str, list[dict], int, int]:
    """Return title, blocks (h / q / em / p), whitespace-stripped chars, pure chars."""
    md = re.sub(r"^<!--.*?-->\s*", "", md.lstrip("\ufeff"), flags=re.S).strip()
    lines = md.splitlines()
    title = ""
    blocks: list[dict] = []
    buf: list[str] = []
    qbuf: list[str] = []

    def flush_para() -> None:
        nonlocal buf
        if buf:
            text = "".join(x.strip() for x in buf)
            buf = []
            blocks.extend(split_em(text))

    def flush_q() -> None:
        nonlocal qbuf
        if qbuf:
            blocks.append({"q": " ".join(x.strip() for x in qbuf)})
            qbuf = []

    for line in lines:
        s = line.strip()
        if s.startswith("# ") and not title:
            flush_para()
            flush_q()
            title = s[2:].strip()
            continue
        if s.startswith("## "):
            flush_para()
            flush_q()
            blocks.append({"h": s[3:].strip()})
            continue
        if s.startswith(">"):
            flush_para()
            qbuf.append(s[1:].strip())
            continue
        if not s:
            flush_para()
            flush_q()
            continue
        flush_q()
        buf.append(s)
    flush_para()
    flush_q()
    all_text = title + "".join(b.get("h", "") + b.get("q", "") + b.get("em", "") + b.get("p", "") for b in blocks)
    count_ws = len(re.sub(r"\s+", "", all_text))
    count_pure = len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", all_text))
    return title, blocks, count_ws, count_pure


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _inline_md(s: str) -> str:
    s = _esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def md_to_html(md: str) -> str:
    """Read-only ledger markdown -> small HTML (headings, lists, quotes, bold, code, hr); all escaped."""
    out: list[str] = []
    in_ul = False
    in_quote = False

    def close_lists() -> None:
        nonlocal in_ul, in_quote
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_quote:
            out.append("</blockquote>")
            in_quote = False

    for raw in md.splitlines():
        s = raw.strip()
        if not s:
            close_lists()
            continue
        if s == "---":
            close_lists()
            out.append("<hr>")
            continue
        if s.startswith("### "):
            close_lists()
            out.append('<h4 class="led-h4">' + _inline_md(s[4:]) + "</h4>")
            continue
        if s.startswith("## "):
            close_lists()
            out.append('<h3 class="led-h3">' + _inline_md(s[3:]) + "</h3>")
            continue
        if s.startswith("# "):
            close_lists()
            out.append('<h3 class="led-h3">' + _inline_md(s[2:]) + "</h3>")
            continue
        if s.startswith(">"):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_quote:
                out.append("<blockquote>")
                in_quote = True
            out.append("<p>" + _inline_md(s[1:].strip()) + "</p>")
            continue
        if s.startswith("- ") or s.startswith("* ") or re.match(r"^\d+\.\s", s):
            if in_quote:
                out.append("</blockquote>")
                in_quote = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            item = re.sub(r"^(\d+\.\s+|[-*]\s+)", "", s)
            out.append("<li>" + _inline_md(item) + "</li>")
            continue
        close_lists()
        out.append("<p>" + _inline_md(s) + "</p>")
    close_lists()
    return "\n".join(out)


def pick_section(md: str, anchor: str) -> str:
    """Cut a `## ...` section out of a markdown document. Anchor: heading prefix (e.g. 二) or full text."""
    if not anchor:
        return md.strip()
    pattern = r"^## " + re.escape(anchor) + r"[、.\s：:]?.*$"
    m = re.search(pattern, md, flags=re.M)
    if not m:
        raise ValueError(f"台账中找不到章节：## {anchor}…")
    rest = md[m.end():]
    nxt = re.search(r"^## ", rest, flags=re.M)
    return md[m.start(): m.end() + (nxt.start() if nxt else len(rest))].strip()


def read_text(path: Path, what: str) -> str:
    if not path.is_file():
        raise ValueError(f"{what} 不存在：{path}")
    if path.suffix.lower() not in (".md", ".txt"):
        raise ValueError(f"{what} 须为 .md 或 .txt：{path}")
    raw = path.read_text(encoding="utf-8-sig")
    if not raw.strip():
        raise ValueError(f"{what} 为空：{path}")
    if "\0" in raw:
        raise ValueError(f"{what} 含空字符：{path}")
    return raw


def doc_entry(path: Path, model_meta: dict, extra: dict | None = None) -> dict:
    raw = read_text(path, "稿件")
    title, blocks, count_ws, count_pure = parse_document(raw)
    out = {
        "model": model_meta.get("tag") or model_meta.get("short") or path.stem,
        "tag": model_meta.get("tag") or path.stem,
        "short": model_meta.get("short") or path.stem,
        "sub": model_meta.get("sub", ""),
        "file": path.name,
        "count_ws": count_ws,
        "count_pure": count_pure,
        "title": title,
        "blocks": blocks,
    }
    if extra:
        out.update(extra)
    return out


# --------------------------------------------------------------------------- board config
def resolve(base: Path, p: str) -> Path:
    q = Path(p)
    return q if q.is_absolute() else (base / q)


def split_label_path(value: str) -> tuple[str | None, str]:
    """'标签:路径' → (标签, 路径); Windows drive paths (C:\\...) are left alone."""
    if re.match(r"^[A-Za-z]:[\\/]", value):
        return None, value
    if ":" in value:
        label, path = value.split(":", 1)
        if label and path and not any(ch in label for ch in "/\\") and not re.search(r"\.[A-Za-z0-9]+$", label):
            return label.strip(), path.strip()
    return None, value


def default_storage(date: str, board_id: str, overrides: dict | None) -> dict:
    date8 = re.sub(r"\D", "", date) or board_id or "board"
    storage = {
        "reviewKey": f"wh{date8}_v4_review",
        "basketKey": f"wh{date8}_v4_basket",
        "legacyReviewKeys": [f"wh{date8}_v3_review", f"wh{date8}_review_v4"],
        "legacyBasketKeys": [f"wh{date8}_v3_basket"],
        "reviewFile": f"review_{date8}_v4.json",
    }
    if overrides:
        merged = dict(storage)
        for key, value in overrides.items():
            if key == "legacyReviewKeys" or key == "legacyBasketKeys":
                merged[key] = list(dict.fromkeys(list(storage[key]) + list(value or [])))
            elif value not in (None, ""):
                merged[key] = value
        storage = merged
    return storage


def build_data_from_config(cfg: dict, base_dir: Path, args, *, default_topic: str | None = None) -> dict:
    title = args.title or cfg.get("title") or APP_TITLE
    date = args.date or cfg.get("date") or ""
    board_id = str(cfg.get("boardId") or re.sub(r"\D", "", date) or "")
    topics = cfg.get("topics") or {}
    genres = cfg.get("genres") or {}
    models = cfg.get("models") or {}
    model_order = list(cfg.get("modelOrder") or models.keys())
    if not topics or not genres or not model_order:
        raise ValueError("board 配置需要 topics / genres / modelOrder（models）")
    if not any(k in models for k in model_order):
        raise ValueError("board 配置缺少 models 定义")

    topic_map = {}
    for tk, tv in topics.items():
        if isinstance(tv, str):
            tv = {"label": tv, "short": tv}
        label = tv.get("label") or tv.get("short") or tk
        short = tv.get("short") or label
        topic_map[tk] = {
            "label": label,
            "short": short,
            "tab": tv.get("tab") or short,
            "note": tv.get("note", ""),
        }
    model_map = {}
    for mk in model_order:
        mv = models[mk] if isinstance(models.get(mk), dict) else {"tag": str(models.get(mk, mk))}
        model_map[mk] = {
            "tag": mv.get("tag") or mv.get("short") or mk,
            "short": mv.get("short") or mv.get("tag") or mk,
            "sub": mv.get("sub", ""),
        }

    cards_cfg = cfg.get("cards") or {}
    cards: dict[str, dict] = {}
    keys: list[str] = []
    for tk in topic_map:
        for gk in genres:
            key = f"{tk}|{gk}"
            src = cards_cfg.get(key) or {}
            group = {}
            for mk in model_order:
                if mk not in src or src[mk] in (None, ""):
                    continue
                spec = src[mk]
                extra = {}
                if isinstance(spec, dict):
                    extra = {k: v for k, v in spec.items() if k not in ("file",)}
                    spec = spec.get("file")
                if not spec:
                    continue
                group[mk] = doc_entry(resolve(base_dir, spec), model_map[mk], extra)
            if group:
                cards[key] = group
                keys.append(key)
    if not cards:
        raise ValueError("board 配置里没有可读取的 cards 稿件")

    all_cols = [f"{gk}|{mk}" for gk in genres for mk in model_order]
    default_cols = cfg.get("defaultCols") or all_cols
    default_cols = [c for c in default_cols if c in all_cols] or all_cols

    ledger_cfg = cfg.get("ledger") or {}
    ledger = {}
    for tk in topic_map:
        ref = ledger_cfg.get(tk)
        if ref is None:
            continue
        if isinstance(ref, str):
            file_part, _, anchor = ref.partition("#")
            ref = {"file": file_part, "anchor": anchor}
        md_full = read_text(resolve(base_dir, ref["file"]), "原文原稿台账")
        section = pick_section(md_full, ref.get("anchor", ""))
        ledger[tk] = {
            "title": ref.get("title") or f"原文原稿 · 事实台账（题 {tk}）",
            "source": ref.get("source") or f"{Path(ref['file']).name} ｜ 只读参考，不可评分",
            "md": section,
            "html": md_to_html(section),
        }
    if not ledger:
        raise ValueError("board 配置缺少 ledger（原文原稿 / 事实台账）")

    storage = default_storage(date, board_id, cfg.get("storage"))
    data = {
        "schema": "lawyerh-rewrite-board-v4",
        "feedbackSchema": "lawyerh-rewrite-feedback-v5",
        "app": "rewrite-workbench",
        "version": VERSION,
        "versionTag": VERSION_TAG,
        "title": title,
        "titleShort": args.title_short or cfg.get("titleShort") or title,
        "date": date,
        "boardId": board_id,
        "topics": topic_map,
        "genres": genres,
        "modelOrder": model_order,
        "models": model_map,
        "nModels": len(model_order),
        "keys": keys,
        "cards": cards,
        "allCols": all_cols,
        "defaultCols": default_cols,
        "defaultTopic": cfg.get("defaultTopic") or next(iter(topic_map)),
        "defaultGenre": cfg.get("defaultGenre") or next(iter(genres)),
        "ledger": ledger,
        "storage": storage,
        "staticHref": cfg.get("staticHref", ""),
        "credit": "" if args.no_author else (cfg.get("credit") if "credit" in cfg else AUTHOR),
        "license": cfg.get("license", LICENSE) if not args.no_author else "",
        "repo": "" if args.no_author else cfg.get("repo", REPO),
    }
    return data


def build_board_topic(cfg: dict, base_dir: Path, args) -> dict:
    return build_data_from_config(cfg, base_dir, args)


# --------------------------------------------------------------------------- legacy single-document inputs
def legacy_board(title: str, genre: str, date: str, ledger_file: Path | None,
                 versions: list[tuple[str, Path]], args) -> dict:
    """Base document + rewrites → a 1-topic, 1-genre board with the base as ledger."""
    if not versions:
        raise ValueError("至少需要一份改写稿")
    topic_label = title or "对照"
    gk = "main"
    models = {}
    cards = {f"A|{gk}": {}}
    for i, (label, path) in enumerate(versions):
        if i >= len(PALETTE):
            raise ValueError("最多支持 9 列（底稿之外最多 9 份对照稿）")
        mk = PALETTE[i]
        clean = re.sub(r"\s+", " ", label).strip() or path.stem
        models[mk] = {"tag": clean, "short": clean if len(clean) <= 8 else clean[:8], "sub": path.name}
        cards[f"A|{gk}"][mk] = doc_entry(path, models[mk])
    ledger = {}
    if ledger_file is not None:
        raw = read_text(ledger_file, "底稿")
        ledger["A"] = {
            "title": "原文原稿",
            "source": ledger_file.name + " ｜ 只读参考，不可评分",
            "md": raw.strip(),
            "html": md_to_html(raw),
        }
    board_id = re.sub(r"\D", "", date) or "board"
    storage = default_storage(date, board_id, None)
    storage["reviewKey"] = "wh" + (board_id if board_id != "board" else "local") + "_v4_review"
    storage["basketKey"] = "wh" + (board_id if board_id != "board" else "local") + "_v4_basket"
    storage["reviewFile"] = f"review_{board_id if board_id != 'board' else 'local'}_v4.json"
    order = list(models)
    return {
        "schema": "lawyerh-rewrite-board-v4",
        "feedbackSchema": "lawyerh-rewrite-feedback-v5",
        "app": "rewrite-workbench",
        "version": VERSION,
        "versionTag": VERSION_TAG,
        "title": title or APP_TITLE,
        "titleShort": args.title_short or title or APP_TITLE,
        "date": date,
        "boardId": board_id,
        "topics": {"A": {"label": topic_label, "short": topic_label, "tab": topic_label[:12], "note": ""}},
        "genres": {gk: genre or "正文"},
        "modelOrder": order,
        "models": models,
        "nModels": len(order),
        "keys": [f"A|{gk}"],
        "cards": cards,
        "allCols": [f"{gk}|{m}" for m in order],
        "defaultCols": [f"{gk}|{m}" for m in order],
        "defaultTopic": "A",
        "defaultGenre": gk,
        "ledger": ledger,
        "storage": storage,
        "staticHref": "",
        "credit": "" if args.no_author else AUTHOR,
        "license": "" if args.no_author else LICENSE,
        "repo": "" if args.no_author else REPO,
    }


# --------------------------------------------------------------------------- output
def render_shell(data: dict, data_src: str, inline_data: bool) -> str:
    def asset(name: str) -> str:
        return (ASSETS / name).read_text(encoding="utf-8")

    page = asset("page.html")
    title = data.get("title") or APP_TITLE
    if data.get("date"):
        title += " · " + data["date"]
    page = page.replace("<!-- TITLE -->", html.escape(title))
    page = page.replace("<!-- STYLE -->", asset("style.css"))
    page = page.replace("<!-- DATA_SRC -->", html.escape(data_src, quote=True))
    if data.get("staticHref"):
        link = '<a href="' + html.escape(data["staticHref"], quote=True) + '">打开手机静态版</a>（无需脚本，直接显示 原文原稿与各列全文）。<br>\n  '
        page = page.replace("<!-- NOSCRIPT -->", link)
    else:
        page = page.replace("<!-- NOSCRIPT -->", "")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    if inline_data:
        data_tag = "<script>window.BOARD_DATA = " + payload + ";</script>"
    else:
        data_tag = '<script src="' + html.escape(data_src, quote=True) + '"></script>'
    page = page.replace("<!-- DATA -->", data_tag)
    model = asset("model.js")
    storage = asset("storage.js")
    workbench = asset("workbench.js")
    boot = r"""
(function boot(){
  function fail(err){
    var box = document.createElement('div');
    box.className = 'noscript-box';
    box.style.display = 'block';
    box.textContent = '工作台启动失败：' + (err && err.message ? err.message : err);
    document.body.insertBefore(box, document.body.firstChild);
  }
  function run(){ try { startWorkbench(); } catch (err) { fail(err); } }
  var q = null;
  try { q = new URLSearchParams(location.search).get('data'); } catch (e) {}
  var def = document.body.getAttribute('data-data-src') || '';
  if (q && q !== def) {
    var s = document.createElement('script');
    s.src = q;
    s.onload = run;
    s.onerror = function(){ fail(new Error('无法加载数据文件 ' + q)); };
    document.head.appendChild(s);
  } else run();
})();
"""
    script = "function startWorkbench(){\n" + model + "\n" + storage + "\n" + workbench + "\n}\n" + boot
    return page.replace("/* SCRIPT */", script)


def render_static(data: dict) -> str:
    """No-script fallback: every topic, the ledger and the default columns as <details> + readonly textarea."""
    esc = html.escape
    title = (data.get("title") or APP_TITLE) + (" · " + data["date"] if data.get("date") else "")
    parts = [
        "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">",
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">",
        "<title>" + esc(title) + "（手机静态版）</title><style>",
        "body{margin:0;background:#f6f4ef;color:#1e2328;font:15px/1.75 -apple-system,'PingFang SC','Microsoft YaHei',sans-serif}",
        "header{padding:10px 12px;background:#fff;border-bottom:1px solid #e2ddd3;font-weight:700}",
        "main{padding:8px 10px 40px}h2{font-size:16px;margin:14px 0 6px;padding-left:8px;border-left:4px solid #b84a39}",
        "h3{font-size:14.5px;margin:10px 0 4px;color:#b84a39}",
        "details{background:#fff;border:1px solid #e2ddd3;border-radius:10px;margin:6px 0;overflow:hidden}",
        "summary{padding:9px 12px;font-weight:600;cursor:pointer;background:#fbfaf7}",
        "textarea{display:block;width:100%;box-sizing:border-box;border:0;border-top:1px dashed #e2ddd3;padding:10px 12px;font:inherit;font-size:14px;line-height:1.8;resize:vertical;background:#fff;color:#1e2328}",
        ".ledger{padding:8px 12px;border-top:1px dashed #e2ddd3;font-size:13.5px}",
        ".ledger h4{font-size:13px;margin:8px 0 3px;color:#b84a39}.ledger ul{padding-left:18px}",
        ".tip{color:#666d74;font-size:12.5px;margin:4px 0 10px}",
        "</style></head><body><header>" + esc(title) + " · 手机静态版</header><main>",
        "<p class=\"tip\">无脚本静态版：点 ▸ 展开每篇；长按或全选即可复制正文。交互评分请用电脑浏览器打开工作台 HTML。</p>",
    ]
    default_cols = data.get("defaultCols") or []
    for tk, topic in data.get("topics", {}).items():
        parts.append("<h2>" + esc(topic.get("label", tk)) + "</h2>")
        led = (data.get("ledger") or {}).get(tk)
        if led:
            parts.append("<details><summary>原文原稿 · 事实台账</summary><div class=\"ledger\">" + led.get("html", "") + "</div></details>")
        for cid in default_cols:
            gk, mk = cid.split("|", 1)
            doc = (data.get("cards") or {}).get(f"{tk}|{gk}", {}).get(mk)
            if not doc:
                continue
            label = data["genres"].get(gk, gk) + " · " + data["models"].get(mk, {}).get("tag", mk)
            text = doc.get("title", "") + "\n\n" + "\n\n".join(
                b.get("h", b.get("q", b.get("em", b.get("p", "")))) for b in doc.get("blocks", []))
            parts.append("<details><summary>" + esc(label) + "</summary><textarea readonly rows=\"10\">" + esc(text) + "</textarea></details>")
    parts.append("</main></body></html>")
    return "\n".join(parts)


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as temp:
        temp.write(text)
    Path(temp.name).replace(path)


# --------------------------------------------------------------------------- cli
def load_json(path: Path, what: str) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{what} 读取失败：{exc}")


def collect_legacy(args) -> dict:
    date = args.date or ""
    title = args.title or APP_TITLE
    if args.board:
        cfg = load_json(args.board, "board 配置")
        return build_data_from_config(cfg, args.board.resolve().parent, args)
    if args.config:
        cfg = load_json(args.config, "配置文件")
        base_dir = args.config.resolve().parent
        if "cards" in cfg and "topics" in cfg:
            return build_data_from_config(cfg, base_dir, args)
        topic = cfg.get("topic") or args.title or "对照"
        genre = args.genre or cfg.get("genre") or "正文"
        versions_cfg = cfg.get("versions") or []
        if not versions_cfg:
            raise ValueError("配置里没有 versions")
        files = [(v.get("model") or Path(v["file"]).stem, resolve(base_dir, v["file"])) for v in versions_cfg]
        ledger_file = resolve(base_dir, cfg["base"]) if cfg.get("base") else (files[0][1] if files else None)
        return legacy_board(topic, genre, date, ledger_file, files[1:], args)
    if args.input_dir:
        folder = args.input_dir
        if not folder.is_dir():
            raise ValueError(f"目录不存在：{folder}")
        files = sorted([p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in (".md", ".txt")
                        and not p.name.startswith(("_", "."))])
        if len(files) < 2:
            raise ValueError("目录模式至少需要 2 份 .md / .txt（首份为底稿）")
        genre = args.genre or "正文"
        versions = [(p.stem, p) for p in files[1:]]
        return legacy_board(title, genre, date, files[0], versions, args)
    if args.base or args.variant:
        if not (args.base and args.variant):
            raise ValueError("--base 与 --variant 需同时使用")
        _, base_path = split_label_path(args.base)
        ledger_file = Path(base_path)
        versions = []
        for item in args.variant:
            label, path = split_label_path(item)
            versions.append((label or Path(path).stem, Path(path)))
        return legacy_board(title, args.genre or "正文", date, ledger_file, versions, args)
    raise ValueError("请用 --board / --config / --input-dir / --base+--variant 指定内容")


def main() -> None:
    parser = argparse.ArgumentParser(description=f"生成改写对比工作台 v{VERSION}（固定模板 HTML + 独立数据文件）")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--board", type=Path, help="board 配置 JSON（题目/体裁/模型/台账/cards 路径）")
    source.add_argument("--config", type=Path, help="简化配置 JSON（topic + versions，或 board 配置）")
    source.add_argument("--input-dir", type=Path, help="按文件名顺序读取本层 .md/.txt，首份为底稿，其余为对照列")
    source.add_argument("--base", help="原稿路径（可写 标签:路径）")
    parser.add_argument("--variant", action="append", default=[], help="对照稿，可重复：标签:路径")
    parser.add_argument("--title", help="主题 / 标题")
    parser.add_argument("--title-short", help="顶栏短标题（默认取配置 titleShort / title）")
    parser.add_argument("--genre", help="单篇模式的体裁名")
    parser.add_argument("--date", help="批次日期，如 2026-12-25")
    parser.add_argument("--no-author", action="store_true", help="中性演示：不写入署名与仓库链接")
    parser.add_argument("--out", required=True, type=Path, help="输出 .html（固定模板壳）")
    parser.add_argument("--data-name", help="数据文件名（默认 <out 名>_data.js），与 HTML 同目录")
    parser.add_argument("--inline-data", action="store_true", help="把数据内嵌进 HTML，单文件分发（无独立数据文件）")
    parser.add_argument("--static-out", type=Path, help="另写一份无脚本手机静态 HTML")
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() != ".html" or args.out.is_symlink():
            raise ValueError("--out 须为 .html 文件")
        data = collect_legacy(args)
        data_src = "" if args.inline_data else (args.data_name or (args.out.stem + "_data.js"))
        if args.static_out and not data.get("staticHref"):
            data["staticHref"] = args.static_out.name
            data_src = "" if args.inline_data else (args.data_name or (args.out.stem + "_data.js"))
        page = render_shell(data, data_src, args.inline_data)
        write_atomic(args.out, page)
        if not args.inline_data:
            payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
            data_path = args.out.parent / data_src
            write_atomic(data_path, "/* 改写对比工作台 v4 数据文件 · 模板固定，只换本文件 */\nwindow.BOARD_DATA = " + payload + ";\n")
        if args.static_out and args.static_out.resolve() != args.out.resolve():
            write_atomic(args.static_out, render_static(data))
        extra = " · inline" if args.inline_data else " · data " + data_src
        print(f"v{VERSION} · {args.out} · {args.out.stat().st_size:,} bytes{extra}")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
