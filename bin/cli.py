#!/usr/bin/env python3
"""设备维保巡检排程引擎 - CLI入口"""

import sys
import argparse
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.data_loader import (
    load_equipment_from_csv,
    load_equipment_from_excel,
    load_teams_from_csv,
    load_teams_from_excel,
)
from src.location_mapper import LocationMapper
from src.validator import validate_equipment_data, validate_team_data
from src.constraint_solver import EquipmentScheduler
from src.rich_displayer import RichDisplayer
from src.config import load_config
from src.logger import (
    setup_logger,
    get_logger,
    log_cli_start,
    log_cli_exit,
    log_data_loading_start,
    log_data_loading_complete,
    log_data_loading_error,
    log_solver_start,
    log_solver_complete,
    log_solver_timeout,
    log_solver_infeasible,
    log_export_start,
    log_export_complete,
    EquipmentDataError,
    ConstraintInfeasibleError,
    SolveTimeoutError,
)
from rich.prompt import Confirm, Prompt, FloatPrompt
from src.excel_exporter import export_to_excel
from src.schedule_models import ScheduleResult


__version__ = "1.0.0"


class EquipmentSchedulerError(Exception):
    """CLI专用异常基类"""
    pass


class DataLoadError(EquipmentSchedulerError):
    """数据加载错误"""
    pass


class ValidationError(EquipmentSchedulerError):
    """数据验证错误"""
    pass


class SolveError(EquipmentSchedulerError):
    """求解错误"""
    pass


def parse_args(args=None):
    """解析命令行参数

    Args:
        args: 命令行参数列表，默认为None（使用sys.argv）

    Returns:
        解析后的参数对象
    """
    # 加载配置
    config = load_config()

    parser = argparse.ArgumentParser(
        prog="equipment-scheduler",
        description="设备维保巡检排程引擎 - 读取设备台账，按班组技能/可用工时/巡检周期/设备位置约束自动生成最优巡检路线",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
示例用法:
  python bin/cli.py --equipment-file data/sample_equipment.csv --team-file data/sample_team.csv
  python bin/cli.py -e data/equipment.xlsx -t data/teams.xlsx -o output.xlsx --solve-timeout 600
  python bin/cli.py --equipment-file data/equipment.csv --team-file data/teams.csv --no-preview

配置说明:
  默认配置可通过 .env 文件修改（参考 .env.example）
  环境变量: SOLVE_TIMEOUT, DEFAULT_PRIORITY_THRESHOLD, DEFAULT_ZONE_STRATEGY
        """
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}"
    )

    parser.add_argument(
        "--equipment-file", "-e",
        required=True,
        help="设备台账文件路径（CSV或Excel）",
        metavar="FILE"
    )

    parser.add_argument(
        "--team-file", "-t",
        required=True,
        help="班组数据文件路径（CSV或Excel）",
        metavar="FILE"
    )

    parser.add_argument(
        "--output", "-o",
        default="schedule_output.xlsx",
        help="输出Excel文件路径（默认: schedule_output.xlsx）",
        metavar="FILE"
    )

    parser.add_argument(
        "--building-layout", "-b",
        default="data/building_layout.csv",
        help="建筑坐标映射文件路径（默认: data/building_layout.csv）",
        metavar="FILE"
    )

    parser.add_argument(
        "--solve-timeout",
        type=int,
        default=config.solve_timeout,
        help=f"求解超时时间，单位秒（默认: {config.solve_timeout}，可通过 .env 或环境变量修改）",
        metavar="SECONDS"
    )

    preview_group = parser.add_mutually_exclusive_group()
    preview_group.add_argument(
        "--preview",
        action="store_true",
        default=True,
        help="显示Rich预览（默认开启）"
    )
    preview_group.add_argument(
        "--no-preview",
        action="store_false",
        dest="preview",
        help="禁用Rich预览"
    )

    return parser.parse_args(args)


def validate_args(args) -> None:
    """验证命令行参数

    Args:
        args: 参数对象

    Raises:
        EquipmentSchedulerError: 参数验证失败时
    """
    errors = []

    # 检查设备文件是否存在
    equipment_path = Path(args.equipment_file)
    if not equipment_path.exists():
        errors.append(f"设备台账文件不存在: {args.equipment_file}")

    # 检查班组文件是否存在
    team_path = Path(args.team_file)
    if not team_path.exists():
        errors.append(f"班组数据文件不存在: {args.team_file}")

    # 检查建筑布局文件（如果指定了非默认路径）
    if args.building_layout and args.building_layout != "data/building_layout.csv":
        layout_path = Path(args.building_layout)
        if not layout_path.exists():
            errors.append(f"建筑坐标映射文件不存在: {args.building_layout}")

    # 检查超时时间
    if args.solve_timeout <= 0:
        errors.append(f"求解超时时间必须大于0: {args.solve_timeout}")

    if errors:
        raise EquipmentSchedulerError("\n".join(errors))


def load_data(args):
    """加载设备台账和班组数据

    Args:
        args: 参数对象

    Returns:
        (equipment_list, teams)

    Raises:
        DataLoadError:加载失败时
    """
    try:
        # 加载设备台账
        equipment_file = Path(args.equipment_file)
        log_data_loading_start(args.equipment_file, "设备台账")
        if equipment_file.suffix.lower() in [".xlsx", ".xls"]:
            equipment_list = load_equipment_from_excel(args.equipment_file)
        else:
            equipment_list = load_equipment_from_csv(args.equipment_file)
        log_data_loading_complete("设备台账", len(equipment_list))

        #加载班组数据
        team_file = Path(args.team_file)
        log_data_loading_start(args.team_file, "班组")
        if team_file.suffix.lower() in [".xlsx", ".xls"]:
            teams = load_teams_from_excel(args.team_file)
        else:
            teams = load_teams_from_csv(args.team_file)
        log_data_loading_complete("班组", len(teams))

        return equipment_list, teams

    except FileNotFoundError as e:
        log_data_loading_error("设备/班组", str(e))
        raise DataLoadError(f"文件未找到: {e}")
    except ValueError as e:
        log_data_loading_error("设备/班组", str(e))
        raise DataLoadError(f"数据格式错误: {e}")
    except Exception as e:
        log_data_loading_error("设备/班组", str(e))
        raise DataLoadError(f"加载数据时发生未知错误: {e}")


def run_scheduler(args, relaxations: Optional[Dict[str, Any]] = None) -> ScheduleResult:
    """运行排程求解器

    Args:
        args: 参数对象
        relaxations: 约束放宽参数（可选），包含：
            - relax_priority: bool，是否放宽高优先级设备必须安排约束
            - extend_hours: float，每个班组额外增加的可用工时（小时）
            - ignore_zone: bool，是否忽略班组区域限制

    Returns:
        ScheduleResult: 排程结果

    Raises:
        SolveError: 求解失败时
    """
    # 加载数据
    equipment_list, teams = load_data(args)

    # 初始化位置映射器
    location_mapper = LocationMapper(args.building_layout if Path(args.building_layout).exists() else None)

    # 数据验证
    console = RichDisplayer().console
    eq_warnings = validate_equipment_data(equipment_list, location_mapper)
    team_errors, team_warnings = validate_team_data(teams, equipment_list)

    # 显示验证警告
    displayer = RichDisplayer()

    if eq_warnings:
        displayer.display_validation_warnings(eq_warnings)

    if team_warnings:
        displayer.display_validation_warnings(team_warnings)

    if team_errors:
        displayer.display_constraint_conflicts(team_errors)
        raise SolveError("班组数据存在错误，请修正后重试")

    # 创建求解器
    try:
        scheduler = EquipmentScheduler(
            equipment_list, teams, location_mapper,
            relaxations=relaxations or {}
        )
        scheduler.add_hard_constraints()
        scheduler.set_optimization_objectives()

        # 执行求解
        log_solver_start(args.solve_timeout)
        result = scheduler.solve(timeout_seconds=args.solve_timeout)

        # 记录求解结果
        if result.is_optimal:
            log_solver_complete(result.solve_time, True, len(result.schedules))
        elif result.schedules:
            log_solver_complete(result.solve_time, False, len(result.schedules))
        else:
            # 检查是否有冲突约束
            conflicts = scheduler.get_conflicting_constraints()
            if conflicts:
                log_solver_infeasible(conflicts)
                raise SolveError("约束无解，请检查约束配置")
            else:
                log_solver_timeout(args.solve_timeout)

        return result

    except SolveTimeoutError as e:
        raise SolveError(f"求解超时: {e}")
    except ConstraintInfeasibleError as e:
        raise SolveError(f"约束无解: {e}")
    except Exception as e:
        raise SolveError(f"求解过程出错: {e}")


def confirm_or_adjust(
    schedule_result: ScheduleResult,
    args,
    max_attempts: int = 3
) -> Tuple[bool, Dict[str, Any]]:
    """班长确认交互流程：展示排程预览→班长确认→可调整约束重新求解

    Args:
        schedule_result: 当前排程结果
        args: 参数对象
        max_attempts: 最大调整循环次数

    Returns:
        (confirmed: bool, adjusted_params: dict)
        - confirmed=True 表示班长最终确认
        - adjusted_params 包含最终使用的放宽参数
    """
    displayer = RichDisplayer()
    console = displayer.console
    current_relaxations: Dict[str, Any] = {}
    attempt = 0

    while attempt < max_attempts:
        attempt += 1

        # 显示当前排程结果预览
        console.print()
        console.print(f"[bold cyan]===== 第 {attempt} 轮排程结果 =====[/bold cyan]")
        displayer.display_schedule_summary(schedule_result)

        # 显示路线详情
        for schedule in schedule_result.schedules:
            displayer.display_route_details(schedule)

        # 显示到期未安排设备
        if schedule_result.overdue_equipment:
            displayer.display_overdue_alert(schedule_result.overdue_equipment)

        if attempt == 1:
            # 第一轮：询问班长是否满意
            console.print()
            confirmed = Confirm.ask(
                "[bold yellow]班长，以上排程方案是否满意？[/bold yellow]",
                default=True
            )
        else:
            # 后续轮次：询问是否接受当前方案
            console.print()
            confirmed = Confirm.ask(
                f"[bold yellow]班长，第 {attempt} 轮方案是否接受？（还有 {max_attempts - attempt} 次调整机会）[/bold yellow]",
                default=True
            )

        if confirmed:
            return True, current_relaxations

        # 班长不满意，询问要调整什么参数
        console.print()
        console.print("[bold cyan]请选择要调整的约束（可多选）：[/bold cyan]")
        console.print("  [1] 放宽高优先级约束（高优先级设备不强制安排）")
        console.print("  [2] 增加班组可用工时")
        console.print("  [3] 忽略班组区域限制")
        console.print("  [4] 重新生成（不调整参数）")

        choice = Prompt.ask(
            "请输入选项编号（多选用逗号分隔，如 1,2）",
            default="4"
        ).strip()

        # 解析选择
        selected = [c.strip() for c in choice.split(",") if c.strip()]

        # 重新求解前先收集新的放宽参数
        new_relaxations: Dict[str, Any] = current_relaxations.copy()

        if "4" in selected:
            # 仅重新生成，不改变参数
            pass
        else:
            if "1" in selected:
                new_relaxations['relax_priority'] = True
            if "2" in selected:
                extend_val = FloatPrompt.ask(
                    "[cyan]请输入每个班组额外增加的工时（小时）[/cyan]",
                    default=4.0
                )
                new_relaxations['extend_hours'] = new_relaxations.get('extend_hours', 0.0) + extend_val
            if "3" in selected:
                new_relaxations['ignore_zone'] = True

            current_relaxations = new_relaxations

        # 重新求解
        console.print()
        console.print("[dim]正在重新求解...[/dim]")

        try:
            schedule_result = run_scheduler(args, relaxations=current_relaxations)
        except SolveError as e:
            console.print(f"[yellow]重新求解失败: {e}[/yellow]")
            # 继续循环，保留当前参数让用户重新选择

    # 达到最大调整次数，直接返回当前结果
    console.print()
    console.print("[yellow]已达到最大调整次数，使用当前方案继续。[/yellow]")
    return True, current_relaxations


def main(args=None):
    """主函数

    Args:
        args: 命令行参数列表，默认为None（使用sys.argv）

    Returns:
        int: 退出码（0成功，1失败）
    """
    # 初始化日志系统
    setup_logger()

    try:
        log_cli_start()

        # 解析参数
        parsed_args = parse_args(args)

        # 验证参数
        validate_args(parsed_args)

        # 显示banner
        console = RichDisplayer().console
        console.print("\n[bold cyan]设备维保巡检排程引擎[/bold cyan] v" + __version__)
        console.print("[dim]正在加载数据...[/dim]\n")

        # 首次求解（无放宽约束）
        result = run_scheduler(parsed_args, relaxations=None)

        # 班长确认交互流程（preview 模式下启用）
        if parsed_args.preview:
            confirmed, final_relaxations = confirm_or_adjust(result, parsed_args)
            if final_relaxations:
                console.print(f"\n[dim]最终放宽参数: {final_relaxations}[/dim]")

        # 导出Excel
        output_path = Path(parsed_args.output)
        log_export_start(str(output_path))
        export_to_excel(result, str(output_path))
        log_export_complete(str(output_path))
        console.print(f"\n[green]✓[/green] 排程结果已导出至: {output_path.resolve()}")

        log_cli_exit(0)
        return 0

    except EquipmentSchedulerError as e:
        console = RichDisplayer().console
        console.print(f"\n[bold red]错误:[/bold red] {e}")
        get_logger().error(f"CLI执行错误: {e}")
        log_cli_exit(1)
        return 1

    except KeyboardInterrupt:
        console = RichDisplayer().console
        console.print("\n[yellow]操作已取消[/yellow]")
        get_logger().warning("用户取消操作")
        log_cli_exit(130)
        return 130

    except Exception as e:
        console = RichDisplayer().console
        console.print(f"\n[bold red]未预期的错误:[/bold red] {e}")
        get_logger().exception(f"未预期的错误: {e}")
        log_cli_exit(1)
        return 1


if __name__ == "__main__":
    sys.exit(main())