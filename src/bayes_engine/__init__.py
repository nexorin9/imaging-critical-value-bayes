# 贝叶斯推断引擎
# 提供先验分布建模、后验概率计算、批量推断功能

from .prior import (
    fit_exponential,
    fit_lognormal,
    select_best_distribution,
    save_prior,
    load_priors,
)

from .posterior import (
    compute_posterior,
    get_base_confirmation_rate,
    posterior_curve,
    get_risk_level,
    calculate_posterior_for_record,
)

from .inferencer import (
    batch_infer,
    inferencer_main,
    InferenceResult,
)

__all__ = [
    'fit_exponential',
    'fit_lognormal',
    'select_best_distribution',
    'save_prior',
    'load_priors',
    'compute_posterior',
    'get_base_confirmation_rate',
    'posterior_curve',
    'get_risk_level',
    'calculate_posterior_for_record',
    'batch_infer',
    'inferencer_main',
    'InferenceResult',
]