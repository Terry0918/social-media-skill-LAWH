"""将任意 runs/ 目录下的成稿打包为朱雀反 AI 检测待测队列（纯文本 + SHA-256 + 回执 CSV 模板）。"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path


def strip_md(md: str) -> str:
    text = md.replace("\r\n", "\n").strip()
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    body = "\n".join(lines).strip()
    body = re.sub(r"^#{1,6}\s+", "", body, flags=re.M)
    body = re.sub(r"\*\*(.*?)\*\*", r"\1", body)
    return body.strip() + "\n"


def count_words(body: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", body)) + len(re.findall(r"[A-Za-z0-9]+", body))


def main() -> None:
    ap = argparse.ArgumentParser(description="准备朱雀反 AI 检测纯文本待测队列")
    ap.add_argument("--runs-dir", required=True, help="包含各组子目录的 runs 路径")
    ap.add_argument("--out-dir", required=True, help="输出队列目录")
    ap.add_argument("--max-groups", type=int, default=0, help="可选：限制组数（0 表示全部）")
    args = ap.parse_args()

    runs_dir = Path(args.runs_dir)
    out_dir = Path(args.out_dir)
    txt_dir = out_dir / "texts"
    txt_dir.mkdir(parents=True, exist_ok=True)

    groups = sorted(p for p in runs_dir.iterdir() if p.is_dir())
    if args.max_groups > 0:
        groups = groups[:args.max_groups]

    queue = []
    idx = 0
    for gdir in groups:
        for md_path in sorted(gdir.glob("*.md")):
            raw = md_path.read_text(encoding="utf-8")
            plain = strip_md(raw)
            if len(plain.strip()) < 80:
                continue
            idx += 1
            item_id = f"ZQ-{idx:03d}"
            kind = "公众号" if "公众号" in md_path.stem else ("长视频" if "长视频" in md_path.stem else ("短视频" if "短视频" in md_path.stem else "其他"))
            sha12 = hashlib.sha256(plain.encode("utf-8")).hexdigest()[:12]
            out_txt = txt_dir / f"{item_id}_{gdir.name}_{kind}.txt"
            out_txt.write_text(plain, encoding="utf-8")
            queue.append({
                "id": item_id,
                "group": gdir.name,
                "kind": kind,
                "source_file": md_path.name,
                "txt_file": f"texts/{out_txt.name}",
                "words": count_words(plain),
                "chars": len(plain.strip()),
                "sha12": sha12,
                "ai_prob": "",
                "human_prob": "",
                "suspected_prob": "",
                "verdict": "",
                "detected_at": "",
                "source_note": "未测（请在朱雀官网登录态或官方 API 检测后如实回填）",
            })

    (out_dir / "queue.json").write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding="utf-8")
    csv_path = out_dir / "zhuque_results_template.csv"
    fields = ["id", "group", "kind", "source_file", "txt_file", "words", "chars", "sha12", "ai_prob", "human_prob", "suspected_prob", "verdict", "detected_at", "source_note"]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(queue)

    print(f"PREPARED {len(queue)} items -> {out_dir}")
    print(f"CSV template: {csv_path}")


if __name__ == "__main__":
    main()
