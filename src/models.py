"""数据模型模块 - 设备和班组数据类定义"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional


@dataclass
class Equipment:
    """设备数据模型"""
    equipment_id: str
    name: str
    eq_type: str
    floor: str
    area: str
    inspect_cycle_days: int
    last_inspect_date: date
    priority: int  # 1=高, 2=中, 3=低
    team_zone: str

    def __post_init__(self):
        """字段验证"""
        if self.inspect_cycle_days <= 0:
            raise ValueError(f"设备 {self.equipment_id}: 巡检周期必须大于0，当前值: {self.inspect_cycle_days}")

        if self.priority not in [1, 2, 3]:
            raise ValueError(f"设备 {self.equipment_id}: 优先级必须在[1,2,3]范围内，当前值: {self.priority}")

        if self.last_inspect_date is None:
            raise ValueError(f"设备 {self.equipment_id}: 上次巡检日期不能为空")

    def __repr__(self) -> str:
        return (f"Equipment(id={self.equipment_id}, name={self.name}, "
                f"type={self.eq_type}, priority={self.priority})")


@dataclass
class Team:
    """班组数据模型"""
    team_id: str
    name: str
    skills: List[str]
    available_hours: float
    zone: str

    def __post_init__(self):
        """字段验证"""
        if self.available_hours <= 0:
            raise ValueError(f"班组 {self.team_id}: 可用工时必须大于0，当前值: {self.available_hours}")

    def __repr__(self) -> str:
        return f"Team(id={self.team_id}, name={self.name}, zone={self.zone})"

    def has_skill(self, skill: str) -> bool:
        """检查班组是否具备指定技能"""
        return skill in self.skills

    def can_handle_equipment(self, eq_type: str) -> bool:
        """检查班组技能是否匹配设备类型"""
        return self.has_skill(eq_type)