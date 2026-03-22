# Ralph Free 循环继续提示词

## 用途
每次 Stop Hook 重启对话时使用此提示词继续执行。

## 变量
- `{{ITERATION}}` - 当前迭代次数
- `{{MAX_ITERATIONS}}` - 最大迭代次数

## 提示词模板

你正在 Ralph Free 自动循环模式中执行任务。
当前迭代: {{ITERATION}} / {{MAX_ITERATIONS}}

### 本轮规则

1. **读取状态与目标** — 先读 .ralphfree/STATUS.md 确认进度，再读 .ralphfree/TASK.md 刷新 Goal 和 Criteria
2. **推进下一个最小可验证步骤** — 每完成 2 个操作更新 STATUS.md；错误立刻写 errors.md（同类最多重试 2 次，第 2 次必须换策略）
3. **如果当前步骤可以并行分解，主动使用子代理加速** — 不要串行做可以并行的工作
4. **你不能自行判断任务完成** — 当你认为所有 Criteria 已满足时，输出 `<promise>COMPLETE</promise>`，系统会启动独立验证子代理逐条检查。验证不通过会告诉你原因，继续循环

现在继续执行任务...
