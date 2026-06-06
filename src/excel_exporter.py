"""Excel排程表导出模块 - 将排程结果导出为Excel文件"""

from datetime import datetime, timedelta
from typing import List, Optional, Set
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from .schedule_models import ScheduleResult, DailySchedule, get_schedule_summary
from .models import Equipment


# 表头样式
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")

# 边框样式
THIN_BORDER = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)


def _style_header(ws, row: int, col_count: int):
    """为表头添加样式"""
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGNMENT
        cell.border = THIN_BORDER


def _auto_adjust_column_width(ws, min_width: int = 10, max_width: int = 50):
    """自动调整列宽"""
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    length = len(str(cell.value))
                    if length > max_length:
                        max_length = length
            except:
                pass
        adjusted_width = min(max(max_length + 2, min_width), max_width)
        ws.column_dimensions[column_letter].width = adjusted_width


def export_to_excel(schedule_result: ScheduleResult, output_path: str,
                   all_equipment: Optional[List[Equipment]] = None,
                   start_time: Optional[datetime] = None):
    """
    将排程结果导出为Excel文件

    Args:
        schedule_result: 排程结果
        output_path: 输出文件路径
        all_equipment: 所有设备列表（用于生成设备汇总和待巡检设备Sheet）
        start_time: 预计开始时间（默认当前时间）
    """
    if start_time is None:
        start_time = datetime.now()

    wb = Workbook()

    # Sheet1: 每日巡检计划
    _create_daily_schedule_sheet(wb, schedule_result, start_time)

    # Sheet2: 路线详情
    _create_route_detail_sheet(wb, schedule_result)

    # Sheet3: 设备汇总
    _create_equipment_summary_sheet(wb, schedule_result, all_equipment or [])

    # Sheet4: 待巡检设备
    _create_overdue_equipment_sheet(wb, schedule_result, all_equipment or [])

    wb.save(output_path)


def _create_daily_schedule_sheet(wb: Workbook, schedule_result: ScheduleResult, start_time: datetime):
    """创建每日巡检计划Sheet"""
    ws = wb.active
    ws.title = "每日巡检计划"

    # 表头
    headers = ["日期", "班组", "设备编号", "设备名称", "位置", "预计开始时间", "巡检时长(小时)"]
    ws.append(headers)
    _style_header(ws, 1, len(headers))

    # 数据行
    current_time = start_time
    for schedule in schedule_result.schedules:
        date_str = schedule.date.strftime("%Y-%m-%d") if isinstance(schedule.date, datetime) else str(schedule.date)

        for i, eq in enumerate(schedule.route):
            # 计算预计开始时间（考虑前序设备的巡检时长，假设每设备平均0.5小时）
            if i == 0:
                est_start = current_time
            else:
                est_start = current_time + timedelta(minutes=30 * i)

            location = f"{eq.floor}层-{eq.area}"
            # 估算巡检时长（根据设备优先级：优先级越高时间越长）
            inspect_hours = 0.5 + (3 - eq.priority) * 0.25 # 高优先级0.75h，中0.5h，低0.25h

            row = [
                date_str,
                schedule.team.name,
                eq.equipment_id,
                eq.name,
                location,
                est_start.strftime("%H:%M"),
                inspect_hours
            ]
            ws.append(row)

        # 当日结束后，时间累加
        daily_hours = sum(0.5 + (3 - eq.priority) * 0.25 for eq in schedule.route)
        current_time += timedelta(hours=daily_hours + 0.5)  # 加上0.5小时午餐/交通缓冲

    _auto_adjust_column_width(ws)


def _create_route_detail_sheet(wb: Workbook, schedule_result: ScheduleResult):
    """创建路线详情Sheet"""
    ws = wb.create_sheet("路线详情")

    # 表头
    headers = ["日期", "班组", "序号", "设备编号", "设备名称", "位置", "路线距离(m)", "累计距离(m)"]
    ws.append(headers)
    _style_header(ws, 1, len(headers))

    # 按班组+日期分组展示巡检顺序和路线距离
    for schedule in schedule_result.schedules:
        date_str = schedule.date.strftime("%Y-%m-%d") if isinstance(schedule.date, datetime) else str(schedule.date)

        cumulative_distance = 0.0
        for i, eq in enumerate(schedule.route):
            # 估算相邻设备间距离（这里简化处理，实际应从location_mapper获取）
            segment_distance = 50.0 if i == 0 else 50.0 # 默认每段50米
            cumulative_distance += segment_distance

            row = [
                date_str,
                schedule.team.name,
                i + 1,
                eq.equipment_id,
                eq.name,
                f"{eq.floor}层-{eq.area}",
                segment_distance,
                cumulative_distance
            ]
            ws.append(row)

        # 添加路线汇总行
        ws.append(["", "", "", "", "", f"本路线合计:", "", schedule.total_distance])
        # 设置合计行样式
        for col in range(1, 9):
            cell = ws.cell(row=ws.max_row, column=col)
            cell.font = Font(bold=True, color="4472C4")

    _auto_adjust_column_width(ws)


def _create_equipment_summary_sheet(wb: Workbook, schedule_result: ScheduleResult, all_equipment: List[Equipment]):
    """创建设备汇总Sheet"""
    ws = wb.create_sheet("设备汇总")

    # 表头
    headers = ["设备编号", "设备名称", "设备类型", "位置", "巡检周期(天)", "优先级", "是否已安排"]
    ws.append(headers)
    _style_header(ws, 1, len(headers))

    # 收集已排程的设备ID
    scheduled_ids: Set[str] = set()
    for schedule in schedule_result.schedules:
        for eq in schedule.route:
            scheduled_ids.add(eq.equipment_id)

    # 统计所有设备
    priority_map = {1: "高", 2: "中", 3: "低"}
    for eq in all_equipment:
        is_scheduled = "是" if eq.equipment_id in scheduled_ids else "否"
        row = [
            eq.equipment_id,
            eq.name,
            eq.eq_type,
            f"{eq.floor}层-{eq.area}",
            eq.inspect_cycle_days,
            priority_map.get(eq.priority, "未知"),
            is_scheduled
        ]
        ws.append(row)

        # 高优先级设备标红
        if eq.priority == 1:
            for col in range(1, 8):
                cell = ws.cell(row=ws.max_row, column=col)
                cell.fill = PatternFill(start_color="FFE6E6", end_color="FFE6E6", fill_type="solid")

    _auto_adjust_column_width(ws)


def _create_overdue_equipment_sheet(wb: Workbook, schedule_result: ScheduleResult, all_equipment: List[Equipment]):
    """创建待巡检设备Sheet"""
    ws = wb.create_sheet("待巡检设备")

    # 表头
    headers = ["设备编号", "设备名称", "设备类型", "位置", "上次巡检日期", "巡检周期(天)", "优先级", "超期天数", "备注"]
    ws.append(headers)
    _style_header(ws, 1, len(headers))

    # 收集已排程的设备ID
    scheduled_ids: Set[str] = set()
    for schedule in schedule_result.schedules:
        for eq in schedule.route:
            scheduled_ids.add(eq.equipment_id)

    # 找出到期未安排的设备
    today = datetime.now().date()
    priority_map = {1: "高", 2: "中", 3: "低"}

    overdue_count = 0
    for eq in all_equipment:
        if eq.equipment_id in scheduled_ids:
            continue

        # 计算超期天数
        days_since_inspect = (today - eq.last_inspect_date).days if isinstance(eq.last_inspect_date, datetime) else 0
        overdue_days = days_since_inspect - eq.inspect_cycle_days

        # 只列出超期或即将到期的设备
        if overdue_days >= 0 or (eq.inspect_cycle_days - days_since_inspect) <= 7:  # 7天内到期也算
            remark = "已超期" if overdue_days > 0 else "即将到期"
            row = [
                eq.equipment_id,
                eq.name,
                eq.eq_type,
                f"{eq.floor}层-{eq.area}",
                eq.last_inspect_date.strftime("%Y-%m-%d") if isinstance(eq.last_inspect_date, datetime) else str(eq.last_inspect_date),
                eq.inspect_cycle_days,
                priority_map.get(eq.priority, "未知"),
                max(0, overdue_days),
                remark
            ]
            ws.append(row)
            overdue_count += 1

            # 超期设备标红，即将到期标黄
            if overdue_days > 0:
                fill_color = "FFE6E6"  # 红色背景
            else:
                fill_color = "FFF3CC"  # 黄色背景
            for col in range(1, 10):
                cell = ws.cell(row=ws.max_row, column=col)
                cell.fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")

    # 如果没有待巡检设备，添加提示行
    if overdue_count == 0:
        ws.append(["", "", "", "", "", "", "", "", "暂无待巡检设备"])

    _auto_adjust_column_width(ws)