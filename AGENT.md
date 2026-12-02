# AGENT.md · 刘衡慧的第二大脑（主配置）

> 这是系统入口。每次开工，先读这一页；不确定的事，回到这一页找规则。
> 系统不是"某个 App"，是 `brain/` 这个文件夹 + 一个 500 行的 CLI + 你。

---

## 0. 它是什么

| 层 | 位置 | 一句话职责 |
|---|---|---|
| Layer 5 Interface | 本文件 + `brain.py` 命令 | 你怎么把它叫起来 |
| Layer 4 Tool/Access | `config/tools.md` | 它能碰到什么 |
| Layer 3 Agent Loop | `brain.py kstar` | 每次做事都走一遍的认知循环 |
| Layer 2 Skill | `../刘衡慧_C10_skills/` | 可复用的行动计划 |
| Layer 1 Memory | `memory/L1–L4` | 记住学过、做过、失败过的一切 |

设计总原则：**文件即数据库，Markdown 是唯一事实源，CLI 只是它的手。**

---

## 1. 加载顺序（每次任务固定）

```
① brain.py search "<任务关键词>"      ← 先看自己有没有做过
② 命中的 L2 经验 → 读「ΔR / 归因 / 动作」
③ 匹配 L3 技能 → 读 SKILL.md 的 Steps + 已知边界
④ 写 R̂（预期结果，必须可量化）
⑤ 执行 → 记 R → 算 ΔR → brain.py kstar 落盘
⑥ |ΔR| > 10% → 记学习信号；连续 2 次越界 → brain.py evolve
```

第 ①、④ 步不做的执行，不算一次循环，只算一次忙。这是这套系统和你以前"直接开干"的唯一区别。

---

## 2. KSTAR 循环规则（Layer 3）

```
K  检索：从 L1/L2/L3 取相关知识与技能；没有就标"冷启动"，不许编。
S  情境：写清约束（时间预算、工具权限、不可动的部分）。
T  任务：拆成 3–5 步，每步都要有可验收的产出。
Â  计划：指定用哪个 Skill、用它的哪几步、跳过哪几步及原因。
R̂  预测：必须数字（条数/分钟/通过率/字数），写下来才算数。
A  执行：按计划跑；中途改计划要记录"为什么改"。
R  结果：数字 + 一句事实描述，不写"感觉不错"。
ΔR (R−R̂)/R̂：>10% 记学习信号；连续 2 次 → 技能必须改，不许"下次注意"。
```

**ΔR 是唯一的学习信号。** 没有数字就没有学习，只有情绪。

---

## 3. 记忆写入规则（Layer 1）

| 什么时候 | 写哪里 | 格式要求 |
|---|---|---|
| 看到/听到/想到任何原始信息 | `memory/L1_raw/YYYY-MM-DD_标题.md` | 允许乱，但必须写"待结构化"的问题 |
| 一件事做完 | `memory/L2_episodes/E###_任务.md` | 必须含 R̂、R、ΔR、归因、一个改动 |
| 同类经验 ≥ 2 条 | `刘衡慧_C10_skills/<name>/SKILL.md` | 按 What/When/Input/Steps/Tools/Output |
| 判断标准、角色、边界变化 | `config/identity.md`（留快照） | 记版本与变化原因 |
| 技能改了 | `<skill>/CHANGELOG.md` | 版本、日期、改了什么、触发证据 |

**禁止**：把没验证的猜测写成结论；把"我打算做"写成"我做了"；删除失败记录。

---

## 4. 技能生命周期（Layer 2）

```
经验（2–3 条同类）→ 候选 Skill → 手动跑一次验证 → 上线(active)
     → 使用中记 ΔR → 连续越界 → 修订(bump version) → 仍无效 → deprecated
```

| 状态 | 含义 | 允许的操作 |
|---|---|---|
| `candidate` | 提炼出来但没验证 | 只能手动跑，不进主流程 |
| `active` | 验证过、在用 | 可被 kstar 调用 |
| `deprecated` | 连续 3 次不用或效果差 | 保留文件，不再调用；半年后归档 |

`brain.py evolve` 会自动检查"近 3 次 ΔR 是否两次越界"，命中就追加 CHANGELOG 并把 version +0.1。**自动改的只是版本号和记录，改内容要人确认**——这条是故意的，防止系统自己漂移。

---

## 5. 命令表（Layer 5）

```powershell
cd brain\scripts
python brain.py audit                  # 五层自检（每次加东西后跑）
python brain.py search "C10 参考系统"   # 跨 L1/L2/L3 检索
python brain.py kstar "任务" --skill research-scanner --expect 8 --actual 7 --unit 个
python brain.py evolve                 # 自进化检查
python brain.py stats                  # 全局统计
python brain.py skill-list             # 技能库
python brain.py note --title "标题" --text "内容"   # 写 L1
python brain.py log 5                  # 看执行日志
```

技能自带脚本：

```powershell
python ..\..\刘衡慧_C10_skills\wechat-pipeline\scripts\check_article.py 稿件.md --strict
python ..\..\刘衡慧_C10_skills\research-scanner\scripts\rank_links.py 候选.csv
```

---

## 6. 每次开工的 30 秒清单

```
□ 今天要做的事，能不能用一句话说清产出物？
□ 检索过了吗（brain.py search）？
□ R̂ 写了吗？是数字吗？
□ 用哪个技能？它的「已知边界」踩到了吗？
□ 收工时：写 L2 了吗？ΔR 超 10% 了吗？超了就登记，不硬扛。
```

---

## 7. 不做什么（边界）

- 不做云端常驻服务：它是"你打开就用"的本地系统，不追求 7×24。
- 不自动发布：公众号/知乎必须本人扫码确认。
- 不自动删除记忆：只标 deprecated，文件永久保留。
- 不在没有 R̂ 的情况下声称"这次做得不错"。
- 不用向量库（规模不到，见 L1 2026-11-12 笔记）；经验过 500 条再议。

---

## 8. 与其他挑战的关系

| 来源 | 沉淀 |
|---|---|
| C1 翻译 | `research-scanner` 的术语核对用法 + E001/E002 |
| C2 论文 | `paper-skeleton` + E005/E006 |
| C4B/C7 内容 | `wechat-pipeline` + E003/E004/E010/E015 |
| C5/C5A GitHub | L4 工具层（版本控制） |
| C6/C6A Web/仪表盘 | L4 工具层（部署与数据看板） |
| C8/C9 项目执行 | `benchmark-debug` + `weekly-planning` + E008/E009/E016 |
| C10 本身 | 系统骨架 + `kstar-aar` + E018–E020 |

C10 的收口动作不是"再做一个新东西"，而是**把 C1–C9 的 20 条经验装进一个能继续长的壳**。
