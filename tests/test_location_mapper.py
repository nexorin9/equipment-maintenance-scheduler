"""设备位置坐标映射模块单元测试"""

import pytest
from src.location_mapper import (
    LocationMapper,
    location_to_coords,
    coords_distance,
    FLOOR_HEIGHT_WEIGHT,
    BASEMENT_HEIGHT_WEIGHT,
)


class TestLocationMapper:
    """LocationMapper 测试"""

    def test_default_mapping_exists(self):
        """测试默认映射是否存在"""
        mapper = LocationMapper()
        # 验证关键位置有映射
        coords = mapper.location_to_coords("1", "影像科")
        assert coords is not None
        assert len(coords) == 2

    def test_floor_to_height_ground(self):
        """测试地上楼层高度计算"""
        mapper = LocationMapper()
        assert mapper._floor_to_height("1") == FLOOR_HEIGHT_WEIGHT
        assert mapper._floor_to_height("3") == 3 * FLOOR_HEIGHT_WEIGHT
        assert mapper._floor_to_height("5") == 5 * FLOOR_HEIGHT_WEIGHT

    def test_floor_to_height_basement(self):
        """测试地下楼层高度计算"""
        mapper = LocationMapper()
        assert mapper._floor_to_height("B1") == BASEMENT_HEIGHT_WEIGHT
        assert mapper._floor_to_height("B2") == 2 * BASEMENT_HEIGHT_WEIGHT

    def test_location_to_coords_exact_match(self):
        """测试精确匹配楼层和区域"""
        mapper = LocationMapper()
        x, y = mapper.location_to_coords("1", "影像科")
        assert x == 0
        assert y == 10

    def test_location_to_coords_floor_only(self):
        """测试只有楼层匹配的情况"""
        mapper = LocationMapper()
        # 应该使用楼层高度计算y坐标
        x, y = mapper.location_to_coords("2", "新区域")
        assert isinstance(x, float)
        assert isinstance(y, float)

    def test_has_mapping(self):
        """测试映射检查"""
        mapper = LocationMapper()
        assert mapper.has_mapping("1", "影像科") is True
        assert mapper.has_mapping("1", "不存在的区域") is False

    def test_get_all_locations(self):
        """测试获取所有已映射位置"""
        mapper = LocationMapper()
        locations = mapper.get_all_locations()
        assert len(locations) > 0
        # 验证返回格式
        for floor, area, coords in locations:
            assert isinstance(floor, str)
            assert isinstance(area, str)
            assert len(coords) == 2

    def test_custom_layout_loading(self):
        """测试从CSV加载自定义布局"""
        import tempfile
        import os

        # 创建临时CSV文件
        csv_content = """floor,area,x_coord,y_coord
1,测试区域,100,200
2,测试区域2,300,400
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            mapper = LocationMapper(custom_layout_path=temp_path)
            x, y = mapper.location_to_coords("1", "测试区域")
            assert x == 100
            assert y == 200
        finally:
            os.unlink(temp_path)


class TestCoordsDistance:
    """坐标距离计算测试"""

    def test_same_point_distance(self):
        """测试同一点距离为0"""
        dist = coords_distance((0, 0), (0, 0))
        assert dist == 0.0

    def test_horizontal_distance(self):
        """测试水平距离"""
        dist = coords_distance((0, 0), (10, 0))
        assert dist == 10.0

    def test_vertical_distance(self):
        """测试垂直距离"""
        dist = coords_distance((0, 0), (0, 10))
        assert dist == 10.0

    def test_diagonal_distance(self):
        """测试对角线距离"""
        dist = coords_distance((0, 0), (3, 4))
        assert dist == 5.0

    def test_negative_coordinates(self):
        """测试负坐标"""
        dist = coords_distance((-10, -20), (-5, -15))
        assert dist > 0


class TestConvenienceFunction:
    """便捷函数测试"""

    def test_location_to_coords_function(self):
        """测试便捷函数"""
        x, y = location_to_coords("1", "影像科")
        assert isinstance(x, float)
        assert isinstance(y, float)

    def test_coords_distance_function(self):
        """测试距离便捷函数"""
        dist = coords_distance((0, 0), (3, 4))
        assert dist == 5.0