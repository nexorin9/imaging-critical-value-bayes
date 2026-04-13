# 后验概率计算模块
# 贝叶斯推断核心算法：给定已过时间t，计算P(未确认|t)的实时后验概率

from dataclasses import dataclass
from typing import Optional

import numpy as np
import scipy.stats as stats


@dataclass
class PosteriorResult:
    """后验概率计算结果"""
    exam_id: str
    posterior_prob: float  # P(未确认|elapsed_minutes)
    risk_level: str  # 低/中/高/极高
    elapsed_minutes: float
    exam_type: str
    survival_prob: float  # S(t) - 存活概率


def compute_posterior(
    elapsed_minutes: float,
    prior_params: dict,
    dist_type: str
) -> float:
    """
    用贝叶斯定理计算后验概率 P(未确认|elapsed_minutes)

    公式: P(未确认|t) = P(未确认) * S(t) / [P(未确认) * S(t) + P(已确认) * F(t)]

    其中:
    - P(未确认) 是先验基础未确认率
    - P(已确认) = 1 - P(未确认)
    - S(t) = P(T > t) 是存活函数（确认延迟超过t的概率）
    - F(t) = P(T <= t) 是累积分布函数（确认延迟不超过t的概率）

    Args:
        elapsed_minutes: 已流逝的时间（分钟）
        prior_params: 先验参数字典，包含:
            - base_confirmation_rate: 基础确认率 P(confirmed)
            - 对于指数分布: {'scale': float, 'loc': float}
            - 对于对数正态: {'shape': float, 'loc': float, 'scale': float}
        dist_type: 分布类型 ('exponential' 或 'lognormal')

    Returns:
        P(未确认|elapsed_minutes)，值在 [0, 1] 范围内

    Raises:
        ValueError: 当参数无效或计算失败时
    """
    if elapsed_minutes < 0:
        raise ValueError(f"elapsed_minutes 必须非负，当前值: {elapsed_minutes}")

    # 提取基础确认率
    base_confirmation_rate = prior_params.get('base_confirmation_rate', 0.7)
    base_unconfirmed_rate = 1 - base_confirmation_rate

    # 处理已确认率过低的情况
    if base_confirmation_rate <= 0:
        return 1.0  # 如果历史确认率为0，则认为必定未确认
    if base_confirmation_rate >= 1:
        return 0.0  # 如果历史确认率为100%，则认为必定已确认

    # 计算存活函数 S(t) 和累积分布函数 F(t)
    try:
        if dist_type == 'exponential':
            scale = prior_params.get('scale', 1.0)
            loc = prior_params.get('loc', 0.0)
            # 指数分布的存活函数: S(t) = exp(-t/scale)
            # 累积分布函数: F(t) = 1 - exp(-t/scale)
            if scale <= 0:
                raise ValueError(f"指数分布 scale 参数必须为正，当前值: {scale}")
            survival_prob = stats.expon.sf(elapsed_minutes, loc=loc, scale=scale)
            cdf_prob = stats.expon.cdf(elapsed_minutes, loc=loc, scale=scale)

        elif dist_type == 'lognormal':
            shape = prior_params.get('shape', 1.0)
            loc = prior_params.get('loc', 0.0)
            scale = prior_params.get('scale', 1.0)
            # 对数正态分布的存活函数和累积分布函数
            if shape <= 0 or scale <= 0:
                raise ValueError(f"对数正态分布 shape 和 scale 参数必须为正")
            survival_prob = stats.lognorm.sf(elapsed_minutes, shape, loc=loc, scale=scale)
            cdf_prob = stats.lognorm.cdf(elapsed_minutes, shape, loc=loc, scale=scale)

        else:
            raise ValueError(f"不支持的分布类型: {dist_type}")

    except Exception as e:
        raise ValueError(f"计算存活函数失败: {e}")

    # 确保概率在有效范围内
    survival_prob = np.clip(survival_prob, 0.0, 1.0)
    cdf_prob = np.clip(cdf_prob, 0.0, 1.0)

    # 贝叶斯定理计算后验概率
    # 正确的公式: P(never confirmed|t) = P(never confirmed) / [P(never confirmed) + P(confirmed) * F(t)]
    # 解释:
    # - P(t|never confirmed) = 1 (如果永不确认,观察任意时间t的概率都是1)
    # - P(t|confirmed) = f(t) = F'(t) (如果会确认,t时刻的密度)
    # - 但使用CDF形式更稳定: P(never confirmed|t) = P(never) / [P(never) + P(confirmed) * F(t)]
    #
    # 这个公式的特性:
    # - t=0: F(0)=0, posterior = P(never) / P(never) = 1 → 不对
    # 实际上,当我们观察到 elapsed time = t 时,说明在 t 时刻还未确认
    # 所以似然应该是: P(未确认|t) ∝ S(t) = P(T > t | confirmed)
    #
    # 正确的贝叶斯更新:
    # P(未确认|t) = P(未确认) * S(t) / P(observed t)
    # P(observed t) = P(未确认 and T>t) + P(已确认 and T=t)
    #               ≈ P(未确认)*1 + P(已确认)*f(t)*dt (连续情况)
    #
    # 简化模型: P(未确认|t) = P(未确认) * S(t) / [P(未确认)*S(t) + P(已确认)*F(t)]
    # 这意味着:
    # - t=0: S(0)=1, F(0)=0 → posterior = P(未确认)/P(未确认) = 1
    # - t→∞: S→0, F→1 → posterior → 0 (不对!)
    #
    # 重新思考:
    # 对于一个case,如果它最终会confirmed,确认时间T~分布;如果不会confirmed,T=∞
    # 我们观察到elapsed time t,想知道它是"未确认"的概率
    #
    # 正确的模型:
    # P(unconfirmed|t) = P(T=∞ | observed T>t) ∝ P(T=∞) * P(T>t | T=∞) / P(T>t)
    # 其中P(T>t | T=∞) = 1 (如果永不确认,任意时刻t观察到的概率都是1)
    # P(T>t) = P(永不确认) + P(会确认) * S(t)
    # 所以: P(unconfirmed|t) = P(永不确认) / [P(永不确认) + P(会确认) * S(t)]
    #
    # 代入 P(永不确认)=1-r, P(会确认)=r:
    # P(unconfirmed|t) = (1-r) / [(1-r) + r * S(t)]
    #
    # 验证:
    # - t=0: S(0)=1 → posterior = (1-r)/(1-r+r) = (1-r)/1 = 1-r (正确!基础未确认率)
    # - t=∞: S(∞)=0 → posterior = (1-r)/(1-r) = 1 (正确!长期未确认=必定未确认)
    # - 单调性: d/dt posterior = -(1-r)*r*dS/dt / [(1-r)+r*S]^2
    #   由于 dS/dt < 0 (survival递减),所以导数 > 0,posterior随t递增 (正确!)
    #
    # 最终公式:
    numerator = base_unconfirmed_rate
    denominator = base_unconfirmed_rate + base_confirmation_rate * survival_prob

    if denominator <= 0:
        return 1.0  # 默认返回高概率

    posterior_prob = numerator / denominator

    # 确保结果在 [0, 1] 范围内
    return float(np.clip(posterior_prob, 0.0, 1.0))


def get_base_confirmation_rate(historical_records) -> dict[str, float]:
    """
    从历史已确认数据计算各类检查的基础确认率

    确认率 = 已确认记录数 / 总记录数

    Args:
        historical_records: 历史记录列表，每个记录是包含以下字段的字典:
            - exam_type: 检查类型（如 'CT', 'MRI', '超声'）
            - status: 确认状态（'confirmed' 或其他表示未确认）
            或 pandas.DataFrame

    Returns:
        dict: key为检查类型，value为基础确认率（0-1之间）
        如果只有全局确认率，返回 {'_global': rate}
    """
    if historical_records is None or len(historical_records) == 0:
        return {'_global': 0.7}  # 默认70%确认率

    # 如果是 pandas DataFrame
    if hasattr(historical_records, 'to_dict'):
        records = historical_records.to_dict('records')
    else:
        records = historical_records

    if len(records) == 0:
        return {'_global': 0.7}

    # 按检查类型统计确认率
    exam_type_stats = {}

    for record in records:
        exam_type = record.get('exam_type', '_unknown')
        status = record.get('status', '')

        if exam_type not in exam_type_stats:
            exam_type_stats[exam_type] = {'total': 0, 'confirmed': 0}

        exam_type_stats[exam_type]['total'] += 1
        if status == 'confirmed':
            exam_type_stats[exam_type]['confirmed'] += 1

    # 计算各类别的确认率
    result = {}
    total_confirmed = 0
    total_records = 0

    for exam_type, stats_data in exam_type_stats.items():
        rate = stats_data['confirmed'] / stats_data['total'] if stats_data['total'] > 0 else 0.7
        result[exam_type] = rate
        total_confirmed += stats_data['confirmed']
        total_records += stats_data['total']

    # 添加全局确认率
    global_rate = total_confirmed / total_records if total_records > 0 else 0.7
    result['_global'] = global_rate

    return result


def posterior_curve(
    exam_record: dict,
    prior_params: dict,
    time_points: list[float]
) -> list[dict]:
    """
    计算后验概率随时间变化的时间序列

    用于绘制后验概率随时间变化的曲线

    Args:
        exam_record: 检查记录，包含:
            - exam_id: 检查ID
            - exam_type: 检查类型
            - elapsed_minutes: 已流逝时间
        prior_params: 先验参数字典
        time_points: 时间点列表（分钟），如 [0, 15, 30, 45, 60, 90, 120]

    Returns:
        list[dict]: 时间序列数据，每个元素包含:
            - time_minutes: 时间点（分钟）
            - posterior_prob: 后验概率
            - risk_level: 风险等级
    """
    exam_id = exam_record.get('exam_id', 'unknown')
    exam_type = exam_record.get('exam_type', 'unknown')
    current_elapsed = exam_record.get('elapsed_minutes', 0)

    dist_type = prior_params.get('distribution', 'exponential')

    results = []
    for t in time_points:
        # 计算在时间点 t 的后验概率
        posterior_prob = compute_posterior(t, prior_params, dist_type)
        risk = get_risk_level(posterior_prob)

        results.append({
            'time_minutes': float(t),
            'posterior_prob': float(posterior_prob),
            'risk_level': risk,
            'exam_id': exam_id,
            'exam_type': exam_type,
        })

    return results


def get_risk_level(posterior_prob: float) -> str:
    """
    将后验概率映射为风险等级

    风险等级划分:
    - 低 (low): P < 0.15
    - 中 (medium): 0.15 <= P < 0.30
    - 高 (high): 0.30 <= P < 0.50
    - 极高 (critical): P >= 0.50

    Args:
        posterior_prob: 后验概率，值在 [0, 1] 范围内

    Returns:
        str: 风险等级 ('low', 'medium', 'high', 'critical')
    """
    posterior_prob = np.clip(posterior_prob, 0.0, 1.0)

    if posterior_prob < 0.15:
        return 'low'
    elif posterior_prob < 0.30:
        return 'medium'
    elif posterior_prob < 0.50:
        return 'high'
    else:
        return 'critical'


def calculate_posterior_for_record(
    exam_id: str,
    exam_type: str,
    elapsed_minutes: float,
    prior_params: dict
) -> PosteriorResult:
    """
    为单条记录计算完整的后验概率结果

    Args:
        exam_id: 检查ID
        exam_type: 检查类型
        elapsed_minutes: 已流逝时间（分钟）
        prior_params: 先验参数字典

    Returns:
        PosteriorResult: 包含完整后验概率信息的结果对象
    """
    dist_type = prior_params.get('distribution', 'exponential')

    posterior_prob = compute_posterior(elapsed_minutes, prior_params, dist_type)
    risk_level = get_risk_level(posterior_prob)

    # 计算存活概率用于调试和分析
    try:
        if dist_type == 'exponential':
            scale = prior_params.get('scale', 1.0)
            loc = prior_params.get('loc', 0.0)
            survival_prob = stats.expon.sf(elapsed_minutes, loc=loc, scale=scale)
        elif dist_type == 'lognormal':
            shape = prior_params.get('shape', 1.0)
            loc = prior_params.get('loc', 0.0)
            scale = prior_params.get('scale', 1.0)
            survival_prob = stats.lognorm.sf(elapsed_minutes, shape, loc=loc, scale=scale)
        else:
            survival_prob = 0.0
    except Exception:
        survival_prob = 0.0

    survival_prob = float(np.clip(survival_prob, 0.0, 1.0))

    return PosteriorResult(
        exam_id=exam_id,
        posterior_prob=posterior_prob,
        risk_level=risk_level,
        elapsed_minutes=elapsed_minutes,
        exam_type=exam_type,
        survival_prob=survival_prob,
    )
