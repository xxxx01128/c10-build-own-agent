#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render_demo.py —— 把真实终端执行记录渲染成 demo 视频。

不是录屏，而是"执行记录的忠实重放"：
  1. 读 demo/terminal_run.log（brain.py 五次真实运行的输出，一字未改）
  2. 按 1280x720 逐帧绘制终端画面
  3. 用 imageio_ffmpeg 自带的 ffmpeg 编码成 H.264

依赖：Pillow、imageio-ffmpeg。
用法：python demo/render_demo.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "demo" / "terminal_run.log"
OUT = ROOT / "刘衡慧_C10_demo.mp4"
PREVIEW = ROOT / "demo" / "demo_预览帧.png"

W, H, FPS = 1280, 720, 24
BG = (15, 17, 21)
FG = (222, 226, 232)
DIM = (130, 140, 155)
ACCENT = (96, 205, 170)
WARN = (240, 180, 90)
TITLE_BG = (23, 27, 34)

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"
f_body = ImageFont.truetype(FONT, 20)
f_small = ImageFont.truetype(FONT, 16)
f_title = ImageFont.truetype(FONT_B, 44)
f_sub = ImageFont.truetype(FONT, 22)
f_head = ImageFont.truetype(FONT_B, 24)
f_big = ImageFont.truetype(FONT_B, 28)


def parse_log():
    text = LOG.read_text(encoding="utf-8")
    parts = re.split(r"^===== \d+\. (\w+) =====$", text, flags=re.M)
    sections = {}
    for i in range(1, len(parts), 2):
        sections[parts[i]] = [l.rstrip() for l in parts[i + 1].strip("\n").splitlines()]
    return sections


def sanitize(s):
    """微软雅黑没有 emoji 字形，渲染前换成等义的 CJK/数学符号，避免出现方块。"""
    return (s.replace("✅", "√").replace("❌", "×")
             .replace("⚠️", "！").replace("⚠", "！")
             .replace("•", "·"))


def wrap(text, font, max_w):
    text = sanitize(text)
    if not text:
        return [""]
    out, cur = [], ""
    for ch in text:
        if ch == "\t":
            ch = "    "
        if font.getlength(cur + ch) <= max_w:
            cur += ch
        else:
            out.append(cur)
            cur = ch
    if cur:
        out.append(cur)
    return out


def prepare(lines, font, max_w):
    out = []
    for l in lines:
        out.extend(wrap(l, font, max_w))
    return out


def color_for(line):
    if line.startswith("√"):
        return ACCENT
    if line.startswith(("×", "！")):
        return WARN
    if line.startswith(("─", "[", "  [", "   [")):
        return (150, 190, 230)
    if "→" in line or "ΔR" in line:
        return ACCENT
    return FG


def chrome(d, section, idx, total):
    d.rectangle([0, 0, W, 62], fill=TITLE_BG)
    d.text((44, 13), "刘衡慧 · C10 第二大脑 · 真实执行记录", font=f_head, fill=(235, 238, 244))
    if total:
        d.text((W - 110, 20), f"{idx:02d}/{total:02d}", font=f_small, fill=DIM)
    d.line([0, 62, W, 62], fill=(45, 52, 64), width=2)
    d.text((44, 76), section, font=f_small, fill=ACCENT)


def render_title():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 8, H], fill=ACCENT)
    d.text((96, 176), "C10 · 构建你的长期智能体 / 第二大脑", font=f_title, fill=(240, 243, 248))
    d.text((98, 252), "刘衡慧 ｜ 2026-12-02 ｜ 交付演示", font=f_sub, fill=DIM)
    lines = [
        "系统 = Markdown 文件夹（L1–L4）+ 500 行 Python CLI + 6 个带版本的技能",
        "本片不是动画，是 brain.py 五次真实运行的输出重放：",
        "audit → search → kstar（完整 KSTAR 循环）→ evolve（ΔR 触发技能改版）→ stats",
    ]
    y = 340
    for l in lines:
        d.text((98, y), l, font=f_body, fill=FG)
        y += 42
    d.text((98, 560), "零第三方依赖 · 复制文件夹即可运行", font=f_small, fill=DIM)
    return img


def render_slide(section, bullets, footer):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    chrome(d, section, 0, 0)
    y = 140
    for b in bullets:
        if b.startswith("#"):
            d.text((64, y), b[1:], font=f_big, fill=(240, 243, 248))
            y += 54
            continue
        d.rectangle([54, y + 8, 60, y + 8], fill=ACCENT)
        for i, ln in enumerate(wrap(b, f_body, W - 170)):
            d.text((80, y + i * 32), ln, font=f_body, fill=FG)
        y += 32 * len(wrap(b, f_body, W - 170)) + 20
    if footer:
        d.text((54, H - 56), footer, font=f_small, fill=DIM)
    return img


def render_terminal(section, lines, visible, idx, total):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    chrome(d, section, idx, total)
    y, lh = 112, 24
    shown = lines[:visible]
    max_lines = (H - 130) // lh
    if len(shown) > max_lines:
        shown = shown[-max_lines:]
    for l in shown:
        d.text((46, y), l, font=f_body, fill=color_for(l))
        y += lh
    if visible < len(lines):
        d.rectangle([48, y + 6, 60, y + 22], fill=ACCENT)
    return img


def chapters(sections):
    return [
        {"kind": "title", "dur": 6.0},

        {"kind": "slide", "section": "五层架构 · 每一层都能跑", "dur": 10.0,
         "bullets": [
             "五层，缺一层系统就退化成文档库",
             "Layer 1  Memory：L1 原始 / L2 KSTAR 经验 / L3 技能 / L4 身份（21 条经验、4 条笔记）",
             "Layer 2  Skill：6 个技能，带 usage_count、last_delta_r、CHANGELOG",
             "Layer 3  Loop：brain.py kstar，K→S→T→Â→R̂→A→R→ΔR，结果落盘",
             "Layer 4  Tool：只列真实调用过的 5 个工具，并写清「没有的」",
             "Layer 5  Interface：CLI 为主（启动成本 3 秒），Markdown 为辅",
         ],
         "footer": "依据：刘衡慧_C10_architecture.md 第一、二节"},

        {"kind": "term", "section": "五层自检 · audit", "key": "audit", "per": 0.26, "hold": 2.0},
        {"kind": "term", "section": "记忆检索 · search", "key": "search", "per": 0.26, "hold": 2.0},

        {"kind": "term", "section": "KSTAR 循环 · kstar（1/2）", "key": "kstar_a", "per": 0.34, "hold": 1.6},
        {"kind": "term", "section": "KSTAR 循环 · kstar（2/2）", "key": "kstar_b", "per": 0.34, "hold": 2.0},

        {"kind": "term", "section": "自进化 · evolve", "key": "evolve", "per": 0.30, "hold": 2.0},
        {"kind": "term", "section": "全局统计 · stats", "key": "stats", "per": 0.28, "hold": 2.2},

        {"kind": "slide", "section": "这一步说明了什么", "dur": 11.0,
         "bullets": [
             "#看完这一步，系统已经改了自己",
             "本次 ΔR = −12.5%，超过 ±10% 容忍带，记为学习信号，写入 E021",
             "evolve 判定 research-scanner 近 3 次两次越界 → v1.3 → v1.4",
             "CHANGELOG 追加一行并写明「触发证据」，原始版本可回滚",
             "内容改动仍需人确认：系统可以提议，但不能替我判断",
             "自进化的含义不是变聪明，而是留下可追溯的改动",
         ],
         "footer": "证据：刘衡慧_C10_skills/research-scanner/CHANGELOG.md"},
    ]


def main() -> int:
    sections = parse_log()
    ks = sections["kstar"]
    cut = next((i for i, l in enumerate(ks) if l.strip().startswith("[R]")), len(ks) // 2)
    pool = {"audit": sections["audit"], "search": sections["search"],
            "kstar_a": ks[:cut], "kstar_b": ks[cut:],
            "evolve": sections["evolve"], "stats": sections["stats"]}

    chs = chapters(sections)
    tmp = Path(tempfile.mkdtemp(prefix="c10frames_"))
    n = 0
    timeline, preview_saved = [], False
    term_total = sum(1 for c in chs if c["kind"] == "term")
    term_idx = 0

    for c in chs:
        if c["kind"] == "title":
            for _ in range(int(c["dur"] * FPS)):
                render_title().save(tmp / f"f{n:05d}.png")
                n += 1
            timeline.append(("标题", c["dur"]))
        elif c["kind"] == "slide":
            for _ in range(int(c["dur"] * FPS)):
                render_slide(c["section"], c["bullets"], c["footer"]).save(tmp / f"f{n:05d}.png")
                n += 1
            timeline.append((c["section"], c["dur"]))
        else:
            term_idx += 1
            lines = prepare(pool[c["key"]], f_body, W - 110)
            n_per = max(1, int(c["per"] * FPS))
            frames = len(lines) * n_per + int(c["hold"] * FPS)
            for f in range(frames):
                vis = min(len(lines), f // n_per + 1)
                fr = render_terminal(c["section"], lines, vis, term_idx, term_total)
                fr.save(tmp / f"f{n:05d}.png")
                n += 1
                if not preview_saved and vis > len(lines) // 2:
                    fr.save(PREVIEW)
                    preview_saved = True
            timeline.append((c["section"], frames / FPS))

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    print(f"编码 {n} 帧…")
    subprocess.run([ffmpeg, "-y", "-framerate", str(FPS), "-i", str(tmp / "f%05d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                    "-movflags", "+faststart", str(OUT)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    shutil.rmtree(tmp, ignore_errors=True)

    dur = n / FPS
    print(f"✅ {OUT.name}  {OUT.stat().st_size / 1e6:.2f} MB  时长 {dur:.1f}s")
    t = 0.0
    for name, d in timeline:
        print(f"  {int(t)//60:02d}:{int(t)%60:02d}  {name}")
        t += d
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
