"""数据验证模块 - 在加载数据后、求解前，对数据进行完整性验证"""

from datetime import date, timedelta
from typing import List, Tuple

from src.models import Equipment, Team
from src.location_mapper import LocationMapper


def validate_equipment_data(
    equipment_list: List[Equipment],
    location_mapper: LocationMapper
) -> List[str]:
    """
    验证设备数据的完整性和一致性

    Args:
        equipment_list: 设备列表
        location_mapper: 位置映射器

    Returns:
        警告列表（返回空列表表示验证通过）
    """
    warnings: List[str] = []

    # 获取所有已映射的位置
    mapped_locations = set()
    for (floor, area), _ in location_mapper.layout.items():
        mapped_locations.add((floor, area))

    # 按区域分组的设备
    zone_equipment: dict = {}
    for eq in equipment_list:
        if eq.team_zone not in zone_equipment:
            zone_equipment[eq.team_zone] = []
        zone_equipment[eq.team_zone].append(eq)

    # 检查1：设备位置无对应坐标映射 → warning
    for eq in equipment_list:
        if not location_mapper.has_mapping(eq.floor, eq.area):
            warnings.append(
                f"设备 {eq.equipment_id}({eq.name}): 位置({eq.floor},{eq.area})无对应坐标映射，"
                f"将使用默认坐标计算"
            )

    # 检查2：有到期设备但无班组负责该区域 → warning
    today = date.today()
    for eq in equipment_list:
        days_since_inspect = (today - eq.last_inspect_date).days
        is_overdue = days_since_inspect >= eq.inspect_cycle_days

        if is_overdue:
            # 检查是否有班组负责该区域
            has_team_for_zone = eq.team_zone in zone_equipment
            if not has_team_for_zone:
                warnings.append(
                    f"设备 {eq.equipment_id}({eq.name}): 已到期({days_since_inspect}天)"
                    f"但无班组负责区域'{eq.team_zone}'"
                )

    # 检查3：班组技能列表为空 → warning（在validate_team_data中检查，这里仅做设备端检查）

    return warnings


def validate_team_data(
    teams: List[Team],
    equipment_list: List[Equipment]
) -> Tuple[List[str], List[str]]:
    """
    验证班组数据的完整性和一致性

    Args:
        teams: 班组列表
        equipment_list: 设备列表（用于检查技能覆盖）

    Returns:
        (errors, warnings) 元组
    """
    errors: List[str] = []
    warnings: List[str] = []

    # 已知的设备类型集合（从Equipment数据中提取）
    known_eq_types: set = set()
    for eq in equipment_list:
        known_eq_types.add(eq.eq_type)

    #已知区域集合
    known_zones: set = set()
    for eq in equipment_list:
        known_zones.add(eq.team_zone)

    for team in teams:
        # 检查：班组available_hours=0 → error
        if team.available_hours <= 0:
            errors.append(
                f"班组 {team.team_id}({team.name}): 可用工时为{team.available_hours}，必须大于0"
            )

        # 检查：班组技能列表为空 → warning
        if not team.skills:
            warnings.append(
                f"班组 {team.team_id}({team.name}): 技能列表为空，无法匹配任何设备类型"
            )

        # 检查：班组技能包含未知类型 → warning
        for skill in team.skills:
            if skill not in known_eq_types and len(known_eq_types) > 0:
                warnings.append(
                    f"班组 {team.team_id}({team.name}): 技能'{skill}'未在设备台账中出现，"
                    f"可能无法匹配任何设备"
                )

        # 检查：班组区域不在设备区域中 → warning
        if team.zone and team.zone not in known_zones and len(known_zones) > 0:
            warnings.append(
                f"班组 {team.team_id}({team.name}): 负责区域'{team.zone}'不在设备台账的任何区域中"
            )

    return errors, warnings


def get_overdue_equipment(equipment_list: List[Equipment]) -> List[Tuple[Equipment, int]]:
    """
    获取已到期的设备列表及超期天数

    Args:
        equipment_list: 设备列表

    Returns:
        [(设备, 超期天数)]列表
    """
    today = date.today()
    overdue: List[Tuple[Equipment, int]] = []

    for eq in equipment_list:
        days_since_inspect = (today - eq.last_inspect_date).days
        if days_since_inspect >= eq.inspect_cycle_days:
            overdue_days = days_since_inspect - eq.inspect_cycle_days
            overdue.append((eq, overdue_days))

    return sorted(overdue, key=lambda x: x[1], reverse=True)


def get_equipment_needing_inspection(
    equipment_list: List[Equipment],
    days_threshold: int = 7
) -> List[Tuple[Equipment, int]]:
    """
    获取即将到期（7天内）的设备列表

    Args:
        equipment_list: 设备列表
        days_threshold: 到期前多少天内算"即将到期"

    Returns:
        [(设备, 剩余天数)] 列表
    """
    today = date.today()
    needing: List[Tuple[Equipment, int]] = []

    for eq in equipment_list:
        days_since_inspect = (today - eq.last_inspect_date).days
        days_until_due = eq.inspect_cycle_days - days_since_inspect
        if 0 <= days_until_due <= days_threshold:
            needing.append((eq, days_until_due))

    return sorted(needing, key=lambda x: x[1])