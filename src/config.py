"""配置管理模块

从 .env 文件加载配置，支持环境变量覆盖。
"""

import os
from pathlib import Path
from typing import Optional

# 尝试导入 python-dotenv
try:
    from dotenv import load_dotenv, find_dotenv
    HAS_DOTENV = True
except ImportError:
    HAS_DOTENV = False


class Config:
    """配置类"""

    def __init__(
        self,
        solve_timeout: int = 300,
        default_priority_threshold: int = 2,
        default_zone_strategy: str = "strict"
    ):
        """初始化配置

        Args:
            solve_timeout: 求解超时时间（秒）
            default_priority_threshold: 默认优先级阈值
            default_zone_strategy: 默认班组区域策略
        """
        self.solve_timeout = solve_timeout
        self.default_priority_threshold = default_priority_threshold
        self.default_zone_strategy = default_zone_strategy

    def __repr__(self):
        return (
            f"Config(solve_timeout={self.solve_timeout}, "
            f"default_priority_threshold={self.default_priority_threshold}, "
            f"default_zone_strategy='{self.default_zone_strategy}')"
        )


def load_config(config_path: Optional[str] = None) -> Config:
    """从环境变量或 .env 文件加载配置

    Args:
        config_path: 可选的 .env 文件路径

    Returns:
        Config: 配置对象
    """
    # 如果有 dotenv 且未指定路径，尝试查找 .env 文件
    if HAS_DOTENV:
        if config_path:
            load_dotenv(config_path)
        else:
            #尝试在项目根目录和父目录查找 .env
            env_path = find_dotenv()
            if env_path:
                load_dotenv(env_path)

    # 从环境变量读取配置
    solve_timeout = int(os.getenv("SOLVE_TIMEOUT", "300"))
    default_priority_threshold = int(os.getenv("DEFAULT_PRIORITY_THRESHOLD", "2"))
    default_zone_strategy = os.getenv("DEFAULT_ZONE_STRATEGY", "strict")

    # 验证区域策略
    if default_zone_strategy not in ("strict", "relaxed"):
        default_zone_strategy = "strict"

    return Config(
        solve_timeout=solve_timeout,
        default_priority_threshold=default_priority_threshold,
        default_zone_strategy=default_zone_strategy
    )


# 全局默认配置实例
_default_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局默认配置（单例模式）"""
    global _default_config
    if _default_config is None:
        _default_config = load_config()
    return _default_config


def reset_config() -> None:
    """重置全局配置（主要用于测试）"""
    global _default_config
    _default_config = None