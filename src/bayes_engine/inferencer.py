# 批量推断模块
# 实现对所有未确认危急值的批量贝叶斯推断，输出结构化推断结果

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from ..config import config
from ..data_adapter import CriticalValueRepository
from .prior import fit_exponential, fit_lognormal, select_best_distribution, save_prior, load_priors
from .posterior import (
    compute_posterior,
    get_base_confirmation_rate,
    get_risk_level,
    calculate_posterior_for_record,
)


class InferenceResult:
    """单条记录的推断结果"""

    def __init__(
        self,
        exam_id: str,
        patient_id: str,
        exam_type: str,
        critical_value: str,
        dept_name: str,
        doctor_id: str,
        issued_at: str,
        elapsed_minutes: float,
        posterior_prob: float,
        risk_level: str,
        distribution: str,
        prior_params: dict,
    ):
        self.exam_id = exam_id
        self.patient_id = patient_id
        self.exam_type = exam_type
        self.critical_value = critical_value
        self.dept_name = dept_name
        self.doctor_id = doctor_id
        self.issued_at = issued_at
        self.elapsed_minutes = elapsed_minutes
        self.posterior_prob = posterior_prob
        self.risk_level = risk_level
        self.distribution = distribution
        self.prior_params = prior_params

    def to_dict(self) -> dict:
        return {
            'exam_id': self.exam_id,
            'patient_id': self.patient_id,
            'exam_type': self.exam_type,
            'critical_value': self.critical_value,
            'dept_name': self.dept_name,
            'doctor_id': self.doctor_id,
            'issued_at': self.issued_at,
            'elapsed_minutes': round(self.elapsed_minutes, 2),
            'posterior_prob': round(self.posterior_prob, 4),
            'risk_level': self.risk_level,
            'distribution': self.distribution,
            'prior_params': self.prior_params,
        }


def batch_infer(
    unconfirmed_records: pd.DataFrame,
    priors: dict[str, dict],
    dist_type: Optional[str] = None,
) -> list[InferenceResult]:
    """
    批量计算所有未确认记录的后验概率

    Args:
        unconfirmed_records: 未确认记录DataFrame，必须包含列：
            - exam_id, patient_id, exam_type, critical_value
            - dept_name, doctor_id, issued_at
        priors: 先验参数字典，key为检查类型，value包含:
            - distribution: 'exponential' 或 'lognormal'
            - parameters: 分布参数
            - base_confirmation_rate: 基础确认率
        dist_type: 可选，强制指定分布类型，若为None则使用priors中的分布类型

    Returns:
        list[InferenceResult]: 推断结果列表
    """
    results = []

    # 计算当前时间
    now = datetime.now()

    for _, record in unconfirmed_records.iterrows():
        exam_id = str(record['exam_id'])
        exam_type = str(record['exam_type'])

        # 计算已流逝时间（分钟）
        issued_at = record['issued_at']
        if pd.isna(issued_at):
            elapsed_minutes = 0.0
        else:
            elapsed_minutes = (now - issued_at).total_seconds() / 60

        # 获取该检查类型的先验参数
        if exam_type in priors:
            prior_info = priors[exam_type]
            if dist_type is None:
                actual_dist_type = prior_info.get('distribution', 'exponential')
            else:
                actual_dist_type = dist_type

            prior_params = {
                **prior_info.get('parameters', {}),
                'base_confirmation_rate': prior_info.get('base_confirmation_rate', 0.7),
            }
        else:
            # 使用全局默认
            actual_dist_type = 'exponential'
            prior_params = {
                'scale': 30.0,
                'loc': 0.0,
                'base_confirmation_rate': priors.get('_global', {}).get('base_confirmation_rate', 0.7),
            }

        # 计算后验概率
        try:
            posterior_prob = compute_posterior(elapsed_minutes, prior_params, actual_dist_type)
        except Exception:
            posterior_prob = 0.0

        risk_level = get_risk_level(posterior_prob)

        # 构建推断结果
        result = InferenceResult(
            exam_id=exam_id,
            patient_id=str(record.get('patient_id', '')),
            exam_type=exam_type,
            critical_value=str(record.get('critical_value', '')),
            dept_name=str(record.get('dept_name', '')),
            doctor_id=str(record.get('doctor_id', '')),
            issued_at=issued_at.isoformat() if not pd.isna(issued_at) else '',
            elapsed_minutes=float(elapsed_minutes),
            posterior_prob=float(posterior_prob),
            risk_level=risk_level,
            distribution=actual_dist_type,
            prior_params={k: float(v) if isinstance(v, (np.floating, float)) else v
                         for k, v in prior_params.items()},
        )

        results.append(result)

    return results


def inferencer_main() -> dict:
    """
    完整推断流程主函数

    流程: 加载数据 → 拟合先验 → 批量推断 → 输出结果JSON

    Returns:
        dict: 包含推断结果的字典
    """
    print("=" * 60)
    print("影像危急值贝叶斯推断引擎")
    print("=" * 60)

    # 1. 加载数据
    print("\n[1/4] 加载数据...")
    repo = CriticalValueRepository(data_dir=config.DATA_DIR)
    repo.load_data()
    print(f"  - LIS记录数: {len(repo.lis_df)}")
    print(f"  - HIS记录数: {len(repo.his_df)}")

    # 2. 分离已确认和未确认记录
    unconfirmed_df = repo.get_all_unconfirmed()
    confirmed_df = repo.get_all_confirmed()
    print(f"  - 未确认记录: {len(unconfirmed_df)}")
    print(f"  - 已确认记录: {len(confirmed_df)}")

    # 3. 拟合先验分布
    print("\n[2/4] 拟合先验分布...")
    priors = {}

    if len(confirmed_df) > 0:
        # 按检查类型分组计算确认延迟
        confirmed_with_delay = confirmed_df[
            confirmed_df['confirmation_delay_minutes'].notna()
        ].copy()

        if len(confirmed_with_delay) > 0:
            # 计算基础确认率
            base_rates = get_base_confirmation_rate(confirmed_df)
            priors['_global'] = {
                'base_confirmation_rate': base_rates.get('_global', 0.7)
            }

            # 按检查类型拟合
            for exam_type in confirmed_with_delay['exam_type'].unique():
                exam_records = confirmed_with_delay[
                    confirmed_with_delay['exam_type'] == exam_type
                ]
                delays = exam_records['confirmation_delay_minutes'].values.astype(float)

                if len(delays) >= 3:
                    try:
                        dist_type, params, delta_aic = select_best_distribution(delays)

                        # 保存先验参数
                        priors_dir = config.PRIORS_DIR
                        save_prior(exam_type, dist_type, params, priors_dir)

                        priors[exam_type] = {
                            'distribution': dist_type,
                            'parameters': _params_to_dict(dist_type, params),
                            'base_confirmation_rate': base_rates.get(exam_type, base_rates.get('_global', 0.7)),
                        }

                        print(f"  - {exam_type}: {dist_type} (ΔAIC={delta_aic:.2f})")
                    except Exception as e:
                        print(f"  - {exam_type}: 拟合失败 ({e})")
                        priors[exam_type] = {
                            'distribution': 'exponential',
                            'parameters': {'scale': 30.0, 'loc': 0.0},
                            'base_confirmation_rate': base_rates.get(exam_type, base_rates.get('_global', 0.7)),
                        }
        else:
            # 没有有效的确认延迟数据，使用默认
            priors['_global'] = {'base_confirmation_rate': 0.7}
    else:
        # 没有已确认数据，使用默认
        priors['_global'] = {'base_confirmation_rate': 0.7}

    print(f"  - 共拟合 {len(priors)} 个检查类型的先验")

    # 4. 批量推断
    print("\n[3/4] 执行批量推断...")
    if len(unconfirmed_df) > 0:
        inference_results = batch_infer(unconfirmed_df, priors)

        # 转换为字典列表
        results_list = [r.to_dict() for r in inference_results]

        # 按后验概率降序排列
        results_list.sort(key=lambda x: x['posterior_prob'], reverse=True)

        print(f"  - 推断完成，共 {len(results_list)} 条结果")
    else:
        results_list = []
        print("  - 无未确认记录，跳过推断")

    # 5. 保存结果
    print("\n[4/4] 保存推断结果...")
    output_path = config.INFERENCE_RESULTS_PATH
    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_data = {
        'generated_at': datetime.now().isoformat(),
        'total_unconfirmed': len(unconfirmed_df),
        'total_inferred': len(results_list),
        'priors_summary': {
            exam_type: {
                'distribution': info.get('distribution', 'unknown'),
                'base_confirmation_rate': info.get('base_confirmation_rate', 0.7),
            }
            for exam_type, info in priors.items()
        },
        'results': results_list,
    }

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    print(f"  - 结果已保存至: {output_path}")

    # 打印摘要统计
    print("\n" + "=" * 60)
    print("推断结果摘要")
    print("=" * 60)

    if results_list:
        risk_counts = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
        for r in results_list:
            risk_counts[r['risk_level']] = risk_counts.get(r['risk_level'], 0) + 1

        print(f"\n风险等级分布:")
        for level, count in risk_counts.items():
            pct = count / len(results_list) * 100
            print(f"  - {level}: {count} ({pct:.1f}%)")

        print(f"\n后验概率 Top 5:")
        for i, r in enumerate(results_list[:5], 1):
            print(f"  {i}. {r['exam_type']} - {r['dept_name']}: P={r['posterior_prob']:.4f} ({r['risk_level']})")

    print("\n推断完成!")
    return output_data


def _params_to_dict(dist_type: str, params: tuple) -> dict:
    """将参数元组转换为字典"""
    if dist_type == 'exponential':
        return {'scale': float(params[0]), 'loc': float(params[1])}
    elif dist_type == 'lognormal':
        return {'shape': float(params[0]), 'loc': float(params[1]), 'scale': float(params[2])}
    else:
        return {}


if __name__ == '__main__':
    inferencer_main()
