#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_article.py —— wechat-pipeline 的排版自检（纯标准库，可直接跑）。

检查项：
  1. 正文字数
  2. 标题层级（不超过 3 级）
  3. 超长段落（>120 字）
  4. 平台敏感符号（如 <script>、外部 class）
  5. 图片是否带说明（alt 或图注）
  6. 一级标题是否只有一个

用法：
  python check_article.py 稿件.md --strict
  python check_article.py 稿件.md --json
"""
import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def check(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    issues = []

    plain = re.sub(r"```.*?```", "", text, flags=re.S)
    plain = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", plain)
    plain = re.sub(r"[#>*_\-\s]", "", plain)
    chars = len(re.findall(r"[\u4e00-\u9fff]", text))

    if chars < 800:
        issues.append({"level": "warn", "code": "SHORT", "msg": f"正文只有 {chars} 字，公众号长文建议 1500+"})
    if chars > 6000:
        issues.append({"level": "warn", "code": "LONG", "msg": f"正文 {chars} 字，移动端阅读偏长，考虑拆篇"})

    heads = re.findall(r"^(#{1,6})\s+(.+)$", text, flags=re.M)
    h1 = [h for lvl, h in heads if len(lvl) == 1]
    if len(h1) > 1:
        issues.append({"level": "error", "code": "H1_MULTI", "msg": f"一级标题 {len(h1)} 个，公众号只应有 1 个"})
    for lvl, _ in heads:
        if len(lvl) > 3:
            issues.append({"level": "error", "code": "HEAD_DEEP", "msg": f"出现 {len(lvl)} 级标题，平台不支持"})
            break

    body_lines = [l for l in text.splitlines() if l.strip() and not l.startswith(("#", "---", "!", "|"))]
    for i, line in enumerate(body_lines, 1):
        n = len(re.findall(r"[\u4e00-\u9fff]", line))
        if n > 120:
            issues.append({"level": "warn", "code": "PARA_LONG", "msg": f"第 {i} 段 {n} 字，超过 120 字建议分段"})
            break

    for bad in ("<script", 'class="', "style src=", "<iframe"):
        if bad in text:
            issues.append({"level": "error", "code": "PLATFORM", "msg": f"含平台会过滤的内容：{bad}"})

    for m in re.finditer(r"!\[([^\]]*)\]\(([^)]*)\)", text):
        if not m.group(1).strip():
            issues.append({"level": "error", "code": "IMG_NO_ALT", "msg": f"图片缺说明：{m.group(2)[:40]}"})

    if not issues:
        issues.append({"level": "ok", "code": "PASS", "msg": "全部通过"})
    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("md_path")
    ap.add_argument("--strict", action="store_true", help="warn 也算失败")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    issues = check(Path(args.md_path))
    if args.json:
        print(json.dumps(issues, ensure_ascii=False, indent=2))
    else:
        for it in issues:
            icon = {"ok": "✅", "warn": "⚠️", "error": "❌"}[it["level"]]
            print(f"{icon} [{it['code']}] {it['msg']}")

    bad = [i for i in issues if i["level"] == "error" or (args.strict and i["level"] == "warn")]
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
