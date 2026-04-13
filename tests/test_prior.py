# 先验分布建模单元测试
import json
import tempfile
from pathlib import Path

import numpy as np
import pytest
import scipy.stats as stats

from src.bayes_engine.prior import (
    fit_exponential,
    fit_lognormal,
    select_best_distribution,
    save_prior,
    load_priors,
)


class TestFitExponential:
    """测试 fit_exponential 函数"""

    def test_fit_returns_valid_params(self):
        """测试拟合返回有效参数"""
        # 生成服从指数分布的测试数据
        np.random.seed(42)
        scale = 30.0  # 平均30分钟
        delays = stats.expon.rvs(scale=scale, size=100)

        result_scale, result_loc = fit_exponential(delays)

        # 验证返回值是数值类型
        assert isinstance(result_scale, float)
        assert isinstance(result_loc, float)

        # 验证拟合的scale参数与真实值接近（允许一定误差）
        assert abs(result_scale - scale) / scale < 0.3  # 30%误差内

    def test_fit_with_small_sample(self):
        """测试少量数据的情况"""
        delays = np.array([10.0, 20.0, 30.0])

        scale, loc = fit_exponential(delays)

        assert isinstance(scale, float)
        assert isinstance(loc, float)

    def test_fit_raises_insufficient_data(self):
        """测试数据不足时抛出异常"""
        with pytest.raises(ValueError, match="需要至少3个数据点"):
            fit_exponential(np.array([1.0, 2.0]))

    def test_fit_raises_no_positive_data(self):
        """测试没有正数据时抛出异常"""
        with pytest.raises(ValueError, match="需要至少3个正值数据点"):
            fit_exponential(np.array([0, 0, 0, 1.0, 2.0]))

    def test_fitted_distribution_computes_pdf(self):
        """验证拟合后的分布可以正常计算PDF"""
        np.random.seed(42)
        delays = stats.expon.rvs(scale=30.0, size=100)

        scale, loc = fit_exponential(delays)

        # 测试PDF计算不报错且结果在合理范围内
        test_points = np.array([0, 10, 30, 60, 120])
        pdf_values = stats.expon.pdf(test_points, loc=loc, scale=scale)

        # PDF值应非负
        assert np.all(pdf_values >= 0)
        # 指数分布PDF单调递减，所以越晚越低
        assert pdf_values[0] > pdf_values[1] > pdf_values[2]


class TestFitLognormal:
    """测试 fit_lognormal 函数"""

    def test_fit_returns_valid_params(self):
        """测试拟合返回有效参数"""
        # 生成服从对数正态分布的测试数据
        np.random.seed(42)
        shape = 0.5  # sigma
        scale = 30.0  # median
        delays = stats.lognorm.rvs(shape, scale=scale, size=100)

        result_shape, result_loc, result_scale = fit_lognormal(delays)

        assert isinstance(result_shape, float)
        assert isinstance(result_loc, float)
        assert isinstance(result_scale, float)

        # 验证拟合的参数与真实值接近
        assert abs(result_shape - shape) / shape < 0.5
        assert abs(result_scale - scale) / scale < 0.5

    def test_fit_raises_insufficient_data(self):
        """测试数据不足时抛出异常"""
        with pytest.raises(ValueError, match="需要至少3个数据点"):
            fit_lognormal(np.array([1.0, 2.0]))

    def test_fitted_distribution_computes_pdf(self):
        """验证拟合后的分布可以正常计算PDF"""
        np.random.seed(42)
        delays = stats.lognorm.rvs(0.5, scale=30.0, size=100)

        shape, loc, scale = fit_lognormal(delays)

        test_points = np.array([1, 10, 30, 60, 120])
        pdf_values = stats.lognorm.pdf(test_points, shape, loc=loc, scale=scale)

        assert np.all(pdf_values >= 0)


class TestSelectBestDistribution:
    """测试 select_best_distribution 函数"""

    def test_select_exponential(self):
        """测试选中指数分布"""
        np.random.seed(42)
        # 明确生成指数分布数据
        delays = stats.expon.rvs(scale=30.0, size=200)

        dist_type, params, delta_aic = select_best_distribution(delays)

        assert dist_type == 'exponential'
        assert isinstance(params, tuple)
        assert len(params) == 2  # (scale, loc)
        assert delta_aic > 0  # 应该有正的AIC差值

    def test_select_lognormal(self):
        """测试选中对数正态分布"""
        np.random.seed(42)
        # 明确生成对数正态分布数据
        delays = stats.lognorm.rvs(0.5, scale=30.0, size=200)

        dist_type, params, delta_aic = select_best_distribution(delays)

        assert dist_type == 'lognormal'
        assert isinstance(params, tuple)
        assert len(params) == 3  # (shape, loc, scale)
        assert delta_aic > 0

    def test_select_raises_insufficient_data(self):
        """测试数据不足时抛出异常"""
        with pytest.raises(ValueError, match="需要至少3个数据点"):
            select_best_distribution(np.array([1.0, 2.0]))


class TestSavePrior:
    """测试 save_prior 函数"""

    def test_save_exponential_prior(self):
        """测试保存指数分布先验"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = save_prior(
                exam_type='CT',
                dist_type='exponential',
                params=(30.0, 0.0),
                output_dir=tmpdir
            )

            assert file_path.exists()

            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            assert data['exam_type'] == 'CT'
            assert data['distribution'] == 'exponential'
            assert data['parameters']['scale'] == 30.0
            assert data['parameters']['loc'] == 0.0
            assert data['num_params'] == 1

    def test_save_lognormal_prior(self):
        """测试保存对数正态分布先验"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = save_prior(
                exam_type='MRI',
                dist_type='lognormal',
                params=(0.5, 0.0, 30.0),
                output_dir=tmpdir
            )

            assert file_path.exists()

            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            assert data['exam_type'] == 'MRI'
            assert data['distribution'] == 'lognormal'
            assert data['parameters']['shape'] == 0.5
            assert data['parameters']['scale'] == 30.0
            assert data['num_params'] == 2

    def test_save_creates_directory(self):
        """测试保存时自动创建目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            new_dir = Path(tmpdir) / 'nested' / 'priors'
            file_path = save_prior(
                exam_type='超声',
                dist_type='exponential',
                params=(20.0, 0.0),
                output_dir=new_dir
            )

            assert new_dir.exists()
            assert file_path.exists()

    def test_save_raises_invalid_dist_type(self):
        """测试不支持的分布类型"""
        with tempfile.TemporaryDirectory() as tmpdir:
            with pytest.raises(ValueError, match="不支持的分布类型"):
                save_prior(
                    exam_type='CT',
                    dist_type='normal',  # 不支持的类型
                    params=(1.0, 2.0, 3.0),
                    output_dir=tmpdir
                )


class TestLoadPriors:
    """测试 load_priors 函数"""

    def test_load_empty_directory(self):
        """测试加载空目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            priors = load_priors(tmpdir)
            assert priors == {}

    def test_load_nonexistent_directory(self):
        """测试加载不存在的目录"""
        priors = load_priors('/nonexistent/path/priors')
        assert priors == {}

    def test_load_multiple_priors(self):
        """测试加载多个先验文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建多个先验文件
            prior1 = {
                'exam_type': 'CT',
                'distribution': 'exponential',
                'parameters': {'scale': 30.0, 'loc': 0.0},
                'num_params': 1,
            }
            prior2 = {
                'exam_type': 'MRI',
                'distribution': 'lognormal',
                'parameters': {'shape': 0.5, 'loc': 0.0, 'scale': 45.0},
                'num_params': 2,
            }

            with open(Path(tmpdir) / 'CT_prior.json', 'w') as f:
                json.dump(prior1, f)
            with open(Path(tmpdir) / 'MRI_prior.json', 'w') as f:
                json.dump(prior2, f)

            priors = load_priors(tmpdir)

            assert 'CT' in priors
            assert 'MRI' in priors
            assert priors['CT']['distribution'] == 'exponential'
            assert priors['MRI']['distribution'] == 'lognormal'

    def test_load_invalid_json_skipped(self):
        """测试无效JSON文件被跳过"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建一个有效的先验文件
            valid_prior = {
                'exam_type': 'CT',
                'distribution': 'exponential',
                'parameters': {'scale': 30.0, 'loc': 0.0},
                'num_params': 1,
            }
            with open(Path(tmpdir) / 'CT_prior.json', 'w') as f:
                json.dump(valid_prior, f)

            # 创建一个无效的JSON文件
            with open(Path(tmpdir) / 'invalid_prior.json', 'w') as f:
                f.write('{ invalid json }')

            priors = load_priors(tmpdir)

            # 有效的应该被加载，无效的应该被跳过
            assert 'CT' in priors
            assert 'invalid_prior' not in priors
