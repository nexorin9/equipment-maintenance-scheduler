"""CLI模块单元测试"""

import pytest
import sys
from pathlib import Path
from io import StringIO
from contextlib import redirect_stdout, redirect_stderr

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from bin.cli import (
    parse_args,
    validate_args,
    EquipmentSchedulerError,
    DataLoadError,
    ValidationError,
    SolveError,
    __version__,
)


class TestParseArgs:
    """测试命令行参数解析"""

    def test_parse_equipment_file_required(self):
        """测试设备文件是必填参数"""
        with pytest.raises(SystemExit):
            parse_args([])

    def test_parse_team_file_required(self):
        """测试班组文件是必填参数"""
        with pytest.raises(SystemExit):
            parse_args(["--equipment-file", "test.csv"])

    def test_parse_equipment_file_short_flag(self):
        """测试设备文件短参数 -e"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv"])
        assert args.equipment_file == "equip.csv"

    def test_parse_team_file_short_flag(self):
        """测试班组文件短参数 -t"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv"])
        assert args.team_file == "team.csv"

    def test_parse_output_default(self):
        """测试输出文件默认值为schedule_output.xlsx"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv"])
        assert args.output == "schedule_output.xlsx"

    def test_parse_output_custom(self):
        """测试自定义输出文件"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv", "-o", "custom_output.xlsx"])
        assert args.output == "custom_output.xlsx"

    def test_parse_building_layout_default(self):
        """测试建筑布局文件默认值"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv"])
        assert args.building_layout == "data/building_layout.csv"

    def test_parse_solve_timeout_default(self):
        """测试求解超时默认值为300"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv"])
        assert args.solve_timeout == 300

    def test_parse_solve_timeout_custom(self):
        """测试自定义求解超时"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv", "--solve-timeout", "600"])
        assert args.solve_timeout == 600

    def test_parse_preview_default_true(self):
        """测试预览默认开启"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv"])
        assert args.preview is True

    def test_parse_no_preview_flag(self):
        """测试--no-preview参数"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv", "--no-preview"])
        assert args.preview is False

    def test_parse_version(self, capsys):
        """测试--version参数"""
        with pytest.raises(SystemExit) as exc_info:
            parse_args(["--version"])
        assert exc_info.value.code == 0

    def test_parse_help(self, capsys):
        """测试--help参数"""
        with pytest.raises(SystemExit) as exc_info:
            parse_args(["--help"])
        assert exc_info.value.code == 0


class TestValidateArgs:
    """测试参数验证"""

    def test_validate_args_nonexistent_equipment_file(self):
        """测试设备文件不存在"""
        args = parse_args(["-e", "nonexistent.csv", "-t", "team.csv"])
        with pytest.raises(EquipmentSchedulerError) as exc_info:
            validate_args(args)
        assert "设备台账文件不存在" in str(exc_info.value)

    def test_validate_args_nonexistent_team_file(self):
        """测试班组文件不存在"""
        args = parse_args(["-e", "equip.csv", "-t", "nonexistent.csv"])
        with pytest.raises(EquipmentSchedulerError) as exc_info:
            validate_args(args)
        assert "班组数据文件不存在" in str(exc_info.value)

    def test_validate_args_invalid_timeout(self):
        """测试无效的超时时间"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv", "--solve-timeout", "0"])
        with pytest.raises(EquipmentSchedulerError) as exc_info:
            validate_args(args)
        assert "求解超时时间必须大于0" in str(exc_info.value)

    def test_validate_args_negative_timeout(self):
        """测试负数超时时间"""
        args = parse_args(["-e", "equip.csv", "-t", "team.csv", "--solve-timeout", "-10"])
        with pytest.raises(EquipmentSchedulerError) as exc_info:
            validate_args(args)
        assert "求解超时时间必须大于0" in str(exc_info.value)


class TestVersion:
    """测试版本号"""

    def test_version_format(self):
        """测试版本号格式"""
        assert __version__ == "1.0.0"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])