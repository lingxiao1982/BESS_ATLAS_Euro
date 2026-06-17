"""BESSAtlas Europe — 数据管道与 BESS 选址评分模型。

本包提供：
- ENTSO-E 日前电价拉取（含离线 mock 回退）；
- 电价衍生指标（spread / 负电价小时 / 高电价小时 / 波动率）；
- 六维选址评分（市场 / 并网 / 土地 / 许可 / 社区 / 环境）与 BESS 综合适宜度；
- 2h/4h BESS 简化套利收益模型；
- 符合 docs/API_SPEC.md 的 mock CSV / Parquet 输出。
"""

__version__ = "1.0.0"
