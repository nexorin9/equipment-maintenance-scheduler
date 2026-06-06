"""数据加载模块 - 从Excel/CSV读取设备和班组数据"""

import csv
from datetime import date, datetime
from typing import List, Optional
from pathlib import Path

from .models import Equipment, Team


# Excel日期序列号起点（1899-12-30）
EXCEL_DATE_EPOCH = date(1899, 12, 30)


def _parse_date(value: str) -> date:
    """解析日期，支持多种格式"""
    if not value:
        raise ValueError("日期值不能为空")

    value = str(value).strip()

    # 尝试 YYYY-MM-DD 格式
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    # 尝试 Excel 日期序列号
    try:
        serial = int(float(value))
        if 1 <= serial <= 50000:  # 合理范围
            return EXCEL_DATE_EPOCH.replace(year=EXCEL_DATE_EPOCH.year + (serial // 365))
    except (ValueError, OverflowError):
        pass

    raise ValueError(f"无法解析日期: {value}")


def load_equipment_from_csv(file_path: str) -> List[Equipment]:
    """从CSV文件加载设备台账"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"设备台账文件不存在: {file_path}")

    equipment_list: List[Equipment] = []
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):  # start=2 因为第1行是表头
            try:
                # 检查必填字段：设备名称为空则跳过
                name = row.get('name', '').strip() or row.get('设备名称', '').strip()
                if not name:
                    continue  # 跳过空名称设备

                equipment_id = row.get('equipment_id', '').strip() or row.get('设备编号', '').strip()
                if not equipment_id:
                    equipment_id = f"E{row_num:04d}"

                eq_type = row.get('eq_type', '').strip() or row.get('设备类型', '').strip() or '通用'
                floor = row.get('floor', '').strip() or row.get('楼层', '').strip() or '1'
                area = row.get('area', '').strip() or row.get('区域', '').strip() or '公共'
                team_zone = row.get('team_zone', '').strip() or row.get('班组区域', '').strip() or '通用'

                # 巡检周期：缺失则默认90天
                cycle_str = row.get('inspect_cycle_days', '').strip() or row.get('巡检周期天数', '').strip()
                inspect_cycle_days = int(cycle_str) if cycle_str else 90

                # 上次巡检日期
                last_date_str = row.get('last_inspect_date', '').strip() or row.get('上次巡检日期', '').strip()
                if last_date_str:
                    last_inspect_date = _parse_date(last_date_str)
                else:
                    last_inspect_date = date.today()

                # 优先级：缺失则默认3（低）
                priority_str = row.get('priority', '').strip() or row.get('优先级', '').strip()
                priority = int(priority_str) if priority_str else 3

                equipment = Equipment(
                    equipment_id=equipment_id,
                    name=name,
                    eq_type=eq_type,
                    floor=floor,
                    area=area,
                    inspect_cycle_days=inspect_cycle_days,
                    last_inspect_date=last_inspect_date,
                    priority=priority,
                    team_zone=team_zone
                )
                equipment_list.append(equipment)

            except Exception as e:
                raise ValueError(f"第{row_num}行设备数据解析失败: {e}") from e

    return equipment_list


def load_equipment_from_excel(file_path: str) -> List[Equipment]:
    """从Excel文件加载设备台账"""
    try:
        import openpyxl
    except ImportError:
        raise ImportError("请安装 openpyxl: pip install openpyxl")

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"设备台账文件不存在: {file_path}")

    workbook = openpyxl.load_workbook(path)
    sheet = workbook.active

    # 读取表头
    headers = [cell.value for cell in sheet[1]]
    header_map = {str(h).strip(): idx for idx, h in enumerate(headers)}

    equipment_list: List[Equipment] = []
    for row_num, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        try:
            def get_val(key: str, default=''):
                idx = header_map.get(key, -1)
                return str(row[idx]).strip() if idx >= 0 and row[idx] is not None else default

            name = get_val('name') or get_val('设备名称')
            if not name:
                continue

            equipment_id = get_val('equipment_id') or get_val('设备编号') or f"E{row_num:04d}"
            eq_type = get_val('eq_type') or get_val('设备类型') or '通用'
            floor = get_val('floor') or get_val('楼层') or '1'
            area = get_val('area') or get_val('区域') or '公共'
            team_zone = get_val('team_zone') or get_val('班组区域') or '通用'

            cycle_str = get_val('inspect_cycle_days') or get_val('巡检周期天数')
            inspect_cycle_days = int(cycle_str) if cycle_str else 90

            last_date_str = get_val('last_inspect_date') or get_val('上次巡检日期')
            if last_date_str:
                last_inspect_date = _parse_date(last_date_str)
            else:
                last_inspect_date = date.today()

            priority_str = get_val('priority') or get_val('优先级')
            priority = int(priority_str) if priority_str else 3

            equipment = Equipment(
                equipment_id=equipment_id,
                name=name,
                eq_type=eq_type,
                floor=floor,
                area=area,
                inspect_cycle_days=inspect_cycle_days,
                last_inspect_date=last_inspect_date,
                priority=priority,
                team_zone=team_zone
            )
            equipment_list.append(equipment)

        except Exception as e:
            raise ValueError(f"第{row_num}行设备数据解析失败: {e}") from e

    workbook.close()
    return equipment_list


def load_teams_from_csv(file_path: str) -> List[Team]:
    """从CSV文件加载班组数据"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"班组数据文件不存在: {file_path}")

    teams: List[Team] = []
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):
            try:
                team_id = row.get('team_id', '').strip() or row.get('班组编号', '').strip()
                if not team_id:
                    team_id = f"T{row_num:04d}"

                name = row.get('name', '').strip() or row.get('班组名称', '').strip() or team_id

                skills_str = row.get('skills', '').strip() or row.get('技能', '').strip()
                skills = [s.strip() for s in skills_str.replace(';', ',').split(',') if s.strip()] if skills_str else []

                available_hours_str = row.get('available_hours', '').strip() or row.get('可用工时', '').strip()
                available_hours = float(available_hours_str) if available_hours_str else 8.0

                zone = row.get('zone', '').strip() or row.get('区域', '').strip() or '通用'

                team = Team(
                    team_id=team_id,
                    name=name,
                    skills=skills,
                    available_hours=available_hours,
                    zone=zone
                )
                teams.append(team)

            except Exception as e:
                raise ValueError(f"第{row_num}行班组数据解析失败: {e}") from e

    return teams


def load_teams_from_excel(file_path: str) -> List[Team]:
    """从Excel文件加载班组数据"""
    try:
        import openpyxl
    except ImportError:
        raise ImportError("请安装 openpyxl: pip install openpyxl")

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"班组数据文件不存在: {file_path}")

    workbook = openpyxl.load_workbook(path)
    sheet = workbook.active

    headers = [cell.value for cell in sheet[1]]
    header_map = {str(h).strip(): idx for idx, h in enumerate(headers)}

    teams: List[Team] = []
    for row_num, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        try:
            def get_val(key: str, default=''):
                idx = header_map.get(key, -1)
                return str(row[idx]).strip() if idx >= 0 and row[idx] is not None else default

            team_id = get_val('team_id') or get_val('班组编号') or f"T{row_num:04d}"
            name = get_val('name') or get_val('班组名称') or team_id

            skills_str = get_val('skills') or get_val('技能')
            skills = [s.strip() for s in skills_str.split(',') if s.strip()] if skills_str else []

            available_hours_str = get_val('available_hours') or get_val('可用工时')
            available_hours = float(available_hours_str) if available_hours_str else 8.0

            zone = get_val('zone') or get_val('区域') or '通用'

            team = Team(
                team_id=team_id,
                name=name,
                skills=skills,
                available_hours=available_hours,
                zone=zone
            )
            teams.append(team)

        except Exception as e:
            raise ValueError(f"第{row_num}行班组数据解析失败: {e}") from e

    workbook.close()
    return teams