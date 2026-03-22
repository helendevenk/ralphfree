#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ralph Free 管理器测试
"""

import pytest
import json
import tempfile
from pathlib import Path
import sys

# 添加 scripts 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from ralph_manager import RalphManager, TaskStatus, PhaseStatus


class TestRalphManager:
    """Ralph Manager 测试套件"""

    @pytest.fixture
    def temp_dir(self):
        """创建临时目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def manager(self, temp_dir):
        """创建管理器实例"""
        return RalphManager(project_dir=temp_dir)

    def test_initialize_creates_work_dir(self, manager, temp_dir):
        """测试初始化创建工作目录"""
        result = manager.initialize("测试任务")

        assert result["success"] is True
        assert (temp_dir / ".ralphfree").exists()

    def test_initialize_creates_four_files(self, manager, temp_dir):
        """测试初始化创建 4-File Pattern"""
        result = manager.initialize("测试任务")

        work_dir = temp_dir / ".ralphfree"
        assert (work_dir / "CODEX_TASK.md").exists()
        assert (work_dir / "STATUS.md").exists()
        assert (work_dir / "notes.md").exists()
        assert (work_dir / "errors.md").exists()

    def test_initialize_creates_stop_hook(self, manager, temp_dir):
        """测试初始化创建 Stop Hook"""
        manager.initialize("测试任务")

        assert (temp_dir / ".claude" / "ralph-loop.local.md").exists()

    def test_initialize_with_custom_max_iterations(self, manager):
        """测试自定义最大迭代次数"""
        result = manager.initialize("测试任务", max_iterations=20)

        status = manager.get_status()
        assert status["max_iterations"] == 20

    def test_get_status_returns_correct_structure(self, manager):
        """测试状态返回正确结构"""
        manager.initialize("测试任务")
        status = manager.get_status()

        assert "task_id" in status
        assert "status" in status
        assert "phases" in status
        assert "errors" in status
        assert len(status["phases"]) == 4

    def test_increment_action_returns_true_on_even(self, manager):
        """测试 2-Action Rule - 偶数时返回 True"""
        manager.initialize("测试任务")

        # 第 1 次，不需要更新
        assert manager.increment_action() is False
        # 第 2 次，需要更新
        assert manager.increment_action() is True
        # 第 3 次，不需要更新
        assert manager.increment_action() is False
        # 第 4 次，需要更新
        assert manager.increment_action() is True

    def test_complete_phase_moves_to_next(self, manager):
        """测试完成阶段后激活下一阶段"""
        manager.initialize("测试任务")

        # 完成第一阶段
        manager.complete_phase("phase_1")

        status = manager.get_status()
        phases = {p["id"]: p["status"] for p in status["phases"]}

        assert phases["phase_1"] == "completed"
        assert phases["phase_2"] == "in_progress"

    def test_is_completed_false_initially(self, manager):
        """测试初始时未完成"""
        manager.initialize("测试任务")
        assert manager.is_completed() is False

    def test_is_completed_true_after_all_phases(self, manager):
        """测试所有阶段完成后返回 True"""
        manager.initialize("测试任务")

        for phase_id in ["phase_1", "phase_2", "phase_3", "phase_4"]:
            manager.complete_phase(phase_id)

        assert manager.is_completed() is True

    def test_record_error_increments_count(self, manager):
        """测试错误记录增加计数"""
        manager.initialize("测试任务")

        manager.record_error("TypeError", "测试错误")

        status = manager.get_status()
        assert status["errors"]["total"] == 1
        assert status["errors"]["resolved"] == 0

    def test_record_error_resolved(self, manager):
        """测试已解决错误记录"""
        manager.initialize("测试任务")

        manager.record_error("TypeError", "测试错误", resolved=True)

        status = manager.get_status()
        assert status["errors"]["total"] == 1
        assert status["errors"]["resolved"] == 1

    def test_mark_blocked_updates_status(self, manager):
        """测试标记阻塞更新状态"""
        manager.initialize("测试任务")

        manager.mark_blocked()

        status = manager.get_status()
        assert status["status"] == "BLOCKED"
        assert status["errors"]["blocked"] == 1

    def test_complete_sets_final_status(self, manager):
        """测试完成任务设置最终状态"""
        manager.initialize("测试任务")

        manager.complete()

        status = manager.get_status()
        assert status["status"] == "COMPLETED"
        assert status["is_active"] is False

    def test_task_file_contains_description(self, manager, temp_dir):
        """测试任务文件包含描述"""
        manager.initialize("实现用户认证系统")

        task_file = temp_dir / ".ralphfree" / "CODEX_TASK.md"
        content = task_file.read_text()

        assert "实现用户认证系统" in content

    def test_task_file_contains_manus_rules(self, manager, temp_dir):
        """测试任务文件包含 Manus 规则"""
        manager.initialize("测试任务")

        task_file = temp_dir / ".ralphfree" / "CODEX_TASK.md"
        content = task_file.read_text()

        assert "Read-Before-Decide" in content
        assert "2-Action" in content
        assert "Never Hide Failures" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
