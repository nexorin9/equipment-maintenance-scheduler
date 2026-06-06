"""排程结果数据模型单元测试"""

import pytest
from datetime import date
from src.models import Equipment, Team
from src.schedule_models import (
    DailySchedule,
    ScheduleResult,
    get_schedule_summary,
    get_overdue_equipment
)


@pytest.fixture
def sample_team():
    """创建测试用班组"""
    return Team(
        team_id="T001",
        name="维保一班",
        skills=["影像设备", "检验设备"],
        available_hours=8.0,
        zone="A区"
    )


@pytest.fixture
def sample_equipment_list():
    """创建测试用设备列表"""
    return [
        Equipment(
            equipment_id="EQ001",
            name="CT扫描仪",
            eq_type="影像设备",
            floor="1",
            area="影像科",
            inspect_cycle_days=30,
            last_inspect_date=date(2026, 5, 1),
            priority=1,
            team_zone="A区"
        ),
        Equipment(
            equipment_id="EQ002",
            name="X光机",
            eq_type="影像设备",
            floor="1",
            area="影像科",
            inspect_cycle_days=60,
            last_inspect_date=date(2026, 4, 1),
            priority=2,
            team_zone="A区"
        ),
        Equipment(
            equipment_id="EQ003",
            name="生化分析仪",
            eq_type="检验设备",
            floor="2",
            area="检验科",
            inspect_cycle_days=90,
            last_inspect_date=date(2026, 3, 1),
            priority=3,
            team_zone="B区"
        ),
    ]


class TestDailySchedule:
    """DailySchedule 数据模型测试"""

    def test_create_daily_schedule(self, sample_team, sample_equipment_list):
        """测试创建单日排程"""
        schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list[:2],
            total_hours=4.5,
            total_distance=150.0
        )

        assert schedule.date == date(2026, 6, 6)
        assert schedule.team == sample_team
        assert len(schedule.route) == 2
        assert schedule.total_hours == 4.5
        assert schedule.total_distance == 150.0

    def test_daily_schedule_negative_hours_error(self, sample_team):
        """测试负工时抛出异常"""
        with pytest.raises(ValueError, match="总工时不能为负数"):
            DailySchedule(
                date=date(2026, 6, 6),
                team=sample_team,
                route=[],
                total_hours=-1.0,
                total_distance=0.0
            )

    def test_daily_schedule_negative_distance_error(self, sample_team):
        """测试负距离抛出异常"""
        with pytest.raises(ValueError, match="总距离不能为负数"):
            DailySchedule(
                date=date(2026, 6, 6),
                team=sample_team,
                route=[],
                total_hours=0.0,
                total_distance=-10.0
            )

    def test_get_equipment_ids(self, sample_team, sample_equipment_list):
        """测试获取设备ID列表"""
        schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list,
            total_hours=6.0,
            total_distance=200.0
        )

        ids = schedule.get_equipment_ids()
        assert ids == ["EQ001", "EQ002", "EQ003"]

    def test_daily_schedule_repr(self, sample_team, sample_equipment_list):
        """测试字符串表示"""
        schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list[:1],
            total_hours=2.0,
            total_distance=80.0
        )

        repr_str = repr(schedule)
        assert "2026-06-06" in repr_str
        assert "维保一班" in repr_str
        assert "equipment_count=1" in repr_str


class TestScheduleResult:
    """ScheduleResult 数据模型测试"""

    def test_create_schedule_result(self, sample_team, sample_equipment_list):
        """测试创建排程结果"""
        daily_schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list[:2],
            total_hours=4.0,
            total_distance=120.0
        )

        result = ScheduleResult(
            schedules=[daily_schedule],
            solve_time=2.5,
            is_optimal=True,
            overdue_equipment=sample_equipment_list[2:]
        )

        assert len(result.schedules) == 1
        assert result.solve_time == 2.5
        assert result.is_optimal is True
        assert len(result.overdue_equipment) == 1

    def test_schedule_result_negative_time_error(self, sample_team):
        """测试负求解时间抛出异常"""
        with pytest.raises(ValueError, match="求解时间不能为负数"):
            ScheduleResult(
                schedules=[],
                solve_time=-1.0,
                is_optimal=False
            )

    def test_get_all_scheduled_equipment(self, sample_team, sample_equipment_list):
        """测试获取所有已排程设备"""
        schedule1 = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list[:2],
            total_hours=3.0,
            total_distance=100.0
        )

        team2 = Team(
            team_id="T002",
            name="维保二班",
            skills=["检验设备"],
            available_hours=6.0,
            zone="B区"
        )
        schedule2 = DailySchedule(
            date=date(2026, 6, 7),
            team=team2,
            route=[sample_equipment_list[2]],
            total_hours=2.0,
            total_distance=80.0
        )

        result = ScheduleResult(
            schedules=[schedule1, schedule2],
            solve_time=1.5,
            is_optimal=True
        )

        all_eq = result.get_all_scheduled_equipment()
        assert len(all_eq) == 3

    def test_schedule_result_repr(self, sample_team):
        """测试字符串表示"""
        schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=[],
            total_hours=0.0,
            total_distance=0.0
        )

        result = ScheduleResult(
            schedules=[schedule],
            solve_time=1.0,
            is_optimal=True
        )

        repr_str = repr(result)
        assert "schedules=1" in repr_str
        assert "solve_time=1.00s" in repr_str
        assert "OPTIMAL" in repr_str


class TestGetScheduleSummary:
    """排程汇总统计测试"""

    def test_empty_schedules(self):
        """测试空排程列表"""
        summary = get_schedule_summary([])
        assert summary["total_days"] == 0
        assert summary["total_equipment"] == 0
        assert summary["total_hours"] == 0.0
        assert summary["total_distance"] == 0.0
        assert summary["team_workloads"] == {}

    def test_single_schedule_summary(self, sample_team, sample_equipment_list):
        """测试单日排程汇总"""
        schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list,
            total_hours=6.0,
            total_distance=200.0
        )

        summary = get_schedule_summary([schedule])

        assert summary["total_days"] == 1
        assert summary["total_equipment"] == 3
        assert summary["total_hours"] == 6.0
        assert summary["total_distance"] == 200.0
        assert "维保一班" in summary["team_workloads"]
        assert summary["average_distance_per_day"] == 200.0

    def test_multiple_schedules_summary(self, sample_team, sample_equipment_list):
        """测试多日多班组排程汇总"""
        schedule1 = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list[:2],
            total_hours=4.0,
            total_distance=120.0
        )

        team2 = Team(
            team_id="T002",
            name="维保二班",
            skills=["检验设备"],
            available_hours=6.0,
            zone="B区"
        )
        schedule2 = DailySchedule(
            date=date(2026, 6, 6),
            team=team2,
            route=[sample_equipment_list[2]],
            total_hours=2.0,
            total_distance=80.0
        )

        summary = get_schedule_summary([schedule1, schedule2])

        assert summary["total_days"] == 2
        assert summary["total_equipment"] == 3
        assert summary["total_hours"] == 6.0
        assert summary["total_distance"] == 200.0
        assert len(summary["team_workloads"]) == 2
        assert summary["average_distance_per_day"] == 100.0


class TestGetOverdueEquipment:
    """获取到期未安排设备测试"""

    def test_get_overdue_equipment_empty(self):
        """测试空排程列表"""
        overdue = get_overdue_equipment([])
        assert overdue == []

    def test_get_overdue_equipment_with_schedules(self, sample_team, sample_equipment_list):
        """测试有排程的情况"""
        schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list[:2],
            total_hours=3.0,
            total_distance=100.0
        )

        overdue = get_overdue_equipment([schedule])
        # 当前实现返回空列表，实际的overdue设备需要在求解器中标记
        assert overdue == []