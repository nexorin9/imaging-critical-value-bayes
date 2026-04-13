"""
rule_loader 模块的单元测试
"""

import os
import sys
import tempfile
import pytest
import yaml

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.alert_engine.rule_loader import RuleLoader, create_rule_loader


class TestRuleLoader:
    """RuleLoader 类的单元测试"""

    @pytest.fixture
    def sample_config(self):
        """创建临时配置文件"""
        config = {
            "default": {
                "threshold": 0.35,
                "min_wait_minutes": 20,
                "max_wait_minutes": 300,
                "dept_thresholds": {
                    "放射科": 0.25,
                    "急诊科": 0.4
                }
            },
            "dept_priority": {
                "放射科": 10,
                "CT室": 10,
                "超声科": 8,
                "急诊科": 9
            },
            "exam_severity": {
                "头颅CT": 10,
                "头颅MRI": 10,
                "腹部CT": 9,
                "心电图": 7
            },
            "risk_thresholds": {
                "extremely_high": 0.90,
                "high": 0.70,
                "medium": 0.50,
                "low": 0.0
            },
            "cooldown_minutes": 45
        }
        return config

    @pytest.fixture
    def temp_config_file(self, sample_config):
        """创建临时配置文件并返回路径"""
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".yaml",
            delete=False,
            encoding="utf-8"
        ) as f:
            yaml.dump(sample_config, f)
            temp_path = f.name
        yield temp_path
        # 清理
        os.unlink(temp_path)

    def test_load_default_config(self):
        """测试加载默认配置文件"""
        loader = RuleLoader()
        assert loader.default_threshold == 0.3
        assert loader.default_min_wait_minutes == 15
        assert loader.default_max_wait_minutes == 240

    def test_load_custom_config(self, temp_config_file):
        """测试加载自定义配置文件"""
        loader = RuleLoader(config_path=temp_config_file)
        assert loader.default_threshold == 0.35
        assert loader.default_min_wait_minutes == 20
        assert loader.default_max_wait_minutes == 300

    def test_file_not_found(self):
        """测试配置文件不存在时抛出异常"""
        with pytest.raises(FileNotFoundError):
            RuleLoader(config_path="/nonexistent/path/rules.yaml")

    def test_get_threshold_with_dept_specific(self, temp_config_file):
        """测试获取科室特定阈值"""
        loader = RuleLoader(config_path=temp_config_file)

        # 有特定配置的科室
        assert loader.get_threshold("放射科") == 0.25
        assert loader.get_threshold("急诊科") == 0.4

        # 无特定配置的科室，返回默认值
        assert loader.get_threshold("内科") == 0.35

    def test_get_severity_existing(self, temp_config_file):
        """测试获取已配置的检查类型严重程度"""
        loader = RuleLoader(config_path=temp_config_file)

        assert loader.get_severity("头颅CT") == 10
        assert loader.get_severity("头颅MRI") == 10
        assert loader.get_severity("腹部CT") == 9
        assert loader.get_severity("心电图") == 7

    def test_get_severity_default(self, temp_config_file):
        """测试获取未配置的检查类型严重程度（返回默认值5）"""
        loader = RuleLoader(config_path=temp_config_file)
        assert loader.get_severity("未知检查") == 5
        assert loader.get_severity("") == 5

    def test_get_dept_priority_existing(self, temp_config_file):
        """测试获取已配置的科室优先级"""
        loader = RuleLoader(config_path=temp_config_file)

        assert loader.get_dept_priority("放射科") == 10
        assert loader.get_dept_priority("CT室") == 10
        assert loader.get_dept_priority("急诊科") == 9
        assert loader.get_dept_priority("超声科") == 8

    def test_get_dept_priority_default(self, temp_config_file):
        """测试获取未配置的科室优先级（返回默认值5）"""
        loader = RuleLoader(config_path=temp_config_file)
        assert loader.get_dept_priority("未知科室") == 5

    def test_get_risk_level(self, temp_config_file):
        """测试风险等级判定"""
        loader = RuleLoader(config_path=temp_config_file)

        # 使用自定义阈值: extremely_high=0.90, high=0.70, medium=0.50
        assert loader.get_risk_level(0.95) == "extremely_high"
        assert loader.get_risk_level(0.90) == "extremely_high"
        assert loader.get_risk_level(0.80) == "high"
        assert loader.get_risk_level(0.70) == "high"
        assert loader.get_risk_level(0.60) == "medium"
        assert loader.get_risk_level(0.50) == "medium"
        assert loader.get_risk_level(0.30) == "low"
        assert loader.get_risk_level(0.0) == "low"

    def test_get_risk_level_default_thresholds(self):
        """测试默认配置的风险等级判定"""
        loader = RuleLoader()

        # 使用默认阈值: extremely_high=0.85, high=0.60, medium=0.40
        assert loader.get_risk_level(0.90) == "extremely_high"
        assert loader.get_risk_level(0.85) == "extremely_high"
        assert loader.get_risk_level(0.70) == "high"
        assert loader.get_risk_level(0.60) == "high"
        assert loader.get_risk_level(0.50) == "medium"
        assert loader.get_risk_level(0.40) == "medium"
        assert loader.get_risk_level(0.30) == "low"

    def test_get_cooldown_minutes(self, temp_config_file):
        """测试获取告警冷却时间"""
        loader = RuleLoader(config_path=temp_config_file)
        assert loader.get_cooldown_minutes() == 45

    def test_get_cooldown_minutes_default(self):
        """测试获取默认告警冷却时间"""
        loader = RuleLoader()
        assert loader.get_cooldown_minutes() == 30

    def test_get_all_config(self, temp_config_file):
        """测试获取完整配置"""
        loader = RuleLoader(config_path=temp_config_file)
        config = loader.get_all_config()

        assert "default" in config
        assert "dept_priority" in config
        assert "exam_severity" in config
        assert config["default"]["threshold"] == 0.35

    def test_create_rule_loader_function(self, temp_config_file):
        """测试便捷创建函数"""
        loader = create_rule_loader(temp_config_file)
        assert isinstance(loader, RuleLoader)
        assert loader.default_threshold == 0.35


class TestRuleLoaderEdgeCases:
    """RuleLoader 边界情况测试"""

    def test_empty_dept_name(self):
        """测试空科室名称"""
        loader = RuleLoader()
        # 空字符串应该返回默认值
        assert loader.get_threshold("") == loader.default_threshold
        assert loader.get_dept_priority("") == 5

    def test_special_characters_in_dept_name(self):
        """测试科室名称包含特殊字符"""
        loader = RuleLoader()
        # 应该能正常处理，不抛出异常
        loader.get_threshold("放射科-CT室")
        loader.get_severity("头颅 CT (平扫)")

    def test_probability_boundaries(self):
        """测试概率边界值"""
        loader = RuleLoader()

        # 边界值 0 和 1
        assert loader.get_risk_level(0.0) == "low"
        assert loader.get_risk_level(1.0) == "extremely_high"

        # 负数和大于1的值（应该也能处理）
        assert loader.get_risk_level(-0.1) == "low"
        assert loader.get_risk_level(1.5) == "extremely_high"
