# 告警记录数据类
# 定义告警记录的数据结构

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class AlertRecord:
    """影像危急值告警记录"""

    exam_id: str                           # 检查ID
    patient_id: str                        # 患者ID
    exam_type: str                         # 检查类型
    dept_name: str                         # 科室名称
    doctor_id: str                         # 医生ID
    doctor_name: Optional[str] = None      # 医生姓名（可选）
    posterior_prob: float = 0.0           # 后验概率 P(未确认|elapsed)
    risk_level: str = "low"                # 风险等级：low/medium/high/critical
    severity_score: float = 0.0            # 综合告警分数
    issued_at: str = ""                    # LIS发布时间
    elapsed_minutes: float = 0.0           # 已流逝时间（分钟）
    message: str = ""                      # 告警消息文本
    alert_time: Optional[str] = None       # 告警触发时间

    # 额外信息
    critical_value: str = ""               # 危急值类型
    dept_priority: int = 5                 # 科室优先级
    exam_severity: int = 5                 # 检查严重程度
    distribution: str = "exponential"      # 所用分布类型
    confirmed_at: Optional[str] = None     # 确认时间（如果已确认）

    def __post_init__(self):
        """数据验证和初始化"""
        # 确保后验概率在 [0, 1] 范围内
        self.posterior_prob = max(0.0, min(1.0, self.posterior_prob))

        # 确保告警触发时间存在
        if self.alert_time is None:
            self.alert_time = datetime.now().isoformat()

        # 生成默认消息
        if not self.message:
            self.message = self._generate_message()

    def _generate_message(self) -> str:
        """生成告警消息"""
        risk_text = {
            "low": "低风险",
            "medium": "中等风险",
            "high": "高风险",
            "critical": "极高高风险"
        }.get(self.risk_level, "未知风险")

        return (
            f"【{self.exam_type}】{self.critical_value}危急值"
            f"已发布{self.elapsed_minutes:.0f}分钟未确认，"
            f"后验概率{self.posterior_prob:.2%}，{risk_text}"
        )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "exam_id": self.exam_id,
            "patient_id": self.patient_id,
            "exam_type": self.exam_type,
            "dept_name": self.dept_name,
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor_name,
            "posterior_prob": round(self.posterior_prob, 4),
            "risk_level": self.risk_level,
            "severity_score": round(self.severity_score, 2),
            "issued_at": self.issued_at,
            "elapsed_minutes": round(self.elapsed_minutes, 1),
            "message": self.message,
            "alert_time": self.alert_time,
            "critical_value": self.critical_value,
            "dept_priority": self.dept_priority,
            "exam_severity": self.exam_severity,
            "distribution": self.distribution,
            "confirmed_at": self.confirmed_at,
        }

    @classmethod
    def from_inference_result(
        cls,
        inference_result: dict,
        risk_level: str,
        severity_score: float,
        message: str = ""
    ) -> "AlertRecord":
        """
        从推断结果创建告警记录

        Args:
            inference_result: 推断结果字典
            risk_level: 风险等级
            severity_score: 综合告警分数
            message: 自定义消息（可选）

        Returns:
            AlertRecord 实例
        """
        return cls(
            exam_id=inference_result.get("exam_id", ""),
            patient_id=inference_result.get("patient_id", ""),
            exam_type=inference_result.get("exam_type", ""),
            dept_name=inference_result.get("dept_name", ""),
            doctor_id=inference_result.get("doctor_id", ""),
            posterior_prob=inference_result.get("posterior_prob", 0.0),
            risk_level=risk_level,
            severity_score=severity_score,
            issued_at=inference_result.get("issued_at", ""),
            elapsed_minutes=inference_result.get("elapsed_minutes", 0.0),
            message=message,
            critical_value=inference_result.get("critical_value", ""),
            distribution=inference_result.get("distribution", "exponential"),
        )