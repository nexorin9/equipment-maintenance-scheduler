"""排程结果数据模型 - 承载约束求解器的输出"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Dict, Optional
from .models import Equipment, Team


@dataclass
class DailySchedule:
    """单日排程数据模型"""
    date: date
    team: Team
    route: List[Equipment] = field(default_factory=list)
    total_hours: float = 0.0
    total_distance: float = 0.0

    def __post_init__(self):
        """字段验证"""
        if self.total_hours < 0:
            raise ValueError(f"总工时不能为负数: {self.total_hours}")
        if self.total_distance < 0:
            raise ValueError(f"总距离不能为负数: {self.total_distance}")

    def __repr__(self) -> str:
        return (f"DailySchedule(date={self.date}, team={self.team.name}, "
                f"equipment_count={len(self.route)}, hours={self.total_hours:.2f}, "
                f"distance={self.total_distance:.2f}m)")

    def get_equipment_ids(self) -> List[str]:
        """获取路线上所有设备ID列表"""
        return [eq.equipment_id for eq in self.route]


@dataclass
class ScheduleResult:
    """排程结果数据模型"""
    schedules: List[DailySchedule] = field(default_factory=list)
    solve_time: float = 0.0
    is_optimal: bool = False
    overdue_equipment: List[Equipment] = field(default_factory=list)

    def __post_init__(self):
        """字段验证"""
        if self.solve_time < 0:
            raise ValueError(f"求解时间不能为负数: {self.solve_time}")

    def __repr__(self) -> str:
        schedule_count = len(self.schedules)
        overdue_count = len(self.overdue_equipment)
        opt_str = "OPTIMAL" if self.is_optimal else "FEASIBLE"
        return (f"ScheduleResult(schedules={schedule_count}, solve_time={self.solve_time:.2f}s, "
                f"status={opt_str}, overdue={overdue_count})")

    def get_all_scheduled_equipment(self) -> List[Equipment]:
        """获取所有已排程的设备列表"""
        all_equipment = []
        for schedule in self.schedules:
            all_equipment.extend(schedule.route)
        return all_equipment


def get_schedule_summary(schedules: List[DailySchedule]) -> Dict:
    """
    生成排程汇总统计信息

    Args:
        schedules: 排程结果列表

    Returns:
        包含统计信息的字典
    """
    if not schedules:
        return {
            "total_days": 0,
            "total_equipment": 0,
            "total_hours": 0.0,
            "total_distance": 0.0,
            "team_workloads": {},
            "average_distance_per_day": 0.0
        }

    total_equipment = sum(len(s.route) for s in schedules)
    total_hours = sum(s.total_hours for s in schedules)
    total_distance = sum(s.total_distance for s in schedules)

    # 统计各班组工作量
    team_workloads: Dict[str, Dict] = {}
    for schedule in schedules:
        team_name = schedule.team.name
        if team_name not in team_workloads:
            team_workloads[team_name] = {
                "days": 0,
                "equipment_count": 0,
                "total_hours": 0.0,
                "total_distance": 0.0
            }
        team_workloads[team_name]["days"] += 1
        team_workloads[team_name]["equipment_count"] += len(schedule.route)
        team_workloads[team_name]["total_hours"] += schedule.total_hours
        team_workloads[team_name]["total_distance"] += schedule.total_distance

    return {
        "total_days": len(schedules),
        "total_equipment": total_equipment,
        "total_hours": round(total_hours, 2),
        "total_distance": round(total_distance, 2),
        "team_workloads": team_workloads,
        "average_distance_per_day": round(total_distance / len(schedules), 2) if schedules else 0.0
    }


def get_overdue_equipment(schedules: List[DailySchedule]) -> List[Equipment]:
    """
    获取到期但未安排的设备列表

    Args:
        schedules: 排程结果列表

    Returns:
        到期未安排的设备列表
    """
    # 收集所有已排程的设备ID
    scheduled_ids = set()
    for schedule in schedules:
        for eq in schedule.route:
            scheduled_ids.add(eq.equipment_id)

    # 从排程结果中获取所有设备
    all_equipment = []
    for schedule in schedules:
        all_equipment.extend(schedule.route)

    # 返回未排程的设备（实际应通过外部传入，这里返回空列表作为占位）
    # 真正的overdue设备需要在约束求解器中标记
    return []