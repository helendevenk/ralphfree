#!/usr/bin/env bash
set -euo pipefail

# Ralph Loop — 无人值守循环引擎 v3.0
# 从 ralph-loop-agent (Vercel Labs) 移植三大特性：
#   1. 上下文压缩：每 N 轮在 STATUS.md 写进度摘要，防止 AI 丢失上下文
#   2. 结构化验证：每轮结束运行 verify.sh（可编程），替代 AI 自判断
#   3. 组合停止条件：迭代数 + 运行时长 + STOP 文件，任一触发即停（OR 逻辑）
#
# 用法：
#   bash skills/ralphfree/scripts/ralph-loop.sh 20 "实现登录注册 + JWT"
#   bash skills/ralphfree/scripts/ralph-loop.sh "实现登录注册 + JWT"   # 默认 10 轮
#
# 环境变量覆盖（可选）：
#   RALPH_MAX_MINUTES=60      # 最大运行分钟数（默认 120）
#   RALPH_SUMMARIZE_EVERY=3   # 每 N 轮写一次进度摘要（默认 3）
#   RALPH_VERIFY_SCRIPT=path  # 自定义验证脚本路径

WORK_DIR=".ralphfree"

# ─── 参数解析 ───────────────────────────────────────────
is_number() { [[ "${1:-}" =~ ^[0-9]+$ ]]; }

MAX_ITERATIONS="10"
TASK_DESCRIPTION=""

if is_number "${1:-}"; then
  MAX_ITERATIONS="$1"
  shift || true
fi
TASK_DESCRIPTION="${*:-}"

# ─── 依赖检查 ───────────────────────────────────────────
if ! command -v codex >/dev/null 2>&1; then
  echo "未找到 codex CLI：请先安装/配置 codex 命令后再运行本脚本。" >&2
  exit 2
fi

# ─── 文件路径 ───────────────────────────────────────────
STATUS_FILE="$WORK_DIR/STATUS.md"
TASK_FILE="$WORK_DIR/TASK.md"
LOG_FILE="$WORK_DIR/codex-run.log"
LAST_MSG_FILE="$WORK_DIR/codex-last-message.txt"
STOP_FILE="$WORK_DIR/STOP"
VERIFY_SCRIPT="${RALPH_VERIFY_SCRIPT:-$WORK_DIR/verify.sh}"
METRICS_FILE="$WORK_DIR/metrics.json"

# ─── 停止条件配置 ───────────────────────────────────────
MAX_MINUTES="${RALPH_MAX_MINUTES:-120}"
SUMMARIZE_EVERY="${RALPH_SUMMARIZE_EVERY:-3}"
START_EPOCH="$(date +%s)"

# ─── 初始化（如果没有 .ralphfree/ 目录） ────────────────
if [[ ! -d "$WORK_DIR" ]]; then
  if [[ -z "$TASK_DESCRIPTION" ]]; then
    echo "未找到 $WORK_DIR/，请直接提供任务描述以便自动初始化：" >&2
    echo "  bash $0 $MAX_ITERATIONS \"任务描述...\"" >&2
    exit 2
  fi
  script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
  bash "$script_dir/init.sh" "$TASK_DESCRIPTION" "$MAX_ITERATIONS"
fi

if [[ ! -f "$STATUS_FILE" || ! -f "$TASK_FILE" ]]; then
  echo "缺少 $STATUS_FILE 或 $TASK_FILE，无法继续。" >&2
  exit 2
fi

# ─── 初始化 metrics.json ────────────────────────────────
if [[ ! -f "$METRICS_FILE" ]]; then
  cat > "$METRICS_FILE" <<MEOF
{
  "start_epoch": $START_EPOCH,
  "iterations_completed": 0,
  "total_elapsed_seconds": 0,
  "stop_reason": null,
  "verify_results": []
}
MEOF
fi

# ─── 工具函数 ───────────────────────────────────────────

is_completed() {
  if command -v rg >/dev/null 2>&1; then
    rg -q "COMPLETED" "$STATUS_FILE" 2>/dev/null
  else
    grep -q "COMPLETED" "$STATUS_FILE" 2>/dev/null
  fi
}

# 组合停止条件检查（OR 逻辑：任一触发就停）
check_stop_conditions() {
  local iteration="$1"
  local now_epoch
  now_epoch="$(date +%s)"
  local elapsed_seconds=$((now_epoch - START_EPOCH))
  local elapsed_minutes=$((elapsed_seconds / 60))

  # 条件 1: STATUS.md 包含 COMPLETED
  if is_completed; then
    update_metrics "$iteration" "$elapsed_seconds" "completed"
    echo "✅ 检测到 STATUS=COMPLETED，任务完成。"
    return 0
  fi

  # 条件 2: STOP 文件存在（手动停止信号）
  if [[ -f "$STOP_FILE" ]]; then
    update_metrics "$iteration" "$elapsed_seconds" "manual_stop"
    echo "🛑 检测到 STOP 文件，手动停止。"
    rm -f "$STOP_FILE"
    return 0
  fi

  # 条件 3: 超过最大运行时长
  if [[ $elapsed_minutes -ge $MAX_MINUTES ]]; then
    update_metrics "$iteration" "$elapsed_seconds" "timeout_${MAX_MINUTES}min"
    echo "⏰ 已运行 ${elapsed_minutes} 分钟，超过限制 ${MAX_MINUTES} 分钟，超时停止。"
    return 0
  fi

  # 条件 4: 达到最大迭代次数
  if [[ $iteration -gt $MAX_ITERATIONS ]]; then
    update_metrics "$iteration" "$elapsed_seconds" "max_iterations_${MAX_ITERATIONS}"
    echo "⚠️ 已达到最大迭代次数 ($MAX_ITERATIONS)。"
    return 0
  fi

  return 1
}

# 更新 metrics.json
update_metrics() {
  local iteration="$1"
  local elapsed="$2"
  local reason="${3:-running}"

  # 用 python 更新 JSON（比 jq 更可靠，macOS 自带 python3）
  python3 -c "
import json, pathlib
f = pathlib.Path('$METRICS_FILE')
d = json.loads(f.read_text()) if f.exists() else {}
d['iterations_completed'] = $iteration
d['total_elapsed_seconds'] = $elapsed
d['stop_reason'] = '$reason' if '$reason' != 'running' else None
f.write_text(json.dumps(d, indent=2, ensure_ascii=False))
" 2>/dev/null || true
}

# 上下文压缩：在 STATUS.md 追加进度摘要
write_progress_summary() {
  local iteration="$1"
  local now
  now="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
  local elapsed_seconds
  elapsed_seconds=$(( $(date +%s) - START_EPOCH ))
  local elapsed_minutes=$((elapsed_seconds / 60))

  # 追加摘要到 STATUS.md 的迭代记录表
  cat >> "$STATUS_FILE" <<SEOF
| $iteration | $now | 进度摘要 - 已运行 ${elapsed_minutes}m, 共 ${iteration} 轮 |
SEOF

  {
    echo ""
    echo "[Context Summary] 迭代 $iteration 完成，已运行 ${elapsed_minutes} 分钟。"
    echo "  下一步：继续推进当前阶段，参考 TASK.md 验收标准。"
  } >> "$LOG_FILE"
}

# 结构化验证：运行 verify.sh 并返回结果
run_verification() {
  local iteration="$1"

  # 如果验证脚本不存在或不可执行，跳过
  if [[ ! -x "$VERIFY_SCRIPT" ]]; then
    return 1  # 返回 1 表示"未验证，继续循环"
  fi

  local verify_output
  local verify_exit
  verify_output="$("$VERIFY_SCRIPT" "$iteration" 2>&1)" || true
  verify_exit=$?

  # 记录验证结果到 metrics.json
  python3 -c "
import json, pathlib
f = pathlib.Path('$METRICS_FILE')
d = json.loads(f.read_text()) if f.exists() else {}
d.setdefault('verify_results', []).append({
    'iteration': $iteration,
    'exit_code': $verify_exit,
    'output': '''$verify_output'''[:500]
})
f.write_text(json.dumps(d, indent=2, ensure_ascii=False))
" 2>/dev/null || true

  # 记录到日志
  {
    echo ""
    echo "[Verify] 迭代 $iteration 验证结果: exit=$verify_exit"
    echo "$verify_output" | head -20
  } >> "$LOG_FILE"

  if [[ $verify_exit -eq 0 ]]; then
    echo "✅ 验证通过（迭代 $iteration）"
    return 0  # 验证通过，任务完成
  else
    echo "🔄 验证未通过（迭代 $iteration）: $verify_output"
    return 1  # 验证失败，继续循环
  fi
}

# ─── 主循环 ─────────────────────────────────────────────
for ((i=1; i<=MAX_ITERATIONS+1; i++)); do

  # 循环开头检查组合停止条件
  if check_stop_conditions "$((i-1))"; then
    exit 0
  fi

  {
    echo ""
    echo "=============================="
    echo "Ralph Loop: $i/$MAX_ITERATIONS"
    echo "=============================="
  } >> "$LOG_FILE"

  # 构造 prompt
  prompt=""
  IFS= read -r -d '' prompt <<'EOF' || true
你正在 Ralph Free 自动循环模式中执行任务。

1. 读取 .ralphfree/STATUS.md 确认进度，再读 .ralphfree/TASK.md 刷新 Goal 和 Criteria。
2. 推进下一个最小可验证步骤。每完成 2 个操作更新 STATUS.md；错误立刻写 errors.md（同类最多重试 2 次，第 2 次必须换策略）。
3. 如果当前步骤可以并行分解，主动使用子代理加速。
4. 你不能自行判断任务完成。当你认为所有 Criteria 已满足时，输出 <promise>COMPLETE</promise>，系统会启动独立验证子代理逐条检查。验证不通过会告诉你原因，继续循环。
EOF

  # 执行 codex（无人值守 + 非交互）
  codex -a never -s workspace-write exec --skip-git-repo-check -o "$LAST_MSG_FILE" "$prompt" 2>&1 | tee -a "$LOG_FILE"

  # ─── 每轮结束后的三大检查 ───────────────────────────

  # 1. 上下文压缩：每 SUMMARIZE_EVERY 轮写一次进度摘要
  if (( i % SUMMARIZE_EVERY == 0 )); then
    write_progress_summary "$i"
  fi

  # 2. 结构化验证：verify.sh（硬标准） + 验证子代理（软标准）
  if [[ -x "$VERIFY_SCRIPT" ]]; then
    if run_verification "$i"; then
      # verify.sh 通过 → 启动验证子代理做第二层检查
      echo "🔍 verify.sh 通过，启动验证子代理..."
      verify_prompt="你是独立验证者。读取 .ralphfree/TASK.md 的 Criteria 区块，逐条检查实际产出（读代码、跑命令）。输出格式：每条 Criteria 一行，✅ 或 ❌ + 证据。最后一行只写 PASS 或 FAIL。如果 FAIL，说明哪些没达标。"
      verify_output="$(codex -a never -s workspace-read exec --skip-git-repo-check "$verify_prompt" 2>&1)" || true

      # 检查验证子代理结论
      if echo "$verify_output" | tail -5 | grep -q "PASS"; then
        # 两层都过 → 真正完成
        if ! is_completed; then
          sed -i '' 's/IN_PROGRESS/COMPLETED/g' "$STATUS_FILE" 2>/dev/null || \
          sed -i 's/IN_PROGRESS/COMPLETED/g' "$STATUS_FILE" 2>/dev/null || true
        fi
        update_metrics "$i" "$(( $(date +%s) - START_EPOCH ))" "verified"
        echo "✅ 双层验证通过（verify.sh + 验证子代理），任务完成。"
        {
          echo ""
          echo "[Verify Agent] 迭代 $i: PASS"
          echo "$verify_output" | tail -20
        } >> "$LOG_FILE"
        exit 0
      else
        # 验证子代理判定 FAIL → 提取失败原因，注入下轮 prompt
        fail_reason="$(echo "$verify_output" | tail -10)"
        echo "🔄 验证子代理判定 FAIL，继续循环。"
        {
          echo ""
          echo "[Verify Agent] 迭代 $i: FAIL"
          echo "$fail_reason"
        } >> "$LOG_FILE"
        # 将失败原因写入 STATUS.md 供下轮 AI 参考
        {
          echo ""
          echo "### 验证反馈（迭代 $i）"
          echo "$fail_reason"
        } >> "$STATUS_FILE"
        # 回滚 COMPLETED 状态（如果 AI 提前标记了）
        sed -i '' 's/COMPLETED/IN_PROGRESS/g' "$STATUS_FILE" 2>/dev/null || \
        sed -i 's/COMPLETED/IN_PROGRESS/g' "$STATUS_FILE" 2>/dev/null || true
      fi
    fi
  fi

done

# 循环结束仍未完成
update_metrics "$MAX_ITERATIONS" "$(( $(date +%s) - START_EPOCH ))" "max_iterations_${MAX_ITERATIONS}"
echo "⚠️ 已达到最大迭代次数 ($MAX_ITERATIONS)。请检查 $STATUS_FILE 并决定是否继续。"
exit 1
