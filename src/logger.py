"""日志模块 - 配置logging和自定义异常类"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


# 自定义异常类
class EquipmentDataError(Exception):
    """设备数据错误异常"""
    pass


class ConstraintInfeasibleError(Exception):
    """约束无解异常"""
    pass


class SolveTimeoutError(Exception):
    """求解超时异常"""
    pass


class SchedulerError(Exception):
    """调度器通用异常基类"""
    pass


# 全局日志器
_logger: Optional[logging.Logger] = None


def setup_logger(log_dir: str = "logs", log_level: int = logging.INFO) -> logging.Logger:
    """配置日志系统

    Args:
        log_dir: 日志目录路径，默认为 logs
        log_level: 日志级别，默认为 INFO

    Returns:
        配置好的日志器
    """
    global _logger

    # 如果已经配置过，直接返回
    if _logger is not None:
        return _logger

    # 创建日志器
    logger = logging.getLogger("equipment_scheduler")
    logger.setLevel(log_level)
    logger.handlers.clear()

    # 确保日志目录存在
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    # 创建文件处理器（INFO级别，写入 logs/scheduler.log）
    log_file = log_path / "scheduler.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(log_level)

    # 创建控制台处理器（WARNING级别，避免CLI输出混乱）
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.WARNING)

    # 设置格式
    file_format = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(name)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_format = logging.Formatter(
        '%(levelname)s: %(message)s'
    )

    file_handler.setFormatter(file_format)
    console_handler.setFormatter(console_format)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    _logger = logger
    return logger


def get_logger() -> logging.Logger:
    """获取日志器（如果未配置则先配置）

    Returns:
        日志器实例
    """
    global _logger
    if _logger is None:
        _logger = setup_logger()
    return _logger


def log_data_loading_start(file_path: str, data_type: str) -> None:
    """记录数据加载开始

    Args:
        file_path: 文件路径
        data_type: 数据类型（equipment/team）
    """
    logger = get_logger()
    logger.info(f"开始加载{data_type}数据: {file_path}")


def log_data_loading_complete(data_type: str, count: int) -> None:
    """记录数据加载完成

    Args:
        data_type: 数据类型
        count: 加载的记录数
    """
    logger = get_logger()
    logger.info(f"{data_type}数据加载完成，共{count}条记录")


def log_data_loading_error(data_type: str, error: str) -> None:
    """记录数据加载错误

    Args:
        data_type: 数据类型
        error: 错误信息
    """
    logger = get_logger()
    logger.error(f"{data_type}数据加载失败: {error}")


def log_solver_start(timeout_seconds: int) -> None:
    """记录求解开始

    Args:
        timeout_seconds: 超时时间（秒）
    """
    logger = get_logger()
    logger.info(f"约束求解开始，超时时间: {timeout_seconds}秒")


def log_solver_complete(solve_time: float, is_optimal: bool, schedule_count: int) -> None:
    """记录求解完成

    Args:
        solve_time: 求解耗时（秒）
        is_optimal: 是否为最优解
        schedule_count: 生成的排程数量
    """
    logger = get_logger()
    optimal_str = "最优解" if is_optimal else "可行解"
    logger.info(f"约束求解完成，状态: {optimal_str}，耗时: {solve_time:.2f}秒，生成{schedule_count}个排程")


def log_solver_timeout(timeout_seconds: int) -> None:
    """记录求解超时

    Args:
        timeout_seconds: 超时时间（秒）
    """
    logger = get_logger()
    logger.warning(f"约束求解超时（{timeout_seconds}秒），返回部分解或空解")


def log_solver_infeasible(conflicts: list) -> None:
    """记录求解无解

    Args:
        conflicts: 冲突约束列表
    """
    logger = get_logger()
    logger.error(f"约束求解无解，冲突约束数: {len(conflicts)}")
    for conflict in conflicts[:5]:  # 只记录前5个冲突
        logger.error(f"  - {conflict}")


def log_validation_warning(warning: str) -> None:
    """记录验证警告

    Args:
        warning: 警告信息
    """
    logger = get_logger()
    logger.warning(f"数据验证警告: {warning}")


def log_export_start(output_path: str) -> None:
    """记录Excel导出开始

    Args:
        output_path: 输出文件路径
    """
    logger = get_logger()
    logger.info(f"开始导出排程结果至: {output_path}")


def log_export_complete(output_path: str) -> None:
    """记录Excel导出完成

    Args:
        output_path: 输出文件路径
    """
    logger = get_logger()
    logger.info(f"排程结果已导出至: {output_path}")


def log_cli_start() -> None:
    """记录CLI启动"""
    logger = get_logger()
    logger.info("=" * 50)
    logger.info("设备维保巡检排程引擎启动")


def log_cli_exit(exit_code: int) -> None:
    """记录CLI退出

    Args:
        exit_code: 退出码
    """
    logger = get_logger()
    status = "成功" if exit_code == 0 else "失败"
    logger.info(f"CLI退出，状态: {status}，退出码: {exit_code}")
    logger.info("=" * 50)