"""
告警规则引擎模块
用于配置、管理和加载影像危急值告警规则
"""

from .rule_loader import RuleLoader
from .alert import AlertRecord
from .trigger import should_trigger, severity_score, calculate_alert_from_inference
from .formatter import (
    format_alert,
    format_alert_table,
    format_alert_table_header,
    format_alert_row,
    format_stats,
    generate_alerts,
    alert_summary,
    severity_color,
)

__all__ = [
    "RuleLoader",
    "AlertRecord",
    "should_trigger",
    "severity_score",
    "calculate_alert_from_inference",
    "format_alert",
    "format_alert_table",
    "format_alert_table_header",
    "format_alert_row",
    "format_stats",
    "generate_alerts",
    "alert_summary",
    "severity_color",
]