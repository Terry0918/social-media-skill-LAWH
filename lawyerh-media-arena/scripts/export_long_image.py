"""使用 Python Pillow 生成 1080px 高清竖屏盲评榜单长图 PNG（适配公众号与竖屏短视频平台）。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_REG_PATH = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD_PATH = r"C:\Windows\Fonts\msyhbd.ttc"
TIER_COLORS = {
    5: (21, 128, 61),
    4: (29, 78, 216),
    3: (161, 98, 7),
    2: (194, 65, 12),
    1: (185, 28, 28),
}
TIER_TEXT = {5: "最好", 4: "很好", 3: "一般", 2: "较差", 1: "差"}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    p = FONT_BOLD_PATH if bold else FONT_REG_PATH
    if not Path(p).exists():
        return ImageFont.load_default()
    return ImageFont.truetype(p, size)


def draw_round_rect(draw: ImageDraw.ImageDraw, xy, r: int, fill, outline=None, width: int = 1):
    draw.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=width)


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 1080px 竖屏高清盲评总榜长图 PNG")
    ap.add_argument("--summary-json", required=True, help="Round7_分析汇总统计.json 路径")
    ap.add_argument("--out", required=True, help="输出 PNG 路径")
    ap.add_argument("--title", default="黄律文案擂台 · 15 模型盲评总榜")
    ap.add_argument("--subtitle", default="45/45 篇实评 ｜ 61 好段 · 75 差段 ｜ 同题五档打分")
    args = ap.parse_args()

    data = json.loads(Path(args.summary_json).read_text(encoding="utf-8"))
    board = data["board"]
    gf = data.get("good_feat_avg", {})
    bf = data.get("bad_feat_avg", {})
    btags = data.get("bad_tags", {})

    W = 1080
    row_h = 88
    H = 300 + len(board) * row_h + 520 + 210
    img = Image.new("RGB", (W, H), (246, 244, 239))
    d = ImageDraw.Draw(img)

    # 顶部深色头图卡片
    draw_round_rect(d, (40, 36, W - 40, 260), 28, (30, 35, 40))
    d.text((80, 68), "LAWH · SOCIAL MEDIA SKILL ARENA", font=font(20, True), fill=(217, 119, 6))
    d.text((80, 108), args.title, font=font(44, True), fill=(255, 255, 255))
    d.text((80, 178), args.subtitle, font=font(24, False), fill=(209, 213, 219))
    d.text((80, 216), "计分：最好5 / 很好4 / 一般3 / 较差2 / 差1（揭晓前匿名独立打乱）", font=font(19, False), fill=(156, 163, 175))

    # 排行榜区域
    y = 288
    draw_round_rect(d, (40, y, W - 40, y + 66 + len(board) * row_h + 24), 24, (255, 255, 255), outline=(226, 221, 211), width=2)
    d.text((76, y + 22), "综合五档均分榜（短 / 长 / 公 三体裁均分）", font=font(26, True), fill=(30, 35, 40))
    ry = y + 72
    for idx, r in enumerate(board, 1):
        bg = (255, 247, 237) if idx == 1 else ((248, 250, 252) if idx % 2 == 0 else (255, 255, 255))
        draw_round_rect(d, (64, ry, W - 64, ry + row_h - 10), 14, bg)
        # 名次徽章
        rc = (184, 74, 57) if idx <= 3 else (107, 114, 128)
        draw_round_rect(d, (80, ry + 18, 134, ry + 60), 12, rc)
        d.text((92 if idx < 10 else 86, ry + 26), f"#{idx}", font=font(22, True), fill=(255, 255, 255))
        # 模型名称 + 底模
        lbl = r["label"].replace(" + Skill", "").replace("冷启动", "").replace("WorkBuddy · 便宜优先（无Skill对照）", "WorkBuddy（无Skill对照）").strip()
        d.text((152, ry + 11), lbl[:28], font=font(22, True), fill=(30, 35, 40))
        d.text((152, ry + 42), f"{r['served']}  ·  好 {r['good']} / 差 {r['bad']} (净{r['net']:+d})", font=font(17, False), fill=(102, 109, 116))
        # 三体裁小圆点
        dx = 640
        for short_k, k_full in [("短", "短视频"), ("长", "长视频"), ("公", "公众号")]:
            lv = r["by_kind"].get(k_full, (None, 0))[1]
            col = TIER_COLORS.get(lv, (156, 163, 175))
            draw_round_rect(d, (dx, ry + 20, dx + 56, ry + 56), 10, col)
            d.text((dx + 10, ry + 26), f"{short_k}{lv}", font=font(17, True), fill=(255, 255, 255))
            dx += 62
        # 右侧进度条 + 均分数字
        bar_x, bar_w = 842, 110
        draw_round_rect(d, (bar_x, ry + 46, bar_x + bar_w, ry + 58), 6, (229, 231, 235))
        fw = int(bar_w * (r["avg"] / 5.0))
        draw_round_rect(d, (bar_x, ry + 46, bar_x + max(fw, 8), ry + 58), 6, (184, 74, 57) if idx == 1 else (29, 78, 216))
        d.text((bar_x, ry + 12), f"{r['avg']:.2f}", font=font(28, True), fill=(184, 74, 57) if idx == 1 else (30, 35, 40))
        d.text((bar_x + 68, ry + 22), "/ 5", font=font(17, False), fill=(107, 114, 128))
        ry += row_h

    # 个人偏好权重总结卡片
    cy = ry + 38
    draw_round_rect(d, (40, cy, W - 40, cy + 485), 24, (255, 255, 255), outline=(226, 221, 211), width=2)
    d.text((76, cy + 24), "我真正喜欢 vs 讨厌什么（61 好段 vs 75 差段实测）", font=font(26, True), fill=(30, 35, 40))

    # 左栏：正权重（绿色）
    draw_round_rect(d, (72, cy + 78, 524, cy + 450), 18, (240, 253, 244), outline=(187, 247, 208), width=2)
    d.text((98, cy + 98), "正权重 · 看到就加分", font=font(23, True), fill=(21, 128, 61))
    pos_lines = [
        f"• 具体数字：好 {int(gf.get('digit',0)*100)}% vs 差 {int(bf.get('digit',0)*100)}%  (2.56×)",
        f"• 引号原话：好 {int(gf.get('quote',0)*100)}% vs 差 {int(bf.get('quote',0)*100)}%  (2.38×)",
        f"• 自然条件词：好 {int(gf.get('hedge',0)*100)}% vs 差 {int(bf.get('hedge',0)*100)}%  (1.57×)",
        f"• 对话感(你)：好 {gf.get('you',0)} vs 差 {bf.get('you',0)}  (1.56×)",
        f"• 问号停顿：好 {int(gf.get('qmark',0)*100)}% vs 差 {int(bf.get('qmark',0)*100)}%  (1.56×)",
        "• 多轮回读润色：ZCode UI 4.33 远超单轮",
        "• DSH 首选最新 DeepSeek V4.1 Flash",
    ]
    py = cy + 148
    for ln in pos_lines:
        d.text((98, py), ln, font=font(20, False), fill=(20, 83, 45))
        py += 40

    # 右栏：负权重（红色）
    draw_round_rect(d, (556, cy + 78, W - 72, cy + 450), 18, (254, 242, 242), outline=(254, 202, 202), width=2)
    d.text((582, cy + 98), "负权重 · 踩到就扣分", font=font(23, True), fill=(185, 28, 28))
    neg_lines = [
        f"• AI 味重：{btags.get('AI味重', 0)} 次（头号杀手 84%）",
        f"• 啰嗦免责段：{btags.get('啰嗦免责', 0)} 次（21%）",
        f"• 播报腔开头：{btags.get('播报腔', 0)} 次（15%）",
        f"• 事实揉错：{btags.get('事实揉错', 0)} 次 / 搬运原文：{btags.get('像搬运原文', 0)} 次",
        "• 公式化 CTA：好段 0% vs 差段 9%",
        "• 旧狠词表：好 0.49 = 差 0.49（失效！）",
        "• 拉黑复读口号：踩刹车/报三笔账等",
    ]
    py = cy + 148
    for ln in neg_lines:
        d.text((582, py), ln, font=font(20, False), fill=(127, 29, 29))
        py += 40

    # 底部落款
    fy = cy + 516
    d.text((64, fy), "开源仓库：github.com/Terry0918/social-media-skill-LAWH", font=font(22, True), fill=(75, 85, 99))
    d.text((64, fy + 36), "数据来自真实盲测 · 自定义 MIT 修改版（排除 Anthropic / Claude） · 可直接发公众号/竖屏视频", font=font(18, False), fill=(107, 114, 128))

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_p, "PNG", optimize=True)
    print(f"LONG IMAGE SAVED: {out_p} ({img.size[0]}x{img.size[1]}, {out_p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
