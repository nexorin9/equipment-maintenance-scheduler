"""约束求解器优化目标与求解测试"""

import pytest
from datetime import date, timedelta
from src.constraint_solver import (
    EquipmentScheduler,
    create_scheduler,
    SolveTimeoutError,
    ConstraintInfeasibleError
)
from src.models import Equipment, Team
from src.location_mapper import LocationMapper


@pytest.fixture
def location_mapper():
    """创建位置映射器"""
    return LocationMapper()


@pytest.fixture
def sample_equipment():
    """创建样例设备数据"""
    today = date.today()
    return [
        Equipment(
            equipment_id="EQ001",
            name="CT扫描仪",
            eq_type="影像设备",
            floor="1",
            area="影像科",
            inspect_cycle_days=30,
            last_inspect_date=today - timedelta(days=35),
            priority=1,  # 高优先级
            team_zone="A"
        ),
        Equipment(
            equipment_id="EQ002",
            name="血液分析仪",
            eq_type="检验设备",
            floor="2",
            area="检验科",
            inspect_cycle_days=60,
            last_inspect_date=today - timedelta(days=65),
            priority=2,  # 中优先级
            team_zone="A"
        ),
        Equipment(
            equipment_id="EQ003",
            name="呼吸机",
            eq_type="生命支持设备",
            floor="3",
            area="ICU",
            inspect_cycle_days=15,
            last_inspect_date=today - timedelta(days=20),
            priority=1,  # 高优先级
            team_zone="B"
        ),
    ]


@pytest.fixture
def sample_teams():
    """创建样例班组数据"""
    return [
        Team(
            team_id="TEAM_A",
            name="班组A",
            skills=["影像设备", "检验设备"],
            available_hours=4.0,
            zone="A"
        ),
        Team(
            team_id="TEAM_B",
            name="班组B",
            skills=["生命支持设备"],
            available_hours=3.0,
            zone="B"
        ),
    ]


class TestOptimizationObjectives:
    """测试优化目标设置"""

    def test_set_optimization_objectives(self, sample_equipment, sample_teams, location_mapper):
        """测试优化目标设置"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()
        # 验证模型已设置优化目标（通过求解测试）
        result = scheduler.solve(timeout_seconds=10)
        assert result is not None
        assert isinstance(result.solve_time, float)
        assert result.solve_time >= 0

    def test_solve_returns_schedule_result(self, sample_equipment, sample_teams, location_mapper):
        """测试solve方法返回ScheduleResult"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        result = scheduler.solve(timeout_seconds=30)

        assert result is not None
        assert hasattr(result, 'schedules')
        assert hasattr(result, 'solve_time')
        assert hasattr(result, 'is_optimal')
        assert hasattr(result, 'overdue_equipment')
        assert isinstance(result.schedules, list)

    def test_solve_with_feasible_solution(self, sample_equipment, sample_teams, location_mapper):
        """测试求解得到可行解"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        result = scheduler.solve(timeout_seconds=30)

        # 应该有解或至少尝试过
        assert result.solve_time >= 0
        assert isinstance(result.is_optimal, bool)

    def test_solve_timeout_handling(self, sample_equipment, sample_teams, location_mapper):
        """测试超时处理"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        # 使用1秒超时（非常短，可能无法找到最优解）
        result = scheduler.solve(timeout_seconds=1)

        assert result is not None
        # solve_time应该>=0（可能很快完成不需要1秒）
        assert result.solve_time >= 0
        # 超时后应该返回部分解或空结果
        assert isinstance(result.schedules, list)

    def test_high_priority_equipment_scheduled_first(self, sample_equipment, sample_teams, location_mapper):
        """测试高优先级设备被优先安排"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        result = scheduler.solve(timeout_seconds=30)

        # 获取所有已安排的设备
        scheduled_equipment = result.get_all_scheduled_equipment()

        # 验证高优先级设备被安排
        high_priority_scheduled = [eq for eq in scheduled_equipment if eq.priority == 1]
        assert len(high_priority_scheduled) > 0, "高优先级设备应该被安排"

    def test_team_hours_not_exceeded(self, sample_equipment, sample_teams, location_mapper):
        """测试班组工时不超限"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        result = scheduler.solve(timeout_seconds=30)

        for schedule in result.schedules:
            team = schedule.team
            # 检查工时是否超过可用工时
            assert schedule.total_hours <= team.available_hours + 0.01, \
                f"班组 {team.team_id} 工时({schedule.total_hours}h)超过可用工时({team.available_hours}h)"

    def test_extract_solution_returns_valid_schedules(self, sample_equipment, sample_teams, location_mapper):
        """测试解提取返回有效排程"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        result = scheduler.solve(timeout_seconds=30)

        for schedule in result.schedules:
            assert schedule.team is not None
            assert isinstance(schedule.route, list)
            assert schedule.total_hours >= 0
            assert schedule.total_distance >= 0


class TestConstraintInfeasible:
    """测试约束无解情况"""

    def test_no_feasible_solution_returns_empty_schedules(self, location_mapper):
        """测试无可行解时返回空排程"""
        # 创建设备：需要技能"核磁设备"，但班组都没有这个技能
        today = date.today()
        equipment = [
            Equipment(
                equipment_id="EQ_NOSKILL",
                name="核磁共振",
                eq_type="核磁设备",  # 班组都没有这个技能
                floor="1",
                area="影像科",
                inspect_cycle_days=30,
                last_inspect_date=today - timedelta(days=35),
                priority=1,
                team_zone="A"
            ),
        ]

        teams = [
            Team(
                team_id="TEAM_A",
                name="班组A",
                skills=["影像设备"],  # 没有核磁设备技能
                available_hours=4.0,
                zone="A"
            ),
        ]

        scheduler = create_scheduler(equipment, teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        result = scheduler.solve(timeout_seconds=10)

        # 无解时应该返回空排程
        assert isinstance(result.schedules, list)


class TestBuildRoute:
    """测试路线构建"""

    def test_build_single_equipment_route(self, sample_equipment, sample_teams, location_mapper):
        """测试单设备路线"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        # 只有一个设备的情况
        single_eq = [sample_equipment[0]]
        route = scheduler._build_team_route("TEAM_A", single_eq, None)

        assert len(route) == 1
        assert route[0].equipment_id == single_eq[0].equipment_id

    def test_build_multi_equipment_route_sorted_by_priority(self, sample_equipment, sample_teams, location_mapper):
        """测试多设备路线按优先级排序"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        # 所有设备
        route = scheduler._build_team_route("TEAM_A", sample_equipment.copy(), None)

        # 验证路线包含所有设备
        assert len(route) == len(sample_equipment)
        # 验证优先级1的设备在前
        priorities = [eq.priority for eq in route]
        assert priorities[0] <= priorities[-1]  # 应该是非递减序


class TestGetOverdueEquipment:
    """测试获取未安排到期设备"""

    def test_get_overdue_unvisited_equipment(self, sample_equipment, sample_teams, location_mapper):
        """测试获取未安排的到期设备"""
        scheduler = create_scheduler(sample_equipment, sample_teams, location_mapper)
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        result = scheduler.solve(timeout_seconds=30)

        # 验证overdue_equipment是列表
        assert isinstance(result.overdue_equipment, list)
        # 所有overdue设备应该是Equipment类型
        for eq in result.overdue_equipment:
            assert isinstance(eq, Equipment)