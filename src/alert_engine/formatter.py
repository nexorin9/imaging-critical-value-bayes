# 告警格式化模块
# 负责将告警记录格式化为可读输出

from typing import List, Optional

from .alert import AlertRecord


# ANSI 颜色代码（Windows 兼容）
class Colors:
    """终端颜色"""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    # 风险等级颜色
    RED = "\033[91m"
    YELLOW = "\033[93m"
    GREEN = "\033[92m"
    BLUE = "\033[94m"
    WHITE = "\033[97m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"

    # 背景色
    BG_RED = "\033[41m"
    BG_YELLOW = "\033[43m"
    BG_GREEN = "\033[42m"


def severity_color(risk_level: str) -> str:
    """
    根据风险等级返回颜色

    Args:
        risk_level: 风险等级 (low/medium/high/critical)

    Returns:
        ANSI 颜色代码
    """
    colors = {
        "low": Colors.GREEN,
        "medium": Colors.YELLOW,
        "high": Colors.RED,
        "critical": Colors.BOLD + Colors.RED,
    }
    return colors.get(risk_level.lower(), Colors.WHITE)


def format_alert(alert: AlertRecord, use_color: bool = True) -> str:
    """
    格式化单条告警为可读字符串

    Args:
        alert: 告警记录
        use_color: 是否使用颜色

    Returns:
        str: 格式化后的告警字符串
    """
    color = severity_color(alert.risk_level) if use_color else ""
    reset = Colors.RESET if use_color else ""

    # 风险等级中文
    risk_text = {
        "low": "低风险",
        "medium": "中风险",
        "high": "高风险",
        "critical": "极高风险"
    }.get(alert.risk_level, "未知")

    # 格式化时间
    if alert.elapsed_minutes < 60:
        time_text = f"{alert.elapsed_minutes:.0f}分钟"
    elif alert.elapsed_minutes < 1440:
        hours = alert.elapsed_minutes / 60
        time_text = f"{hours:.1f}小时"
    else:
        days = alert.elapsed_minutes / 1440
        time_text = f"{days:.1f}天"

    # 科室和医生
    dept_doc = f"{alert.dept_name}"
    if alert.doctor_name:
        dept_doc += f" - {alert.doctor_name}"
    elif alert.doctor_id:
        dept_doc += f" ({alert.doctor_id})"

    lines = [
        f"{color}{'=' * 60}{reset}",
        f"{color}【告警】{alert.exam_type} - {alert.critical_value}{reset}",
        f"  患者ID: {alert.patient_id}",
        f"  科室/医生: {dept_doc}",
        f"  风险等级: {color}{risk_text}{reset} (分数: {alert.severity_score:.1f})",
        f"  后验概率: {color}{alert.posterior_prob:.2%}{reset}",
        f"  已等待: {color}{time_text}{reset}",
        f"  检查ID: {alert.exam_id}",
        f"  发布时间: {alert.issued_at}",
        f"  消息: {alert.message}",
        f"{color}{'=' * 60}{reset}",
    ]

    return "\n".join(lines)


def format_alert_table_header(use_color: bool = True) -> str:
    """
    格式化告警表格表头

    Args:
        use_color: 是否使用颜色

    Returns:
        str: 表头字符串
    """
    color = Colors.BOLD + Colors.CYAN if use_color else ""
    reset = Colors.RESET if use_color else ""

    return (
        f"{color}"
        f"{'检查ID':<14} {'患者ID':<10} {'检查类型':<10} "
        f"{'科室':<8} {'风险':<6} {'后验概率':<10} "
        f"{'等待时间':<10} {'分数':<6}"
        f"{reset}"
    )


def format_alert_row(alert: AlertRecord, use_color: bool = True) -> str:
    """
    格式化单条告警为表格行

    Args:
        alert: 告警记录
        use_color: 是否使用颜色

    Returns:
        str: 表格行字符串
    """
    color = severity_color(alert.risk_level) if use_color else ""
    reset = Colors.RESET if use_color else ""

    # 格式化等待时间
    if alert.elapsed_minutes < 60:
        time_text = f"{alert.elapsed_minutes:.0f}min"
    elif alert.elapsed_minutes < 1440:
        time_text = f"{alert.elapsed_minutes / 60:.1f}h"
    else:
        time_text = f"{alert.elapsed_minutes / 1440:.1f}d"

    # 风险等级缩写
    risk_abbr = {
        "low": "低",
        "medium": "中",
        "high": "高",
        "critical": "极高"
    }.get(alert.risk_level, "?")

    return (
        f"{color}"
        f"{alert.exam_id:<14} {alert.patient_id:<10} {alert.exam_type:<10} "
        f"{alert.dept_name:<8} {risk_abbr:<6} {alert.posterior_prob:<10.2%} "
        f"{time_text:<10} {alert.severity_score:<6.1f}"
        f"{reset}"
    )


def format_alert_table(alerts: List[AlertRecord], use_color: bool = True) -> str:
    """
    格式化告警列表为表格

    Args:
        alerts: 告警记录列表
        use_color: 是否使用颜色

    Returns:
        str: 表格字符串
    """
    if not alerts:
        return "无告警记录"

    header = format_alert_table_header(use_color)
    separator = "-" * len(header.replace(Colors.BOLD + Colors.CYAN, "").replace(Colors.RESET, ""))

    rows = [format_alert_row(a, use_color) for a in alerts]

    return "\n".join([header, separator] + rows)


def format_stats(stats: dict, use_color: bool = True) -> str:
    """
    格式化统计摘要为 ASCII 图形

    Args:
        stats: 统计字典
        use_color: 是否使用颜色

    Returns:
        str: 格式化后的统计字符串
    """
    color = Colors.BOLD if use_color else ""
    reset = Colors.RESET if use_color else ""

    total = stats.get("total", 0)
    risk_counts = stats.get("risk_distribution", {})
    dept_counts = stats.get("dept_distribution", {})

    # 风险分布
    risk_lines = ["\n风险分布:"]
    max_count = max(risk_counts.values()) if risk_counts else 1

    risk_bars = {
        "critical": ("极高高风险", Colors.RED),
        "high": ("高风险", Colors.YELLOW),
        "medium": ("中风险", Colors.BLUE),
        "low": ("低风险", Colors.GREEN),
    }

    for level, (label, clr) in risk_bars.items():
        count = risk_counts.get(level, 0)
        pct = (count / total * 100) if total > 0 else 0
        bar_len = int((count / max_count) * 20) if max_count > 0 else 0
        bar = "█" * bar_len
        color_code = clr if use_color else ""
        risk_lines.append(
            f"  {color_code}{label}: {count} ({pct:.1f}%) {bar}{reset}"
        )

    # 科室分布
    dept_lines = ["\n科室分布:"]
    if dept_counts:
        max_dept_count = max(dept_counts.values())
        sorted_depts = sorted(dept_counts.items(), key=lambda x: x[1], reverse=True)[:5]

        for dept, count in sorted_depts:
            pct = (count / total * 100) if total > 0 else 0
            bar_len = int((count / max_dept_count) * 20) if max_dept_count > 0 else 0
            bar = "▓" * bar_len
            dept_lines.append(
                f"  {dept}: {count} ({pct:.1f}%) {bar}"
            )
    else:
        dept_lines.append("  无数据")

    # 整体统计
    summary = [
        f"\n{color}{'=' * 40}{reset}",
        f"{color}告警统计摘要{reset}",
        f"  总告警数: {color}{total}{reset}",
        f"  未处理: {color}{stats.get('unhandled', 0)}{reset}",
        f"  已确认: {color}{stats.get('handled', 0)}{reset}",
    ]

    return "\n".join(summary + risk_lines + dept_lines + [f"{color}{'=' * 40}{reset}"])


def generate_alerts(
    inference_results: List[dict],
    rule_loader
) -> List[AlertRecord]:
    """
    从推断结果生成告警列表

    Args:
        inference_results: 推断结果列表
        rule_loader: 规则加载器

    Returns:
        List[AlertRecord]: 告警记录列表
    """
    from .trigger import calculate_alert_from_inference

    alerts = []
    for infer_result in inference_results:
        alert, reason = calculate_alert_from_inference(infer_result, rule_loader)
        if alert is not None:
            alerts.append(alert)

    # 按严重分数降序排列
    alerts.sort(key=lambda x: x.severity_score, reverse=True)

    return alerts


def alert_summary(alerts: List[AlertRecord]) -> dict:
    """
    生成告警统计摘要

    Args:
        alerts: 告警列表

    Returns:
        dict: 统计摘要字典
    """
    if not alerts:
        return {
            "total": 0,
            "risk_distribution": {},
            "dept_distribution": {},
            "unhandled": 0,
            "handled": 0,
            "avg_score": 0.0,
            "max_score": 0.0,
        }

    # 风险等级分布
    risk_counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    for alert in alerts:
        risk_counts[alert.risk_level] = risk_counts.get(alert.risk_level, 0) + 1

    # 科室分布
    dept_counts = {}
    for alert in alerts:
        dept_counts[alert.dept_name] = dept_counts.get(alert.dept_name, 0) + 1

    # 分数统计
    scores = [a.severity_score for a in alerts]
    avg_score = sum(scores) / len(scores) if scores else 0.0
    max_score = max(scores) if scores else 0.0

    return {
        "total": len(alerts),
        "risk_distribution": risk_counts,
        "dept_distribution": dept_counts,
        "unhandled": len(alerts),  # 简化版，假设都未处理
        "handled": 0,
        "avg_score": round(avg_score, 2),
        "max_score": max_score,
    }