"""设备位置坐标映射模块 - 将楼层/区域字符串映射为数值坐标"""

import csv
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# 楼层高度权重（米）
# 地上层每层+10m，地下每层-5m
FLOOR_HEIGHT_WEIGHT = 10  # 地上层每层高度
BASEMENT_HEIGHT_WEIGHT = -5  # 地下层每层高度

# 默认医院建筑坐标映射表
DEFAULT_BUILDING_LAYOUT = {
    # floor, area: (x_coord, y_coord)
    # 地上楼层
    ("5", "影像科"): (0, 50),
    ("5", "检验科"): (20, 50),
    ("5", "手术室"): (40, 50),
    ("4", "ICU"): (0, 40),
    ("4", "住院部"): (20, 40),
    ("3", "门诊"): (0, 30),
    ("3", "急诊"): (20, 30),
    ("2", "检验科"): (0, 20),
    ("1", "影像科"): (0, 10),
    ("1", "大厅"): (10, 10),
    # 地下楼层
    ("B1", "设备间"): (0, -5),
    ("B1", "停车场"): (20, -5),
}


class LocationMapper:
    """位置坐标映射器"""

    def __init__(self, custom_layout_path: Optional[str] = None):
        """
        初始化位置映射器

        Args:
            custom_layout_path: 自定义建筑布局CSV文件路径
        """
        self.layout: Dict[Tuple[str, str], Tuple[float, float]] = dict(DEFAULT_BUILDING_LAYOUT)

        if custom_layout_path and Path(custom_layout_path).exists():
            self._load_from_csv(custom_layout_path)

    def _load_from_csv(self, file_path: str) -> None:
        """从CSV文件加载自定义坐标映射"""
        path = Path(file_path)
        with open(path, newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                floor = row.get('floor', '').strip() or row.get('楼层', '').strip()
                area = row.get('area', '').strip() or row.get('区域', '').strip()
                x_str = row.get('x_coord', '').strip() or row.get('x', '').strip()
                y_str = row.get('y_coord', '').strip() or row.get('y', '').strip()

                if floor and area and x_str and y_str:
                    try:
                        x = float(x_str)
                        y = float(y_str)
                        self.layout[(floor, area)] = (x, y)
                    except ValueError:
                        pass

    def location_to_coords(self, floor: str, area: str) -> Tuple[float, float]:
        """
        将楼层和区域转换为坐标

        Args:
            floor: 楼层字符串（如 "1", "2", "B1"）
            area: 区域名称（如 "影像科", "大厅"）

        Returns:
            (x, y) 坐标元组
        """
        # 直接查找
        if (floor, area) in self.layout:
            x, y = self.layout[(floor, area)]
            return (float(x), float(y))

        # 尝试按楼层和区域前缀匹配
        for (f, a), coords in self.layout.items():
            if f == floor and area in a:
                x, y = coords
                return (float(x), float(y))

        # 使用默认楼层高度计算y坐标
        y = self._floor_to_height(floor)
        # x坐标基于区域名称哈希
        x = self._area_to_x(area)

        return (float(x), float(y))

    def _floor_to_height(self, floor: str) -> float:
        """将楼层转换为高度（米）"""
        floor = floor.upper().strip()

        if floor.startswith('B'):
            # 地下楼层
            try:
                level = int(floor[1:])
                return level * BASEMENT_HEIGHT_WEIGHT
            except ValueError:
                return BASEMENT_HEIGHT_WEIGHT  # 默认B1
        else:
            # 地上楼层
            try:
                level = int(floor)
                return level * FLOOR_HEIGHT_WEIGHT
            except ValueError:
                return FLOOR_HEIGHT_WEIGHT  # 默认1楼

    def _area_to_x(self, area: str) -> float:
        """将区域名称映射为x坐标（基于区域类型）"""
        # 区域x坐标映射
        area_x_map = {
            "影像科": 0,
            "检验科": 10,
            "手术室": 20,
            "ICU": 30,
            "门诊": 40,
            "急诊": 50,
            "住院部": 60,
            "大厅": 70,
            "设备间": 80,
            "停车场": 90,
        }

        for key, x in area_x_map.items():
            if key in area:
                return x

        # 默认区域位置
        return 35.0

    def has_mapping(self, floor: str, area: str) -> bool:
        """检查是否存在直接映射"""
        return (floor, area) in self.layout

    def get_all_locations(self) -> List[Tuple[str, str, Tuple[float, float]]]:
        """获取所有已映射的位置"""
        return [(f, a, coords) for (f, a), coords in self.layout.items()]


def location_to_coords(floor: str, area: str) -> Tuple[float, float]:
    """
    将楼层和区域转换为坐标（便捷函数）

    Args:
        floor: 楼层字符串（如 "1", "2", "B1"）
        area: 区域名称（如 "影像科", "大厅"）

    Returns:
        (x, y) 坐标元组
    """
    mapper = LocationMapper()
    return mapper.location_to_coords(floor, area)


def coords_distance(coord1: Tuple[float, float], coord2: Tuple[float, float]) -> float:
    """
    计算两个坐标之间的欧氏距离（米）

    Args:
        coord1: 第一个坐标 (x1, y1)
        coord2: 第二个坐标 (x2, y2)

    Returns:
        欧氏距离（米）
    """
    import math
    x1, y1 = coord1
    x2, y2 = coord2
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)