"""性能测试基准数据生成器 - 生成大规模设备数据集用于性能测试"""

import csv
import random
import uuid
from datetime import date, timedelta
from pathlib import Path
from typing import List, Dict, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from src.models import Equipment


# 设备类型和对应技能
EQUIPMENT_TYPES = {
    "CT设备": ["T01", "T03"],  # 可由影像班组或综合班组处理
    "MRI设备": ["T01", "T03"],
    "X光设备": ["T01", "T03"],
    "检验设备": ["T03"],
    "监护设备": ["T02", "T03"],
    "输液设备": ["T02", "T03"],
    "呼吸设备": ["T02", "T03"],
    "手术设备": ["T03"],
    "麻醉设备": ["T03"],
    "自助设备": ["T03"],
    "特种设备": ["T03"],
}

# 楼层和区域配置
FLOOR_AREAS = {
    "5": ["影像科", "检验科", "手术室"],
    "4": ["ICU", "住院部"],
    "3": ["门诊", "急诊"],
    "2": ["检验科"],
    "1": ["影像科", "大厅"],
    "B1": ["设备间", "停车场"],
}

# 区域到班组的映射
ZONE_MAP = {
    "影像科": "A",
    "检验科": "C",
    "手术室": "C",
    "ICU": "B",
    "住院部": "B",
    "门诊": "C",
    "急诊": "C",
    "大厅": "C",
    "设备间": "C",
    "停车场": "C",
}

# 区域到可用设备类型的映射（根据班组技能）
# Zone A: Team T01 (CT/MRI/X光设备)
# Zone B: Team T02 (监护/输液/呼吸设备)
# Zone C: Team T03 (检验/自助/特种/手术/麻醉设备)
ZONE_TO_EQUIPMENT_TYPES = {
    "A": ["CT设备", "MRI设备", "X光设备"],
    "B": ["监护设备", "输液设备", "呼吸设备"],
    "C": ["检验设备", "自助设备", "特种设备", "手术设备", "麻醉设备"],
}

# 优先级分布（1=高, 2=中, 3=低）
PRIORITY_WEIGHTS = [0.15, 0.35, 0.50]  # 15%高优先级, 35%中优先级, 50%低优先级


def generate_equipment_id() -> str:
    """生成唯一设备ID"""
    return f"EQ{uuid.uuid4().hex[:6].upper()}"


def generate_device_name(eq_type: str, index: int) -> str:
    """生成设备名称"""
    return f"{eq_type}-{index}号"


def weighted_priority() -> int:
    """根据权重生成优先级"""
    r = random.random()
    if r < PRIORITY_WEIGHTS[0]:
        return 1
    elif r < PRIORITY_WEIGHTS[0] + PRIORITY_WEIGHTS[1]:
        return 2
    else:
        return 3


def generate_equipment_list(num_devices: int) -> List["Equipment"]:
    """生成指定数量的设备数据

    Args:
        num_devices: 设备数量

    Returns:
        List of Equipment objects
    """
    # 延迟导入避免循环依赖
    from src.models import Equipment

    equipment_list = []

    # 获取所有区域（用于均匀分布）
    all_zones = list(ZONE_TO_EQUIPMENT_TYPES.keys())

    # 获取每种设备类型的计数器（用于命名）
    eq_types = list(EQUIPMENT_TYPES.keys())
    type_counts = {eq_type: 0 for eq_type in eq_types}

    for i in range(num_devices):
        # 选择区域（均匀分布到各区域）
        if i < len(all_zones):
            zone = all_zones[i % len(all_zones)]
        else:
            zone = random.choice(all_zones)

        # 选择该区域对应的设备类型
        available_eq_types = ZONE_TO_EQUIPMENT_TYPES[zone]
        eq_type = random.choice(available_eq_types)

        type_counts[eq_type] += 1

        # 选择该区域对应的楼层和区域
        # 找出所有属于该zone的区域
        valid_areas = [area for area, z in ZONE_MAP.items() if z == zone]
        floor_area_pairs = []
        for floor, areas in FLOOR_AREAS.items():
            for area in areas:
                if area in valid_areas:
                    floor_area_pairs.append((floor, area))

        floor, area = random.choice(floor_area_pairs)

        # 生成巡检周期（30/60/90/180天）
        inspect_cycle_days = random.choice([30, 60, 90, 180])

        # 生成上次巡检日期（确保有足够的到期设备）
        days_ago = random.randint(0, inspect_cycle_days + 30)
        last_inspect_date = date.today() - timedelta(days=days_ago)

        # 生成优先级
        priority = weighted_priority()

        equipment = Equipment(
            equipment_id=generate_equipment_id(),
            name=generate_device_name(eq_type, type_counts[eq_type]),
            eq_type=eq_type,
            floor=floor,
            area=area,
            inspect_cycle_days=inspect_cycle_days,
            last_inspect_date=last_inspect_date,
            priority=priority,
            team_zone=zone,
        )
        equipment_list.append(equipment)

    return equipment_list


def save_equipment_to_csv(equipment_list, output_path: str) -> None:
    """保存设备数据到CSV文件

    Args:
        equipment_list: 设备数据列表（可以是Dict或Equipment对象）
        output_path: 输出文件路径
    """
    fieldnames = [
        "equipment_id", "name", "eq_type", "floor", "area",
        "inspect_cycle_days", "last_inspect_date", "priority", "team_zone"
    ]

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for eq in equipment_list:
            if isinstance(eq, dict):
                writer.writerow(eq)
            else:
                # Equipment object
                writer.writerow({
                    "equipment_id": eq.equipment_id,
                    "name": eq.name,
                    "eq_type": eq.eq_type,
                    "floor": eq.floor,
                    "area": eq.area,
                    "inspect_cycle_days": eq.inspect_cycle_days,
                    "last_inspect_date": eq.last_inspect_date.strftime("%Y-%m-%d"),
                    "priority": eq.priority,
                    "team_zone": eq.team_zone,
                })


def generate_large_dataset(
    num_devices: int = 100,
    output_dir: str = "data"
) -> Tuple[str, List["Equipment"]]:
    """生成大规模设备数据集

    Args:
        num_devices: 设备数量
        output_dir: 输出目录

    Returns:
        (output_path, equipment_list): 文件路径和设备数据列表
    """
    equipment_list = generate_equipment_list(num_devices)

    # 确保输出目录存在
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # 生成文件名
    filename = f"benchmark_equipment_{num_devices}.csv"
    output_path = Path(output_dir) / filename

    # 保存文件
    save_equipment_to_csv(equipment_list, str(output_path))

    return str(output_path), equipment_list


if __name__ == "__main__":
    # 测试生成100台设备
    path, data = generate_large_dataset(100, "data")
    print(f"Generated {len(data)} equipment records to {path}")
    print(f"Sample: {data[0]}")