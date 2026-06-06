"""班长确认交互流程单元测试"""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from bin.cli import confirm_or_adjust
from src.schedule_models import ScheduleResult, DailySchedule
from src.models import Equipment, Team
from datetime import date


class MockArgs:
    """模拟命令行参数"""
    def __init__(self):
        self.equipment_file = "data/sample_equipment.csv"
        self.team_file = "data/sample_team.csv"
        self.building_layout = "data/building_layout.csv"
        self.solve_timeout = 300


def make_mock_schedule_result():
    """创建模拟排程结果"""
    team = Team(
        team_id="T001",
        name="一班",
        skills=["电气", "机械"],
        available_hours=8.0,
        zone="A"
    )
    eq1 = Equipment(
        equipment_id="E001",
        name="CT机",
        eq_type="影像",
        floor="1",
        area="影像科",
        inspect_cycle_days=90,
        last_inspect_date=date(2026, 1, 1),
        priority=1,
        team_zone="A"
    )
    eq2 = Equipment(
        equipment_id="E002",
        name="X光机",
        eq_type="影像",
        floor="1",
        area="影像科",
        inspect_cycle_days=90,
        last_inspect_date=date(2026, 1, 1),
        priority=2,
        team_zone="A"
    )
    schedule = DailySchedule(
        date=date.today(),
        team=team,
        route=[eq1, eq2],
        total_hours=1.0,
        total_distance=50.0
    )
    return ScheduleResult(
        schedules=[schedule],
        solve_time=0.5,
        is_optimal=True,
        overdue_equipment=[eq1]
    )


class TestConfirmOrAdjust:
    """测试班长确认交互流程"""

    @patch('bin.cli.Confirm.ask')
    def test_confirm_on_first_attempt(self, mock_confirm):
        """测试第一轮即确认"""
        mock_confirm.return_value = True

        args = MockArgs()
        result = make_mock_schedule_result()

        confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        assert confirmed is True
        assert relaxations == {}
        assert mock_confirm.call_count == 1

    @patch('bin.cli.Confirm.ask')
    def test_confirm_after_adjustment(self, mock_confirm):
        """测试调整参数后确认"""
        # 第一轮拒绝，第二轮确认
        mock_confirm.side_effect = [False, True]

        # mock Prompt.ask 返回 "4"（重新生成，不调整参数）
        with patch('bin.cli.Prompt.ask', return_value="4"):
            args = MockArgs()
            result = make_mock_schedule_result()

            # 模拟 run_scheduler 在重新求解时也返回相同结果
            with patch('bin.cli.run_scheduler', return_value=result):
                confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        assert confirmed is True
        assert mock_confirm.call_count == 2

    @patch('bin.cli.Confirm.ask')
    @patch('bin.cli.FloatPrompt.ask')
    @patch('bin.cli.Prompt.ask')
    def test_extend_hours_adjustment(self, mock_choice, mock_float, mock_confirm):
        """测试增加工时调整"""
        # 第一轮拒绝，第二轮确认
        mock_confirm.side_effect = [False, True]
        # 选择增加工时选项
        mock_choice.return_value = "2"
        mock_float.return_value = 4.0

        args = MockArgs()
        result = make_mock_schedule_result()

        with patch('bin.cli.run_scheduler', return_value=result):
            confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        assert confirmed is True
        assert 'extend_hours' in relaxations
        assert relaxations['extend_hours'] == 4.0

    @patch('bin.cli.Confirm.ask')
    @patch('bin.cli.Prompt.ask')
    def test_relax_priority_adjustment(self, mock_choice, mock_confirm):
        """测试放宽优先级约束"""
        mock_confirm.side_effect = [False, True]
        mock_choice.return_value = "1"

        args = MockArgs()
        result = make_mock_schedule_result()

        with patch('bin.cli.run_scheduler', return_value=result):
            confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        assert confirmed is True
        assert relaxations.get('relax_priority') is True

    @patch('bin.cli.Confirm.ask')
    @patch('bin.cli.Prompt.ask')
    def test_ignore_zone_adjustment(self, mock_choice, mock_confirm):
        """测试忽略区域限制"""
        mock_confirm.side_effect = [False, True]
        mock_choice.return_value = "3"

        args = MockArgs()
        result = make_mock_schedule_result()

        with patch('bin.cli.run_scheduler', return_value=result):
            confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        assert confirmed is True
        assert relaxations.get('ignore_zone') is True

    @patch('bin.cli.Confirm.ask')
    @patch('bin.cli.FloatPrompt.ask')
    @patch('bin.cli.Prompt.ask')
    def test_multiple_adjustments_accumulate(self, mock_choice, mock_float, mock_confirm):
        """测试多次调整参数累积"""
        # 第一轮选1+2，第二轮确认
        mock_confirm.side_effect = [False, True]
        mock_choice.side_effect = ["1,2", "4"]
        mock_float.return_value = 2.0

        args = MockArgs()
        result = make_mock_schedule_result()

        with patch('bin.cli.run_scheduler', return_value=result):
            confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        assert confirmed is True
        assert relaxations.get('relax_priority') is True
        assert relaxations.get('extend_hours') == 2.0

    @patch('bin.cli.Confirm.ask')
    @patch('bin.cli.Prompt.ask')
    def test_max_attempts_returns_current(self, mock_choice, mock_confirm):
        """测试达到最大调整次数后返回当前方案"""
        # 所有轮次都拒绝
        mock_confirm.return_value = False
        mock_choice.return_value = "4"

        args = MockArgs()
        result = make_mock_schedule_result()

        with patch('bin.cli.run_scheduler', return_value=result):
            confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        # 达到最大次数后应返回 True（强制接受当前方案）
        assert confirmed is True
        assert mock_confirm.call_count == 3

    @patch('bin.cli.Confirm.ask')
    @patch('bin.cli.Prompt.ask')
    def test_option_4_regenerates_without_changes(self, mock_choice, mock_confirm):
        """测试选项4仅重新生成不改变参数"""
        # 第一轮拒绝，选4重新生成
        mock_confirm.side_effect = [False, True]
        mock_choice.return_value = "4"

        args = MockArgs()
        result = make_mock_schedule_result()

        with patch('bin.cli.run_scheduler', return_value=result) as mock_run:
            confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        assert confirmed is True
        # 重新生成了两次（初始一次，选项4一次）
        assert mock_run.call_count == 1  # confirm_or_adjust 内部调用一次
        # relaxations 应该为空
        assert relaxations == {}

    @patch('bin.cli.Confirm.ask')
    @patch('bin.cli.Prompt.ask')
    def test_empty_choice_defaults_to_retry(self, mock_choice, mock_confirm):
        """测试空输入默认重新生成"""
        mock_confirm.side_effect = [False, True]
        mock_choice.return_value = ""  # 空输入

        args = MockArgs()
        result = make_mock_schedule_result()

        with patch('bin.cli.run_scheduler', return_value=result):
            confirmed, relaxations = confirm_or_adjust(result, args, max_attempts=3)

        assert confirmed is True


class TestRelaxationsParameter:
    """测试放松参数对约束求解器的影响"""

    def test_relaxations_field_exists(self):
        """测试 EquipmentScheduler 接受 relaxations 参数"""
        from src.constraint_solver import EquipmentScheduler
        from src.location_mapper import LocationMapper

        # 创建最小测试数据
        team = Team(
            team_id="T001",
            name="一班",
            skills=["电气"],
            available_hours=8.0,
            zone="A"
        )
        eq = Equipment(
            equipment_id="E001",
            name="测试设备",
            eq_type="电气",
            floor="1",
            area="影像科",
            inspect_cycle_days=90,
            last_inspect_date=date(2026, 1, 1),
            priority=3,
            team_zone="A"
        )

        mapper = LocationMapper()

        # 不带 relaxations
        scheduler1 = EquipmentScheduler([eq], [team], mapper, relaxations={})
        assert scheduler1.relaxations == {}

        # 带 relaxations
        scheduler2 = EquipmentScheduler(
            [eq], [team], mapper,
            relaxations={'relax_priority': True, 'extend_hours': 4.0, 'ignore_zone': True}
        )
        assert scheduler2.relaxations['relax_priority'] is True
        assert scheduler2.relaxations['extend_hours'] == 4.0
        assert scheduler2.relaxations['ignore_zone'] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])