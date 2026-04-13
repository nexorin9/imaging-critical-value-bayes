"""
告警规则加载器
负责从YAML配置文件加载和解析告警规则
"""

import os
import yaml
from typing import Dict, Any, Optional


class RuleLoader:
    """告警规则加载器类"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化规则加载器

        Args:
            config_path: 规则配置文件路径，默认为 None（使用模块内的 rules.yaml）
        """
        if config_path is None:
            # 默认使用当前目录下的 rules.yaml
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(current_dir, "rules.yaml")

        self.config_path = config_path
        self._config: Dict[str, Any] = {}
        self._load_config()

    def _load_config(self) -> None:
        """加载并解析YAML配置文件"""
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"规则配置文件不存在: {self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f)

        self._validate_config()

    def _validate_config(self) -> None:
        """验证配置文件结构"""
        required_keys = ["default", "dept_priority", "exam_severity"]
        for key in required_keys:
            if key not in self._config:
                raise ValueError(f"配置文件缺少必需键: {key}")

    @property
    def default_threshold(self) -> float:
        """获取默认告警阈值"""
        return self._config.get("default", {}).get("threshold", 0.3)

    @property
    def default_min_wait_minutes(self) -> int:
        """获取默认最小等待时间（分钟）"""
        return self._config.get("default", {}).get("min_wait_minutes", 15)

    @property
    def default_max_wait_minutes(self) -> int:
        """获取默认最大等待时间（分钟）"""
        return self._config.get("default", {}).get("max_wait_minutes", 240)

    def get_threshold(self, dept_name: str) -> float:
        """
        获取科室特定告警阈值

        Args:
            dept_name: 科室名称

        Returns:
            科室特定的告警阈值，如果未配置则返回默认值
        """
        # 先检查是否有科室特定配置
        dept_configs = self._config.get("default", {}).get("dept_thresholds", {})
        if dept_name in dept_configs:
            return dept_configs[dept_name]

        # 返回默认阈值
        return self.default_threshold

    def get_severity(self, exam_type: str) -> int:
        """
        获取检查类型严重程度

        Args:
            exam_type: 检查类型名称

        Returns:
            严重程度分数（1-10），如果未配置则返回5（中等）
        """
        exam_severity = self._config.get("exam_severity", {})
        return exam_severity.get(exam_type, 5)

    def get_dept_priority(self, dept_name: str) -> int:
        """
        获取科室优先级

        Args:
            dept_name: 科室名称

        Returns:
            优先级分数（数值越高优先级越高），如果未配置则返回5
        """
        dept_priority = self._config.get("dept_priority", {})
        return dept_priority.get(dept_name, 5)

    def get_risk_level(self, posterior_prob: float) -> str:
        """
        根据后验概率确定风险等级

        Args:
            posterior_prob: 后验概率（0-1）

        Returns:
            风险等级：extremely_high, high, medium, low
        """
        thresholds = self._config.get("risk_thresholds", {
            "extremely_high": 0.85,
            "high": 0.60,
            "medium": 0.40,
            "low": 0.0
        })

        if posterior_prob >= thresholds.get("extremely_high", 0.85):
            return "extremely_high"
        elif posterior_prob >= thresholds.get("high", 0.60):
            return "high"
        elif posterior_prob >= thresholds.get("medium", 0.40):
            return "medium"
        else:
            return "low"

    def get_cooldown_minutes(self) -> int:
        """获取告警冷却时间（分钟）"""
        return self._config.get("cooldown_minutes", 30)

    def get_all_config(self) -> Dict[str, Any]:
        """获取完整配置字典"""
        return self._config.copy()


# 便捷函数：创建默认规则加载器
def create_rule_loader(config_path: Optional[str] = None) -> RuleLoader:
    """
    创建规则加载器实例

    Args:
        config_path: 可选的配置文件路径

    Returns:
        RuleLoader 实例
    """
    return RuleLoader(config_path)