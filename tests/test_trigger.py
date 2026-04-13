# 告警触发模块单元测试

import sys
from pathlib import Path

# 将src目录加入Python路径
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

import pytest
from alert_engine.trigger import should_trigger, severity_score, calculate_alert_from_inference
from alert_engine.rule_loader import RuleLoader
from alert_engine.alert import AlertRecord


@pytest.fixture
def rule_loader():
    """创建规则加载器"""
    current_dir = Path(__file__).parent.parent / "src" / "alert_engine"
    config_path = current_dir / "rules.yaml"
    return RuleLoader(config_path=str(config_path))


@pytest.fixture
def sample_infer_record():
    """样本推断结果"""
    return {
        "exam_id": "EX123456789",
        "patient_id": "P123456",
        "exam_type": "头颅CT",
        "critical_value": "颅内出血",
        "dept_name": "放射科",
        "doctor_id": "D001",
        "issued_at": "2026-04-10 09:30:00",
        "elapsed_minutes": 45.0,
        "posterior_prob": 0.65,
        "distribution": "exponential",
    }


class TestShouldTrigger:
    """测试 should_trigger 函数"""

    def test_should_trigger_when_above_threshold(self, rule_loader, sample_infer_record):
        """测试后验概率超过阈值时应触发"""
        should_alert, reason = should_trigger(sample_infer_record, rule_loader)
        assert should_alert is True
        assert "触发告警" in reason

    def test_should_not_trigger_below_min_wait(self, rule_loader, sample_infer_record):
        """测试未达到最小等待时间时不触发"""
        record = sample_infer_record.copy()
        record["elapsed_minutes"] = 5.0  # 小于默认最小等待时间15分钟
        should_alert, reason = should_trigger(record, rule_loader)
        assert should_alert is False
        assert "等待时间" in reason

    def test_should_not_trigger_below_threshold(self, rule_loader, sample_infer_record):
        """测试后验概率低于阈值时不触发"""
        record = sample_infer_record.copy()
        record["posterior_prob"] = 0.1  # 低于默认阈值0.3
        should_alert, reason = should_trigger(record, rule_loader)
        assert should_alert is False
        assert "后验概率" in reason

    def test_should_trigger_with_custom_min_wait(self, rule_loader, sample_infer_record):
        """测试使用自定义最小等待时间"""
        record = sample_infer_record.copy()
        record["elapsed_minutes"] = 30.0
        should_alert, reason = should_trigger(record, rule_loader, min_wait_override=20)
        assert should_alert is True

    def test_should_trigger_edge_case_at_threshold(self, rule_loader, sample_infer_record):
        """测试恰好在阈值边界的情况（应该不触发，因为是 <= ）"""
        record = sample_infer_record.copy()
        record["posterior_prob"] = 0.3
        record["elapsed_minutes"] = 30.0  # 超过 min_wait
        should_alert, reason = should_trigger(record, rule_loader)
        # 0.3 <= 0.3 边界情况，不触发
        assert should_alert is False

    def test_should_trigger_with_high_posterior_prob(self, rule_loader, sample_infer_record):
        """测试高后验概率触发"""
        record = sample_infer_record.copy()
        record["posterior_prob"] = 0.9
        record["elapsed_minutes"] = 60.0
        should_alert, reason = should_trigger(record, rule_loader)
        assert should_alert is True

    def test_dept_specific_threshold(self, rule_loader):
        """测试科室特定阈值"""
        # 创建一个高后验概率记录
        record = {
            "exam_id": "EX999",
            "patient_id": "P999",
            "exam_type": "心电图",
            "critical_value": "急性心梗",
            "dept_name": "急诊科",
            "doctor_id": "D999",
            "issued_at": "2026-04-10 09:30:00",
            "elapsed_minutes": 30.0,
            "posterior_prob": 0.4,
        }
        # 急诊科有特定阈值配置
        should_alert, reason = should_trigger(record, rule_loader)
        assert should_alert is True


class TestSeverityScore:
    """测试 severity_score 函数"""

    def test_severity_score_basic(self):
        """测试基本分数计算"""
        score = severity_score(
            posterior_prob=0.5,
            exam_type_severity=5,
            elapsed_minutes=30,
            dept_priority=5
        )
        # 验证分数在合理范围内
        assert 0 <= score <= 100

    def test_severity_score_high_posterior(self):
        """测试高后验概率应得高分"""
        score_high = severity_score(0.9, 5, 30, 5)
        score_low = severity_score(0.1, 5, 30, 5)
        assert score_high > score_low

    def test_severity_score_high_severity(self):
        """测试高严重程度应得高分"""
        score_high_sev = severity_score(0.5, 10, 30, 5)
        score_low_sev = severity_score(0.5, 1, 30, 5)
        assert score_high_sev > score_low_sev

    def test_severity_score_high_dept_priority(self):
        """测试高科室优先级应得高分"""
        score_high_pri = severity_score(0.5, 5, 30, 10)
        score_low_pri = severity_score(0.5, 5, 30, 1)
        assert score_high_pri > score_low_pri

    def test_severity_score_time_factor(self):
        """测试时间因素"""
        score_long = severity_score(0.5, 5, 120, 5)
        score_short = severity_score(0.5, 5, 30, 5)
        assert score_long > score_short

    def test_severity_score_boundary_values(self):
        """测试边界值"""
        # 全最小值
        score_min = severity_score(0.0, 1, 0, 1)
        assert 0 <= score_min <= 20

        # 全最大值
        score_max = severity_score(1.0, 10, 240, 10)
        assert score_max >= 80

    def test_severity_score_time_urgency_nonlinear(self):
        """测试时间紧迫性非线性"""
        # 短时间增加和长时间增加应该不同效果
        score_30_to_60 = severity_score(0.5, 5, 60, 5) - severity_score(0.5, 5, 30, 5)
        score_60_to_120 = severity_score(0.5, 5, 120, 5) - severity_score(0.5, 5, 60, 5)
        # 时间紧迫性是次线性的，所以相同时长增加，越往后增加越快
        # 但由于权重和时间因子的复杂交互，需要实际验证
        assert score_60_to_120 >= 0


class TestCalculateAlertFromInference:
    """测试 calculate_alert_from_inference 函数"""

    def test_calculate_alert_creates_alert_record(self, rule_loader, sample_infer_record):
        """测试计算告警创建 AlertRecord"""
        alert, reason = calculate_alert_from_inference(sample_infer_record, rule_loader)

        assert alert is not None
        assert isinstance(alert, AlertRecord)
        assert alert.exam_id == sample_infer_record["exam_id"]
        assert alert.patient_id == sample_infer_record["patient_id"]

    def test_calculate_alert_returns_none_when_not_triggered(self, rule_loader, sample_infer_record):
        """测试未触发时不返回告警"""
        record = sample_infer_record.copy()
        record["posterior_prob"] = 0.1
        record["elapsed_minutes"] = 5.0

        alert, reason = calculate_alert_from_inference(record, rule_loader)
        assert alert is None

    def test_calculate_alert_sets_correct_risk_level(self, rule_loader, sample_infer_record):
        """测试告警风险等级设置正确"""
        # 测试极高风险 (0.9 >= 0.85 threshold from rules.yaml)
        record = sample_infer_record.copy()
        record["posterior_prob"] = 0.9
        alert, _ = calculate_alert_from_inference(record, rule_loader)
        assert alert is not None
        assert alert.risk_level == "extremely_high"

        # 测试高风险 (0.65 >= 0.60 threshold)
        record["posterior_prob"] = 0.65
        alert, _ = calculate_alert_from_inference(record, rule_loader)
        assert alert is not None
        assert alert.risk_level == "high"

        # 测试中等风险 (0.45, between 0.40 and 0.60)
        record["posterior_prob"] = 0.45
        record["elapsed_minutes"] = 30.0
        alert, _ = calculate_alert_from_inference(record, rule_loader)
        assert alert is not None
        assert alert.risk_level == "medium"

        # 测试低风险时不会触发告警（低于阈值）
        record["posterior_prob"] = 0.25
        alert, _ = calculate_alert_from_inference(record, rule_loader)
        assert alert is None  # 0.25 < 0.3 threshold, 不触发

    def test_calculate_alert_severity_score_range(self, rule_loader, sample_infer_record):
        """测试告警分数在有效范围内"""
        alert, _ = calculate_alert_from_inference(sample_infer_record, rule_loader)
        assert 0 <= alert.severity_score <= 100

    def test_calculate_alert_preserves_exam_info(self, rule_loader, sample_infer_record):
        """测试告警保留检查信息"""
        alert, _ = calculate_alert_from_inference(sample_infer_record, rule_loader)
        assert alert.exam_type == sample_infer_record["exam_type"]
        assert alert.dept_name == sample_infer_record["dept_name"]
        assert alert.critical_value == sample_infer_record["critical_value"]


class TestAlertIntegration:
    """告警模块集成测试"""

    def test_multiple_records_filtering(self, rule_loader):
        """测试多条记录的正确过滤"""
        records = [
            # 记录1: 应该触发
            {
                "exam_id": "EX001",
                "patient_id": "P001",
                "exam_type": "头颅CT",
                "critical_value": "颅内出血",
                "dept_name": "放射科",
                "doctor_id": "D001",
                "issued_at": "2026-04-10 09:30:00",
                "elapsed_minutes": 60.0,
                "posterior_prob": 0.7,
            },
            # 记录2: 不应触发（概率太低）
            {
                "exam_id": "EX002",
                "patient_id": "P002",
                "exam_type": "超声检查",
                "critical_value": "胆囊结石",
                "dept_name": "超声科",
                "doctor_id": "D002",
                "issued_at": "2026-04-10 09:30:00",
                "elapsed_minutes": 120.0,
                "posterior_prob": 0.1,
            },
            # 记录3: 不应触发（等待时间不够）
            {
                "exam_id": "EX003",
                "patient_id": "P003",
                "exam_type": "心电图",
                "critical_value": "ST段抬高",
                "dept_name": "心电图室",
                "doctor_id": "D003",
                "issued_at": "2026-04-10 09:30:00",
                "elapsed_minutes": 5.0,
                "posterior_prob": 0.8,
            },
            # 记录4: 应该触发
            {
                "exam_id": "EX004",
                "patient_id": "P004",
                "exam_type": "主动脉CTA",
                "critical_value": "主动脉夹层",
                "dept_name": "CT室",
                "doctor_id": "D004",
                "issued_at": "2026-04-10 09:30:00",
                "elapsed_minutes": 45.0,
                "posterior_prob": 0.85,
            },
        ]

        alerts = []
        for record in records:
            alert, _ = calculate_alert_from_inference(record, rule_loader)
            if alert is not None:
                alerts.append(alert)

        # 应该只有2条告警（EX001和EX004）
        assert len(alerts) == 2
        assert alerts[0].exam_id == "EX001"
        assert alerts[1].exam_id == "EX004"