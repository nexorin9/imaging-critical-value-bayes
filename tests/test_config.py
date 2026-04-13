# tests/test_config.py
"""
配置模块单元测试
测试配置加载、环境变量覆盖、默认值等
"""

import os
import tempfile
from pathlib import Path

import pytest

# 确保项目根目录在 path 中
import sys

sys_path = Path(__file__).parent.parent
if str(sys_path) not in sys.path:
    sys.path.insert(0, str(sys_path))


class TestConfigDefaults:
    """测试配置默认值"""

    def test_default_data_dir(self):
        """测试默认数据目录"""
        from src.config import Config

        # 创建新实例（不使用全局 config 以避免 .env 影响）
        cfg = Config()

        assert cfg.DATA_DIR == Path("./data")
        assert isinstance(cfg.DATA_DIR, Path)

    def test_default_api_port(self):
        """测试默认 API 端口"""
        from src.config import Config

        cfg = Config()
        assert cfg.API_PORT == 5000

    def test_default_alert_threshold(self):
        """测试默认告警阈值"""
        from src.config import Config

        cfg = Config()
        assert cfg.ALERT_THRESHOLD == 0.3
        assert 0.0 <= cfg.ALERT_THRESHOLD <= 1.0

    def test_default_priors_dir(self):
        """测试默认先验参数目录"""
        from src.config import Config

        cfg = Config()
        assert cfg.PRIORS_DIR == Path("./data/priors")

    def test_risk_level_thresholds(self):
        """测试风险等级阈值配置"""
        from src.config import Config

        cfg = Config()
        thresholds = cfg.RISK_LEVEL_THRESHOLDS

        assert "low" in thresholds
        assert "medium" in thresholds
        assert "high" in thresholds
        assert "critical" in thresholds

        # 验证阈值递增
        assert thresholds["low"] < thresholds["medium"]
        assert thresholds["medium"] < thresholds["high"]
        assert thresholds["high"] <= 1.0


class TestConfigEnvOverride:
    """测试环境变量覆盖"""

    def test_env_override_data_dir(self, tmp_path):
        """测试 DATA_DIR 环境变量覆盖"""
        data_dir = tmp_path / "custom_data"

        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".env") as f:
            f.write(f"DATA_DIR={data_dir}\n")
            env_path = f.name

        try:
            # 清除可能存在的旧配置
            import importlib

            import src.config

            # 重新加载模块以读取新的 .env
            os.environ["DATA_DIR"] = str(data_dir)
            importlib.reload(src.config)

            from src.config import Config

            cfg = Config()
            assert cfg.DATA_DIR == data_dir
        finally:
            os.unlink(env_path)
            if "DATA_DIR" in os.environ:
                del os.environ["DATA_DIR"]
            importlib.reload(src.config)

    def test_env_override_api_port(self):
        """测试 API_PORT 环境变量覆盖"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".env") as f:
            f.write("API_PORT=8080\n")
            env_path = f.name

        try:
            os.environ["API_PORT"] = "8080"

            import importlib

            import src.config

            importlib.reload(src.config)

            from src.config import Config

            cfg = Config()
            assert cfg.API_PORT == 8080
        finally:
            os.unlink(env_path)
            if "API_PORT" in os.environ:
                del os.environ["API_PORT"]
            importlib.reload(src.config)

    def test_env_override_alert_threshold(self):
        """测试 ALERT_THRESHOLD 环境变量覆盖"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".env") as f:
            f.write("ALERT_THRESHOLD=0.5\n")
            env_path = f.name

        try:
            os.environ["ALERT_THRESHOLD"] = "0.5"

            import importlib

            import src.config

            importlib.reload(src.config)

            from src.config import Config

            cfg = Config()
            assert cfg.ALERT_THRESHOLD == 0.5
        finally:
            os.unlink(env_path)
            if "ALERT_THRESHOLD" in os.environ:
                del os.environ["ALERT_THRESHOLD"]
            importlib.reload(src.config)


class TestConfigToDict:
    """测试配置转字典"""

    def test_to_dict_contains_all_fields(self):
        """测试 to_dict 包含所有必要字段"""
        from src.config import Config

        cfg = Config()
        d = cfg.to_dict()

        required_fields = [
            "DATA_DIR",
            "API_PORT",
            "API_HOST",
            "ALERT_THRESHOLD",
            "PRIOR_DIR",
            "MIN_WAIT_MINUTES",
        ]

        for field in required_fields:
            assert field in d, f"Missing field: {field}"

    def test_to_dict_returns_strings_for_paths(self):
        """测试 to_dict 对路径返回字符串"""
        from src.config import Config

        cfg = Config()
        d = cfg.to_dict()

        assert isinstance(d["DATA_DIR"], str)
        assert isinstance(d["PRIOR_DIR"], str)


class TestConfigFromEnv:
    """测试 from_env 工厂方法"""

    def test_from_env_returns_config_instance(self):
        """测试 from_env 返回 Config 实例"""
        from src.config import Config

        cfg = Config.from_env()
        assert isinstance(cfg, Config)
        assert cfg.API_PORT == 5000
