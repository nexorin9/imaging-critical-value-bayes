# 后验概率计算模块测试
import sys
from pathlib import Path

# 将src目录加入Python路径
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

import pytest
import numpy as np
from src.bayes_engine.posterior import (
    compute_posterior,
    get_base_confirmation_rate,
    posterior_curve,
    get_risk_level,
    calculate_posterior_for_record,
    PosteriorResult,
)


class TestComputePosterior:
    """测试 compute_posterior 函数"""

    def test_posterior_probability_range(self):
        """验证后验概率在 [0, 1] 范围内"""
        prior_params = {
            'base_confirmation_rate': 0.7,
            'scale': 30.0,
            'loc': 0.0,
        }

        # 测试多个时间点
        for t in [0, 15, 30, 60, 120, 180]:
            prob = compute_posterior(t, prior_params, 'exponential')
            assert 0 <= prob <= 1, f"后验概率 {prob} 不在 [0, 1] 范围内 (t={t})"

    def test_posterior_increases_with_time(self):
        """验证后验概率随时间单调递增"""
        prior_params = {
            'base_confirmation_rate': 0.7,
            'scale': 30.0,
            'loc': 0.0,
        }

        prev_prob = 0.0
        for t in [0, 15, 30, 60, 90, 120]:
            prob = compute_posterior(t, prior_params, 'exponential')
            assert prob >= prev_prob, f"后验概率在 t={t} 时不单调递增: {prob} < {prev_prob}"
            prev_prob = prob

    def test_posterior_at_zero_time(self):
        """验证 t=0 时的后验概率等于基础未确认率"""
        base_confirmation_rate = 0.7
        prior_params = {
            'base_confirmation_rate': base_confirmation_rate,
            'scale': 30.0,
            'loc': 0.0,
        }

        prob = compute_posterior(0, prior_params, 'exponential')
        # t=0 时，S(0) = 1
        # P(未确认|0) = P(未确认) = 1 - P(确认) = 1 - 0.7 = 0.3
        # 这是正确的:初始后验等于基础未确认率,随着时间推移后验增加
        assert abs(prob - 0.3) < 0.001, f"t=0 时后验概率应为 0.3(基础未确认率)，实际为 {prob}"

    def test_exponential_distribution(self):
        """测试指数分布的后验概率计算"""
        prior_params = {
            'base_confirmation_rate': 0.8,
            'scale': 30.0,
            'loc': 0.0,
        }

        prob_30 = compute_posterior(30, prior_params, 'exponential')
        prob_60 = compute_posterior(60, prior_params, 'exponential')

        # 指数分布：S(t) = exp(-t/scale)
        # t=30: S(30) = exp(-1) ≈ 0.368
        # t=60: S(60) = exp(-2) ≈ 0.135
        assert 0 <= prob_30 <= 1
        assert prob_60 > prob_30  # 时间越长，未确认概率越高

    def test_lognormal_distribution(self):
        """测试对数正态分布的后验概率计算"""
        prior_params = {
            'base_confirmation_rate': 0.7,
            'shape': 0.8,
            'loc': 0.0,
            'scale': 20.0,
        }

        prob = compute_posterior(30, prior_params, 'lognormal')
        assert 0 <= prob <= 1

        # 多次调用应返回一致结果
        prob2 = compute_posterior(30, prior_params, 'lognormal')
        assert abs(prob - prob2) < 0.0001

    def test_negative_elapsed_raises_error(self):
        """验证负时间参数会抛出 ValueError"""
        prior_params = {
            'base_confirmation_rate': 0.7,
            'scale': 30.0,
            'loc': 0.0,
        }

        with pytest.raises(ValueError, match="elapsed_minutes 必须非负"):
            compute_posterior(-10, prior_params, 'exponential')

    def test_invalid_distribution_raises_error(self):
        """验证无效分布类型会抛出 ValueError"""
        prior_params = {
            'base_confirmation_rate': 0.7,
            'scale': 30.0,
            'loc': 0.0,
        }

        with pytest.raises(ValueError, match="不支持的分布类型"):
            compute_posterior(30, prior_params, 'invalid_dist')

    def test_zero_confirmation_rate(self):
        """验证确认率为0时返回1.0"""
        prior_params = {
            'base_confirmation_rate': 0.0,
            'scale': 30.0,
            'loc': 0.0,
        }

        prob = compute_posterior(60, prior_params, 'exponential')
        assert abs(prob - 1.0) < 0.001

    def test_full_confirmation_rate(self):
        """验证确认率为1时返回0.0"""
        prior_params = {
            'base_confirmation_rate': 1.0,
            'scale': 30.0,
            'loc': 0.0,
        }

        prob = compute_posterior(60, prior_params, 'exponential')
        assert abs(prob - 0.0) < 0.001

    def test_very_large_time(self):
        """验证极大时间值的行为"""
        prior_params = {
            'base_confirmation_rate': 0.7,
            'scale': 30.0,
            'loc': 0.0,
        }

        # 非常大的时间，S(t) ≈ 0
        prob = compute_posterior(10000, prior_params, 'exponential')
        assert 0 <= prob <= 1
        # 理论上 S(10000) ≈ 0，所以 P(未确认|10000) ≈ 1


class TestGetBaseConfirmationRate:
    """测试 get_base_confirmation_rate 函数"""

    def test_empty_records(self):
        """验证空记录返回默认确认率"""
        result = get_base_confirmation_rate([])
        assert '_global' in result
        assert result['_global'] == 0.7

    def test_none_records(self):
        """验证 None 记录返回默认确认率"""
        result = get_base_confirmation_rate(None)
        assert '_global' in result
        assert result['_global'] == 0.7

    def test_all_confirmed(self):
        """验证全部已确认记录"""
        records = [
            {'exam_type': 'CT', 'status': 'confirmed'},
            {'exam_type': 'CT', 'status': 'confirmed'},
            {'exam_type': 'CT', 'status': 'confirmed'},
        ]
        result = get_base_confirmation_rate(records)
        assert result['CT'] == 1.0
        assert result['_global'] == 1.0

    def test_all_unconfirmed(self):
        """验证全部未确认记录"""
        records = [
            {'exam_type': 'MRI', 'status': 'pending'},
            {'exam_type': 'MRI', 'status': ''},
            {'exam_type': 'MRI', 'status': None},
        ]
        result = get_base_confirmation_rate(records)
        assert result['MRI'] == 0.0
        assert result['_global'] == 0.0

    def test_mixed_records(self):
        """验证混合确认状态"""
        records = [
            {'exam_type': '超声', 'status': 'confirmed'},
            {'exam_type': '超声', 'status': 'confirmed'},
            {'exam_type': '超声', 'status': 'pending'},
            {'exam_type': '超声', 'status': 'confirmed'},
        ]
        result = get_base_confirmation_rate(records)
        assert abs(result['超声'] - 0.75) < 0.001

    def test_multiple_exam_types(self):
        """验证多种检查类型"""
        records = [
            {'exam_type': 'CT', 'status': 'confirmed'},
            {'exam_type': 'CT', 'status': 'confirmed'},
            {'exam_type': 'MRI', 'status': 'confirmed'},
            {'exam_type': 'MRI', 'status': 'pending'},
        ]
        result = get_base_confirmation_rate(records)
        assert abs(result['CT'] - 1.0) < 0.001
        assert abs(result['MRI'] - 0.5) < 0.001


class TestRiskLevel:
    """测试 get_risk_level 函数"""

    def test_risk_level_boundaries(self):
        """验证风险等级边界"""
        assert get_risk_level(0.0) == 'low'
        assert get_risk_level(0.14) == 'low'
        assert get_risk_level(0.15) == 'medium'
        assert get_risk_level(0.29) == 'medium'
        assert get_risk_level(0.30) == 'high'
        assert get_risk_level(0.49) == 'high'
        assert get_risk_level(0.50) == 'critical'
        assert get_risk_level(1.0) == 'critical'

    def test_risk_level_values(self):
        """验证各风险等级对应的值"""
        # Low: P < 0.15
        for p in [0.0, 0.05, 0.10, 0.14]:
            assert get_risk_level(p) == 'low', f"{p} 应为 low"

        # Medium: 0.15 <= P < 0.30
        for p in [0.15, 0.20, 0.25, 0.29]:
            assert get_risk_level(p) == 'medium', f"{p} 应为 medium"

        # High: 0.30 <= P < 0.50
        for p in [0.30, 0.35, 0.40, 0.49]:
            assert get_risk_level(p) == 'high', f"{p} 应为 high"

        # Critical: P >= 0.50
        for p in [0.50, 0.70, 0.90, 1.0]:
            assert get_risk_level(p) == 'critical', f"{p} 应为 critical"

    def test_risk_level_edge_cases(self):
        """验证边界情况"""
        assert get_risk_level(-0.1) == 'low'  # 负值被裁剪为0
        assert get_risk_level(1.5) == 'critical'  # 大于1的值被裁剪为1


class TestPosteriorCurve:
    """测试 posterior_curve 函数"""

    def test_posterior_curve_output(self):
        """验证后验概率曲线输出格式"""
        exam_record = {
            'exam_id': 'EX001',
            'exam_type': 'CT',
            'elapsed_minutes': 30,
        }
        prior_params = {
            'distribution': 'exponential',
            'base_confirmation_rate': 0.7,
            'scale': 30.0,
            'loc': 0.0,
        }
        time_points = [0, 15, 30, 45, 60]

        result = posterior_curve(exam_record, prior_params, time_points)

        assert len(result) == 5
        for i, point in enumerate(result):
            assert 'time_minutes' in point
            assert 'posterior_prob' in point
            assert 'risk_level' in point
            assert 'exam_id' in point
            assert 'exam_type' in point
            assert point['time_minutes'] == time_points[i]
            assert 0 <= point['posterior_prob'] <= 1

    def test_posterior_curve_monotonic(self):
        """验证后验概率曲线单调递增"""
        exam_record = {
            'exam_id': 'EX002',
            'exam_type': 'MRI',
            'elapsed_minutes': 20,
        }
        prior_params = {
            'distribution': 'exponential',
            'base_confirmation_rate': 0.7,
            'scale': 25.0,
            'loc': 0.0,
        }
        time_points = [0, 10, 20, 30, 40, 50]

        result = posterior_curve(exam_record, prior_params, time_points)

        prev_prob = 0.0
        for point in result:
            assert point['posterior_prob'] >= prev_prob - 0.0001
            prev_prob = point['posterior_prob']


class TestCalculatePosteriorForRecord:
    """测试 calculate_posterior_for_record 函数"""

    def test_posterior_result_fields(self):
        """验证 PosteriorResult 包含所有必要字段"""
        prior_params = {
            'distribution': 'exponential',
            'base_confirmation_rate': 0.7,
            'scale': 30.0,
            'loc': 0.0,
        }

        result = calculate_posterior_for_record(
            exam_id='EX001',
            exam_type='CT',
            elapsed_minutes=30,
            prior_params=prior_params
        )

        assert isinstance(result, PosteriorResult)
        assert result.exam_id == 'EX001'
        assert result.exam_type == 'CT'
        assert result.elapsed_minutes == 30
        assert 0 <= result.posterior_prob <= 1
        assert result.risk_level in ['low', 'medium', 'high', 'critical']
        assert 0 <= result.survival_prob <= 1

    def test_posterior_result_risk_level_consistency(self):
        """验证 PosteriorResult 中的 risk_level 与 posterior_prob 一致"""
        prior_params = {
            'distribution': 'exponential',
            'base_confirmation_rate': 0.5,
            'scale': 20.0,
            'loc': 0.0,
        }

        # 测试不同时间点
        for t in [10, 30, 60, 100]:
            result = calculate_posterior_for_record(
                exam_id='EX003',
                exam_type='超声',
                elapsed_minutes=t,
                prior_params=prior_params
            )
            expected_risk = get_risk_level(result.posterior_prob)
            assert result.risk_level == expected_risk
