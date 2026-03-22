#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ralph Free 计划生成器

把自然语言任务描述拆解为 LoopPlan（Phase/Task 结构），
供 morning-plan /plan 命令和 PlanValidator 使用。

设计原则：
- 纯数据结构 + 模板化生成，不依赖 LLM
- LLM 拆解由上层（morning-plan skill）负责，这里只管数据结构和序列化
- 与 PlanValidator 鸭子类型兼容（phases/tasks/max_iterations/manus_rules/completion_criteria）
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class TaskState(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class Task:
    """单个可执行任务"""
    id: str
    description: str
    state: TaskState = TaskState.PENDING
    test_command: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    forbidden: Optional[str] = None
    completed_at: Optional[str] = None
    fail_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "state": self.state.value,
            "test_command": self.test_command,
            "acceptance_criteria": self.acceptance_criteria,
            "forbidden": self.forbidden,
            "completed_at": self.completed_at,
            "fail_count": self.fail_count,
        }

    def to_markdown_line(self) -> str:
        check = "x" if self.state == TaskState.COMPLETED else " "
        return f"- [{check}] {self.description}"


@dataclass
class Phase:
    """一个执行阶段，包含多个 Task"""
    phase_id: str
    name: str
    weight: float = 0.25
    tasks: List[Task] = field(default_factory=list)
    test_command: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    forbidden: Optional[str] = None
    stop_condition: Optional[str] = None

    @property
    def id(self) -> str:
        """兼容 PlanValidator 用 getattr(phase, 'id')"""
        return self.phase_id

    @property
    def is_completed(self) -> bool:
        return all(t.state in (TaskState.COMPLETED, TaskState.SKIPPED) for t in self.tasks) and len(self.tasks) > 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase_id": self.phase_id,
            "name": self.name,
            "weight": self.weight,
            "tasks": [t.to_dict() for t in self.tasks],
            "test_command": self.test_command,
            "acceptance_criteria": self.acceptance_criteria,
            "forbidden": self.forbidden,
            "stop_condition": self.stop_condition,
        }

    def to_markdown(self, index: int) -> str:
        lines = [f"## Phase {index}: {self.name} [权重: {self.weight}]"]
        for task in self.tasks:
            lines.append(task.to_markdown_line())
        if self.acceptance_criteria:
            lines.append(f"- 验收标准: {self.acceptance_criteria}")
        if self.test_command:
            lines.append(f"- 测试命令: `{self.test_command}`")
        if self.forbidden:
            lines.append(f"- 禁止: {self.forbidden}")
        if self.stop_condition:
            lines.append(f"- 停止条件: {self.stop_condition}")
        return "\n".join(lines)


@dataclass
class LoopPlan:
    """完整的执行计划，兼容 PlanValidator 的鸭子类型接口"""
    plan_id: str
    task_description: str
    phases: List[Phase] = field(default_factory=list)
    max_iterations: int = 10
    max_duration: str = "8h"
    max_cost: str = "$15"
    manus_rules: List[str] = field(default_factory=lambda: [
        "Read-Before-Decide: 每次行动前先读 STATUS.md",
        "2-Action Rule: 每 2 个动作更新一次 STATUS.md",
        "Never Hide Failures: 错误必须记录到 errors.md",
        "Store Don't Stuff: 研究发现写 notes.md，不要塞进上下文",
        "失败 2 次换策略: 同一个方法失败 2 次必须换思路",
        "卡住就停: 超过 30 分钟无进展，停止并写 STATUS.md 说明原因",
    ])
    completion_criteria: List[str] = field(default_factory=lambda: [
        "所有 Phase 的任务全部 COMPLETED 或 SKIPPED",
        "测试命令全部通过",
        "STATUS.md 标记为 COMPLETED",
    ])
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    created_by: str = "morning-plan"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "task_description": self.task_description,
            "phases": [p.to_dict() for p in self.phases],
            "max_iterations": self.max_iterations,
            "max_duration": self.max_duration,
            "max_cost": self.max_cost,
            "manus_rules": self.manus_rules,
            "completion_criteria": self.completion_criteria,
            "created_at": self.created_at,
            "created_by": self.created_by,
        }

    def to_codex_task_md(self) -> str:
        """生成 TASK.md 内容（ralphfree 4-File Pattern）"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            f"# 任务计划 - {datetime.now().strftime('%Y-%m-%d')}",
            "",
            f"> **任务**: {self.task_description}",
            "",
            "## 元信息",
            f"- 创建时间: {now}",
            f"- 创建者: {self.created_by}",
            "- 执行者: Claude Code（自主执行）",
            f"- 最大迭代: {self.max_iterations}",
            f"- 成本上限: {self.max_cost}",
            f"- 时间上限: {self.max_duration}",
            "",
        ]

        for i, phase in enumerate(self.phases, 1):
            lines.append(phase.to_markdown(i))
            lines.append("")

        lines.append("## Manus 规则（AI 必须遵守）")
        for i, rule in enumerate(self.manus_rules, 1):
            lines.append(f"{i}. {rule}")
        lines.append("")

        lines.append("## 完成条件")
        for criterion in self.completion_criteria:
            lines.append(f"- {criterion}")
        lines.append("")
        lines.append("## 完成后操作")
        lines.append("1. 将 STATUS.md 状态更新为 `COMPLETED`")
        lines.append("2. 输出 `<promise>COMPLETE</promise>` 作为完成信号")

        return "\n".join(lines)

    def to_status_md(self) -> str:
        """生成 STATUS.md 初始内容"""
        now = datetime.now()
        lines = [
            "# 任务执行状态",
            "",
            "> 此文件是进度追踪的**唯一权威来源**",
            "",
            "---",
            "",
            "## 基本信息",
            "",
            "| 字段 | 值 |",
            "|------|-----|",
            f"| 任务ID | {self.plan_id} |",
            f"| 开始时间 | {now.isoformat()} |",
            "| 当前状态 | IN_PROGRESS |",
            f"| 最后更新 | {now.isoformat()} |",
            "",
            "---",
            "",
            "## 阶段进度",
            "",
            "| 阶段 | 状态 | 完成时间 |",
            "|------|------|----------|",
        ]

        for i, phase in enumerate(self.phases):
            icon = "🔄 进行中" if i == 0 else "⬜ 待开始"
            lines.append(f"| Phase {i+1}: {phase.name} | {icon} | - |")

        lines.extend([
            "",
            "---",
            "",
            "## 当前任务",
            "",
            f"**正在执行**: Phase 1 - {self.phases[0].name}" if self.phases else "**无任务**",
            "",
            "---",
            "",
            "## 迭代记录",
            "",
            "| 迭代 | 时间 | 完成内容 |",
            "|------|------|----------|",
            f"| 1 | {now.isoformat()} | 初始化 |",
        ])

        return "\n".join(lines)


class LoopPlanner:
    """
    计划生成器。

    两种用法：
    1. from_phases(): 上层（morning-plan /plan）已经用 LLM 拆解好了，直接传入结构化数据
    2. create_default(): 用默认 4 阶段模板，适合简单任务或 ralphfree 直接调用
    """

    def __init__(self, max_iterations: int = 10, max_duration: str = "8h", max_cost: str = "$15"):
        self.max_iterations = max_iterations
        self.max_duration = max_duration
        self.max_cost = max_cost

    def from_phases(self, task_description: str, phases_data: List[Dict[str, Any]]) -> LoopPlan:
        """从结构化数据创建计划（morning-plan /plan 用 LLM 拆解后调用这个）"""
        plan_id = f"PLAN-{int(datetime.now().timestamp())}"
        phases = []

        for i, pd in enumerate(phases_data):
            tasks = []
            for j, td in enumerate(pd.get("tasks", [])):
                tasks.append(Task(
                    id=f"p{i+1}_t{j+1}",
                    description=td if isinstance(td, str) else td.get("description", ""),
                    test_command=td.get("test_command") if isinstance(td, dict) else None,
                    acceptance_criteria=td.get("acceptance_criteria") if isinstance(td, dict) else None,
                    forbidden=td.get("forbidden") if isinstance(td, dict) else None,
                ))

            phases.append(Phase(
                phase_id=f"phase_{i+1}",
                name=pd.get("name", f"阶段 {i+1}"),
                weight=pd.get("weight", round(1.0 / max(len(phases_data), 1), 2)),
                tasks=tasks,
                test_command=pd.get("test_command"),
                acceptance_criteria=pd.get("acceptance_criteria"),
                forbidden=pd.get("forbidden"),
                stop_condition=pd.get("stop_condition"),
            ))

        return LoopPlan(
            plan_id=plan_id,
            task_description=task_description,
            phases=phases,
            max_iterations=self.max_iterations,
            max_duration=self.max_duration,
            max_cost=self.max_cost,
        )

    def create_default(self, task_description: str) -> LoopPlan:
        """用默认 4 阶段模板创建计划"""
        default_phases = [
            {
                "name": "分析与规划",
                "weight": 0.15,
                "tasks": ["理解任务需求", "分析现有代码结构", "制定实现计划"],
            },
            {
                "name": "核心实现",
                "weight": 0.40,
                "tasks": ["实现核心功能", "编写单元测试"],
            },
            {
                "name": "集成与验证",
                "weight": 0.30,
                "tasks": ["集成测试", "代码审查", "修复问题"],
            },
            {
                "name": "完善与收尾",
                "weight": 0.15,
                "tasks": ["代码优化", "文档更新", "最终验证"],
            },
        ]
        return self.from_phases(task_description, default_phases)

    def write_4files(self, plan: LoopPlan, work_dir: Path) -> Dict[str, Path]:
        """把 LoopPlan 写入 ralphfree 4-File Pattern"""
        work_dir.mkdir(parents=True, exist_ok=True)

        files = {}

        task_file = work_dir / "TASK.md"
        task_file.write_text(plan.to_codex_task_md(), encoding="utf-8")
        files["task"] = task_file

        status_file = work_dir / "STATUS.md"
        status_file.write_text(plan.to_status_md(), encoding="utf-8")
        files["status"] = status_file

        notes_file = work_dir / "notes.md"
        notes_file.write_text(
            "# 任务研究笔记\n\n> 存储研究发现，避免填塞上下文\n\n---\n\n"
            "## 技术调研\n\n（执行过程中记录）\n\n---\n\n"
            "## 代码发现\n\n（执行过程中记录）\n\n---\n\n"
            "## 决策记录\n\n| 时间 | 决策 | 理由 |\n|------|------|------|\n",
            encoding="utf-8",
        )
        files["notes"] = notes_file

        errors_file = work_dir / "errors.md"
        errors_file.write_text(
            "# 错误追踪日志\n\n> 遵循 Never Hide Failures 规则\n\n---\n\n"
            "## 错误记录\n\n（遇到错误时立即记录）\n",
            encoding="utf-8",
        )
        files["errors"] = errors_file

        return files
