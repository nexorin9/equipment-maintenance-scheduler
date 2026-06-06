"""Excel导出模块单元测试"""

import pytest
import os
import tempfile
from datetime import date, datetime
from openpyxl import load_workbook

from src.models import Equipment, Team
from src.schedule_models import DailySchedule, ScheduleResult
from src.excel_exporter import export_to_excel


@pytest.fixture
def sample_team():
    """创建测试用班组"""
    return Team(
        team_id="T001",
        name="维保一班",
        skills=["影像设备", "检验设备"],
        available_hours=8.0,
        zone="A区"
    )


@pytest.fixture
def sample_team2():
    """创建第二个测试用班组"""
    return Team(
        team_id="T002",
        name="维保二班",
        skills=["检验设备"],
        available_hours=6.0,
        zone="B区"
    )


@pytest.fixture
def sample_equipment_list():
    """创建测试用设备列表"""
    return [
        Equipment(
            equipment_id="EQ001",
            name="CT扫描仪",
            eq_type="影像设备",
            floor="1",
            area="影像科",
            inspect_cycle_days=30,
            last_inspect_date=date(2026, 5, 1),
            priority=1,
            team_zone="A区"
        ),
        Equipment(
            equipment_id="EQ002",
            name="X光机",
            eq_type="影像设备",
            floor="1",
            area="影像科",
            inspect_cycle_days=60,
            last_inspect_date=date(2026, 4, 1),
            priority=2,
            team_zone="A区"
        ),
        Equipment(
            equipment_id="EQ003",
            name="生化分析仪",
            eq_type="检验设备",
            floor="2",
            area="检验科",
            inspect_cycle_days=90,
            last_inspect_date=date(2026, 3, 1),
            priority=3,
            team_zone="B区"
        ),
    ]


@pytest.fixture
def sample_schedule_result(sample_team, sample_equipment_list):
    """创建测试用排程结果"""
    schedule1 = DailySchedule(
        date=date(2026, 6, 6),
        team=sample_team,
        route=sample_equipment_list[:2],
        total_hours=4.0,
        total_distance=120.0
    )

    schedule2 = DailySchedule(
        date=date(2026, 6, 7),
        team=sample_team,
        route=[sample_equipment_list[2]],
        total_hours=2.0,
        total_distance=80.0
    )

    return ScheduleResult(
        schedules=[schedule1, schedule2],
        solve_time=2.5,
        is_optimal=True,
        overdue_equipment=[]
    )


@pytest.fixture
def temp_excel_path():
    """创建临时Excel文件路径"""
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        temp_path = f.name
    yield temp_path
    # 清理
    if os.path.exists(temp_path):
        os.remove(temp_path)


class TestExportToExcel:
    """Excel导出功能测试"""

    def test_export_creates_file(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试导出功能创建文件"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        assert os.path.exists(temp_excel_path), "Excel文件应被创建"

    def test_export_creates_four_sheets(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试导出包含4个Sheet"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        wb = load_workbook(temp_excel_path)
        assert len(wb.sheetnames) == 4, "应包含4个Sheet"
        assert "每日巡检计划" in wb.sheetnames
        assert "路线详情" in wb.sheetnames
        assert "设备汇总" in wb.sheetnames
        assert "待巡检设备" in wb.sheetnames

    def test_daily_schedule_sheet_headers(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试每日巡检计划Sheet表头"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        wb = load_workbook(temp_excel_path)
        ws = wb["每日巡检计划"]
        headers = [cell.value for cell in ws[1]]
        assert "日期" in headers
        assert "班组" in headers
        assert "设备编号" in headers
        assert "设备名称" in headers
        assert "位置" in headers
        assert "预计开始时间" in headers
        assert "巡检时长(小时)" in headers

    def test_daily_schedule_sheet_data(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试每日巡检计划Sheet数据"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        wb = load_workbook(temp_excel_path)
        ws = wb["每日巡检计划"]
        # 数据行应在表头之后
        assert ws.max_row > 1, "应有数据行"

    def test_route_detail_sheet_headers(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试路线详情Sheet表头"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        wb = load_workbook(temp_excel_path)
        ws = wb["路线详情"]
        headers = [cell.value for cell in ws[1]]
        assert "日期" in headers
        assert "班组" in headers
        assert "序号" in headers
        assert "设备编号" in headers
        assert "设备名称" in headers
        assert "位置" in headers
        assert "路线距离(m)" in headers
        assert "累计距离(m)" in headers

    def test_equipment_summary_sheet_headers(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试设备汇总Sheet表头"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        wb = load_workbook(temp_excel_path)
        ws = wb["设备汇总"]
        headers = [cell.value for cell in ws[1]]
        assert "设备编号" in headers
        assert "设备名称" in headers
        assert "设备类型" in headers
        assert "位置" in headers
        assert "巡检周期(天)" in headers
        assert "优先级" in headers
        assert "是否已安排" in headers

    def test_equipment_summary_has_all_equipment(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试设备汇总包含所有设备"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        wb = load_workbook(temp_excel_path)
        ws = wb["设备汇总"]
        equipment_ids = [row[0] for row in ws.iter_rows(min_row=2, values_only=True) if row[0]]
        assert "EQ001" in equipment_ids
        assert "EQ002" in equipment_ids
        assert "EQ003" in equipment_ids

    def test_overdue_equipment_sheet_headers(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试待巡检设备Sheet表头"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        wb = load_workbook(temp_excel_path)
        ws = wb["待巡检设备"]
        headers = [cell.value for cell in ws[1]]
        assert "设备编号" in headers
        assert "设备名称" in headers
        assert "设备类型" in headers
        assert "位置" in headers
        assert "上次巡检日期" in headers
        assert "巡检周期(天)" in headers
        assert "优先级" in headers
        assert "超期天数" in headers
        assert "备注" in headers

    def test_header_style_bold(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试表头字体加粗"""
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list)
        wb = load_workbook(temp_excel_path)
        ws = wb["每日巡检计划"]
        header_cell = ws.cell(row=1, column=1)
        assert header_cell.font.bold is True, "表头字体应加粗"


class TestExportWithDifferentData:
    """不同数据场景导出测试"""

    def test_export_empty_schedule_result(self, temp_excel_path):
        """测试空排程结果导出"""
        empty_result = ScheduleResult(schedules=[], solve_time=0.0, is_optimal=False)
        export_to_excel(empty_result, temp_excel_path, [])
        assert os.path.exists(temp_excel_path)

    def test_export_without_all_equipment(self, sample_schedule_result, temp_excel_path):
        """测试不提供设备列表时的导出"""
        export_to_excel(sample_schedule_result, temp_excel_path)
        assert os.path.exists(temp_excel_path)
        wb = load_workbook(temp_excel_path)
        # 设备汇总和待巡检设备Sheet应为空或只有表头
        ws_summary = wb["设备汇总"]
        assert ws_summary.max_row >= 1

    def test_export_multiple_days_multiple_teams(self, sample_team, sample_team2, sample_equipment_list, temp_excel_path):
        """测试多日多班组排程导出"""
        schedule1 = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team,
            route=sample_equipment_list[:2],
            total_hours=4.0,
            total_distance=120.0
        )
        schedule2 = DailySchedule(
            date=date(2026, 6, 6),
            team=sample_team2,
            route=[sample_equipment_list[2]],
            total_hours=2.0,
            total_distance=80.0
        )
        result = ScheduleResult(
            schedules=[schedule1, schedule2],
            solve_time=1.5,
            is_optimal=True
        )
        export_to_excel(result, temp_excel_path, sample_equipment_list)
        assert os.path.exists(temp_excel_path)

    def test_export_with_custom_start_time(self, sample_schedule_result, sample_equipment_list, temp_excel_path):
        """测试指定开始时间导出"""
        custom_start = datetime(2026, 6, 6, 8, 0)  # 早上8点
        export_to_excel(sample_schedule_result, temp_excel_path, sample_equipment_list, start_time=custom_start)
        assert os.path.exists(temp_excel_path)
        wb = load_workbook(temp_excel_path)
        ws = wb["每日巡检计划"]
        # 检查时间格式
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[5]:  # 预计开始时间列
                assert ":" in str(row[5]), "时间格式应包含冒号"