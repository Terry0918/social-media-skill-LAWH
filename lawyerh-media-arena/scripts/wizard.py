"""黄律文案擂台 · 引导式多 Agent / 多模型配置向导（v2）。

支持：
1. 任意文章 / 事实台账路径
2. 自定义对比模式（无 Skill 基准 / 黄律文案 Skill / 双跑对比）
3. 接收用户自定义的 N 个 Agent 路径/命令 + N 个模型 ID（默认 DSH 推荐最新 DeepSeek V4.1 Flash）
4. 自动生成 arena_config.json、桌面端 open-computer-use 任务书、以及多 Agent 执行清单 RUN_PLAN.md
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def ask(prompt: str, default: str = "") -> str:
    sfx = f" [{default}]" if default else ""
    try:
        val = input(f"{prompt}{sfx}: ").strip()
    except EOFError:
        return default
    return val or default


def main() -> None:
    print("\n=== 黄律文案擂台 · 引导式配置向导 v2（支持多 Agent / 多模型路径） ===\n")
    src = ask("1/5 待改写文章或事实台账 Markdown 路径", "examples/round7_campus_ai/input/V3_事实台账_公开示例版.md")
    prefix = ask("2/5 稿件短代号（如 V4）", "V4")
    print("\n3/5 选择对比模式：[1] 无 Skill 基准  [2] 黄律文案 Skill  [3] 双跑对比（推荐）")
    mode = ask("输入 1 / 2 / 3", "3")

    print("\n4/5 填写要测试的 Agent / 模型清单（直接回车结束；留空使用默认 3 组示范）：")
    print("    提示：DSH 连官方 DeepSeek 推荐使用最新 `deepseek/deepseek-flash` (DeepSeek V4.1 Flash)")
    agents = []
    while True:
        name = ask(f"  - Agent #{len(agents)+1} 组名（留空结束）", "")
        if not name:
            break
        path_cmd = ask("    可执行路径或 CLI 命令（如 codex / dsh / workbuddy / 桌面端UI）", "codex")
        model_id = ask("    模型 ID（如 deepseek/deepseek-flash）", "deepseek/deepseek-flash")
        agents.append({"group": name, "agent_path_or_cmd": path_cmd, "model": model_id})

    if not agents:
        agents = [
            {"group": "dsh_v41_flash", "agent_path_or_cmd": "dsh --profile headless", "model": "deepseek/deepseek-flash"},
            {"group": "codex_skill", "agent_path_or_cmd": "codex exec --skip-git-repo-check", "model": "group/cheap-first"},
            {"group": "zcode_desktop_ui", "agent_path_or_cmd": "open-computer-use -> ZCode UI", "model": "magpie/便宜优先"},
        ]

    use_ocu = ask("\n5/5 是否生成桌面端任务书（供开源 open-computer-use 跨端操作）？(y/n)", "y").lower().startswith("y")

    out_dir = ROOT / "local_db" / f"arena_{prefix}"
    (out_dir / "runs").mkdir(parents=True, exist_ok=True)
    cfg = {
        "source": src,
        "prefix": prefix,
        "mode": {"1": "bare_only", "2": "skill_only", "3": "compare_both"}.get(mode, "compare_both"),
        "agents": agents,
        "use_open_computer_use": use_ocu,
        "skill_path": str(ROOT / "skills" / "huang-lawyer-media-rewrite" / "SKILL.md"),
        "methods_path": str(ROOT / "METHODS.md"),
        "weights_path": str(ROOT / "data" / "personal_weights_LAWH.json"),
    }
    (out_dir / "arena_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    plan = [
        f"# 多 Agent 评测执行清单（{prefix}）",
        "",
        f"- 素材：`{src}`",
        f"- 模式：`{cfg['mode']}`",
        f"- Skill：`{cfg['skill_path']}`",
        "",
        "| 组名 | Agent 路径 / 命令 | 模型 ID | 预期输出目录 |",
        "|---|---|---|---|",
    ]
    for ag in agents:
        plan.append(f"| `{ag['group']}` | `{ag['agent_path_or_cmd']}` | `{ag['model']}` | `runs/{ag['group']}/` |")
    plan += [
        "",
        "## 各组完成 3 稿后，一键生成五档看板 + 实时偏好库 + 1080px 长图",
        "```bash",
        f"python scripts/build_arena_page.py --runs-dir \"{out_dir / 'runs'}\" --source \"{src}\" --prefix {prefix} --out \"{out_dir / 'arena_5tier.html'}\" --share-out \"{out_dir / 'arena_share.html'}\"",
        f"python scripts/preference_server.py --dir \"{out_dir}\" --db-dir \"{out_dir / 'db'}\" --port 8811",
        "```",
    ]
    (out_dir / "RUN_PLAN.md").write_text("\n".join(plan) + "\n", encoding="utf-8")

    if use_ocu:
        (out_dir / "DESKTOP_AGENT_TASK.md").write_text(
            f"# 桌面端跨 Agent 盲测任务书（{prefix}）\n\n> 可手动投喂或使用开源 `open-computer-use` (`ocu mcp`) 自动调度。\n\n- 素材：`{src}`\n- Skill：`{cfg['skill_path']}`\n- 输出：`{prefix}_公众号.md`（1,600–2,200字）、`{prefix}_长视频.md`（1,100–1,500字）、`{prefix}_短视频.md`（380–520字）\n",
            encoding="utf-8",
        )

    print(f"\n配置与执行清单已生成：\n  - {out_dir / 'arena_config.json'}\n  - {out_dir / 'RUN_PLAN.md'}")


if __name__ == "__main__":
    main()
