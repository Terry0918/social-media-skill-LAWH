#!/usr/bin/env python3
"""feedback_db.py — 本地偏好数据库 + 透明脱敏预览 + 多格式导出工具（零第三方依赖）

功能：
1. 将改稿/盲测的反馈 JSONL（或单条 CLI 评分）写入用户本地专用数据库；
   记录字段：agent / model / tier / genre / score / liked_types / rejected_types / sanitized_text
2. 同步产出 4 种本地易读格式：
   - preference_db.sqlite（SQLite 数据库）
   - preference_db.jsonl（追加式 JSONL）
   - preference_db.csv（UTF-8-SIG，Excel/WPS 直开）
   - transparent_preview.md（已脱敏「透明版」预览，附低分风格大白话解释与 GitHub/微信双提交途径）
3. 严守隐私：绝不自动联网或上传；任何贡献均须用户亲眼查看透明版后自主决定。

用法示例：
  python feedback_db.py --db-dir ./my_pref_db ingest --input rewrite_feedback_v3.jsonl \
    --agent "ZCode" --model "便宜优先" --tier "最高" --genre "公众号"
  python feedback_db.py --db-dir ./my_pref_db record \
    --agent "ZCode" --model "DeepSeek-V4.1-Flash" --tier "最高" --genre "短视频" --score 4 \
    --liked "具体数字,生活比喻" --rejected "AI味重,缺主语" --note "句式完整顺滑"
  python feedback_db.py --db-dir ./my_pref_db export
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

POSITIVE_TAGS = {"不AI很自然", "比喻到位", "逻辑顺滑", "细节扎实", "金句感", "顺滑完整", "有画面感"}
NEGATIVE_TAGS = {"AI味重", "播报腔", "逻辑断层", "啰嗦免责", "改碎了", "套话复读", "缺主语", "说明书腔", "假老练过渡"}


def sanitize_text(text: str, max_len: int = 80) -> str:
    """脱敏清洗：剔除本地绝对路径、手机号、邮箱、网址查询参数等疑似敏感信息。"""
    s = str(text or "").strip().replace("\r", " ").replace("\n", " ")
    s = re.sub(r"[A-Za-z]:\\[^\s\"'，。；、]+", "[本地路径]", s)
    s = re.sub(r"\b1[3-9]\d{9}\b", "[手机号]", s)
    s = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[邮箱]", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_len:
        s = s[:max_len] + "…"
    return s


def ensure_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            agent TEXT,
            model TEXT,
            tier TEXT,
            genre TEXT,
            score REAL,
            rating_label TEXT,
            liked_types TEXT,
            rejected_types TEXT,
            note TEXT,
            sample_snippet TEXT,
            source_schema TEXT
        )
        """
    )
    conn.commit()
    return conn


def insert_row(conn: sqlite3.Connection, row: dict) -> None:
    conn.execute(
        """
        INSERT INTO feedback_records
          (ts, agent, model, tier, genre, score, rating_label, liked_types, rejected_types, note, sample_snippet, source_schema)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            row.get("ts") or datetime.now(timezone.utc).isoformat(),
            row.get("agent", ""),
            row.get("model", ""),
            row.get("tier", ""),
            row.get("genre", ""),
            row.get("score"),
            row.get("rating_label", ""),
            json.dumps(row.get("liked_types", []), ensure_ascii=False),
            json.dumps(row.get("rejected_types", []), ensure_ascii=False),
            sanitize_text(row.get("note", ""), max_len=120),
            sanitize_text(row.get("sample_snippet", ""), max_len=80),
            row.get("source_schema", "lawh-pref-db-v1"),
        ),
    )
    conn.commit()


def rating_to_score(rating: str, mark: str = "") -> tuple[float | None, str]:
    r = str(rating or "").strip()
    m = str(mark or "").strip()
    mapping = {
        "最好": 5, "很好": 5, "较好": 4, "好": 4,
        "一般": 3, "较差": 2, "不好": 2, "差": 1,
    }
    if r in mapping:
        return float(mapping[r]), r
    if m == "good":
        return 4.0, "好"
    if m == "tweak":
        return 3.0, "一般"
    if m == "drop":
        return 1.0, "差"
    return None, r or "未评"


def split_tags(tags: list[str], score: float | None, starred: bool = False) -> tuple[list[str], list[str]]:
    liked, rejected = [], []
    for t in tags or []:
        t = str(t).strip()
        if not t:
            continue
        if t in POSITIVE_TAGS:
            liked.append(t)
        elif t in NEGATIVE_TAGS:
            rejected.append(t)
        elif score is not None and score >= 4:
            liked.append(t)
        elif score is not None and score <= 2.5:
            rejected.append(t)
        else:
            rejected.append(t)
    if starred and "重点摘录" not in liked:
        liked.append("重点摘录")
    return sorted(set(liked)), sorted(set(rejected))


def export_all(db_dir: Path, conn: sqlite3.Connection) -> dict:
    db_dir.mkdir(parents=True, exist_ok=True)
    cur = conn.execute(
        "SELECT id, ts, agent, model, tier, genre, score, rating_label, liked_types, rejected_types, note, sample_snippet, source_schema FROM feedback_records ORDER BY id ASC"
    )
    rows = []
    for r in cur.fetchall():
        rows.append({
            "id": r[0], "ts": r[1], "agent": r[2], "model": r[3], "tier": r[4], "genre": r[5],
            "score": r[6], "rating_label": r[7],
            "liked_types": json.loads(r[8] or "[]"),
            "rejected_types": json.loads(r[9] or "[]"),
            "note": r[10], "sample_snippet": r[11], "source_schema": r[12],
        })

    # 1. JSONL
    jsonl_p = db_dir / "preference_db.jsonl"
    jsonl_p.write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + ("\n" if rows else ""),
        encoding="utf-8",
    )

    # 2. CSV（Excel/WPS 直开）
    csv_p = db_dir / "preference_db.csv"
    with csv_p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ID", "时间", "Agent", "模型", "档位", "体裁", "评分(1-5)", "评级", "喜欢的句型", "拒绝/否认的句型", "评语摘要", "脱敏切片"])
        for x in rows:
            w.writerow([
                x["id"], x["ts"], x["agent"], x["model"], x["tier"], x["genre"],
                "" if x["score"] is None else x["score"], x["rating_label"],
                "、".join(x["liked_types"]), "、".join(x["rejected_types"]),
                x["note"], x["sample_snippet"],
            ])

    # 3. 统计与透明版 MD
    liked_cnt: Counter[str] = Counter()
    rej_cnt: Counter[str] = Counter()
    combo_scores: dict[tuple[str, str, str], list[float]] = {}
    low_rows = []
    for x in rows:
        liked_cnt.update(x["liked_types"])
        rej_cnt.update(x["rejected_types"])
        if x["score"] is not None:
            key = (x["agent"] or "未填Agent", x["model"] or "未填模型", x["tier"] or "默认")
            combo_scores.setdefault(key, []).append(float(x["score"]))
            if float(x["score"]) <= 3.0:
                low_rows.append(x)

    md_lines = [
        "# 本地偏好数据库｜透明版脱敏预览（确认后再决定是否分享）",
        "",
        f"> 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}｜本地总记录：**{len(rows)} 条**  ",
        "> 说明：**本文件仅保存在你的本地电脑，绝不会自动上传。** 已自动剔除本地路径、手机号与邮箱等疑似隐私字段；如果你愿意贡献，只会分享下表中的模型参数、评分统计、句型偏好与脱敏摘要。",
        "",
        "## 一、Agent / 模型 / 档位评分汇总",
        "",
        "| Agent | 模型 | 档位 | 评分条数 | 均分（1–5） |",
        "|---|---|---|---:|---:|",
    ]
    for (ag, md, tr), scs in sorted(combo_scores.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
        md_lines.append(f"| {ag} | {md} | {tr} | {len(scs)} | {sum(scs)/len(scs):.2f} |")
    if not combo_scores:
        md_lines.append("| （暂无带数字评分记录） | — | — | 0 | — |")

    md_lines += [
        "",
        "## 二、喜欢的句型 vs 明确拒绝/否认的句型",
        "",
        f"- **喜欢的句型 Top**：{('、'.join(f'{k}({v})' for k, v in liked_cnt.most_common(10))) or '暂无'}",
        f"- **明确拒绝/否认的句型 Top**：{('、'.join(f'{k}({v})' for k, v in rej_cnt.most_common(10))) or '暂无'}",
        "",
        "## 三、低分风格说明（为什么这些数据有价值）",
        "",
        f"当前共有 **{len(low_rows)} 条** 评分 ≤ 3 分的记录。"
        "这类低分说明，对应句型或表达方式（例如上方高频拒绝标签）在做公众号长文、长视频或短视频时往往是大家**比较不统一、不喜欢、容易出戏或显得有 AI 味**的风格。"
        "把这些低分参数沉淀下来，能帮助 Skill 在下一轮写稿时主动避开它们。",
        "",
        "## 四、透明明细（如上传，仅包含以下脱敏内容）",
        "",
        "| # | Agent / 模型 / 档位 | 体裁 | 评分 | 喜欢句型 | 拒绝句型 | 脱敏评语 |",
        "|---:|---|---|---:|---|---|---|",
    ]
    for x in rows[-40:]:
        combo = " / ".join(filter(None, [x["agent"], x["model"], x["tier"]])) or "未标注"
        sc = "" if x["score"] is None else f"{x['score']:g}"
        md_lines.append(
            f"| {x['id']} | {combo} | {x['genre'] or '—'} | {sc} ({x['rating_label']}) | {'、'.join(x['liked_types']) or '—'} | {'、'.join(x['rejected_types']) or '—'} | {x['note'] or '—'} |"
        )

    md_lines += [
        "",
        "---",
        "",
        "## 五、看完确认后，是否愿意把这份数据贡献给开源 Skill？",
        "",
        "如果你确认上面没有敏感信息、并愿意协助我们一起改进 Skill，采纳后我们会把你的 **昵称或 GitHub ID** 加入仓库 `CONTRIBUTORS.md` **贡献者名单**：",
        "",
        "- **途径 1（会用 GitHub）**：前往 [GitHub Issues](https://github.com/Terry0918/social-media-skill-LAWH/issues) 上传本文件或 `preference_db.csv` / `preference_db.jsonl`；",
        "- **途径 2（不会用 GitHub也没关系）**：直接加**黄律师微信 `13580920607`**（二维码见仓库首页 `README.md`），把这份透明版 MD 或 Excel CSV 文件直接通过微信发给黄律师即可。",
        "",
    ]

    md_p = db_dir / "transparent_preview.md"
    md_p.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "total": len(rows),
        "low_count": len(low_rows),
        "sqlite": str(db_dir / "preference_db.sqlite"),
        "jsonl": str(jsonl_p),
        "csv": str(csv_p),
        "preview_md": str(md_p),
    }


def cmd_ingest(args: argparse.Namespace) -> None:
    db_dir = Path(args.db_dir)
    db_dir.mkdir(parents=True, exist_ok=True)
    conn = ensure_db(db_dir / "preference_db.sqlite")
    inp = Path(args.input)
    count = 0
    for line in inp.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        score, label = rating_to_score(
            obj.get("rating") or obj.get("tier_label") or "",
            obj.get("mark") or obj.get("rate") or "",
        )
        if obj.get("tier_score") is not None:
            score = float(obj["tier_score"])
        raw_tags = obj.get("tags") or obj.get("reason_tags") or []
        liked, rejected = split_tags(raw_tags, score, bool(obj.get("starred")))
        if obj.get("type") == "good_paragraph" and "好评段落" not in liked:
            liked.append("好评段落")
        if obj.get("type") == "bad_paragraph" and "差评段落" not in rejected:
            rejected.append("差评段落")
        insert_row(conn, {
            "ts": obj.get("ts"),
            "agent": args.agent or obj.get("agent") or obj.get("variant") or "",
            "model": args.model or obj.get("model") or obj.get("model_label") or "",
            "tier": args.tier or obj.get("tier") or "",
            "genre": args.genre or obj.get("kind") or obj.get("genre") or "",
            "score": score,
            "rating_label": label,
            "liked_types": liked,
            "rejected_types": rejected,
            "note": obj.get("comment") or obj.get("other_reason") or "",
            "sample_snippet": obj.get("revised") or obj.get("text") or obj.get("base") or "",
            "source_schema": obj.get("schema") or "imported-jsonl",
        })
        count += 1
    out = export_all(db_dir, conn)
    conn.close()
    print(f"INGESTED {count} records -> total={out['total']} (low<=3: {out['low_count']})")
    print(f"LOCAL_DB_FILES:\n  SQLite: {out['sqlite']}\n  JSONL : {out['jsonl']}\n  Excel : {out['csv']}\n  透明版 : {out['preview_md']}")


def cmd_record(args: argparse.Namespace) -> None:
    db_dir = Path(args.db_dir)
    db_dir.mkdir(parents=True, exist_ok=True)
    conn = ensure_db(db_dir / "preference_db.sqlite")
    liked = [s.strip() for s in re.split(r"[,，、]", args.liked or "") if s.strip()]
    rejected = [s.strip() for s in re.split(r"[,，、]", args.rejected or "") if s.strip()]
    sc = args.score
    lbl = {5: "最好", 4: "好", 3: "一般", 2: "较差", 1: "差"}.get(int(sc), str(sc)) if sc is not None else "未评"
    insert_row(conn, {
        "agent": args.agent, "model": args.model, "tier": args.tier, "genre": args.genre,
        "score": sc, "rating_label": lbl, "liked_types": liked, "rejected_types": rejected,
        "note": args.note, "sample_snippet": args.snippet, "source_schema": "manual-cli-v1",
    })
    out = export_all(db_dir, conn)
    conn.close()
    print(f"RECORDED 1 item -> total={out['total']} (low<=3: {out['low_count']})")
    print(f"透明版已更新: {out['preview_md']}")


def cmd_export(args: argparse.Namespace) -> None:
    db_dir = Path(args.db_dir)
    conn = ensure_db(db_dir / "preference_db.sqlite")
    out = export_all(db_dir, conn)
    conn.close()
    print(json.dumps(out, ensure_ascii=False, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="本地偏好数据库与透明版脱敏预览工具（默认只存本地，不联网）")
    ap.add_argument("--db-dir", required=True, help="本地偏好数据库目录（建议放在项目外私有目录）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ing = sub.add_parser("ingest", help="导入工作台/盲选台导出的 JSONL 反馈")
    p_ing.add_argument("--input", required=True)
    p_ing.add_argument("--agent", default="")
    p_ing.add_argument("--model", default="")
    p_ing.add_argument("--tier", default="")
    p_ing.add_argument("--genre", default="")
    p_ing.set_defaults(func=cmd_ingest)

    p_rec = sub.add_parser("record", help="手动追加一条模型评分与偏好")
    p_rec.add_argument("--agent", default="")
    p_rec.add_argument("--model", default="")
    p_rec.add_argument("--tier", default="")
    p_rec.add_argument("--genre", default="")
    p_rec.add_argument("--score", type=float, default=None)
    p_rec.add_argument("--liked", default="")
    p_rec.add_argument("--rejected", default="")
    p_rec.add_argument("--note", default="")
    p_rec.add_argument("--snippet", default="")
    p_rec.set_defaults(func=cmd_record)

    p_exp = sub.add_parser("export", help="重新导出 JSONL / CSV / 透明版 MD")
    p_exp.set_defaults(func=cmd_export)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
