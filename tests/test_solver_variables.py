"""约束求解器变量测试"""

import pytest
from datetime import date
from src.models import Equipment, Team
from src.location_mapper import LocationMapper
from src.constraint_solver import EquipmentScheduler


@pytest.fixture
def sample_equipment():
    """样例设备数据"""
    return [
        Equipment(
            equipment_id="EQ001",
            name="CT扫描仪",
            eq_type="影像设备",
            floor="5",
            area="影像科",
            inspect_cycle_days=30,
            last_inspect_date=date(2026, 5, 1),
            priority=1,
            team_zone="A"
        ),
        Equipment(
            equipment_id="EQ002",
            name="生化分析仪",
            eq_type="检验设备",
            floor="2",
            area="检验科",
            inspect_cycle_days=60,
            last_inspect_date=date(2026, 4, 15),
            priority=2,
            team_zone="B"
        ),
        Equipment(
            equipment_id="EQ003",
            name="呼吸机",
            eq_type="ICU设备",
            floor="4",
            area="ICU",
            inspect_cycle_days=90,
            last_inspect_date=date(2026, 3, 1),
            priority=1,
            team_zone="A"
        ),
    ]


@pytest.fixture
def sample_teams():
    """样例班组数据"""
    return [
        Team(
            team_id="T001",
            name="影像班",
            skills=["影像设备", "CT", "MRI"],
            available_hours=8.0,
            zone="A"
        ),
        Team(
            team_id="T002",
            name="检验班",
            skills=["检验设备", "生化分析仪"],
            available_hours=6.0,
            zone="B"
        ),
    ]


@pytest.fixture
def scheduler(sample_equipment, sample_teams):
    """单一调度器实例（避免多次创建CP模型导致内存问题）"""
    location_mapper = LocationMapper()
    return EquipmentScheduler(sample_equipment, sample_teams, location_mapper)


class TestEquipmentSchedulerInit:
    """测试EquipmentScheduler初始化"""

    def test_scheduler_creation(self, scheduler):
        """测试调度器创建"""
        assert scheduler is not None
        assert scheduler.num_equipment == 3
        assert scheduler.num_teams == 2

    def test_device_to_node_mapping(self, scheduler):
        """测试设备节点映射"""
        assert scheduler.device_to_node["EQ001"] == 0
        assert scheduler.device_to_node["EQ002"] == 1
        assert scheduler.device_to_node["EQ003"] == 2

        assert scheduler.node_to_device[0] == "EQ001"
        assert scheduler.node_to_device[1] == "EQ002"
        assert scheduler.node_to_device[2] == "EQ003"

    def test_team_mapping(self, scheduler):
        """测试班组索引映射"""
        assert scheduler.team_id_to_index["T001"] == 0
        assert scheduler.team_id_to_index["T002"] == 1


class TestRouteVariables:
    """测试路线变量"""

    def test_route_vars_created(self, scheduler):
        """测试路线弧变量是否创建"""
        # 验证路线变量存在（不应该有自环变量）
        assert ("EQ001", "EQ002") in scheduler.route_vars
        assert ("EQ001", "EQ003") in scheduler.route_vars
        assert ("EQ002", "EQ001") in scheduler.route_vars
        assert ("EQ002", "EQ003") in scheduler.route_vars
        assert ("EQ003", "EQ001") in scheduler.route_vars
        assert ("EQ003", "EQ002") in scheduler.route_vars

    def test_visit_vars_created(self, scheduler):
        """测试访问标记变量是否创建"""
        assert "EQ001" in scheduler.visit_vars
        assert "EQ002" in scheduler.visit_vars
        assert "EQ003" in scheduler.visit_vars

    def test_assign_vars_created(self, scheduler):
        """测试班组分配变量是否创建"""
        assert "EQ001" in scheduler.assign_vars
        assert "EQ002" in scheduler.assign_vars
        assert "EQ003" in scheduler.assign_vars

        # 验证变量类型正确
        assign_var = scheduler.assign_vars["EQ001"]
        assert assign_var is not None


class TestDistanceMatrix:
    """测试距离矩阵计算"""

    def test_equipment_coords(self, scheduler):
        """测试设备坐标计算"""
        assert "EQ001" in scheduler.equipment_coords
        assert "EQ002" in scheduler.equipment_coords
        assert "EQ003" in scheduler.equipment_coords

    def test_distance_calculation(self, scheduler):
        """测试距离计算"""
        # 测试距离对称性
        dist_12 = scheduler.get_distance("EQ001", "EQ002")
        dist_21 = scheduler.get_distance("EQ002", "EQ001")
        assert dist_12 == dist_21
        assert dist_12 >= 0

        # 测试不同设备对之间的距离
        dist_13 = scheduler.get_distance("EQ001", "EQ003")
        assert dist_13 >= 0


class TestHelperMethods:
    """测试辅助方法"""

    def test_get_equipment_by_node(self, scheduler):
        """测试根据节点获取设备"""
        eq = scheduler.get_equipment_by_node(0)
        assert eq.equipment_id == "EQ001"

        eq = scheduler.get_equipment_by_node(1)
        assert eq.equipment_id == "EQ002"

    def test_get_equipment_by_id(self, scheduler):
        """测试根据ID获取设备"""
        eq = scheduler.get_equipment_by_id("EQ001")
        assert eq.name == "CT扫描仪"

    def test_get_team_by_index(self, scheduler):
        """测试根据索引获取班组"""
        team = scheduler.get_team_by_index(0)
        assert team.name == "影像班"

        team = scheduler.get_team_by_index(1)
        assert team.name == "检验班"

    def test_get_inspect_hours(self, scheduler, sample_equipment):
        """测试获取巡检耗时"""
        hours = scheduler.get_inspect_hours(sample_equipment[0])
        assert hours > 0


class TestConstraintMethods:
    """测试约束相关方法"""

    def test_get_conflicting_constraints(self, scheduler):
        """测试冲突约束列表"""
        conflicts = scheduler.get_conflicting_constraints()
        assert len(conflicts) > 0
        # 冲突消息应包含具体设备或约束信息
        assert any("设备" in c or "班组" in c or "工时" in c for c in conflicts)

    def test_get_constraint_violations(self, scheduler):
        """测试约束违规列表"""
        violations = scheduler.get_constraint_violations()
        assert isinstance(violations, list)