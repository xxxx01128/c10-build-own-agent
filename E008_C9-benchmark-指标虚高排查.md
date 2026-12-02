---
id: E008
date: 2026-10-30
type: kstar-episode
skill: benchmark-debug
delta_r: -0.19
verdict: 正常
tags: C9,benchmark
---

# E008 · C9 benchmark 指标虚高排查

## K（Knowledge：检索到的已有知识）
- C9 代码 + 人工抽检表

## S（Situation：当前情境与约束）
- 机器 0.91，人工 0.72，差距 0.19

## T（Task：任务拆解）
1. 复现 2. 看代码猜原因 3. 改

## Â（Action Plan：行动计划）
直接读打分脚本，猜了两处都猜错

## R̂（预测结果）
1 小时内定位

## A（Action：实际执行）
直接读打分脚本，猜了两处都猜错

## R（Result：实际结果）
花了 2 小时，根因是空回答被计为正确

## ΔR（偏差与学习信号）
- 量化：-0.19（R̂ 与 R 见上）
- 归因：跳过抽样对照，直接猜代码
- 动作：把「抽样 20 条人工对照」前置

## 沉淀
- 指标问题的根因常在「异常值怎么算」而不是主逻辑
