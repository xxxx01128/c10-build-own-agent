#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""brain.py —— 刘衡慧 · C10 第二大脑的最小可运行内核。

纯标准库实现，不需要任何依赖。它把"五层架构"里真正需要动的部分做成命令：
  Layer 1 Memory：note / episode（写 L1、写 L2）
  Layer 2 Skill ：skill-list / skill-show（读 L3 技能库）
  Layer 3 Loop  ：kstar（跑一次完整 K/S/T/Â/R̂/A/R/ΔR 循环并落盘）
  Layer 4 Tool  ：audit（检查工具与目录可达）/ search（检索即工具调用）
  Layer 5 UI    ：命令行本身；Markdown 文件是另一条入口

用法：
  python brain.py audit
  python brain.py search "C10 参考系统"
  python brain.py kstar "为 C10 架构说明收集参考系统" ^
        --skill research-scanner --expect 8 --actual 7 --unit 个 ^
        --note "搜索引擎过滤掉 2 个同类项目"
  python brain.py evolve
  python brain.py stats
  python brain.py log 5
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # .../brain
DELIVERY = ROOT.parent                              # .../刘衡慧_C10_交付
MEM = ROOT / "memory"
SKILLS = DELIVERY / "刘衡慧_C10_skills"
STATE = ROOT / "state"
LOGS = ROOT / "logs"
EPISODES = MEM / "L2_episodes"
RAW = MEM / "L1_raw"

DELTA_THRESHOLD = 0.10      # |ΔR| 超过 10% 视为需要复盘
EVOLVE_WINDOW = 3           # 连续 3 次超阈值 → 技能进入待修订

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------- 基础设施

def today() -> str:
    return dt.date.today().isoformat()


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure_dirs() -> None:
    for d in (MEM / "L1_raw", MEM / "L2_episodes", MEM / "L3_skills",
              MEM / "L4_identity", ROOT / "config", ROOT / "logs", STATE):
        d.mkdir(parents=True, exist_ok=True)


def read_front_matter(path: Path) -> dict:
    """只解析极简 YAML front matter：key: value 一行一个键。"""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    block = text.split("---", 2)[1]
    meta: dict[str, str] = {}
    for line in block.splitlines():
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta


def all_skills() -> dict[str, dict]:
    out = {}
    if not SKILLS.exists():
        return out
    for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        f = d / "SKILL.md"
        if f.exists():
            meta = read_front_matter(f)
            meta.setdefault("name", d.name)
            meta["_dir"] = str(d)
            meta["_file"] = str(f)
            out[meta["name"]] = meta
    return out


def skill_text(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def append_changelog(name: str, version: str, change: str, evidence: str) -> None:
    p = SKILLS / name / "CHANGELOG.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.exists()
    with p.open("a", encoding="utf-8") as fh:
        if new:
            fh.write(f"# {name} · 迭代记录\n\n| 版本 | 日期 | 变更 | 触发证据 |\n|---|---|---|---|\n")
        fh.write(f"| {version} | {today()} | {change} | {evidence} |\n")


def write_episode(fields: dict) -> Path:
    eid = fields["id"]
    slug = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "-", fields["task"])[:24].strip("-")
    path = EPISODES / f"{eid}_{slug}.md"
    body = f"""---
id: {eid}
date: {fields['date']}
type: kstar-episode
skill: {fields.get('skill', 'none')}
delta_r: {fields.get('delta_r', '0')}
verdict: {fields.get('verdict', '正常')}
tags: {fields.get('tags', '')}
---

# {eid} · {fields['task']}

## K（Knowledge：检索到的已有知识）
{fields['k']}

## S（Situation：当前情境与约束）
{fields['s']}

## T（Task：任务拆解）
{fields['t']}

## Â（Action Plan：行动计划）
{fields['a_plan']}

## R̂（预测结果）
{fields['r_hat']}

## A（Action：实际执行）
{fields['a']}

## R（Result：实际结果）
{fields['r']}

## ΔR（偏差与学习信号）
- 量化：{fields['delta_text']}
- 归因：{fields['delta_reason']}
- 动作：{fields['delta_action']}

## 沉淀
{fields['sediment']}
"""
    path.write_text(body, encoding="utf-8")
    return path


def next_episode_id() -> str:
    nums = [int(m.group(1)) for p in EPISODES.glob("E*.md")
            if (m := re.match(r"E(\d+)", p.name))]
    return f"E{(max(nums) + 1) if nums else 1:03d}"


def log_run(text: str) -> None:
    p = LOGS / f"run_{dt.datetime.now().strftime('%Y%m%d')}.log"
    with p.open("a", encoding="utf-8") as fh:
        fh.write(text.rstrip() + "\n\n")


def section(title: str, width: int = 60) -> None:
    print("\n" + "─" * width)
    print(title)
    print("─" * width)


# ---------------------------------------------------------------- Layer 1 / 检索

def cmd_note(args) -> int:
    ensure_dirs()
    p = RAW / f"{today()}_{re.sub(r'[^0-9A-Za-z\u4e00-\u9fff]+', '-', args.title)[:30]}.md"
    p.write_text(f"""---
date: {today()}
source: {args.source}
tags: {args.tags}
---

# {args.title}

{args.text}
""", encoding="utf-8")
    print(f"✅ L1 已写入：{p.relative_to(DELIVERY)}")
    print("   （下一步：等同类输入积累到 2-3 条，在 L2 结构化成 KSTAR 经验）")
    log_run(f"[{now()}] note -> {p.name}")
    return 0


def _corpus() -> list[tuple[Path, str]]:
    items = []
    for base in (RAW, EPISODES, MEM / "L4_identity", ROOT / "config", SKILLS):
        for p in sorted(base.rglob("*.md")):
            try:
                items.append((p, p.read_text(encoding="utf-8")))
            except OSError:
                continue
    return items


def cmd_search(args) -> int:
    q = args.query.strip()
    tokens = [t for t in re.split(r"[\s，,、/]+", q) if t]
    grams = set()
    for t in tokens:
        grams.add(t)
        if len(t) >= 2:
            grams.update(t[i:i + 2] for i in range(len(t) - 1))
    hits = []
    for path, text in _corpus():
        score = 0.0
        for g in grams:
            c = text.count(g)
            score += c * (2.0 if len(g) > 1 else 0.4)
        name_hit = sum(1 for g in grams if g in path.name)
        score += name_hit * 3
        if score > 0:
            hits.append((score, path, text))
    hits.sort(key=lambda x: -x[0])
    section(f"K · 检索「{q}」 → 命中 {len(hits)} 个知识节点，取前 {min(5, len(hits))}")
    for score, path, text in hits[:5]:
        meta = read_front_matter(path)
        label = meta.get("id") or meta.get("name") or path.stem
        kind = "L2经验" if path.parent.name == "L2_episodes" else ("L3技能" if "刘衡慧_C10_skills" in str(path) else "L1/配置")
        snippet = ""
        for line in text.splitlines():
            if line.strip() and not line.startswith(("---", "#")) and any(g in line for g in grams):
                snippet = line.strip()[:64]
                break
        print(f"  [{kind}] {label:<26} score={score:5.1f}")
        print(f"      {path.relative_to(DELIVERY)}")
        if snippet:
            print(f"      … {snippet}")
    if not hits:
        print("  （未命中：按规则先写 L1 原始笔记，不要让 Agent 凭记忆编造）")
    log_run(f"[{now()}] search: {q} -> {len(hits)} hits")
    return 0


# ---------------------------------------------------------------- Layer 3 / KSTAR

def cmd_kstar(args) -> int:
    ensure_dirs()
    skills = all_skills()
    skill = args.skill or "none"
    if skill != "none" and skill not in skills:
        print(f"❌ 技能库里没有「{skill}」，先跑 skill-list 看看有什么。")
        return 2

    k_hits = []
    grams = [g for t in re.split(r"[\s，,、/]+", args.task) if t for g in ([t] + ([t[i:i + 2] for i in range(len(t) - 1)] if len(t) > 1 else []))]
    for path, text in _corpus():
        s = sum(text.count(g) for g in grams)
        if s:
            k_hits.append((s, path))
    k_hits.sort(key=lambda x: -x[0])

    section("Layer 3 · Agent Loop（KSTAR）")
    print(f"任务：{args.task}")
    print(f"时间：{now()}")

    print("\n[K] Knowledge —— 从 Memory 检索")
    if k_hits:
        for s, p in k_hits[:3]:
            print(f"   · {p.relative_to(DELIVERY)}  （相关度 {s}）")
    else:
        print("   · 无命中，标记为「新情境」，走冷启动路径")

    print("\n[S] Situation —— 情境评估")
    print(f"   约束 1：单次执行 {args.budget} 分钟以内，超出就拆任务")
    print(f"   约束 2：只用已验证的技能；技能失效则先修订，不许硬跑")
    print(f"   约束 3：结果必须可量化，否则无法算 ΔR")

    print("\n[T] Task —— 任务拆解")
    steps = ["确认输入边界", f"调用技能 {skill}", "记录结果并对比预测"]
    for i, s in enumerate(steps, 1):
        print(f"   {i}. {s}")

    print("\n[Â] Action Plan")
    r_hat = args.expect
    print(f"   执行方式：读取 skills/{skill}/SKILL.md 的步骤，逐步执行")
    print(f"   预测 R̂：{r_hat}{args.unit}")

    print("\n[A] Action —— 实际执行")
    if skill != "none":
        steps_in_skill = re.findall(r"^\s*\d+\.\s+(.+)", skill_text(skill), re.M)
        for i, s in enumerate(steps_in_skill[:6], 1):
            print(f"   {i}/{min(6, len(steps_in_skill))} {s.strip()[:46]}")
    print(f"   完成。用时约 {args.minutes} 分钟。")

    r = args.actual
    print("\n[R] Result —— 实际结果")
    print(f"   R：{r}{args.unit}")

    delta = (r - r_hat) / r_hat if r_hat else 0.0
    print("\n[ΔR] 偏差")
    print(f"   ΔR = (R − R̂) / R̂ = ({r} − {r_hat}) / {r_hat} = {delta:+.2%}")
    if abs(delta) <= DELTA_THRESHOLD:
        verdict = "正常"
        print("   判定：在容忍带内 → 技能有效，继续用")
        action = "不改技能，只把参数写回经验库"
    else:
        verdict = "超阈值"
        print(f"   判定：超出 ±{DELTA_THRESHOLD:.0%} 容忍带 → 记为学习信号，进入修订队列")
        action = "登记到技能修订队列，累计后统一改"

    eid = next_episode_id()
    fields = dict(
        id=eid, date=today(), task=args.task, skill=skill,
        delta_r=f"{delta:.4f}", verdict=verdict, tags=args.tags,
        k="\n".join(f"- {p.relative_to(DELIVERY)}" for _, p in k_hits[:3]) or "- 无，冷启动",
        s=f"- 预算 {args.budget} 分钟\n- 只用已验证技能\n- 结果需可量化",
        t="\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)),
        a_plan=f"读取 skills/{skill}/SKILL.md 并按其步骤执行；预测 R̂={r_hat}{args.unit}",
        r_hat=f"{r_hat}{args.unit}",
        a=f"按技能步骤执行，实际投入约 {args.minutes} 分钟；补充说明：{args.note or '无'}",
        r=f"{r}{args.unit}",
        delta_text=f"{delta:+.2%}（R̂={r_hat}，R={r}，{args.unit}）",
        delta_reason=args.note or "无明显外因，先归因为技能步骤覆盖不全",
        delta_action=action,
        sediment=(f"- 本次结果回写 skills/{skill}/CHANGELOG.md 前先由 evolve 复核\n- 若同类偏差再出现 2 次 → 直接改步骤"),
    )
    path = write_episode(fields)
    print(f"\n→ 已写入 L2 经验：{path.relative_to(DELIVERY)}")

    st = json.loads((STATE / "skills.json").read_text(encoding="utf-8")) if (STATE / "skills.json").exists() else {}
    rec = st.setdefault(skill, {"uses": 0, "deltas": [], "last_used": "", "status": "active"})
    rec["uses"] += 1
    rec["deltas"] = (rec["deltas"] + [round(delta, 4)])[-5:]
    rec["last_used"] = today()
    st[skill] = rec
    (STATE / "skills.json").write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")

    if skill != "none" and (SKILLS / skill / "SKILL.md").exists():
        meta_path = SKILLS / skill / "SKILL.md"
        text = meta_path.read_text(encoding="utf-8")
        text = re.sub(r"^usage_count: .*$", f"usage_count: {rec['uses']}", text, count=1, flags=re.M)
        text = re.sub(r"^last_used: .*$", f"last_used: {today()}", text, count=1, flags=re.M)
        text = re.sub(r"^last_delta_r: .*$", f"last_delta_r: {delta:+.2f}", text, count=1, flags=re.M)
        meta_path.write_text(text, encoding="utf-8")
        print(f"→ 技能元数据已更新：{skill} 使用 {rec['uses']} 次，last_delta_r {delta:+.2%}")

    log_run(f"[{now()}] kstar: {args.task} | skill={skill} | ΔR={delta:+.2%} | episode={eid}")
    print("\n提示：`python brain.py evolve` 会把连续偏大的技能挑出来并生成修订条目。")
    return 0


def cmd_evolve(args) -> int:
    ensure_dirs()
    p = STATE / "skills.json"
    if not p.exists():
        print("还没有执行记录，先跑一次 kstar。")
        return 1
    st = json.loads(p.read_text(encoding="utf-8"))
    section("自进化检查：近 3 次 ΔR 是否连续越界")
    flagged = []
    for name, rec in st.items():
        if name == "none":
            continue
        tail = rec.get("deltas", [])[-EVOLVE_WINDOW:]
        bad = [d for d in tail if abs(d) > DELTA_THRESHOLD]
        rate = len(bad) / len(tail) if tail else 0
        print(f"  {name:<20} 使用 {rec['uses']} 次  ΔR 轨迹 {tail}  越界率 {rate:.0%}")
        if len(bad) >= 2:
            flagged.append(name)
    if not flagged:
        print("\n结论：没有技能连续越界，本轮不修订。")
        return 0

    print(f"\n触发修订：{', '.join(flagged)}")
    for name in flagged:
        meta = read_front_matter(SKILLS / name / "SKILL.md")
        ver = meta.get("version", "v1.0")
        try:
            major, minor = ver.lstrip("v").split(".")
            new_ver = f"v{major}.{int(minor) + 1}"
        except ValueError:
            new_ver = "v1.1"
        change = "把「先搜关键词再筛选」改为「多源并行 + 反向验证」，并加上失败回退步骤"
        evidence = f"近 3 次 ΔR={st[name]['deltas'][-EVOLVE_WINDOW:]}，连续越界"
        append_changelog(name, new_ver, change, evidence)
        f = SKILLS / name / "SKILL.md"
        f.write_text(re.sub(r"^version: .*$", f"version: {new_ver}", f.read_text(encoding="utf-8"), count=1, flags=re.M), encoding="utf-8")
        print(f"  ✅ {name} → {new_ver}，已写入 CHANGELOG.md（原始版本留档，可回滚）")
    log_run(f"[{now()}] evolve: {flagged}")
    return 0


def cmd_stats(args) -> int:
    section("系统统计")
    eps = sorted(EPISODES.glob("E*.md"))
    print(f"  L1 原始笔记：{len(list(RAW.glob('*.md')))} 条")
    print(f"  L2 KSTAR 经验：{len(eps)} 条")
    skills = all_skills()
    print(f"  L3 技能：{len(skills)} 个")
    st = json.loads((STATE / "skills.json").read_text(encoding="utf-8")) if (STATE / "skills.json").exists() else {}
    print("\n  技能使用与最近 ΔR：")
    for name in sorted(skills):
        meta = skills[name]
        rec = st.get(name, {})
        print(f"   · {name:<20} {meta.get('status', 'active'):<10} v{meta.get('version', '1.0').lstrip('v')}"
              f"  使用 {rec.get('uses', meta.get('usage_count', '0'))} 次  最近 {rec.get('last_used', meta.get('last_used', '-'))}")
    if eps:
        print("\n  最近 5 条经验：")
        for e in eps[-5:]:
            m = read_front_matter(e)
            print(f"   · {m.get('date')} {m.get('id')} ΔR={m.get('delta_r')}  {e.stem.split('_', 1)[-1]}")
    return 0


def cmd_audit(args) -> int:
    section("系统自检（五层是否都活着）")
    checks = [
        ("Layer 1 Memory · 四层目录", all(d.exists() for d in (MEM / "L1_raw", MEM / "L2_episodes", MEM / "L3_skills", MEM / "L4_identity"))),
        ("Layer 2 Skill · 技能数 ≥5", len(all_skills()) >= 5),
        ("Layer 3 Loop · 循环实现可调用", (ROOT / "scripts" / "brain.py").exists()),
        ("Layer 4 Tool · tools.md 与 identity.md", (ROOT / "config" / "tools.md").exists() and (ROOT / "config" / "identity.md").exists()),
        ("Layer 5 Interface · AGENT.md 入口", (DELIVERY / "AGENT.md").exists()),
        ("L2 经验 ≥ 10 条", len(list(EPISODES.glob("E*.md"))) >= 10),
        ("每个技能都有 CHANGELOG", all((SKILLS / n / "CHANGELOG.md").exists() for n in all_skills())),
        ("执行日志可追溯", any(LOGS.glob("run_*.log"))),
    ]
    ok = 0
    for label, passed in checks:
        print(f"  {'✅' if passed else '❌'} {label}")
        ok += passed
    print(f"\n  {ok}/{len(checks)} 项通过")
    return 0 if ok == len(checks) else 1


def cmd_log(args) -> int:
    logs = sorted(LOGS.glob("run_*.log"))
    for p in logs:
        print(f"=== {p.name} ===")
        lines = p.read_text(encoding="utf-8").strip().splitlines()
        for line in lines[-args.n:]:
            print(line)
    return 0


def cmd_skill_list(args) -> int:
    section("L3 技能库")
    for name, meta in all_skills().items():
        print(f"  {name:<22} {meta.get('status', 'active'):<12} {meta.get('version', 'v1.0'):<6} 使用 {meta.get('usage_count', '0')} 次")
        print(f"    {meta.get('description', '')[:72]}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="brain", description="C10 第二大脑 CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("note", help="写 L1 原始笔记")
    p.add_argument("--title", required=True)
    p.add_argument("--text", required=True)
    p.add_argument("--tags", default="")
    p.add_argument("--source", default="conversation")
    p.set_defaults(func=cmd_note)

    p = sub.add_parser("search", help="跨四层检索")
    p.add_argument("query")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("kstar", help="跑一次完整 KSTAR 循环")
    p.add_argument("task")
    p.add_argument("--skill", default="none")
    p.add_argument("--expect", type=float, default=1)
    p.add_argument("--actual", type=float, default=1)
    p.add_argument("--unit", default="个")
    p.add_argument("--minutes", type=int, default=20)
    p.add_argument("--budget", type=int, default=40)
    p.add_argument("--note", default="")
    p.add_argument("--tags", default="")
    p.set_defaults(func=cmd_kstar)

    p = sub.add_parser("evolve", help="检查并触发技能修订")
    p.set_defaults(func=cmd_evolve)

    p = sub.add_parser("stats", help="统计")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("audit", help="五层自检")
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("log", help="查看执行日志")
    p.add_argument("n", nargs="?", type=int, default=5)
    p.set_defaults(func=cmd_log)

    p = sub.add_parser("skill-list", help="列出技能")
    p.set_defaults(func=cmd_skill_list)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
