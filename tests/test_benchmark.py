"""性能测试：大数据集基准测试（100+设备）

验证约束求解器在大规模设备数据下的性能表现。
"""

import pytest
import time
from datetime import date, timedelta
from pathlib import Path

from src.constraint_solver import EquipmentScheduler
from src.models import Equipment, Team
from src.location_mapper import LocationMapper
from tests.benchmark_data_generator import generate_large_dataset, generate_equipment_list


@pytest.fixture
def location_mapper():
    """创建位置映射器"""
    return LocationMapper('data/building_layout.csv')


@pytest.fixture
def teams():
    """创建班组数据"""
    return [
        Team(
            team_id="T01",
            name="影像科班组",
            skills=["CT设备", "MRI设备", "X光设备"],
            available_hours=8.0,
            zone="A"
        ),
        Team(
            team_id="T02",
            name="ICU班组",
            skills=["监护设备", "输液设备", "呼吸设备"],
            available_hours=8.0,
            zone="B"
        ),
        Team(
            team_id="T03",
            name="综合班组",
            skills=["检验设备", "自助设备", "特种设备", "手术设备", "麻醉设备"],
            available_hours=10.0,
            zone="C"
        ),
    ]


@pytest.fixture
def large_equipment_list():
    """生成100台设备的大规模测试数据"""
    return generate_equipment_list(100)


def test_benchmark_100_devices(large_equipment_list, teams, location_mapper):
    """测试100台设备的求解性能

    验证：
    - 100台设备可在600秒内至少得出FEASIBLE解
    - 记录求解状态和时间
    """
    # 创建求解器
    scheduler = EquipmentScheduler(large_equipment_list, teams, location_mapper)
    scheduler.add_hard_constraints()
    scheduler.set_optimization_objectives()

    # 执行求解（600秒超时）
    start_time = time.time()
    result = scheduler.solve(timeout_seconds=600)
    solve_time = time.time() - start_time

    # 确定求解状态
    if result.is_optimal:
        status = "OPTIMAL"
    elif len(result.schedules) > 0:
        status = "FEASIBLE"
    else:
        status = "INFEASIBLE or TIMEOUT"

    # 记录结果
    print(f"\n=== Benchmark Result (100 devices) ===")
    print(f"Status: {status}")
    print(f"Solve Time: {solve_time:.2f} seconds")
    print(f"Schedules: {len(result.schedules)}")
    print(f"Overdue Equipment: {len(result.overdue_equipment)}")

    # 验证：必须在600秒内至少得出FEASIBLE解
    assert status in ["OPTIMAL", "FEASIBLE"], \
        f"Benchmark failed: no feasible solution found within 600s (status={status})"

    # 写入结果文件
    benchmark_file = Path("tests/benchmark_result.txt")
    with open(benchmark_file, "w", encoding="utf-8") as f:
        f.write("=== Equipment Maintenance Scheduler Benchmark Report ===\n")
        f.write(f"Date: {date.today().isoformat()}\n")
        f.write(f"Dataset: 100 devices\n")
        f.write(f"Teams: {len(teams)}\n")
        f.write("---\n")
        f.write(f"Solve Status: {status}\n")
        f.write(f"Solve Time: {solve_time:.2f} seconds\n")
        f.write(f"Schedules Generated: {len(result.schedules)}\n")
        f.write(f"Overdue Equipment: {len(result.overdue_equipment)}\n")
        f.write("---\n")
        f.write("Validation: PASS (at least FEASIBLE solution found within 600s)\n")

    print(f"\nBenchmark result saved to {benchmark_file}")


def test_benchmark_data_generation():
    """测试基准数据生成器"""
    equipment = generate_equipment_list(100)
    assert len(equipment) == 100

    # 验证数据完整性
    for eq in equipment:
        assert eq.equipment_id.startswith("EQ")
        assert eq.name
        assert eq.eq_type
        assert eq.floor in ["5", "4", "3", "2", "1", "B1"]
        assert eq.area
        assert eq.inspect_cycle_days in [30, 60, 90, 180]
        assert eq.priority in [1, 2, 3]
        assert eq.team_zone in ["A", "B", "C"]

    print(f"\nGenerated {len(equipment)} valid equipment records")


if __name__ == "__main__":
    # 直接运行时生成数据并测试
    equipment = generate_equipment_list(100)
    test_benchmark_data_generation()