# Ralph Free 状态检查提示词

## 用途
当用户说 `ralphfree 状态` 时使用此提示词。

---

## 提示词模板

检查 Ralph Free 任务执行状态。

### 检查步骤

1. **检查工作目录是否存在**
   ```bash
   ls -la .ralphfree/
   ```

2. **读取状态文件**
   ```
   读取 .ralphfree/STATUS.md
   ```

3. **读取错误记录**
   ```
   读取 .ralphfree/errors.md
   ```

4. **生成状态报告**

### 报告格式

```markdown
# Ralph Free 状态报告

## 基本信息
- 任务ID: {从 STATUS.md 读取}
- 当前状态: {IN_PROGRESS / COMPLETED / BLOCKED}
- 开始时间: {从 STATUS.md 读取}

## 阶段进度
| 阶段 | 状态 |
|------|------|
| Phase 1: 分析与规划 | ✅/🔄/⬜ |
| Phase 2: 核心实现   | ✅/🔄/⬜ |
| Phase 3: 集成与验证 | ✅/🔄/⬜ |
| Phase 4: 完善与收尾 | ✅/🔄/⬜ |

## 当前任务
{当前正在执行的任务}

## 错误统计
- 总错误数: {数量}
- 已解决: {数量}
- 阻塞中: {数量}

## 建议操作
{根据状态给出建议}
```

现在开始检查状态...
