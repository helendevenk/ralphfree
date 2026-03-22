#!/usr/bin/env bash
set -euo pipefail

# Ralph Free 初始化脚本：创建 .ralphfree/ 与 4-File Pattern
PROMPT="${1:-}"
MAX_ITERATIONS="${2:-10}"

if [[ -z "$PROMPT" ]]; then
  echo "用法: bash skills/ralphfree/scripts/init.sh \"任务描述\" [max_iterations]" >&2
  exit 2
fi

DATETIME="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
TIMESTAMP="$(date +%s)"
WORK_DIR=".ralphfree"

mkdir -p "$WORK_DIR"

cat > "$WORK_DIR/TASK.md" <<EOF
# Ralph Free 任务文档

> 由 RalphFree 初始化 | $DATETIME
> 基于 Manus 上下文工程原则 + 4-File Pattern

## Goal

$PROMPT

## Criteria（验收标准）

> ⚠️ 你不能自行判断任务完成。当你认为已完成时输出 <promise>COMPLETE</promise>，
> 系统会启动独立验证子代理对着以下标准逐条检查。验证不通过会继续循环。

- [ ] 核心功能实现完成
- [ ] 测试通过
- [ ] 无明显错误
- [ ] （请在方案确认后补充具体验收条件）

## 任务信息

| 字段 | 值 |
|------|-----|
| 任务ID | TASK-$TIMESTAMP |
| 创建时间 | $DATETIME |
| 最大迭代 | $MAX_ITERATIONS 次 |

## 分阶段任务清单

### Phase 1: 分析与规划
- [ ] 理解任务需求
- [ ] 分析现有代码结构
- [ ] 制定实现计划

### Phase 2: 核心实现
- [ ] 实现核心功能
- [ ] 编写单元测试

### Phase 3: 集成与验证
- [ ] 集成测试
- [ ] 代码审查
- [ ] 修复问题

### Phase 4: 完善与收尾
- [ ] 代码优化
- [ ] 文档更新
- [ ] 最终验证

## Manus 工作规则

1. **Read-Before-Decide** — 每次重大决策前重读本文件
2. **2-Action Rule** — 每完成 2 个操作更新 STATUS.md
3. **Never Hide Failures** — 错误立即记录到 errors.md（同类最多重试 2 次）
4. **Store Don't Stuff** — 大量输出写入文件，对话只保留摘要

## 完成信号

将 STATUS.md 状态更新为 \`COMPLETED\`，输出 \`<promise>COMPLETE</promise>\`。
系统将启动验证子代理对着 Criteria 逐条检查，通过后才真正结束。
EOF

cat > "$WORK_DIR/STATUS.md" <<EOF
# 任务执行状态

> 此文件是进度追踪的**唯一权威来源**

---

## 基本信息

| 字段 | 值 |
|------|-----|
| 任务ID | TASK-$TIMESTAMP |
| 开始时间 | $DATETIME |
| 当前状态 | IN_PROGRESS |
| 最后更新 | $DATETIME |

---

## 阶段进度

| 阶段 | 状态 | 完成时间 |
|------|------|----------|
| Phase 1: 分析与规划 | 🔄 进行中 | - |
| Phase 2: 核心实现 | ⬜ 待开始 | - |
| Phase 3: 集成与验证 | ⬜ 待开始 | - |
| Phase 4: 完善与收尾 | ⬜ 待开始 | - |

---

## 当前任务

**正在执行**: Phase 1 - 分析与规划

---

## 迭代记录

| 迭代 | 时间 | 完成内容 |
|------|------|----------|
| 1 | $DATETIME | 初始化 |
EOF

cat > "$WORK_DIR/notes.md" <<'EOF'
# 任务研究笔记

> 存储研究发现，避免填塞上下文

---

## 技术调研

（执行过程中记录）

---

## 代码发现

（执行过程中记录）

---

## 决策记录

| 时间 | 决策 | 理由 |
|------|------|------|
EOF

cat > "$WORK_DIR/errors.md" <<'EOF'
# 错误追踪日志

> 遵循 Never Hide Failures 规则

---

## 错误记录

（遇到错误时立即记录）
EOF

touch "$WORK_DIR/codex-run.log"

# 生成结构化验证脚本模板（用户可自定义）
cat > "$WORK_DIR/verify.sh" <<'VEOF'
#!/usr/bin/env bash
# Ralph Loop 结构化验证脚本
# 每轮迭代结束后自动运行。exit 0 = 验证通过（任务完成），exit 1 = 继续循环。
# 参数: $1 = 当前迭代号
#
# 本脚本自动从 TASK.md 的 Criteria 区块读取验收标准进行检查。
# 自定义方法：编辑下面的检查项，或直接修改 TASK.md 中的 Criteria。

ITERATION="${1:-0}"
TASK_FILE=".ralphfree/TASK.md"
STATUS_FILE=".ralphfree/STATUS.md"
ERRORS_FILE=".ralphfree/errors.md"

# 检查 1: STATUS.md 是否标记 COMPLETED
if grep -q "COMPLETED" "$STATUS_FILE" 2>/dev/null; then
  echo "✅ STATUS.md 已标记 COMPLETED"
else
  echo "❌ STATUS.md 未标记 COMPLETED"
  exit 1
fi

# 检查 2: 没有 BLOCKING 级别的错误
if grep -q "BLOCKING" "$ERRORS_FILE" 2>/dev/null; then
  echo "❌ 存在 BLOCKING 错误"
  exit 1
fi

# 检查 3: Criteria 区块中的 checkbox 是否全部勾选
if [[ -f "$TASK_FILE" ]]; then
  # 提取 Criteria 区块（从 ## Criteria 到下一个 ##），兼容 macOS/Linux
  CRITERIA_BLOCK=$(awk '/^## Criteria/{found=1; next} /^## [^C]/{found=0} found' "$TASK_FILE")
  UNCHECKED=$(echo "$CRITERIA_BLOCK" | grep -c '\- \[ \]' || true)
  if [[ "$UNCHECKED" -gt 0 ]]; then
    echo "❌ Criteria 中有 $UNCHECKED 条未勾选"
    echo "$CRITERIA_BLOCK" | grep '\- \[ \]'
    exit 1
  fi
  echo "✅ Criteria 全部勾选"
fi

# 检查 4: （可选）运行项目测试
# if command -v npm >/dev/null 2>&1 && [[ -f "package.json" ]]; then
#   npm test --silent 2>/dev/null || { echo "❌ 测试未通过"; exit 1; }
# fi

echo "✅ 所有验证通过（迭代 $ITERATION）"
exit 0
VEOF
chmod +x "$WORK_DIR/verify.sh"

# 初始化 metrics.json（运行指标追踪）
cat > "$WORK_DIR/metrics.json" <<JEOF
{
  "start_epoch": $TIMESTAMP,
  "iterations_completed": 0,
  "total_elapsed_seconds": 0,
  "stop_reason": null,
  "verify_results": []
}
JEOF

# Claude Stop Hook（Codex 无需，但保留兼容）
mkdir -p .claude
cat > .claude/ralph-loop.local.md <<EOF
---
active: true
iteration: 1
max_iterations: $MAX_ITERATIONS
completion_promise: "COMPLETE"
started_at: "$DATETIME"
mode: manus
work_dir: "$WORK_DIR"
---

$PROMPT
EOF

echo "✅ Ralph Free 初始化完成：$WORK_DIR/"
