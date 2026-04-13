# 先验分布建模模块
# 用历史已确认数据拟合每类检查的确认延迟分布（指数分布或对数正态）

import json
from pathlib import Path
from typing import Optional

import numpy as np
import scipy.stats as stats


def fit_exponential(delays: np.ndarray) -> tuple[float, float]:
    """
    用指数分布拟合延迟数据

    Args:
        delays: 延迟时间数组（分钟），应大于0

    Returns:
        tuple(scale, loc): scipy指数分布参数
        - scale: 尺度参数 (1/lambda)
        - loc: 位置参数

    Raises:
        ValueError: 当数据不足以拟合或数据无效时
    """
    if len(delays) < 3:
        raise ValueError(f"需要至少3个数据点来拟合分布，当前只有 {len(delays)} 个")

    # 过滤掉非正值
    valid_delays = delays[delays > 0]
    if len(valid_delays) < 3:
        raise ValueError(f"需要至少3个正值数据点来拟合分布")

    # scipy.stats.expon.fit 返回 (loc, scale)
    loc, scale = stats.expon.fit(valid_delays, floc=0)
    return (float(scale), float(loc))


def fit_lognormal(delays: np.ndarray) -> tuple[float, float, float]:
    """
    用对数正态分布拟合延迟数据

    Args:
        delays: 延迟时间数组（分钟），应大于0

    Returns:
        tuple(shape, loc, scale): scipy对数正态分布参数
        - shape: 形状参数 (sigma)
        - loc: 位置参数 (mu)
        - scale: 尺度参数 (median)

    Raises:
        ValueError: 当数据不足以拟合或数据无效时
    """
    if len(delays) < 3:
        raise ValueError(f"需要至少3个数据点来拟合分布，当前只有 {len(delays)} 个")

    # 过滤掉非正值
    valid_delays = delays[delays > 0]
    if len(valid_delays) < 3:
        raise ValueError(f"需要至少3个正值数据点来拟合分布")

    # scipy.stats.lognorm.fit 返回 (shape, loc, scale)
    shape, loc, scale = stats.lognorm.fit(valid_delays, floc=0)
    return (float(shape), float(loc), float(scale))


def _compute_aic(delays: np.ndarray, dist_type: str) -> float:
    """
    计算给定分布对数据的AIC值

    Args:
        delays: 延迟时间数组
        dist_type: 分布类型 ('exponential' 或 'lognormal')

    Returns:
        AIC值
    """
    valid_delays = delays[delays > 0]
    n = len(valid_delays)

    if dist_type == 'exponential':
        # 指数分布的AIC
        loc, scale = stats.expon.fit(valid_delays, floc=0)
        log_likelihood = np.sum(stats.expon.logpdf(valid_delays, loc=loc, scale=scale))
    elif dist_type == 'lognormal':
        # 对数正态分布的AIC
        shape, loc, scale = stats.lognorm.fit(valid_delays, floc=0)
        log_likelihood = np.sum(stats.lognorm.logpdf(valid_delays, shape, loc=loc, scale=scale))
    else:
        raise ValueError(f"不支持的分布类型: {dist_type}")

    # AIC = 2 * k - 2 * ln(L)，k是参数数量
    # 指数分布: k=1 (只有scale)
    # 对数正态分布: k=2 (shape和scale)
    k = 1 if dist_type == 'exponential' else 2

    aic = 2 * k - 2 * log_likelihood
    return aic


def select_best_distribution(delays: np.ndarray) -> tuple[str, tuple, float]:
    """
    用AIC对比选择最优分布

    Args:
        delays: 延迟时间数组（分钟）

    Returns:
        tuple(最优分布类型, 参数元组, AIC差值)
        - dist_type: 'exponential' 或 'lognormal'
        - params: 对应的参数元组
        - delta_aic: 相对于次优分布的AIC差值（正值表示改进程度）

    Raises:
        ValueError: 当数据不足以拟合任一分布时
    """
    if len(delays) < 3:
        raise ValueError(f"需要至少3个数据点来选择分布，当前只有 {len(delays)} 个")

    valid_delays = delays[delays > 0]
    if len(valid_delays) < 3:
        raise ValueError(f"需要至少3个正值数据点来拟合分布")

    try:
        aic_exp = _compute_aic(delays, 'exponential')
    except Exception:
        aic_exp = np.inf

    try:
        aic_lognorm = _compute_aic(delays, 'lognormal')
    except Exception:
        aic_lognorm = np.inf

    if aic_exp < aic_lognorm:
        # 指数分布更优
        params = fit_exponential(delays)
        delta_aic = aic_lognorm - aic_exp
        return ('exponential', params, delta_aic)
    else:
        # 对数正态分布更优
        params = fit_lognormal(delays)
        delta_aic = aic_exp - aic_lognorm
        return ('lognormal', params, delta_aic)


def save_prior(
    exam_type: str,
    dist_type: str,
    params: tuple,
    output_dir: str | Path
) -> Path:
    """
    保存先验参数到JSON文件

    Args:
        exam_type: 检查类型（如 'CT', 'MRI', '超声' 等）
        dist_type: 分布类型 ('exponential' 或 'lognormal')
        params: 分布参数元组
        output_dir: 输出目录路径

    Returns:
        保存的文件路径
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 构建参数字典
    if dist_type == 'exponential':
        param_dict = {
            'scale': float(params[0]),
            'loc': float(params[1]),
        }
        num_params = 1
    elif dist_type == 'lognormal':
        param_dict = {
            'shape': float(params[0]),
            'loc': float(params[1]),
            'scale': float(params[2]),
        }
        num_params = 2
    else:
        raise ValueError(f"不支持的分布类型: {dist_type}")

    prior_data = {
        'exam_type': exam_type,
        'distribution': dist_type,
        'parameters': param_dict,
        'num_params': num_params,
    }

    # 文件名使用检查类型
    safe_exam_type = exam_type.replace('/', '_').replace(' ', '_')
    file_path = output_dir / f"{safe_exam_type}_prior.json"

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(prior_data, f, indent=2, ensure_ascii=False)

    return file_path


def load_priors(priors_dir: str | Path) -> dict[str, dict]:
    """
    加载所有先验参数

    Args:
        priors_dir: 先验参数目录路径

    Returns:
        dict: key为检查类型，value为先验参数字典
        {
            'CT': {
                'distribution': 'exponential',
                'parameters': {'scale': ..., 'loc': ...},
                'num_params': 1
            },
            ...
        }
    """
    priors_dir = Path(priors_dir)
    priors = {}

    if not priors_dir.exists():
        return priors

    for file_path in priors_dir.glob("*_prior.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                prior_data = json.load(f)

            exam_type = prior_data.get('exam_type', file_path.stem.replace('_prior', ''))
            priors[exam_type] = {
                'distribution': prior_data.get('distribution', 'exponential'),
                'parameters': prior_data.get('parameters', {}),
                'num_params': prior_data.get('num_params', 1),
            }
        except (json.JSONDecodeError, IOError) as e:
            # 跳过无效文件
            print(f"警告: 无法加载先验文件 {file_path}: {e}")
            continue

    return priors