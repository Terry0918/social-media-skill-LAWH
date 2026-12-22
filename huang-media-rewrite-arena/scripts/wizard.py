"""黄律文案擂台 · 引导式 5 步向导（Interactive Wizard）。

一步步问清：
1. 输入文章 / 事实台账路径
2. 限制评测组数（例如 2 组快速对比 / 6 组横向 / 全部）
3. 模式选择：① 无 Skill 基准 / ② 黄律文案 Skill / ③ 双跑对比模式（推荐！）
4. 是否生成桌面端 Agent 任务书（配合开源 open-computer-use 自动调度多 Agent）
5. 输出一个可直接执行的 workspace 目录与启动指令
"""
from __future__ import annotations

import json
import sys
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
    print("\n=== 黄律文案擂台 · 引导式 5 步配置向导 ===\n")
    src = ask("1/4 请输入待改写文章或事实台账 Markdown 路径", "examples/round7_campus_ai/input/V3_事实台账_公开示例版.md")
    prefix = ask("2/4 稿件短代号（如 V4 / 选题英文短码）", "V4")
    print("\n3/4 请选择对比模式：")
    print("  [1] 不使用 Skill（先跑一轮冷对比基准）")
    print("  [2] 使用「黄律文案 Skill」（直接生成公众号+长视频+短视频+抛光）")
    print("  [3] 同时跑对比模式（推荐：同一模型分别跑 无Skill vs 有Skill）")
    mode = ask("输入 1 / 2 / 3", "3")
    limit = ask("4/4 限制评测的模型/Agent 组数（例如 2、4、6）", "4")
    use_ocu = ask("是否生成桌面端 Agent 任务书（配合开源 open-computer-use 跨端比对）？(y/n)", "y").lower().startswith("y")

    out_dir = ROOT / "local_db" / f"arena_{prefix}"
    (out_dir / "runs").mkdir(parents=True, exist_ok=True)
    cfg = {
        "source": src,
        "prefix": prefix,
        "mode": {"1": "bare_only", "2": "skill_only", "3": "compare_both"}.get(mode, "compare_both"),
        "max_groups": int(limit) if limit.isdigit() else 4,
        "use_open_computer_use": use_ocu,
        "skill_path": str(ROOT / "skills" / "huang-lawyer-media-rewrite" / "SKILL.md"),
        "rubric_path": str(ROOT / "RUBRIC.md"),
        "prompts": {
            "bare_p1": str(ROOT / "prompts" / "R7_bare_P1.md"),
            "bare_p2": str(ROOT / "prompts" / "R7_bare_P2.md"),
            "skill_p1": str(ROOT / "prompts" / "R7_skill_P1.md"),
            "skill_p2": str(ROOT / "prompts" / "R7_skill_P2.md"),
        },
    }
    (out_dir / "arena_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    if use_ocu:
        task_md = f"""# 桌面端 Agent 跨端盲测任务书（{prefix}）

> 可手动投喂给 ZCode / WorkBuddy 等桌面端，也可由安装好的开源工具 `open-computer-use`（`ocu`）自动投喂并回收。

- 素材/台账：`{src}`
- 技能方法论：`{cfg['skill_path']}`
- 评分标准：`{cfg['rubric_path']}`
- 运行模式：`{cfg['mode']}`

请按提示词生成 3 份纯净 Markdown（去首行 `# 标题` 后计汉字+英文数字词）：
1. `{prefix}_公众号.md`（1,600–2,200 字）
2. `{prefix}_长视频.md`（1,100–1,500 字）
3. `{prefix}_短视频.md`（380–520 字，第 1 句严禁重复标题）
"""
        (out_dir / "DESKTOP_AGENT_TASK.md").write_text(task_md, encoding="utf-8")

    print(f"\n配置已生成：{out_dir / 'arena_config.json'}")
    if use_ocu:
        print(f"桌面端任务书已生成：{out_dir / 'DESKTOP_AGENT_TASK.md'}")
        print("提示：如需自动调度多个桌面端，先运行 `npm install -g open-computer-use`，挂载 MCP `ocu mcp` 后让主控按此任务书投喂。")
    print("\n各模型把 3 稿放入 `runs/<组名>/` 后，执行以下两行即可打开五档盲选看板并自动保存偏好库：")
    print(f"  python scripts/build_arena_page.py --runs-dir \"{out_dir / 'runs'}\" --source \"{src}\" --prefix {prefix} --out \"{out_dir / 'arena_5tier.html'}\" --share-out \"{out_dir / 'arena_share.html'}\"")
    print(f"  python scripts/preference_server.py --dir \"{out_dir}\" --port 8799")


if __name__ == "__main__":
    main()
