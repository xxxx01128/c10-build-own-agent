#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rank_links.py —— research-scanner 的可运行辅助脚本（纯标准库）。

把候选清单（CSV：type,title,url）去重、打分，输出 Markdown 表格。
type 取值：paper / repo / doc / blog / media；paper/repo/doc = 3 分，blog = 2 分，media = 1 分。

用法：
  python rank_links.py examples/示例_候选.csv --out 调研清单.md
"""
import argparse
import csv
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

WEIGHT = {"paper": 3, "repo": 3, "doc": 3, "blog": 2, "media": 1}
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def norm_title(t: str) -> str:
    return re.sub(r"[\s\-—–·:：|()（）\[\]【】]+", "", t.lower())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    rows, seen_title, seen_url = [], set(), set()
    with open(args.csv_path, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            title = (r.get("title") or "").strip()
            url = (r.get("url") or "").strip()
            typ = (r.get("type") or "blog").strip().lower()
            if not title or not url:
                continue
            nt, nu = norm_title(title), urlparse(url).netloc + urlparse(url).path
            if nt in seen_title or nu in seen_url:
                continue
            seen_title.add(nt)
            seen_url.add(nu)
            rows.append({"title": title, "url": url, "type": typ,
                         "score": WEIGHT.get(typ, 1)})

    rows.sort(key=lambda x: -x["score"])
    md = ["| # | 结论/标题 | 类型 | 分数 | 链接 |", "|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        md.append(f"| {i} | {r['title']} | {r['type']} | {r['score']} | {r['url']} |")
    markdown = "\n".join(md) + "\n"

    low = [r for r in rows if r["score"] < 2]
    print(f"候选 {len(rows)} 条，可用 {len(rows) - len(low)} 条，低可信 {len(low)} 条")
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
        print(f"已写出 {args.out}")
    else:
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
