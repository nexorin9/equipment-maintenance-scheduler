"""Rich CLI路线预览展示模块 - 使用rich库实现美观的CLI输出"""

from typing import List, Optional
from datetime import date
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
from rich.panel import Panel
from rich.text import Text
from rich.tree import Tree
from .schedule_models import DailySchedule, ScheduleResult
from .models import Equipment


# 巡检耗时估算（小时）
DEFAULT_INSPECT_HOURS = 0.5

# 优先级颜色映射
PRIORITY_COLORS = {
    1: "[red]",    # 高优先级 - 红色
    2: "[yellow]", # 中优先级 - 黄色
    3: "[green]",  # 低优先级 - 绿色
}

# 优先级标签
PRIORITY_LABELS = {
    1: "高",
    2: "中",
    3: "低",
}


class RichDisplayer:
    """Rich CLI展示器"""

    def __init__(self, console: Optional[Console] = None):
        """初始化展示器

        Args:
            console: Rich Console实例，默认创建新实例
        """
        self.console = console or Console()

    def display_schedule_summary(self, schedule_result: ScheduleResult) -> None:
        """展示排程结果汇总

        Args:
            schedule_result: 排程结果
        """
        schedules = schedule_result.schedules

        if not schedules:
            self.console.print("[yellow]未生成任何排程结果[/yellow]")
            return

        # 打印汇总信息头部
        self.console.print()
        status_text = "[green]最优解[/green]" if schedule_result.is_optimal else "[yellow]可行解[/yellow]"
        solve_time_text = f"{schedule_result.solve_time:.2f}秒"
        self.console.print(f"求解状态: {status_text} | 求解时间: {solve_time_text}")

        # 显示每日排程汇总表
        self._display_daily_summary_table(schedules)

        # 显示班组工作量
        self.display_team_workload(schedules)

        # 显示到期未安排设备
        if schedule_result.overdue_equipment:
            self.display_overdue_alert(schedule_result.overdue_equipment)

    def _display_daily_summary_table(self, schedules: List[DailySchedule]) -> None:
        """展示每日排程汇总表

        Args:
            schedules: 排程结果列表
        """
        table = Table(title="[bold cyan]每日巡检计划汇总[/bold cyan]")
        table.add_column("日期", justify="center", style="cyan")
        table.add_column("班组", justify="left", style="magenta")
        table.add_column("设备数", justify="right", style="green")
        table.add_column("总工时(h)", justify="right", style="yellow")
        table.add_column("总距离(m)", justify="right")
        table.add_column("状态", justify="center")

        for schedule in schedules:
            # 计算可用工时剩余
            available_hours = schedule.team.available_hours
            used_hours = schedule.total_hours
            remaining = available_hours - used_hours

            # 计算状态
            if remaining < 0:
                status = "[red]超负荷[/red]"
            elif remaining < available_hours * 0.2:
                status = "[yellow]接近满负荷[/yellow]"
            else:
                status = "[green]正常[/green]"

            date_str = schedule.date.strftime("%Y-%m-%d") if isinstance(schedule.date, date) else str(schedule.date)

            table.add_row(
                date_str,
                schedule.team.name,
                str(len(schedule.route)),
                f"{schedule.total_hours:.2f}",
                f"{schedule.total_distance:.1f}",
                status
            )

        self.console.print(table)

    def display_route_details(self, schedule: DailySchedule) -> None:
        """展示单日路线详情

        Args:
            schedule: 单日排程
        """
        self.console.print()
        title = f"[bold cyan]路线详情 - {schedule.team.name} - {schedule.date}[/bold cyan]"
        self.console.print(title)

        if not schedule.route:
            self.console.print("[yellow]该日无巡检任务[/yellow]")
            return

        # 创建路线树
        tree = Tree("[bold]巡检路线[/bold]")

        for idx, equipment in enumerate(schedule.route):
            priority_label = PRIORITY_LABELS.get(equipment.priority, "未知")
            priority_color = PRIORITY_COLORS.get(equipment.priority, "")

            # 计算从上一个设备到当前设备的距离
            if idx == 0:
                distance_str = "起点"
            else:
                prev_eq = schedule.route[idx - 1]
                dist = self._get_distance_between_equipment(prev_eq, equipment)
                distance_str = f"+{dist:.1f}m"

            # 巡检时长
            inspect_hours = DEFAULT_INSPECT_HOURS

            # 构建设备信息行
            info = f"{equipment.name} ({equipment.equipment_id}) | {equipment.floor}楼-{equipment.area} | 优先级:{priority_color}{priority_label}[/{priority_color}] | 距离:{distance_str} | 巡检:{inspect_hours:.1f}h"

            tree.add(f"[{idx + 1}] {info}")

        self.console.print(tree)

        # 打印路线统计
        self.console.print(f"\n[dim]路线总距离: {schedule.total_distance:.1f}m | 总工时: {schedule.total_hours:.2f}h | 设备数: {len(schedule.route)}[/dim]")

    def display_team_workload(self, schedules: List[DailySchedule]) -> None:
        """使用rich Progress展示班组工时负载条形图

        Args:
            schedules: 排程结果列表
        """
        # 统计各班组工作量
        team_workloads = {}
        for schedule in schedules:
            team_name = schedule.team.name
            if team_name not in team_workloads:
                team_workloads[team_name] = {
                    "used": 0.0,
                    "available": schedule.team.available_hours,
                    "equipment_count": 0
                }
            team_workloads[team_name]["used"] += schedule.total_hours
            team_workloads[team_name]["equipment_count"] += len(schedule.route)

        self.console.print()
        self.console.print("[bold cyan]班组工时负载[/bold cyan]")

        for team_name, workload in team_workloads.items():
            used = workload["used"]
            available = workload["available"]
            percentage = (used / available * 100) if available > 0 else 0

            # 计算条形图
            bar_length = 30
            filled_length = int(bar_length * min(percentage / 100, 1.0))
            bar = "█" * filled_length + "░" * (bar_length - filled_length)

            # 颜色选择
            if percentage > 100:
                color = "red"
            elif percentage > 80:
                color = "yellow"
            else:
                color = "green"

            # 显示条形图
            self.console.print(f"  {team_name}: [{color}]{bar}[/{color}] {percentage:.1f}% ({used:.2f}/{available:.2f}h)")

    def display_overdue_alert(self, overdue_list: List[Equipment]) -> None:
        """显示到期预警（红色高亮）

        Args:
            overdue_list: 到期设备列表
        """
        if not overdue_list:
            return

        self.console.print()
        panel = Panel(
            "[bold red]⚠ 到期未安排设备预警[/bold red]\n"
            f"共有 [red]{len(overdue_list)}[/red] 台设备已到期但未安排巡检：",
            border_style="red"
        )
        self.console.print(panel)

        # 显示到期设备列表
        table = Table(show_header=True, header_style="bold red")
        table.add_column("设备ID", style="cyan")
        table.add_column("设备名称", style="white")
        table.add_column("位置", style="yellow")
        table.add_column("优先级", justify="center")
        table.add_column("已超期", justify="right")

        from datetime import date
        today = date.today()

        for eq in overdue_list:
            days_overdue = (today - eq.last_inspect_date).days - eq.inspect_cycle_days
            priority_label = PRIORITY_LABELS.get(eq.priority, "?")
            priority_color = PRIORITY_COLORS.get(eq.priority, "")

            table.add_row(
                eq.equipment_id,
                eq.name,
                f"{eq.floor}楼-{eq.area}",
                f"{priority_color}{priority_label}[/{priority_color}]",
                f"[red]{days_overdue}天[/red]"
            )

        self.console.print(table)

    def display_validation_warnings(self, warnings: List[str]) -> None:
        """显示数据验证警告

        Args:
            warnings: 警告信息列表
        """
        if not warnings:
            return

        self.console.print()
        panel = Panel(
            "[bold yellow]⚠ 数据验证警告[/bold yellow]\n" + "\n".join(f"  • {w}" for w in warnings),
            border_style="yellow"
        )
        self.console.print(panel)

    def display_constraint_conflicts(self, conflicts: List[str]) -> None:
        """显示约束冲突信息

        Args:
            conflicts: 冲突信息列表
        """
        if not conflicts:
            return

        self.console.print()
        panel = Panel(
            "[bold red]✗ 约束冲突（无解）[/bold red]\n" + "\n".join(f"  • {c}" for c in conflicts),
            border_style="red"
        )
        self.console.print(panel)

    def solve_progress(self, iteration: int, best_solution: Optional[float] = None) -> None:
        """显示求解进度

        Args:
            iteration: 当前迭代次数
            best_solution: 当前最优解（距离）
        """
        if best_solution is not None:
            self.console.print(f"\r[cyan]求解进度[/cyan]: 迭代 {iteration} | 当前最优距离: {best_solution}m", end="")
        else:
            self.console.print(f"\r[cyan]求解进度[/cyan]: 迭代 {iteration}...", end="")

    def display_equipment_list(self, equipment_list: List[Equipment], title: str = "设备列表") -> None:
        """显示设备列表

        Args:
            equipment_list: 设备列表
            title: 标题
        """
        if not equipment_list:
            self.console.print("[yellow]设备列表为空[/yellow]")
            return

        table = Table(title=f"[bold]{title}[/bold]")
        table.add_column("ID", style="cyan")
        table.add_column("名称", style="white")
        table.add_column("类型", style="magenta")
        table.add_column("位置", style="yellow")
        table.add_column("优先级", justify="center")

        for eq in equipment_list:
            priority_label = PRIORITY_LABELS.get(eq.priority, "?")
            priority_color = PRIORITY_COLORS.get(eq.priority, "")

            table.add_row(
                eq.equipment_id,
                eq.name,
                eq.eq_type,
                f"{eq.floor}-{eq.area}",
                f"{priority_color}{priority_label}[/{priority_color}]"
            )

        self.console.print(table)

    def _get_distance_between_equipment(self, eq1: Equipment, eq2: Equipment) -> float:
        """计算两个设备间的距离（估算）

        Args:
            eq1: 设备1
            eq2: 设备2

        Returns:
            距离（米）
        """
        from .location_mapper import LocationMapper, coords_distance

        mapper = LocationMapper()
        coords1 = mapper.location_to_coords(eq1.floor, eq1.area)
        coords2 = mapper.location_to_coords(eq2.floor, eq2.area)
        return coords_distance(coords1, coords2)


# 全局便捷函数
_console = Console()


def display_schedule_rich(schedule_result: ScheduleResult) -> None:
    """便捷函数：展示排程结果

    Args:
        schedule_result: 排程结果
    """
    displayer = RichDisplayer()
    displayer.display_schedule_summary(schedule_result)


def display_route_rich(schedule: DailySchedule) -> None:
    """便捷函数：展示单日路线详情

    Args:
        schedule: 单日排程
    """
    displayer = RichDisplayer()
    displayer.display_route_details(schedule)


def display_team_workload_rich(schedules: List[DailySchedule]) -> None:
    """便捷函数：展示班组工时负载

    Args:
        schedules: 排程结果列表
    """
    displayer = RichDisplayer()
    displayer.display_team_workload(schedules)


def display_overdue_alert_rich(overdue_list: List[Equipment]) -> None:
    """便捷函数：显示到期预警

    Args:
        overdue_list: 到期设备列表
    """
    displayer = RichDisplayer()
    displayer.display_overdue_alert(overdue_list)


def solve_progress_rich(iteration: int, best_solution: Optional[float] = None) -> None:
    """便捷函数：显示求解进度

    Args:
        iteration: 当前迭代次数
        best_solution: 当前最优解
    """
    displayer = RichDisplayer()
    displayer.solve_progress(iteration, best_solution)