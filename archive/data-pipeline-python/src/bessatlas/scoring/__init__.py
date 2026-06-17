"""BESS 选址评分子包。

包含六个维度评分与综合适宜度：
- :mod:`market` —— Market Revenue Score
- :mod:`site` —— Grid / Land / Permitting / Community / Environmental
- :mod:`suitability` —— BESS Suitability Score（加权综合）
"""

from .common import clamp, scale_linear, scale_linear_inverse  # noqa: F401
from .market import MarketScoreInput, market_revenue_score  # noqa: F401
from .site import (  # noqa: F401
    community_sentiment_score,
    environmental_constraint_score,
    grid_connection_score,
    land_suitability_score,
    permitting_risk_score,
)
from .suitability import SuitabilityResult, bess_suitability_score  # noqa: F401
