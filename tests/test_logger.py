"""日志模块测试"""

import pytest
import logging
import tempfile
import shutil
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.logger import (
    setup_logger,
    get_logger,
    log_data_loading_start,
    log_data_loading_complete,
    log_data_loading_error,
    log_solver_start,
    log_solver_complete,
    log_solver_timeout,
    log_solver_infeasible,
    log_validation_warning,
    log_export_start,
    log_export_complete,
    log_cli_start,
    log_cli_exit,
    EquipmentDataError,
    ConstraintInfeasibleError,
    SolveTimeoutError,
    SchedulerError,
)


class TestCustomExceptions:
    """测试自定义异常类"""

    def test_equipment_data_error(self):
        """测试EquipmentDataError异常"""
        error = EquipmentDataError("测试错误")
        assert str(error) == "测试错误"
        assert isinstance(error, Exception)

    def test_constraint_infeasible_error(self):
        """测试ConstraintInfeasibleError异常"""
        error = ConstraintInfeasibleError("约束无解")
        assert str(error) == "约束无解"
        assert isinstance(error, Exception)

    def test_solve_timeout_error(self):
        """测试SolveTimeoutError异常"""
        error = SolveTimeoutError("求解超时")
        assert str(error) == "求解超时"
        assert isinstance(error, Exception)

    def test_scheduler_error(self):
        """测试SchedulerError异常"""
        error = SchedulerError("调度器错误")
        assert str(error) == "调度器错误"
        assert isinstance(error, Exception)


class TestLoggerSetup:
    """测试日志配置"""

    def setup_method(self):
        """每个测试前创建临时日志目录"""
        self.temp_dir = tempfile.mkdtemp()
        self.log_dir = Path(self.temp_dir) / "logs"

    def teardown_method(self):
        """每个测试后清理临时目录"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_setup_logger_creates_log_dir(self):
        """测试setup_logger创建日志目录"""
        logger = setup_logger(str(self.log_dir))
        assert self.log_dir.exists()
        assert self.log_dir.is_dir()

    def test_setup_logger_returns_logger(self):
        """测试setup_logger返回日志器"""
        logger = setup_logger(str(self.log_dir))
        assert logger is not None
        assert isinstance(logger, logging.Logger)

    def test_get_logger_returns_logger(self):
        """测试get_logger返回日志器"""
        logger = get_logger()
        assert logger is not None
        assert isinstance(logger, logging.Logger)

    def test_logger_has_file_handler(self):
        """测试日志器包含文件处理器"""
        logger = setup_logger(str(self.log_dir))
        has_file_handler = any(
            isinstance(h, logging.FileHandler)
            for h in logger.handlers
        )
        assert has_file_handler

    def test_logger_has_console_handler(self):
        """测试日志器包含控制台处理器"""
        logger = setup_logger(str(self.log_dir))
        has_console_handler = any(
            isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
            for h in logger.handlers
        )
        assert has_console_handler


class TestLogFunctions:
    """测试日志记录函数"""

    def setup_method(self):
        """每个测试前创建临时日志目录"""
        self.temp_dir = tempfile.mkdtemp()
        self.log_dir = Path(self.temp_dir) / "logs"
        setup_logger(str(self.log_dir))

    def teardown_method(self):
        """每个测试后清理临时目录"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_log_data_loading_start(self):
        """测试数据加载开始日志"""
        log_data_loading_start("test.csv", "设备台账")
        logger = get_logger()
        # 检查日志文件内容
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "开始加载设备台账数据" in content
            assert "test.csv" in content

    def test_log_data_loading_complete(self):
        """测试数据加载完成日志"""
        log_data_loading_complete("设备台账", 10)
        logger = get_logger()
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "设备台账数据加载完成" in content
            assert "10" in content

    def test_log_data_loading_error(self):
        """测试数据加载错误日志"""
        log_data_loading_error("设备台账", "文件不存在")
        logger = get_logger()
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "设备台账数据加载失败" in content
            assert "文件不存在" in content

    def test_log_solver_start(self):
        """测试求解开始日志"""
        log_solver_start(300)
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "约束求解开始" in content
            assert "300" in content

    def test_log_solver_complete(self):
        """测试求解完成日志"""
        log_solver_complete(1.5, True, 3)
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "约束求解完成" in content
            assert "最优解" in content

    def test_log_solver_complete_feasible(self):
        """测试求解完成日志（可行解）"""
        log_solver_complete(2.0, False, 2)
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "可行解" in content

    def test_log_solver_timeout(self):
        """测试求解超时日志"""
        log_solver_timeout(300)
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "超时" in content

    def test_log_solver_infeasible(self):
        """测试求解无解日志"""
        conflicts = ["冲突1", "冲突2", "冲突3"]
        log_solver_infeasible(conflicts)
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "约束求解无解" in content

    def test_log_export_start(self):
        """测试导出开始日志"""
        log_export_start("output.xlsx")
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "开始导出排程结果" in content

    def test_log_export_complete(self):
        """测试导出完成日志"""
        log_export_complete("output.xlsx")
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "排程结果已导出" in content

    def test_log_cli_start(self):
        """测试CLI启动日志"""
        log_cli_start()
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "设备维保巡检排程引擎启动" in content

    def test_log_cli_exit(self):
        """测试CLI退出日志"""
        log_cli_exit(0)
        log_file = self.log_dir / "scheduler.log"
        if log_file.exists():
            content = log_file.read_text(encoding='utf-8')
            assert "CLI退出" in content
            assert "成功" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])