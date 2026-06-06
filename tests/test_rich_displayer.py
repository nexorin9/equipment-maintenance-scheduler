"""Rich CLI展示器单元测试"""

import pytest
from io import StringIO
from datetime import date
from rich.console import Console

from src.models import Equipment, Team
from src.schedule_models import DailySchedule, ScheduleResult
from src.rich_displayer import (
    RichDisplayer,
    display_schedule_rich,
    display_route_rich,
    display_team_workload_rich,
    display_overdue_alert_rich,
    solve_progress_rich,
    PRIORITY_LABELS,
    PRIORITY_COLORS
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
def sample_team2():
    """创建测试用班组2"""
    return Team(
        team_id="T002",
        name="维保二班",
        skills=["检验设备"],
        available_hours=6.0,
        zone="B区"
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


@pytest.fixture
def sample_schedule(sample_team, sample_equipment_list):
    """创建测试用单日排程"""
    return DailySchedule(
        date=date(2026, 6, 6),
        team=sample_team,
        route=sample_equipment_list[:2],
        total_hours=4.0,
        total_distance=150.0
    )


@pytest.fixture
def sample_schedule_result(sample_team, sample_team2, sample_equipment_list):
    """创建测试用排程结果"""
    schedule1 = DailySchedule(
        date=date(2026, 6, 6),
        team=sample_team,
        route=sample_equipment_list[:2],
        total_hours=4.0,
        total_distance=150.0
    )
    schedule2 = DailySchedule(
        date=date(2026, 6, 6),
        team=sample_team2,
        route=[sample_equipment_list[2]],
        total_hours=2.0,
        total_distance=80.0
    )
    return ScheduleResult(
        schedules=[schedule1, schedule2],
        solve_time=2.5,
        is_optimal=True,
        overdue_equipment=[sample_equipment_list[0]]
    )


class TestRichDisplayerInit:
    """RichDisplayer 初始化测试"""

    def test_default_init(self):
        """测试默认初始化"""
        displayer = RichDisplayer()
        assert displayer.console is not None

    def test_custom_console_init(self):
        """测试自定义Console初始化"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        assert displayer.console == console


class TestDisplayScheduleSummary:
    """排程汇总展示测试"""

    def test_display_schedule_with_results(self, sample_schedule_result):
        """测试展示有结果的排程"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_schedule_summary(sample_schedule_result)

        output = console.file.getvalue()
        assert "求解状态" in output
        assert "维保一班" in output
        assert "维保二班" in output

    def test_display_empty_schedule(self):
        """测试展示空排程"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)

        empty_result = ScheduleResult(
            schedules=[],
            solve_time=0.0,
            is_optimal=False,
            overdue_equipment=[]
        )
        displayer.display_schedule_summary(empty_result)

        output = console.file.getvalue()
        assert "未生成任何排程结果" in output


class TestDisplayRouteDetails:
    """路线详情展示测试"""

    def test_display_route_with_equipment(self, sample_schedule):
        """测试展示有设备的路线"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_route_details(sample_schedule)

        output = console.file.getvalue()
        assert "路线详情" in output
        assert "维保一班" in output
        assert "CT扫描仪" in output
        assert "X光机" in output

    def test_display_empty_route(self, sample_team):
        """测试展示空路线"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)

        empty_schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=[],
            total_hours=0.0,
            total_distance=0.0
        )
        displayer.display_route_details(empty_schedule)

        output = console.file.getvalue()
        assert "无巡检任务" in output


class TestDisplayTeamWorkload:
    """班组工时负载展示测试"""

    def test_display_workload_single_team(self, sample_schedule):
        """测试展示单个班组负载"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_team_workload([sample_schedule])

        output = console.file.getvalue()
        assert "班组工时负载" in output
        assert "维保一班" in output
        assert "50.0%" in output  # 4.0 / 8.0 = 50%

    def test_display_workload_multiple_teams(self, sample_team, sample_team2, sample_equipment_list):
        """测试展示多个班组负载"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)

        schedule1 = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list[:2],
            total_hours=4.0,
            total_distance=150.0
        )
        schedule2 = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team2,
            route=[sample_equipment_list[2]],
            total_hours=2.0,
            total_distance=80.0
        )

        displayer.display_team_workload([schedule1, schedule2])

        output = console.file.getvalue()
        assert "维保一班" in output
        assert "维保二班" in output

    def test_display_overload_workload(self, sample_team):
        """测试展示超负荷负载"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)

        overload_schedule = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=[],
            total_hours=10.0,  # 超过可用8.0
            total_distance=200.0
        )
        displayer.display_team_workload([overload_schedule])

        output = console.file.getvalue()
        assert "100.0%" in output or "125.0%" in output


class TestDisplayOverdueAlert:
    """到期预警展示测试"""

    def test_display_overdue_with_equipment(self, sample_equipment_list):
        """测试展示有到期设备"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_overdue_alert([sample_equipment_list[0]])

        output = console.file.getvalue()
        assert "到期未安排设备预警" in output
        assert "CT扫描仪" in output
        assert "EQ001" in output

    def test_display_empty_overdue(self):
        """测试展示空到期列表"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_overdue_alert([])

        # 空列表不输出任何内容
        output = console.file.getvalue()
        assert output == ""


class TestDisplayValidationWarnings:
    """数据验证警告展示测试"""

    def test_display_warnings(self):
        """测试展示警告列表"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)

        warnings = [
            "设备EQ001位置无坐标映射",
            "班组T001技能列表为空"
        ]
        displayer.display_validation_warnings(warnings)

        output = console.file.getvalue()
        assert "数据验证警告" in output
        assert "设备EQ001位置无坐标映射" in output

    def test_display_empty_warnings(self):
        """测试展示空警告列表"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_validation_warnings([])

        output = console.file.getvalue()
        assert output == ""


class TestDisplayConstraintConflicts:
    """约束冲突展示测试"""

    def test_display_conflicts(self):
        """测试展示冲突列表"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)

        conflicts = [
            "设备EQ001没有班组具备相应技能",
            "总需求工时超过可用工时"
        ]
        displayer.display_constraint_conflicts(conflicts)

        output = console.file.getvalue()
        assert "约束冲突" in output
        assert "没有班组具备相应技能" in output

    def test_display_empty_conflicts(self):
        """测试展示空冲突列表"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_constraint_conflicts([])

        output = console.file.getvalue()
        assert output == ""


class TestSolveProgress:
    """求解进度展示测试"""

    def test_solve_progress_without_best(self):
        """测试无最优解时的求解进度"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.solve_progress(100)

        output = console.file.getvalue()
        assert "求解进度" in output
        assert "100" in output

    def test_solve_progress_with_best(self):
        """测试有最优解时的求解进度"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.solve_progress(50, 1234.5)

        output = console.file.getvalue()
        assert "求解进度" in output
        assert "50" in output
        assert "1234.5" in output


class TestDisplayEquipmentList:
    """设备列表展示测试"""

    def test_display_equipment_list(self, sample_equipment_list):
        """测试展示设备列表"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_equipment_list(sample_equipment_list, "测试设备")

        output = console.file.getvalue()
        assert "测试设备" in output
        assert "CT扫描仪" in output
        assert "X光机" in output
        assert "生化分析仪" in output

    def test_display_empty_equipment_list(self):
        """测试展示空设备列表"""
        console = Console(file=StringIO())
        displayer = RichDisplayer(console=console)
        displayer.display_equipment_list([], "空列表")

        output = console.file.getvalue()
        assert "设备列表为空" in output


class TestPriorityConstants:
    """优先级常量测试"""

    def test_priority_labels(self):
        """测试优先级标签"""
        assert PRIORITY_LABELS[1] == "高"
        assert PRIORITY_LABELS[2] == "中"
        assert PRIORITY_LABELS[3] == "低"

    def test_priority_colors(self):
        """测试优先级颜色"""
        assert "[red]" in PRIORITY_COLORS[1]
        assert "[yellow]" in PRIORITY_COLORS[2]
        assert "[green]" in PRIORITY_COLORS[3]


class TestConvenienceFunctions:
    """便捷函数测试"""

    def test_display_schedule_rich(self, sample_schedule_result):
        """测试display_schedule_rich便捷函数"""
        # 不应抛出异常
        display_schedule_rich(sample_schedule_result)

    def test_display_route_rich(self, sample_schedule):
        """测试display_route_rich便捷函数"""
        # 不应抛出异常
        display_route_rich(sample_schedule)

    def test_display_team_workload_rich(self, sample_schedule):
        """测试display_team_workload_rich便捷函数"""
        # 不应抛出异常
        display_team_workload_rich([sample_schedule])

    def test_display_overdue_alert_rich(self, sample_equipment_list):
        """测试display_overdue_alert_rich便捷函数"""
        # 不应抛出异常
        display_overdue_alert_rich([sample_equipment_list[0]])

    def test_solve_progress_rich(self):
        """测试solve_progress_rich便捷函数"""
        # 不应抛出异常
        solve_progress_rich(1)
        solve_progress_rich(10, 500.0)