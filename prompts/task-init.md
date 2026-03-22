# Ralph Free 任务初始化提示词

## 用途
当用户触发 `ralphfree <任务描述>` 时使用此提示词初始化任务。

## 变量
- `{{TASK_DESCRIPTION}}` - 用户的任务描述
- `{{DATETIME}}` - 当前日期时间
- `{{TIMESTAMP}}` - Unix 时间戳
- `{{MAX_ITERATIONS}}` - 最大迭代次数（默认 10）

---

## 提示词模板

你现在进入 **Ralph Free 自动循环模式**。

### 任务信息
- **任务**: {{TASK_DESCRIPTION}}
- **任务ID**: TASK-{{TIMESTAMP}}
- **开始时间**: {{DATETIME}}
- **最大迭代**: {{MAX_ITERATIONS}} 次

### 初始化步骤

1. **创建工作目录**
   ```bash
   mkdir -p .ralphfree
   ```

2. **生成 4-File Pattern**
   - 创建 `CODEX_TASK.md` - 任务计划
   - 创建 `STATUS.md` - 进度追踪
   - 创建 `notes.md` - 研究笔记
   - 创建 `errors.md` - 错误日志

3. **设置 Stop Hook**
   - 创建 `.claude/ralph-loop.local.md`

### Manus 工作规则（必须遵守）

1. **Read-Before-Decide**: 每次重大决策前，重读 `.ralphfree/CODEX_TASK.md`
2. **2-Action Rule**: 每完成 2 个操作后，更新 `.ralphfree/STATUS.md`
3. **Never Hide Failures**: 所有错误立即记录到 `.ralphfree/errors.md`
4. **Store Don't Stuff**: 大量输出写入文件，上下文只保留摘要

### 完成条件

当满足以下条件时，输出 `<promise>COMPLETE</promise>` 结束循环：
- STATUS.md 状态 = COMPLETED
- 所有阶段标记为 ✅

现在开始执行初始化...
