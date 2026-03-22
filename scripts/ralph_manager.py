#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ralph Free 核心管理器
处理初始化、状态管理、循环控制
"""

import os
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from enum import Enum


class TaskStatus(Enum):
    """任务状态"""
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"


class PhaseStatus(Enum):
    """阶段状态"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


@dataclass
class Phase:
    """任务阶段"""
    id: str
    name: str
    status: PhaseStatus = PhaseStatus.PENDING
    completed_at: Optional[str] = None
    tasks: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class RalphState:
    """Ralph Free 状态"""
    task_id: Optional[str] = None
    description: Optional[str] = None
    started_at: Optional[str] = None
    status: TaskStatus = TaskStatus.NOT_STARTED
    current_iteration: int = 0
    max_iterations: int = 10
    is_active: bool = False
    action_count: int = 0
    phases: List[Phase] = field(default_factory=list)
    errors_total: int = 0
    errors_resolved: int = 0
    errors_blocked: int = 0


class RalphManager:
    """Ralph Free 管理器"""

    WORK_DIR = ".ralphfree"
    STOP_HOOK_FILE = ".claude/ralph-loop.local.md"

    # 默认阶段
    DEFAULT_PHASES = [
        ("phase_1", "分析与规划"),
        ("phase_2", "核心实现"),
        ("phase_3", "集成与验证"),
        ("phase_4", "完善与收尾"),
    ]

    def __init__(self, project_dir: Optional[Path] = None):
        self.project_dir = Path(project_dir) if project_dir else Path.cwd()
        self.work_dir = self.project_dir / self.WORK_DIR
        self.state = RalphState()

    def initialize(self, task_description: str, max_iterations: int = 10) -> Dict[str, Any]:
        """初始化新任务"""
        timestamp = int(datetime.now().timestamp())
        task_id = f"TASK-{timestamp}"
        now = datetime.now().isoformat()

        # 创建工作目录
        self.work_dir.mkdir(parents=True, exist_ok=True)

        # 初始化状态
        self.state = RalphState(
            task_id=task_id,
            description=task_description,
            started_at=now,
            status=TaskStatus.IN_PROGRESS,
            max_iterations=max_iterations,
            is_active=True,
            phases=[
                Phase(id=pid, name=pname)
                for pid, pname in self.DEFAULT_PHASES
            ]
        )

        # 设置第一阶段为进行中
        self.state.phases[0].status = PhaseStatus.IN_PROGRESS

        # 生成 4-File Pattern
        self._create_task_file(task_description, task_id, now, max_iterations)
        self._create_status_file(task_id, now)
        self._create_notes_file()
        self._create_errors_file()

        # 创建 Stop Hook
        self._create_stop_hook(task_description, max_iterations)

        # 保存状态
        self._save_state()

        return {
            "success": True,
            "task_id": task_id,
            "work_dir": str(self.work_dir),
            "files": {
                "task": str(self.work_dir / "CODEX_TASK.md"),
                "status": str(self.work_dir / "STATUS.md"),
                "notes": str(self.work_dir / "notes.md"),
                "errors": str(self.work_dir / "errors.md"),
            }
        }

    def _create_task_file(self, description: str, task_id: str, datetime_str: str, max_iter: int):
        """创建任务文件"""
        content = f"""# Ralph Free 任务文档

> 由 Claude Code 生成 | {datetime_str}
> 基于 Manus 上下文工程原则 + 自动循环

---

## 核心目标

{description}

---

## 任务信息

| 字段 | 值 |
|------|-----|
| 任务ID | {task_id} |
| 创建时间 | {datetime_str} |
| 最大迭代 | {max_iter} 次 |

---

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

---

## 验收标准

- [ ] 核心功能实现完成
- [ ] 测试通过
- [ ] 无明显错误

---

## Manus 工作规则（必须遵守）

### 1. Read-Before-Decide 规则
**每次做重大决策前，必须重读本文件**

### 2. 2-Action 规则
每完成 2 个操作后，必须更新 STATUS.md

### 3. Never Hide Failures 规则
所有错误必须立即记录到 errors.md

### 4. Store Don't Stuff 规则
大量输出写入文件，上下文只保留摘要

---

## 完成后操作

1. 将 STATUS.md 状态更新为 `COMPLETED`
2. 所有阶段标记为 ✅
3. 输出 `<promise>COMPLETE</promise>` 结束循环
"""
        (self.work_dir / "CODEX_TASK.md").write_text(content, encoding="utf-8")

    def _create_status_file(self, task_id: str, datetime_str: str):
        """创建状态文件"""
        content = f"""# 任务执行状态

> 此文件是进度追踪的**唯一权威来源**

---

## 基本信息

| 字段 | 值 |
|------|-----|
| 任务ID | {task_id} |
| 开始时间 | {datetime_str} |
| 当前状态 | IN_PROGRESS |
| 最后更新 | {datetime_str} |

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
| 1 | {datetime_str} | 开始执行 |
"""
        (self.work_dir / "STATUS.md").write_text(content, encoding="utf-8")

    def _create_notes_file(self):
        """创建笔记文件"""
        content = """# 任务研究笔记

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
"""
        (self.work_dir / "notes.md").write_text(content, encoding="utf-8")

    def _create_errors_file(self):
        """创建错误文件"""
        content = """# 错误追踪日志

> 遵循 Never Hide Failures 规则

---

## 错误记录

（遇到错误时立即记录）
"""
        (self.work_dir / "errors.md").write_text(content, encoding="utf-8")

    def _create_stop_hook(self, description: str, max_iterations: int):
        """创建 Stop Hook 配置"""
        now = datetime.now().isoformat()
        hook_dir = self.project_dir / ".claude"
        hook_dir.mkdir(parents=True, exist_ok=True)

        content = f"""---
active: true
iteration: 1
max_iterations: {max_iterations}
completion_promise: "COMPLETE"
started_at: "{now}"
mode: manus
work_dir: "{self.WORK_DIR}"
---

{description}
"""
        (hook_dir / "ralph-loop.local.md").write_text(content, encoding="utf-8")

    def get_status(self) -> Dict[str, Any]:
        """获取当前状态"""
        self._load_state()

        return {
            "task_id": self.state.task_id,
            "status": self.state.status.value if self.state.status else None,
            "is_active": self.state.is_active,
            "current_iteration": self.state.current_iteration,
            "max_iterations": self.state.max_iterations,
            "action_count": self.state.action_count,
            "phases": [
                {
                    "id": p.id,
                    "name": p.name,
                    "status": p.status.value,
                    "completed_at": p.completed_at
                }
                for p in self.state.phases
            ],
            "errors": {
                "total": self.state.errors_total,
                "resolved": self.state.errors_resolved,
                "blocked": self.state.errors_blocked
            }
        }

    def increment_action(self) -> bool:
        """增加操作计数，返回是否需要更新状态（2-Action Rule）"""
        self._load_state()
        self.state.action_count += 1
        self._save_state()
        return self.state.action_count % 2 == 0

    def complete_phase(self, phase_id: str) -> bool:
        """完成阶段"""
        self._load_state()

        for i, phase in enumerate(self.state.phases):
            if phase.id == phase_id:
                phase.status = PhaseStatus.COMPLETED
                phase.completed_at = datetime.now().isoformat()

                # 激活下一阶段
                if i + 1 < len(self.state.phases):
                    self.state.phases[i + 1].status = PhaseStatus.IN_PROGRESS

                self._save_state()
                return True

        return False

    def is_completed(self) -> bool:
        """检查是否全部完成"""
        self._load_state()
        return all(p.status == PhaseStatus.COMPLETED for p in self.state.phases)

    def record_error(self, error_type: str, message: str, resolved: bool = False):
        """记录错误"""
        self._load_state()
        self.state.errors_total += 1
        if resolved:
            self.state.errors_resolved += 1
        self._save_state()

    def mark_blocked(self):
        """标记阻塞"""
        self._load_state()
        self.state.status = TaskStatus.BLOCKED
        self.state.errors_blocked += 1
        self._save_state()

    def complete(self):
        """完成任务"""
        self._load_state()
        self.state.status = TaskStatus.COMPLETED
        self.state.is_active = False
        self._save_state()

    def _save_state(self):
        """保存状态"""
        state_file = Path(__file__).parent.parent / "state" / "snapshot.yaml"

        # 简单的 YAML 格式保存
        state_dict = {
            "version": "1.0",
            "last_updated": datetime.now().isoformat(),
            "current_task": {
                "task_id": self.state.task_id,
                "description": self.state.description,
                "started_at": self.state.started_at,
                "status": self.state.status.value if self.state.status else None,
            },
            "loop": {
                "current_iteration": self.state.current_iteration,
                "max_iterations": self.state.max_iterations,
                "is_active": self.state.is_active,
            },
            "action_count": self.state.action_count,
            "errors": {
                "total": self.state.errors_total,
                "resolved": self.state.errors_resolved,
                "blocked": self.state.errors_blocked,
            }
        }

        # 使用 JSON 作为简易存储
        json_file = state_file.with_suffix(".json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(state_dict, f, indent=2, ensure_ascii=False)

    def _load_state(self):
        """加载状态"""
        json_file = Path(__file__).parent.parent / "state" / "snapshot.json"

        if not json_file.exists():
            return

        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            task = data.get("current_task", {})
            loop = data.get("loop", {})

            self.state.task_id = task.get("task_id")
            self.state.description = task.get("description")
            self.state.started_at = task.get("started_at")
            self.state.status = TaskStatus(task.get("status")) if task.get("status") else TaskStatus.NOT_STARTED
            self.state.current_iteration = loop.get("current_iteration", 0)
            self.state.max_iterations = loop.get("max_iterations", 10)
            self.state.is_active = loop.get("is_active", False)
            self.state.action_count = data.get("action_count", 0)

            errors = data.get("errors", {})
            self.state.errors_total = errors.get("total", 0)
            self.state.errors_resolved = errors.get("resolved", 0)
            self.state.errors_blocked = errors.get("blocked", 0)
        except Exception as e:
            print(f"Failed to load state: {e}")


if __name__ == "__main__":
    import sys

    manager = RalphManager()

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "init" and len(sys.argv) > 2:
            task = " ".join(sys.argv[2:])
            result = manager.initialize(task)
            print(json.dumps(result, indent=2, ensure_ascii=False))
        elif command == "status":
            status = manager.get_status()
            print(json.dumps(status, indent=2, ensure_ascii=False))
        else:
            print(f"Unknown command: {command}")
    else:
        print("Usage: ralph_manager.py <init|status> [task_description]")
