"""设备数据模型单元测试"""

import pytest
from datetime import date
from src.models import Equipment, Team


class TestEquipment:
    """Equipment 模型测试"""

    def test_valid_equipment_creation(self):
        """测试有效设备创建"""
        eq = Equipment(
            equipment_id="EQ001",
            name="CT扫描仪",
            eq_type="影像设备",
            floor="1",
            area="影像科",
            inspect_cycle_days=90,
            last_inspect_date=date(2026, 1, 1),
            priority=1,
            team_zone="A"
        )
        assert eq.equipment_id == "EQ001"
        assert eq.name == "CT扫描仪"
        assert eq.priority == 1

    def test_invalid_inspect_cycle_days(self):
        """测试巡检周期验证"""
        with pytest.raises(ValueError, match="巡检周期必须大于0"):
            Equipment(
                equipment_id="EQ002",
                name="测试设备",
                eq_type="影像设备",
                floor="1",
                area="影像科",
                inspect_cycle_days=0,
                last_inspect_date=date(2026, 1, 1),
                priority=1,
                team_zone="A"
            )

    def test_invalid_priority(self):
        """测试优先级验证"""
        with pytest.raises(ValueError, match="优先级必须在"):
            Equipment(
                equipment_id="EQ003",
                name="测试设备",
                eq_type="影像设备",
                floor="1",
                area="影像科",
                inspect_cycle_days=90,
                last_inspect_date=date(2026, 1, 1),
                priority=5,
                team_zone="A"
            )

    def test_equipment_repr(self):
        """测试设备字符串表示"""
        eq = Equipment(
            equipment_id="EQ001",
            name="CT扫描仪",
            eq_type="影像设备",
            floor="1",
            area="影像科",
            inspect_cycle_days=90,
            last_inspect_date=date(2026, 1, 1),
            priority=1,
            team_zone="A"
        )
        assert "EQ001" in repr(eq)
        assert "CT扫描仪" in repr(eq)


class TestTeam:
    """Team 模型测试"""

    def test_valid_team_creation(self):
        """测试有效班组创建"""
        team = Team(
            team_id="T001",
            name="维保一组",
            skills=["影像设备", "检验设备"],
            available_hours=8.0,
            zone="A"
        )
        assert team.team_id == "T001"
        assert team.name == "维保一组"
        assert team.available_hours == 8.0

    def test_invalid_available_hours(self):
        """测试可用工时验证"""
        with pytest.raises(ValueError, match="可用工时必须大于0"):
            Team(
                team_id="T002",
                name="测试班组",
                skills=["影像设备"],
                available_hours=0,
                zone="A"
            )

    def test_team_has_skill(self):
        """测试技能检查"""
        team = Team(
            team_id="T001",
            name="维保一组",
            skills=["影像设备", "检验设备"],
            available_hours=8.0,
            zone="A"
        )
        assert team.has_skill("影像设备") is True
        assert team.has_skill("手术设备") is False

    def test_team_can_handle_equipment(self):
        """测试设备类型匹配"""
        team = Team(
            team_id="T001",
            name="维保一组",
            skills=["影像设备", "检验设备"],
            available_hours=8.0,
            zone="A"
        )
        assert team.can_handle_equipment("影像设备") is True
        assert team.can_handle_equipment("手术设备") is False

    def test_team_repr(self):
        """测试班组字符串表示"""
        team = Team(
            team_id="T001",
            name="维保一组",
            skills=["影像设备"],
            available_hours=8.0,
            zone="A"
        )
        assert "T001" in repr(team)
        assert "维保一组" in repr(team)