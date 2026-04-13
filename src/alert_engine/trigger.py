# 告警触发判断模块
# 判断是否触发告警，计算综合告警分数

from typing import Optional

from .alert import AlertRecord
from .rule_loader import RuleLoader


def should_trigger(
    infer_record: dict,
    rule_loader: RuleLoader,
    min_wait_override: Optional[int] = None
) -> tuple[bool, str]:
    """
    判断是否触发告警

    触发条件:
    1. 后验概率 > 阈值
    2. 已流逝时间 >= 最小等待时间

    Args:
        infer_record: 推断结果字典，包含:
            - exam_id: 检查ID
            - dept_name: 科室名称
            - posterior_prob: 后验概率
            - elapsed_minutes: 已流逝时间
            - exam_type: 检查类型
        rule_loader: 规则加载器
        min_wait_override: 最小等待时间覆盖值（可选）

    Returns:
        tuple[bool, str]: (是否触发, 原因说明)
    """
    dept_name = infer_record.get("dept_name", "")
    exam_type = infer_record.get("exam_type", "")
    posterior_prob = infer_record.get("posterior_prob", 0.0)
    elapsed_minutes = infer_record.get("elapsed_minutes", 0.0)

    # 获取科室特定阈值
    threshold = rule_loader.get_threshold(dept_name)
    min_wait = min_wait_override if min_wait_override is not None else rule_loader.default_min_wait_minutes

    # 检查是否超过最小等待时间
    if elapsed_minutes < min_wait:
        return False, f"等待时间{elapsed_minutes:.0f}分钟 < 最小等待{min_wait}分钟"

    # 检查后验概率是否超过阈值
    if posterior_prob <= threshold:
        return False, f"后验概率{posterior_prob:.4f} <= 阈值{threshold:.4f}"

    # 获取风险等级
    risk_level = rule_loader.get_risk_level(posterior_prob)

    return True, f"触发告警: {risk_level}风险"


def severity_score(
    posterior_prob: float,
    exam_type_severity: int,
    elapsed_minutes: float,
    dept_priority: int = 5,
    max_elapsed_minutes: int = 240
) -> float:
    """
    计算综合告警分数

    综合分数 = 后验概率权重 * 后验概率
            + 严重程度权重 * 标准化严重程度
            + 科室优先级权重 * 标准化科室优先级
            + 时间紧迫性权重 * 时间紧迫性

    分数范围: 0-100

    Args:
        posterior_prob: 后验概率 (0-1)
        exam_type_severity: 检查类型严重程度 (1-10)
        elapsed_minutes: 已流逝时间（分钟）
        dept_priority: 科室优先级 (1-10)
        max_elapsed_minutes: 最大流逝时间（用于归一化）

    Returns:
        float: 综合告警分数 (0-100)
    """
    # 权重配置
    WEIGHT_POSTERIOR = 0.40
    WEIGHT_SEVERITY = 0.25
    WEIGHT_DEPT = 0.15
    WEIGHT_TIME = 0.20

    # 归一化各维度到 [0, 1]
    norm_posterior = max(0.0, min(1.0, posterior_prob))
    norm_severity = max(0.0, min(1.0, exam_type_severity / 10.0))
    norm_dept = max(0.0, min(1.0, dept_priority / 10.0))
    norm_time = max(0.0, min(1.0, elapsed_minutes / max_elapsed_minutes))

    # 时间紧迫性（非线性，随着时间增加紧迫性增加更快）
    time_urgency = norm_time ** 0.7  # 次线性，让时间因素更敏感

    # 综合分数
    score = (
        WEIGHT_POSTERIOR * norm_posterior +
        WEIGHT_SEVERITY * norm_severity +
        WEIGHT_DEPT * norm_dept +
        WEIGHT_TIME * time_urgency
    ) * 100

    return round(score, 2)


def calculate_alert_from_inference(
    infer_record: dict,
    rule_loader: RuleLoader
) -> tuple[Optional[AlertRecord], str]:
    """
    从推断结果计算告警记录

    Args:
        infer_record: 推断结果字典
        rule_loader: 规则加载器

    Returns:
        tuple[AlertRecord | None, str]: (告警记录或None, 触发原因)
    """
    dept_name = infer_record.get("dept_name", "")
    exam_type = infer_record.get("exam_type", "")

    # 检查是否应该触发
    should_alert, reason = should_trigger(infer_record, rule_loader)

    if not should_alert:
        return None, reason

    # 获取科室优先级和检查严重程度
    dept_priority = rule_loader.get_dept_priority(dept_name)
    exam_severity = rule_loader.get_severity(exam_type)

    # 计算综合告警分数
    posterior_prob = infer_record.get("posterior_prob", 0.0)
    elapsed_minutes = infer_record.get("elapsed_minutes", 0.0)
    score = severity_score(
        posterior_prob,
        exam_severity,
        elapsed_minutes,
        dept_priority
    )

    # 获取风险等级
    risk_level = rule_loader.get_risk_level(posterior_prob)

    # 创建告警记录
    alert = AlertRecord(
        exam_id=infer_record.get("exam_id", ""),
        patient_id=infer_record.get("patient_id", ""),
        exam_type=exam_type,
        dept_name=dept_name,
        doctor_id=infer_record.get("doctor_id", ""),
        posterior_prob=posterior_prob,
        risk_level=risk_level,
        severity_score=score,
        issued_at=infer_record.get("issued_at", ""),
        elapsed_minutes=elapsed_minutes,
        critical_value=infer_record.get("critical_value", ""),
        dept_priority=dept_priority,
        exam_severity=exam_severity,
        distribution=infer_record.get("distribution", "exponential"),
    )

    return alert, reason