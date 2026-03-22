#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ralph Free 计划验证器
验证循环计划的完整性和可行性
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class ValidationLevel(Enum):
    """验证级别"""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationIssue:
    """验证问题"""
    level: ValidationLevel
    code: str
    message: str
    phase_id: Optional[str] = None
    suggestion: Optional[str] = None


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    score: float
    issues: List[ValidationIssue] = field(default_factory=list)
    checked_at: str = field(default_factory=lambda: datetime.now().isoformat())


class PlanValidator:
    """计划验证器"""

    def __init__(self):
        self.min_phases = 2
        self.max_phases = 10
        self.min_tasks_per_phase = 1
        self.max_iterations_limit = 50

    def validate(self, plan: Any) -> ValidationResult:
        """完整验证计划"""
        issues = []
        scores = {}

        # 1. 检查阶段
        score, phase_issues = self._check_phases(plan)
        scores["phases"] = score
        issues.extend(phase_issues)

        # 2. 检查任务
        score, task_issues = self._check_tasks(plan)
        scores["tasks"] = score
        issues.extend(task_issues)

        # 3. 检查迭代设置
        score, iter_issues = self._check_iterations(plan)
        scores["iterations"] = score
        issues.extend(iter_issues)

        # 4. 检查 Manus 规则
        score, rule_issues = self._check_manus_rules(plan)
        scores["manus_rules"] = score
        issues.extend(rule_issues)

        # 5. 检查完成条件
        score, criteria_issues = self._check_completion_criteria(plan)
        scores["completion"] = score
        issues.extend(criteria_issues)

        # 计算总分
        total_score = sum(scores.values()) / len(scores) if scores else 0

        # 有 ERROR 则不通过
        is_valid = not any(i.level == ValidationLevel.ERROR for i in issues)

        return ValidationResult(
            is_valid=is_valid,
            score=round(total_score, 2),
            issues=issues
        )

    def _check_phases(self, plan) -> Tuple[float, List[ValidationIssue]]:
        """检查阶段"""
        issues = []
        phases = getattr(plan, 'phases', [])

        if not phases:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                code="NO_PHASES",
                message="计划没有定义阶段",
                suggestion="添加至少 2 个阶段"
            ))
            return 0, issues

        if len(phases) < self.min_phases:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="FEW_PHASES",
                message=f"阶段数过少 ({len(phases)})",
                suggestion=f"建议至少 {self.min_phases} 个阶段"
            ))
            return 70, issues

        if len(phases) > self.max_phases:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="MANY_PHASES",
                message=f"阶段数过多 ({len(phases)})",
                suggestion="考虑合并相关阶段"
            ))
            return 80, issues

        return 100, issues

    def _check_tasks(self, plan) -> Tuple[float, List[ValidationIssue]]:
        """检查任务"""
        issues = []
        total_tasks = 0

        for phase in getattr(plan, 'phases', []):
            tasks = getattr(phase, 'tasks', [])
            total_tasks += len(tasks)

            if len(tasks) < self.min_tasks_per_phase:
                issues.append(ValidationIssue(
                    level=ValidationLevel.WARNING,
                    code="FEW_TASKS",
                    message=f"阶段 {phase.phase_id} 任务过少",
                    phase_id=phase.phase_id,
                    suggestion="建议每阶段至少 1 个任务"
                ))

        if total_tasks == 0:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                code="NO_TASKS",
                message="计划没有定义任务",
                suggestion="为每个阶段添加任务"
            ))
            return 0, issues

        return max(0, 100 - len(issues) * 10), issues

    def _check_iterations(self, plan) -> Tuple[float, List[ValidationIssue]]:
        """检查迭代设置"""
        issues = []
        max_iter = getattr(plan, 'max_iterations', 10)

        if max_iter < 1:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                code="INVALID_ITERATIONS",
                message="最大迭代次数必须 >= 1",
                suggestion="设置合理的迭代次数"
            ))
            return 0, issues

        if max_iter > self.max_iterations_limit:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="HIGH_ITERATIONS",
                message=f"迭代次数过高 ({max_iter})",
                suggestion=f"建议不超过 {self.max_iterations_limit}"
            ))
            return 80, issues

        return 100, issues

    def _check_manus_rules(self, plan) -> Tuple[float, List[ValidationIssue]]:
        """检查 Manus 规则"""
        issues = []
        rules = getattr(plan, 'manus_rules', [])

        required_keywords = ["Read-Before-Decide", "2-Action", "Never Hide Failures"]
        missing = []

        rules_text = " ".join(rules).lower()
        for keyword in required_keywords:
            if keyword.lower() not in rules_text:
                missing.append(keyword)

        if missing:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="MISSING_RULES",
                message=f"缺少 Manus 规则: {', '.join(missing)}",
                suggestion="添加完整的 Manus 工作规则"
            ))
            return 70, issues

        return 100, issues

    def _check_completion_criteria(self, plan) -> Tuple[float, List[ValidationIssue]]:
        """检查完成条件"""
        issues = []
        criteria = getattr(plan, 'completion_criteria', [])

        if not criteria:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="NO_CRITERIA",
                message="没有定义完成条件",
                suggestion="添加明确的完成条件"
            ))
            return 70, issues

        criteria_text = " ".join(criteria).lower()
        if "complete" not in criteria_text and "completed" not in criteria_text:
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                code="UNCLEAR_COMPLETION",
                message="完成条件可能不够明确",
                suggestion="添加 <promise>COMPLETE</promise> 作为完成信号"
            ))
            return 90, issues

        return 100, issues

    def quick_check(self, plan) -> bool:
        """快速检查"""
        result = self.validate(plan)
        return result.is_valid

    def format_report(self, result: ValidationResult) -> str:
        """格式化报告"""
        lines = [
            "# 计划验证报告",
            "",
            f"**状态**: {'✅ 通过' if result.is_valid else '❌ 未通过'}",
            f"**评分**: {result.score}/100",
            f"**检查时间**: {result.checked_at}",
            "",
        ]

        errors = [i for i in result.issues if i.level == ValidationLevel.ERROR]
        warnings = [i for i in result.issues if i.level == ValidationLevel.WARNING]
        infos = [i for i in result.issues if i.level == ValidationLevel.INFO]

        if errors:
            lines.extend(["## ❌ 错误", ""])
            for issue in errors:
                lines.append(f"- **[{issue.code}]** {issue.message}")
                if issue.suggestion:
                    lines.append(f"  - 💡 {issue.suggestion}")
            lines.append("")

        if warnings:
            lines.extend(["## ⚠️ 警告", ""])
            for issue in warnings:
                lines.append(f"- **[{issue.code}]** {issue.message}")
                if issue.suggestion:
                    lines.append(f"  - 💡 {issue.suggestion}")
            lines.append("")

        if infos:
            lines.extend(["## ℹ️ 信息", ""])
            for issue in infos:
                lines.append(f"- {issue.message}")
            lines.append("")

        return "\n".join(lines)
