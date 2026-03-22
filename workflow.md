# Ralph Free v3.0 Workflow

> 自动循环引擎 + Manus 4-File Pattern + 组合停止条件 + 上下文压缩 + 结构化验证

## 核心约束

- **状态外部化**：所有关键进度写入 `.ralphfree/STATUS.md`
- **只追加**：`notes.md` / `errors.md` 永不回写历史，只追加新信息
- **限次重试**：同类错误最多 2 次，第 2 次必须换策略

## Phase 1：初始化

1. 创建 `.ralphfree/` 目录
2. 生成 4-File Pattern（`TASK.md`/`STATUS.md`/`notes.md`/`errors.md`）
3. 生成 `verify.sh` 结构化验证脚本模板
4. 生成 `metrics.json` 运行指标文件
5. （可选）生成 `.claude/ralph-loop.local.md` 给 Claude Stop Hook 使用

## Phase 2：循环执行

每轮迭代：
1. **检查组合停止条件**（OR 逻辑，任一触发即停）：
   - STATUS.md 包含 COMPLETED
   - STOP 文件存在（手动信号）
   - 超过最大运行时长（默认 120 分钟）
   - 超过最大迭代次数
2. 读取 `.ralphfree/TASK.md`（Read-Before-Decide）
3. 执行当前阶段的下一个任务
4. 每完成 2 个操作更新一次 `.ralphfree/STATUS.md`
5. 发现写 `notes.md`，错误写 `errors.md`
6. **上下文压缩**：每 N 轮（默认 3）在 STATUS.md 追加进度摘要
7. **结构化验证**：运行 `verify.sh`，exit 0 = 完成，exit 1 = 继续

## Phase 3：完成

1. `STATUS.md` 当前状态改为 `COMPLETED`
2. 输出 `<promise>COMPLETE</promise>`（Codex/Claude 都可识别的完成信号）
3. `metrics.json` 记录最终停止原因和运行统计

## 停止条件对照表

| 条件 | 来源 | 配置方式 |
|------|------|----------|
| 迭代次数 | ralph-loop-agent `iterationCountIs()` | 命令行参数或 config.yaml |
| 运行时长 | ralph-loop-agent `costIs()` 思路 | `RALPH_MAX_MINUTES` 环境变量 |
| 手动停止 | 原创 | `touch .ralphfree/STOP` |
| COMPLETED 标记 | 原有 | AI 自行更新 STATUS.md |
| 验证通过 | ralph-loop-agent `verifyCompletion` | `.ralphfree/verify.sh` |

## 版本历史

- v3.0 — 从 ralph-loop-agent 移植三大特性（组合停止条件/上下文压缩/结构化验证），codex_loop.sh → ralph-loop.sh
- v2.0 — Codex 可复用版本 + 4-File Pattern
- v1.0 — 初始版本
