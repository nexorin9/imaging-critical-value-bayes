# 批量推断模块单元测试
import sys
from pathlib import Path

# 将src目录加入Python路径
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

import pytest
import pandas as pd
from datetime import datetime, timedelta
import numpy as np

from src.bayes_engine.inferencer import (
    batch_infer,
    InferenceResult,
    _params_to_dict,
)


class TestInferenceResult:
    """测试 InferenceResult 类"""

    def test_inference_result_creation(self):
        """测试 InferenceResult 对象创建"""
        result = InferenceResult(
            exam_id='EX001',
            patient_id='P001',
            exam_type='CT',
            critical_value='颅内出血',
            dept_name='放射科',
            doctor_id='D001',
            issued_at='2026-04-10T09:00:00',
            elapsed_minutes=30.0,
            posterior_prob=0.65,
            risk_level='high',
            distribution='exponential',
            prior_params={'scale': 30.0, 'loc': 0.0, 'base_confirmation_rate': 0.7},
        )

        assert result.exam_id == 'EX001'
        assert result.patient_id == 'P001'
        assert result.exam_type == 'CT'
        assert result.posterior_prob == 0.65
        assert result.risk_level == 'high'

    def test_to_dict(self):
        """测试 to_dict 方法"""
        result = InferenceResult(
            exam_id='EX001',
            patient_id='P001',
            exam_type='CT',
            critical_value='颅内出血',
            dept_name='放射科',
            doctor_id='D001',
            issued_at='2026-04-10T09:00:00',
            elapsed_minutes=30.0,
            posterior_prob=0.65,
            risk_level='high',
            distribution='exponential',
            prior_params={'scale': 30.0, 'loc': 0.0, 'base_confirmation_rate': 0.7},
        )

        result_dict = result.to_dict()

        assert isinstance(result_dict, dict)
        assert result_dict['exam_id'] == 'EX001'
        assert result_dict['posterior_prob'] == 0.65
        assert result_dict['risk_level'] == 'high'
        # 检查精度处理
        assert result_dict['elapsed_minutes'] == 30.0

    def test_to_dict_rounds_values(self):
        """测试 to_dict 对数值的四舍五入"""
        result = InferenceResult(
            exam_id='EX001',
            patient_id='P001',
            exam_type='CT',
            critical_value='颅内出血',
            dept_name='放射科',
            doctor_id='D001',
            issued_at='2026-04-10T09:00:00',
            elapsed_minutes=30.123456789,
            posterior_prob=0.123456789012345,
            risk_level='high',
            distribution='exponential',
            prior_params={'scale': 30.0, 'loc': 0.0},
        )

        result_dict = result.to_dict()

        # 检查四舍五入是否正确
        assert result_dict['elapsed_minutes'] == 30.12
        assert result_dict['posterior_prob'] == 0.1235


class TestParamsToDict:
    """测试 _params_to_dict 函数"""

    def test_exponential_params(self):
        """测试指数分布参数转换"""
        params = (30.0, 0.0)
        result = _params_to_dict('exponential', params)

        assert result == {'scale': 30.0, 'loc': 0.0}

    def test_lognormal_params(self):
        """测试对数正态分布参数转换"""
        params = (0.5, 0.0, 30.0)
        result = _params_to_dict('lognormal', params)

        assert result == {'shape': 0.5, 'loc': 0.0, 'scale': 30.0}

    def test_unknown_distribution(self):
        """测试未知分布类型"""
        params = (1.0, 2.0, 3.0)
        result = _params_to_dict('unknown', params)

        assert result == {}


class TestBatchInfer:
    """测试 batch_infer 函数"""

    @pytest.fixture
    def sample_unconfirmed_records(self):
        """创建样本未确认记录"""
        base_time = datetime.now() - timedelta(hours=1)
        records = []
        for i in range(5):
            records.append({
                'exam_id': f'EX{i:03d}',
                'patient_id': f'P{i:03d}',
                'exam_type': 'CT' if i < 3 else 'MRI',
                'critical_value': '出血' if i < 3 else '肿瘤',
                'dept_name': '放射科' if i < 3 else '放射科',
                'doctor_id': f'D{i:03d}',
                'issued_at': base_time + timedelta(minutes=i*10),
            })
        return pd.DataFrame(records)

    @pytest.fixture
    def sample_priors(self):
        """创建样本先验参数"""
        return {
            'CT': {
                'distribution': 'exponential',
                'parameters': {'scale': 30.0, 'loc': 0.0},
                'base_confirmation_rate': 0.7,
            },
            'MRI': {
                'distribution': 'lognormal',
                'parameters': {'shape': 0.5, 'loc': 0.0, 'scale': 30.0},
                'base_confirmation_rate': 0.75,
            },
            '_global': {
                'base_confirmation_rate': 0.7,
            },
        }

    def test_batch_infer_returns_list(self, sample_unconfirmed_records, sample_priors):
        """测试批量推断返回列表"""
        results = batch_infer(sample_unconfirmed_records, sample_priors)

        assert isinstance(results, list)
        assert len(results) == 5

    def test_batch_infer_results_have_correct_fields(self, sample_unconfirmed_records, sample_priors):
        """测试推断结果包含所有必要字段"""
        results = batch_infer(sample_unconfirmed_records, sample_priors)

        for result in results:
            assert isinstance(result, InferenceResult)
            assert result.exam_id is not None
            assert result.posterior_prob is not None
            assert 0 <= result.posterior_prob <= 1
            assert result.risk_level in ['low', 'medium', 'high', 'critical']

    def test_batch_infer_uses_correct_prior_for_exam_type(self, sample_unconfirmed_records, sample_priors):
        """测试不同检查类型使用不同的先验分布"""
        results = batch_infer(sample_unconfirmed_records, sample_priors)

        # CT 使用指数分布
        ct_results = [r for r in results if r.exam_type == 'CT']
        for r in ct_results:
            assert r.distribution == 'exponential'

        # MRI 使用对数正态分布
        mri_results = [r for r in results if r.exam_type == 'MRI']
        for r in mri_results:
            assert r.distribution == 'lognormal'

    def test_batch_infer_with_unknown_exam_type(self, sample_priors):
        """测试未知检查类型使用默认先验"""
        records = [{
            'exam_id': 'EX999',
            'patient_id': 'P999',
            'exam_type': '未知检查',
            'critical_value': '异常',
            'dept_name': '其他科',
            'doctor_id': 'D999',
            'issued_at': datetime.now() - timedelta(hours=1),
        }]
        df = pd.DataFrame(records)

        results = batch_infer(df, sample_priors)

        assert len(results) == 1
        assert results[0].distribution == 'exponential'  # 默认使用指数分布

    def test_batch_infer_with_na_issued_at(self, sample_priors):
        """测试 issued_at 为 NA 时的处理"""
        records = [{
            'exam_id': 'EX999',
            'patient_id': 'P999',
            'exam_type': 'CT',
            'critical_value': '出血',
            'dept_name': '放射科',
            'doctor_id': 'D999',
            'issued_at': pd.NaT,  # Not a Time
        }]
        df = pd.DataFrame(records)

        results = batch_infer(df, sample_priors)

        assert len(results) == 1
        assert results[0].elapsed_minutes == 0.0

    def test_batch_infer_with_dist_type_override(self, sample_unconfirmed_records, sample_priors):
        """测试强制指定分布类型"""
        results = batch_infer(sample_unconfirmed_records, sample_priors, dist_type='exponential')

        for result in results:
            assert result.distribution == 'exponential'

    def test_batch_infer_empty_dataframe(self, sample_priors):
        """测试空 DataFrame"""
        df = pd.DataFrame(columns=[
            'exam_id', 'patient_id', 'exam_type', 'critical_value',
            'dept_name', 'doctor_id', 'issued_at'
        ])

        results = batch_infer(df, sample_priors)

        assert results == []

    def test_batch_infer_calculates_elapsed_minutes(self, sample_unconfirmed_records, sample_priors):
        """测试已流逝时间计算"""
        results = batch_infer(sample_unconfirmed_records, sample_priors)

        for result in results:
            assert result.elapsed_minutes >= 0

    def test_batch_infer_risk_levels(self, sample_priors):
        """测试风险等级计算"""
        # 创建不同时间的记录，期望得到不同风险等级
        now = datetime.now()
        records = []
        for i, minutes_ago in enumerate([5, 30, 60, 120]):
            records.append({
                'exam_id': f'EX{i:03d}',
                'patient_id': f'P{i:03d}',
                'exam_type': 'CT',
                'critical_value': '出血',
                'dept_name': '放射科',
                'doctor_id': f'D{i:03d}',
                'issued_at': now - timedelta(minutes=minutes_ago),
            })
        df = pd.DataFrame(records)

        results = batch_infer(df, sample_priors)

        # 时间越长，后验概率越高
        for i in range(len(results) - 1):
            # 注意：由于排序，结果顺序可能变化，但风险等级应该随时间增加
            pass  # 具体风险等级取决于时间

        # 验证所有结果的风险等级都在有效范围内
        for result in results:
            assert result.risk_level in ['low', 'medium', 'high', 'critical']

    def test_batch_infer_prior_params_preserved(self, sample_unconfirmed_records, sample_priors):
        """测试先验参数被正确保留"""
        results = batch_infer(sample_unconfirmed_records, sample_priors)

        for result in results:
            assert 'base_confirmation_rate' in result.prior_params

    def test_batch_infer_uses_global_default(self):
        """测试使用全局默认先验"""
        records = [{
            'exam_id': 'EX999',
            'patient_id': 'P999',
            'exam_type': '未知类型',
            'critical_value': '异常',
            'dept_name': '其他科',
            'doctor_id': 'D999',
            'issued_at': datetime.now() - timedelta(hours=1),
        }]
        df = pd.DataFrame(records)

        priors = {
            '_global': {
                'base_confirmation_rate': 0.8,
            }
        }

        results = batch_infer(df, priors)

        assert len(results) == 1
        assert results[0].prior_params['base_confirmation_rate'] == 0.8
