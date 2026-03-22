---
name: ralphfree
description: "USE THIS SKILL whenever user says RalphFree、自动循环任务、长任务自动化、ralph loop. 自动循环引擎，让长任务可观测、可恢复、可追溯，4-File Pattern外部记忆系统。"
version: "3.0"
---

# Ralph Free（RalphFree）v3.0

> **自动循环引擎 + Manus 4-File Pattern**
> 让任务"可观测、可恢复、可追溯、可验证"，并把上下文从对话转移到文件系统。

## 你说的 RalphFree skill 在哪里

Claude 版位于：`~/.claude/skills/ralphfree/`
本目录 `skills/ralphfree/` 是我根据 Claude 版迁移出来的 Codex 可复用版本（保留核心规则，补齐 Codex 侧循环脚本）。

## 核心机制（必须理解的 5 件事）

1. **4-File Pattern（外部记忆）**
   - `.ralphfree/TASK.md`：目标与阶段（只读）
   - `.ralphfree/STATUS.md`：权威进度（持续更新）
   - `.ralphfree/notes.md`：研究/发现（只追加）
   - `.ralphfree/errors.md`：错误轨迹（只追加）
2. **Manus 三条硬规则**
   - Read-Before-Decide：每次重大决策前重读 `TASK.md`
   - 2-Action Rule：每完成 2 个操作更新一次 `STATUS.md`
   - Never Hide Failures：错误立刻落盘到 `errors.md`（同类错误最多重试 2 次）
3. **组合停止条件**（v3.0 新增，从 ralph-loop-agent 移植）
   - 迭代次数限制（默认 10 轮）
   - 运行时长限制（默认 120 分钟）
   - STOP 文件信号（`touch .ralphfree/STOP`）
   - STATUS.md 标记 COMPLETED
   - **OR 逻辑**：任一条件触发即停
4. **上下文压缩**（v3.0 新增）
   - 每 N 轮（默认 3 轮）在 STATUS.md 追加进度摘要
   - 防止 AI 在长任务中丢失上下文
5. **结构化验证**（v3.0 新增）
   - 每轮结束运行 `.ralphfree/verify.sh`（可编程）
   - exit 0 = 验证通过，任务完成；exit 1 = 继续循环
   - 验证结果记录到 `metrics.json`
   - 自动循环
     - Claude：依赖 Stop Hook 自动重启对话（`.claude/ralph-loop.local.md`）
     - Codex：用 `skills/ralphfree/scripts/ralph-loop.sh` 轮询 `STATUS.md` 来模拟循环

## Codex 侧怎么用（推荐）

在目标项目根目录运行：

```bash
# 1) 初始化 4-File Pattern（创建 .ralphfree/）
bash skills/ralphfree/scripts/init.sh "你的任务描述" 10

# 2) 启动循环（直到 COMPLETED 或达到停止条件）
bash skills/ralphfree/scripts/ralph-loop.sh 10

# 环境变量覆盖（可选）：
RALPH_MAX_MINUTES=60 bash skills/ralphfree/scripts/ralph-loop.sh 20
RALPH_SUMMARIZE_EVERY=5 bash skills/ralphfree/scripts/ralph-loop.sh 10
```

说明：
- `init.sh` 会创建 `.ralphfree/` 四个文件 + `verify.sh` 验证模板 + `metrics.json` 指标文件
- `ralph-loop.sh` 每轮调用一次 `codex`，并检查组合停止条件 + 运行验证脚本
- 手动停止：`touch .ralphfree/STOP`

## 自定义验证脚本

`init.sh` 自动生成 `.ralphfree/verify.sh` 模板，你可以自定义验收标准：

```bash
# 示例：加入项目测试
if npm test --silent 2>/dev/null; then
  echo "✅ 测试通过"
else
  echo "❌ 测试未通过"
  exit 1
fi
```

## 相关文件

- `skills/ralphfree/workflow.md`
- `skills/ralphfree/config.yaml`
- `skills/ralphfree/scripts/init.sh`
- `skills/ralphfree/scripts/ralph-loop.sh`（v3.0，原 codex_loop.sh）
- `skills/ralphfree/scripts/codex_loop.sh`（v2.0 旧版，保留兼容）
- `skills/ralphfree/scripts/ralph_manager.py`

