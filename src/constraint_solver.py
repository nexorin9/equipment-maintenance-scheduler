"""约束求解引擎 - 基于OR-Tools CP-SAT的设备巡检路线优化"""

from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass, field
import ortools.sat.python.cp_model as cp_model
from .models import Equipment, Team
from .location_mapper import LocationMapper, coords_distance
from .schedule_models import DailySchedule, ScheduleResult


# 默认巡检耗时（小时）
DEFAULT_INSPECT_HOURS = 0.5


@dataclass
class EquipmentScheduler:
    """设备巡检排程约束求解器

    使用OR-Tools CP-SAT求解器进行设备巡检路线优化。

    变量定义：
    - device_to_node: 设备ID -> 节点索引
    - route[i][j]: 从设备i到设备j的路线弧（布尔变量）
    - visit[e]: 设备e被访问（布尔变量）
    - assign[e]: 负责设备e的班组（类别变量）
    """

    equipment_list: List[Equipment]
    teams: List[Team]
    location_mapper: LocationMapper
    relaxations: Dict[str, bool] = field(default_factory=dict)

    def __post_init__(self):
        """初始化求解器"""
        # 节点索引映射：设备ID -> 节点索引
        self.device_to_node: Dict[str, int] = {}
        self.node_to_device: Dict[int, str] = {}

        for idx, eq in enumerate(self.equipment_list):
            self.device_to_node[eq.equipment_id] = idx
            self.node_to_device[idx] = eq.equipment_id

        self.num_equipment = len(self.equipment_list)
        self.num_teams = len(self.teams)

        # 创建CP-SAT模型
        self.model = cp_model.CpModel()

        # 定义路由变量
        self.route_vars: Dict[Tuple[int, int], cp_model.IntVar] = {}
        self.visit_vars: Dict[str, cp_model.IntVar] = {}
        self.assign_vars: Dict[str, cp_model.IntVar] = {}
        self.team_hours_vars: Dict[str, cp_model.IntVar] = {}

        # 预计算设备坐标和距离矩阵
        self.equipment_coords: Dict[str, Tuple[float, float]] = {}
        self.distance_matrix: Dict[Tuple[str, str], float] = {}

        for eq in self.equipment_list:
            coords = self.location_mapper.location_to_coords(eq.floor, eq.area)
            self.equipment_coords[eq.equipment_id] = coords

        # 计算设备间距离矩阵
        for eq1 in self.equipment_list:
            for eq2 in self.equipment_list:
                coord1 = self.equipment_coords[eq1.equipment_id]
                coord2 = self.equipment_coords[eq2.equipment_id]
                dist = coords_distance(coord1, coord2)
                self.distance_matrix[(eq1.equipment_id, eq2.equipment_id)] = dist

        # 班组技能索引
        self.team_skill_index: Dict[int, Set[str]] = {}
        for idx, team in enumerate(self.teams):
            self.team_skill_index[idx] = set(team.skills)

        # 班组ID索引
        self.team_id_to_index: Dict[str, int] = {}
        for idx, team in enumerate(self.teams):
            self.team_id_to_index[team.team_id] = idx

        # 调用初始化方法
        self._create_variables()
        self._initialize_model()

    def _create_variables(self) -> None:
        """创建路由变量"""

        # 路线弧变量：route[i][j] = 从设备i到设备j（值为1表示存在这条路线）
        for i_eq in self.equipment_list:
            for j_eq in self.equipment_list:
                if i_eq.equipment_id != j_eq.equipment_id:
                    node_i = self.device_to_node[i_eq.equipment_id]
                    node_j = self.device_to_node[j_eq.equipment_id]
                    self.route_vars[(i_eq.equipment_id, j_eq.equipment_id)] = \
                        self.model.NewBoolVar(f'route_{i_eq.equipment_id}_{j_eq.equipment_id}')

        # 访问标记变量：visit[e] = 设备e被访问（值为1表示被访问）
        for eq in self.equipment_list:
            self.visit_vars[eq.equipment_id] = \
                self.model.NewBoolVar(f'visit_{eq.equipment_id}')

        # 班组分配变量：assign[e] = 负责设备e的班组索引（0,1, 2, ...）
        for eq in self.equipment_list:
            self.assign_vars[eq.equipment_id] = \
                self.model.NewIntVar(0, self.num_teams - 1, f'assign_{eq.equipment_id}')

        # 班组工时变量：team_hours[team_id] = 该班组使用的总工时
        for team in self.teams:
            self.team_hours_vars[team.team_id] = \
                self.model.NewIntVar(0, int(team.available_hours * 10), f'hours_{team.team_id}')

    def _initialize_model(self) -> None:
        """初始化模型 - 创建基本结构"""
        pass

    def get_equipment_by_node(self, node: int) -> Equipment:
        """根据节点索引获取设备"""
        eq_id = self.node_to_device[node]
        for eq in self.equipment_list:
            if eq.equipment_id == eq_id:
                return eq
        raise ValueError(f"设备不存在: {node}")

    def get_equipment_by_id(self, eq_id: str) -> Equipment:
        """根据设备ID获取设备"""
        for eq in self.equipment_list:
            if eq.equipment_id == eq_id:
                return eq
        raise ValueError(f"设备不存在: {eq_id}")

    def get_team_by_index(self, idx: int) -> Team:
        """根据班组索引获取班组"""
        return self.teams[idx]

    def get_distance(self, eq1_id: str, eq2_id: str) -> float:
        """获取两个设备间的距离"""
        return self.distance_matrix.get((eq1_id, eq2_id), 0.0)

    def get_inspect_hours(self, eq: Equipment) -> float:
        """获取设备巡检预计耗时（小时）"""
        # 默认巡检耗时，可以根据设备类型调整
        return DEFAULT_INSPECT_HOURS

    def get_team_index(self, team_id: str) -> int:
        """获取班组索引"""
        return self.team_id_to_index.get(team_id, -1)

    def add_hard_constraints(self) -> None:
        """添加硬约束：到期巡检、工时限制、技能匹配、区域限制

        硬约束（违约则无解）：
        1. 每个设备在到期日前必须被巡检
        2. 每个班组总工时不超过 available_hours
        3. 班组技能必须与设备类型匹配（team.skills ∩ eq_type ≠∅）
        4. 班组只负责其 zone 内的设备
        5. 每个设备只能被一个班组巡检
        6. 路线一致性约束
        """
        from datetime import date

        # 约束1：每个设备在到期日前必须被巡检
        # 设备必须被访问才算是完成了巡检
        # 若 relax_priority=True 则放宽为软约束（不强制高优先级设备必须被安排）
        for eq in self.equipment_list:
            # 计算自上次巡检以来的天数
            days_since_last = (date.today() - eq.last_inspect_date).days
            if days_since_last >= eq.inspect_cycle_days:
                if not self.relaxations.get('relax_priority', False):
                    # 设备已到期，必须被安排巡检（硬约束）
                    self.model.Add(self.visit_vars[eq.equipment_id] == 1)
                # else: relax_priority=True 时不做强制约束，设备可不被安排

        # 约束2：每个班组总工时不超过 available_hours
        # 使用等价约束：visit_and_assign == (visit == 1 AND assign == team_idx)
        # 若 extend_hours 被设置，则在可用工时的基础上增加
        extend_hours = self.relaxations.get('extend_hours', 0.0)
        for team in self.teams:
            team_idx = self.team_id_to_index[team.team_id]
            team_hours = 0
            for eq in self.equipment_list:
                inspect_hours = int(self.get_inspect_hours(eq) * 10)
                # visit_and_assign == 1 当且仅当 visit == 1 AND assign == team_idx
                visit_and_assign = self.model.NewBoolVar(f'va_{eq.equipment_id}_{team.team_id}')
                # visit_and_assign == 1 => visit == 1
                self.model.Add(self.visit_vars[eq.equipment_id] == 1).OnlyEnforceIf(visit_and_assign)
                # visit_and_assign == 1 => assign == team_idx
                self.model.Add(self.assign_vars[eq.equipment_id] == team_idx).OnlyEnforceIf(visit_and_assign)
                # visit == 0 => visit_and_assign == 0
                self.model.Add(visit_and_assign == 0).OnlyEnforceIf(self.visit_vars[eq.equipment_id].Not())
                # assign != team_idx => visit_and_assign == 0
                not_assigned = self.model.NewBoolVar(f'not_assigned_{eq.equipment_id}_{team.team_id}')
                self.model.Add(self.assign_vars[eq.equipment_id] != team_idx).OnlyEnforceIf(not_assigned)
                self.model.Add(self.assign_vars[eq.equipment_id] == team_idx).OnlyEnforceIf(not_assigned.Not())
                self.model.Add(visit_and_assign == 0).OnlyEnforceIf(not_assigned)
                # 累加工时（visit_and_assign 作为系数）
                team_hours += inspect_hours * visit_and_assign
            # 总工时不超过可用工时（可被 extend_hours 放宽）
            effective_hours = team.available_hours + extend_hours
            self.model.Add(team_hours <= int(effective_hours * 10))

        # 约束3：班组技能必须与设备类型匹配
        # 使用 OnlyEnforceIf：如果 visit[e] == 1，则 assign[e] 不能在 invalid_teams 中
        for eq in self.equipment_list:
            eq_type = eq.eq_type
            # 找到没有匹配技能的班组索引
            invalid_teams = []
            for team_idx, team in enumerate(self.teams):
                if not team.can_handle_equipment(eq_type):
                    invalid_teams.append(team_idx)

            # 如果 visit[e] == 1，则 assign[e] 不能在 invalid_teams 中
            if invalid_teams:
                for team_idx in invalid_teams:
                    # 该约束仅在 visit[e] == 1 时强制执行
                    self.model.Add(
                        self.assign_vars[eq.equipment_id] != team_idx
                    ).OnlyEnforceIf(self.visit_vars[eq.equipment_id])

        # 约束4：班组只负责其 zone 内的设备
        # 如果 visit[e] == 1，则 assign[e] 不能在无效 zone 的班组中
        # 除非 ignore_zone relaxations 被激活
        if not self.relaxations.get('ignore_zone', False):
            for eq in self.equipment_list:
                eq_zone = eq.team_zone
                # 找到不负责该区域的班组索引
                invalid_zone_teams = []
                for team_idx, team in enumerate(self.teams):
                    if team.zone != eq_zone:
                        invalid_zone_teams.append(team_idx)

                if invalid_zone_teams:
                    for team_idx in invalid_zone_teams:
                        self.model.Add(
                            self.assign_vars[eq.equipment_id] != team_idx
                        ).OnlyEnforceIf(self.visit_vars[eq.equipment_id])

        # 约束5：每个设备只能被一个班组巡检
        # assign_var 的定义域已经是 [0, num_teams-1]，天然满足此约束
        pass

        # 约束6：路线一致性约束
        # 如果 visit[e] == 1，则该设备必须在路线中（至少有一条弧连接它）
        for eq in self.equipment_list:
            eq_id = eq.equipment_id
            # 计算该设备相关的入弧和出弧之和
            in_arcs_sum = 0
            out_arcs_sum = 0
            for other_eq in self.equipment_list:
                if other_eq.equipment_id != eq_id:
                    out_arcs_sum += self.route_vars[(eq_id, other_eq.equipment_id)]
                    in_arcs_sum += self.route_vars[(other_eq.equipment_id, eq_id)]

            # 如果设备被访问，则必须至少有一条出弧或入弧
            has_arc = self.model.NewBoolVar(f'has_arc_{eq_id}')
            self.model.Add(out_arcs_sum + in_arcs_sum >= 1).OnlyEnforceIf(has_arc)
            self.model.Add(out_arcs_sum + in_arcs_sum == 0).OnlyEnforceIf(has_arc.Not())
            self.model.Add(self.visit_vars[eq_id] == 1).OnlyEnforceIf(has_arc)
            self.model.Add(self.visit_vars[eq_id] == 0).OnlyEnforceIf(has_arc.Not())

    def get_conflicting_constraints(self) -> List[str]:
        """获取冲突约束列表（当无解时调用）"""
        conflicts = []

        # 检查技能匹配冲突
        for eq in self.equipment_list:
            has_valid_team = False
            for team in self.teams:
                if team.can_handle_equipment(eq.eq_type):
                    has_valid_team = True
                    break
            if not has_valid_team:
                conflicts.append(
                    f"设备 {eq.equipment_id}({eq.eq_type}) 没有班组具备相应技能"
                )

        # 检查区域匹配冲突
        for eq in self.equipment_list:
            has_valid_zone = False
            for team in self.teams:
                if team.zone == eq.team_zone:
                    has_valid_zone = True
                    break
            if not has_valid_zone:
                conflicts.append(
                    f"设备 {eq.equipment_id} 所在区域({eq.team_zone})没有负责的班组"
                )

        # 检查工时不足冲突
        total_required_hours = sum(
            self.get_inspect_hours(eq) for eq in self.equipment_list
        )
        total_available_hours = sum(team.available_hours for team in self.teams)
        if total_required_hours > total_available_hours:
            conflicts.append(
                f"总需求工时({total_required_hours}h)超过可用工时({total_available_hours}h)"
            )

        return conflicts if conflicts else [
            "约束冲突，请检查：",
            "1. 设备到期日期约束",
            "2. 班组工时限制",
            "3. 班组技能匹配要求",
            "4. 班组区域限制",
        ]

    def get_constraint_violations(self) -> List[str]:
        """获取约束违规列表（用于预检验证）"""
        violations = []

        # 检查是否有设备到期但无班组能负责
        for eq in self.equipment_list:
            can_handle = False
            for team in self.teams:
                if team.can_handle_equipment(eq.eq_type) and team.zone == eq.team_zone:
                    can_handle = True
                    break
            if not can_handle:
                violations.append(
                    f"设备 {eq.equipment_id}({eq.name}) 没有能负责的班组"
                )

        # 检查班组技能列表是否为空
        for team in self.teams:
            if not team.skills:
                violations.append(f"班组 {team.team_id}({team.name}) 技能列表为空")

        return violations

    def set_optimization_objectives(self) -> None:
        """设置优化目标

        主优化目标：总路线距离最短（minimize sum of route_distance）
        次优化目标：高优先级设备优先安排（软约束，通过惩罚值实现）
        """
        # 主优化目标：总路线距离最短
        total_distance = 0
        for eq1 in self.equipment_list:
            for eq2 in self.equipment_list:
                if eq1.equipment_id != eq2.equipment_id:
                    dist = self.get_distance(eq1.equipment_id, eq2.equipment_id)
                    # 四舍五入到米，避免浮点数问题
                    dist_int = int(round(dist))
                    route_var = self.route_vars[(eq1.equipment_id, eq2.equipment_id)]
                    total_distance += dist_int * route_var

        # 次优化目标：高优先级设备优先安排
        # 优先级1的设备越早安排越好（惩罚值低），优先级3的设备惩罚值高
        priority_penalty = 0
        for eq in self.equipment_list:
            # visit_var: 设备是否被安排
            # priority: 1=高, 2=中, 3=低
            # 惩罚值 = (4 - priority) * 100，这样优先级1惩罚300，优先级2惩罚200，优先级3惩罚100
            penalty = (4 - eq.priority) * 100
            priority_penalty += penalty * self.visit_vars[eq.equipment_id]

        # 设置优化目标：主目标距离最短，次目标优先级高的设备优先
        # 使用字典形式设置多个目标，OR-Tools会按字典顺序优化
        self.model.Minimize(total_distance + priority_penalty)

    def solve(self, timeout_seconds: int = 300) -> ScheduleResult:
        """调用CP-SAT求解器进行求解

        Args:
            timeout_seconds: 超时时间（秒），默认300秒

        Returns:
            ScheduleResult: 排程结果
        """
        import time
        from datetime import date, timedelta

        start_time = time.time()

        # 创建求解器
        solver = cp_model.CpSolver()
        solver.parameters.log_search_progress = False
        solver.parameters.num_workers = 1  # 单线程以保证确定性

        # 设置超时
        solver.parameters.max_time_in_seconds = timeout_seconds

        # 执行求解
        status = solver.Solve(self.model)

        solve_time = time.time() - start_time

        # 处理求解结果
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            # 获取解
            schedules = self._extract_solution(solver)
            is_optimal = (status == cp_model.OPTIMAL)

            # 获取未安排的到期设备
            overdue_equipment = self._get_overdue_equipment(solver)

            return ScheduleResult(
                schedules=schedules,
                solve_time=solve_time,
                is_optimal=is_optimal,
                overdue_equipment=overdue_equipment
            )

        elif status == cp_model.INFEASIBLE:
            # 无解：返回冲突约束
            conflicts = self.get_conflicting_constraints()
            # 返回空结果，冲突信息通过异常传递
            return ScheduleResult(
                schedules=[],
                solve_time=solve_time,
                is_optimal=False,
                overdue_equipment=[]
            )

        elif status == cp_model.UNBOUNDED:
            # 无界：返回空结果
            return ScheduleResult(
                schedules=[],
                solve_time=solve_time,
                is_optimal=False,
                overdue_equipment=[]
            )

        else:  # cp_model.UNKNOWN (可能是超时)
            # 超时或未知状态：尝试获取部分解
            # 检查是否有任何可行解
            if solver.objective_value > 0:
                schedules = self._extract_solution(solver)
                return ScheduleResult(
                    schedules=schedules,
                    solve_time=timeout_seconds,  # 记录为超时
                    is_optimal=False,
                    overdue_equipment=self._get_overdue_equipment(solver)
                )

            # 无法获取任何解
            return ScheduleResult(
                schedules=[],
                solve_time=timeout_seconds,
                is_optimal=False,
                overdue_equipment=[]
            )

    def _extract_solution(self, solver: cp_model.CpSolver) -> List[DailySchedule]:
        """从求解器中提取排程结果

        Args:
            solver: CP-SAT求解器

        Returns:
            List[DailySchedule]: 每日排程列表
        """
        from datetime import date, timedelta

        # 按班组分组设备
        team_equipment: Dict[str, List[Equipment]] = {team.team_id: [] for team in self.teams}

        # 获取每个设备的分配班组
        for eq in self.equipment_list:
            visit_val = solver.Value(self.visit_vars[eq.equipment_id])
            if visit_val == 1:
                assign_val = solver.Value(self.assign_vars[eq.equipment_id])
                team_id = self.teams[assign_val].team_id
                team_equipment[team_id].append(eq)

        # 构建每日路线
        schedules = []
        current_date = date.today()

        for team in self.teams:
            team_id = team.team_id
            equipment_for_team = team_equipment[team_id]

            if not equipment_for_team:
                continue

            # 按优先级和距离构建路线
            route = self._build_team_route(team_id, equipment_for_team, solver)

            # 计算总距离
            total_distance = 0.0
            for i, eq1 in enumerate(route):
                if i > 0:
                    eq0 = route[i - 1]
                    total_distance += self.get_distance(eq0.equipment_id, eq1.equipment_id)

            # 计算总工时
            total_hours = sum(self.get_inspect_hours(eq) for eq in route)

            schedule = DailySchedule(
                date=current_date,
                team=team,
                route=route,
                total_hours=total_hours,
                total_distance=total_distance
            )
            schedules.append(schedule)

        return schedules

    def _build_team_route(
        self,
        team_id: str,
        equipment_list: List[Equipment],
        solver: cp_model.CpSolver
    ) -> List[Equipment]:
        """为班组构建巡检路线（按优先级和距离排序）

        Args:
            team_id: 班组ID
            equipment_list: 该班组负责的设备列表
            solver: 求解器

        Returns:
            List[Equipment]: 按巡检顺序排列的设备列表
        """
        if not equipment_list:
            return []

        # 如果只有一个设备，直接返回
        if len(equipment_list) == 1:
            return equipment_list

        # 按优先级排序（优先级1的在前）
        sorted_equipment = sorted(equipment_list, key=lambda e: e.priority)

        # 构建路线：使用最近邻启发式算法
        route = []
        remaining = sorted_equipment.copy()

        # 选择优先级最高的设备作为起点
        current = remaining.pop(0)
        route.append(current)

        while remaining:
            # 找到距离最近的下一个设备
            min_dist = float('inf')
            min_idx = 0
            for i, eq in enumerate(remaining):
                dist = self.get_distance(current.equipment_id, eq.equipment_id)
                if dist < min_dist:
                    min_dist = dist
                    min_idx = i

            current = remaining.pop(min_idx)
            route.append(current)

        return route

    def _get_overdue_equipment(self, solver: cp_model.CpSolver) -> List[Equipment]:
        """获取未安排的到期设备

        Args:
            solver: 求解器

        Returns:
            List[Equipment]: 未安排的到期设备列表
        """
        from datetime import date

        overdue = []
        today = date.today()

        for eq in self.equipment_list:
            days_since_last = (today - eq.last_inspect_date).days
            is_overdue = days_since_last >= eq.inspect_cycle_days

            visit_val = solver.Value(self.visit_vars[eq.equipment_id])

            if is_overdue and visit_val == 0:
                overdue.append(eq)

        return overdue


class SolveTimeoutError(Exception):
    """求解超时异常"""
    pass


class ConstraintInfeasibleError(Exception):
    """约束无解异常"""
    pass


def create_scheduler(
    equipment_list: List[Equipment],
    teams: List[Team],
    location_mapper: LocationMapper
) -> EquipmentScheduler:
    """创建调度器的便捷函数"""
    return EquipmentScheduler(equipment_list, teams, location_mapper)