"""数据加载器单元测试"""

import csv
import tempfile
import os
from datetime import date
from pathlib import Path

import pytest

from src.data_loader import (
    load_equipment_from_csv,
    load_equipment_from_excel,
    load_teams_from_csv,
    load_teams_from_excel,
    _parse_date,
)


class TestDateParsing:
    """日期解析测试"""

    def test_parse_yyyy_mm_dd(self):
        assert _parse_date("2024-01-15") == date(2024, 1, 15)

    def test_parse_yyyy_slash_mm_dd(self):
        assert _parse_date("2024/06/20") == date(2024, 6, 20)

    def test_parse_yyyy_dot_mm_dd(self):
        assert _parse_date("2024.03.10") == date(2024, 3, 10)

    def test_parse_empty_raises(self):
        with pytest.raises(ValueError, match="不能为空"):
            _parse_date("")

    def test_parse_invalid_raises(self):
        with pytest.raises(ValueError, match="无法解析"):
            _parse_date("not-a-date")


class TestLoadEquipmentCSV:
    """设备CSV加载测试"""

    def _write_equipment_csv(self, content: str) -> str:
        fd, path = tempfile.mkstemp(suffix='.csv')
        with os.fdopen(fd, 'w', encoding='utf-8-sig') as f:
            f.write(content)
        return path

    def test_load_basic_equipment(self):
        csv_content = (
            "equipment_id,name,eq_type,floor,area,inspect_cycle_days,last_inspect_date,priority,team_zone\n"
            "E001,CT机,影像设备,3,影像科,90,2024-01-01,1,影像\n"
            "E002,心电图机,检验设备,2,检验科,60,2024-03-15,2,检验\n"
        )
        path = self._write_equipment_csv(csv_content)
        try:
            equipment = load_equipment_from_csv(path)
            assert len(equipment) == 2
            assert equipment[0].equipment_id == "E001"
            assert equipment[0].name == "CT机"
            assert equipment[0].inspect_cycle_days == 90
            assert equipment[0].priority == 1
            assert equipment[1].equipment_id == "E002"
        finally:
            os.unlink(path)

    def test_skip_empty_name(self):
        csv_content = (
            "equipment_id,name,eq_type,floor,area,inspect_cycle_days,last_inspect_date,priority,team_zone\n"
            "E001,CT机,影像设备,3,影像科,90,2024-01-01,1,影像\n"
            "E002,,检验设备,2,检验科,60,2024-03-15,2,检验\n"
        )
        path = self._write_equipment_csv(csv_content)
        try:
            equipment = load_equipment_from_csv(path)
            assert len(equipment) == 1
            assert equipment[0].equipment_id == "E001"
        finally:
            os.unlink(path)

    def test_default_inspect_cycle_90(self):
        csv_content = (
            "equipment_id,name,eq_type,floor,area,last_inspect_date,priority,team_zone\n"
            "E001,CT机,影像设备,3,影像科,2024-01-01,1,影像\n"
        )
        path = self._write_equipment_csv(csv_content)
        try:
            equipment = load_equipment_from_csv(path)
            assert len(equipment) == 1
            assert equipment[0].inspect_cycle_days == 90
        finally:
            os.unlink(path)

    def test_default_priority_3(self):
        csv_content = (
            "equipment_id,name,eq_type,floor,area,inspect_cycle_days,last_inspect_date,team_zone\n"
            "E001,CT机,影像设备,3,影像科,90,2024-01-01,影像\n"
        )
        path = self._write_equipment_csv(csv_content)
        try:
            equipment = load_equipment_from_csv(path)
            assert len(equipment) == 1
            assert equipment[0].priority == 3
        finally:
            os.unlink(path)

    def test_chinese_headers(self):
        csv_content = (
            "设备编号,设备名称,设备类型,楼层,区域,巡检周期天数,上次巡检日期,优先级,班组区域\n"
            "E003,MRI机,影像设备,4,影像科,180,2024-02-01,1,影像\n"
        )
        path = self._write_equipment_csv(csv_content)
        try:
            equipment = load_equipment_from_csv(path)
            assert len(equipment) == 1
            assert equipment[0].name == "MRI机"
        finally:
            os.unlink(path)

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError, match="不存在"):
            load_equipment_from_csv("/nonexistent/path/equipment.csv")


class TestLoadTeamsCSV:
    """班组CSV加载测试"""

    def _write_team_csv(self, content: str) -> str:
        fd, path = tempfile.mkstemp(suffix='.csv')
        with os.fdopen(fd, 'w', encoding='utf-8-sig') as f:
            f.write(content)
        return path

    def test_load_basic_teams(self):
        csv_content = (
            "team_id,name,skills,available_hours,zone\n"
            "T001,维保一班,影像设备;电气,8.0,影像\n"
            "T002,维保二班,检验设备,6.5,检验\n"
        )
        path = self._write_team_csv(csv_content)
        try:
            teams = load_teams_from_csv(path)
            assert len(teams) == 2
            assert teams[0].team_id == "T001"
            assert "影像设备" in teams[0].skills
            assert teams[0].available_hours == 8.0
        finally:
            os.unlink(path)

    def test_skills_as_comma_separated(self):
        csv_content = (
            "team_id,name,skills,available_hours,zone\n"
            "T001,综合班,\"影像设备,电气,暖通\",8.0,通用\n"
        )
        path = self._write_team_csv(csv_content)
        try:
            teams = load_teams_from_csv(path)
            assert len(teams) == 1
            assert "影像设备" in teams[0].skills
            assert "电气" in teams[0].skills
            assert "暖通" in teams[0].skills
        finally:
            os.unlink(path)

    def test_chinese_headers(self):
        csv_content = (
            "班组编号,班组名称,技能,可用工时,区域\n"
                       "T003,Specialist班,精密仪器,7.0,ICU\n"
        )
        path = self._write_team_csv(csv_content)
        try:
            teams = load_teams_from_csv(path)
            assert len(teams) == 1
            assert teams[0].name == "Specialist班"
        finally:
            os.unlink(path)

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError, match="不存在"):
            load_teams_from_csv("/nonexistent/path/teams.csv")


class TestLoadEquipmentExcel:
    """设备Excel加载测试"""

    def _write_equipment_xlsx(self, data: list) -> str:
        try:
            import openpyxl
        except ImportError:
            pytest.skip("openpyxl not installed")

        fd, path = tempfile.mkstemp(suffix='.xlsx')
        os.close(fd)
        os.unlink(path)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append([
            'equipment_id', 'name', 'eq_type', 'floor', 'area',
            'inspect_cycle_days', 'last_inspect_date', 'priority', 'team_zone'
        ])
        for row in data:
            ws.append(row)
        wb.save(path)
        return path

    def test_load_from_excel(self):
        data = [
            ["E001", "CT机", "影像设备", "3", "影像科", 90, "2024-01-01", 1, "影像"],
            ["E002", "心电图机", "检验设备", "2", "检验科", 60, "2024-03-15", 2, "检验"],
        ]
        path = self._write_equipment_xlsx(data)
        try:
            equipment = load_equipment_from_excel(path)
            assert len(equipment) == 2
            assert equipment[0].name == "CT机"
        finally:
            os.unlink(path)


class TestLoadTeamsExcel:
    """班组Excel加载测试"""

    def _write_team_xlsx(self, data: list) -> str:
        try:
            import openpyxl
        except ImportError:
            pytest.skip("openpyxl not installed")

        fd, path = tempfile.mkstemp(suffix='.xlsx')
        os.close(fd)
        os.unlink(path)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(['team_id', 'name', 'skills', 'available_hours', 'zone'])
        for row in data:
            ws.append(row)
        wb.save(path)
        return path

    def test_load_from_excel(self):
        data = [
            ["T001", "维保一班", "影像设备;电气", 8.0, "影像"],
            ["T002", "维保二班", "检验设备", 6.5, "检验"],
        ]
        path = self._write_team_xlsx(data)
        try:
            teams = load_teams_from_excel(path)
            assert len(teams) == 2
            assert teams[0].name == "维保一班"
        finally:
            os.unlink(path)