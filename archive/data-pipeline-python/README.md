# BESSAtlas Europe — 数据管道与评分模型

独立储能（BESS）选址数据管道与评分模型，覆盖 **德国 (DE)、荷兰 (NL)、比利时 (BE)、奥地利 (AT)**。
从 ENTSO-E 日前电价出发，计算价格指标 → 六维选址评分 → BESS 综合适宜度 →
2h/4h 简化收益模型，并输出符合 `docs/API_SPEC.md` 的 mock CSV / Parquet / JSON。

> 本目录为独立的 Python 子项目，**不修改** `apps/web` 与 `apps/api`。

## 目录结构

```
data-pipeline/
├── pyproject.toml            # 包元数据 / 依赖 / pytest 配置
├── requirements.txt          # 运行与测试依赖
├── src/bessatlas/
│   ├── config.py             # 国家画像、竞价区、权重、阈值、技术经济参数
│   ├── entsoe_client.py      # ENTSO-E 日前电价拉取 + XML 解析 + 合成回退
│   ├── price_metrics.py      # daily/monthly spread、负/高电价小时、波动率
│   ├── scoring/
│   │   ├── common.py         # 归一化工具
│   │   ├── market.py         # Market Revenue Score
│   │   ├── site.py           # Grid/Land/Permitting/Community/Environmental
│   │   └── suitability.py    # BESS Suitability Score（加权综合）
│   ├── revenue_model.py      # 2h/4h BESS 简化收益模型 (NPV/IRR/回收期/LCOE)
│   ├── mock_data.py          # 地块/项目/国家汇总 mock 生成
│   ├── io_utils.py           # CSV/Parquet/JSON 写出
│   └── generate.py           # 端到端编排 CLI
├── tests/                    # pytest 单元 / 集成测试
└── output/                   # 生成的交付数据（tabular/ + api/）
```

## 安装

```bash
cd data-pipeline
pip install -r requirements.txt
```

## 运行管道

```bash
# 默认：回溯 365 天，每国 12 个地块，输出到 ./output
python -m bessatlas.generate --output ./output --days 365 --parcels 12

# 可复现输出（固定区间结束日）
python -m bessatlas.generate --reference-date 2026-06-01
```

### 接入真实 ENTSO-E 数据

设置环境变量后自动改用官方 Restful API（失败时回退合成）：

```bash
export ENTSOE_API_TOKEN=<your-token>   # Windows PowerShell: $env:ENTSOE_API_TOKEN="..."
python -m bessatlas.generate
```

未配置 token 时，管道使用**确定性合成电价**（模拟日内双峰、季节性、负电价与尖峰），
保证离线联调可复现。

## 输出文件

### `output/tabular/`（供后端 / 分析，CSV + Parquet）
| 文件 | 说明 |
|------|------|
| `prices_dayahead` | 四国逐小时日前电价 |
| `price_daily_metrics` | 每日 spread / 负·高电价小时 / 波动率 |
| `price_monthly_metrics` | 每月聚合指标 |
| `zone_metrics_summary` | 竞价区周期汇总（含 capture_spread） |
| `countries` | 国家汇总（含六维评分展平） |
| `parcels` | 地块（含 ScoreBreakdown 展平） |
| `projects` | 项目（含财务快照展平） |
| `bess_revenue_model` | 各国 2h vs 4h 收益模型结果 |

### `output/api/`（供前端，JSON，符合 `API_SPEC`）
`countries.json`、`parcels.json`、`projects.json`（`ParcelSummary` / `ProjectSummary` / `CountrySummary` 形状）。

### `output/manifest.json`
本次运行的元数据：期间、电价来源、文件路径、汇总统计。

## 评分体系

| 维度 | 模块 | 关键输入 | API 映射 |
|------|------|----------|----------|
| Market Revenue | `scoring/market.py` | spread、波动率、高/负电价小时、FCR/aFRR/容量 | `market` |
| Grid Connection | `scoring/site.py` | 变电站距离/电压、可用容量、拥堵 | `grid` |
| Land Suitability | `scoring/site.py` | 面积、用地类型、可得性 | `land` |
| Permitting Risk | `scoring/site.py` | 许可时长、运营商数量 | → `regulatory` |
| Community Sentiment | `scoring/site.py` | 接受度、用地类型 | → `regulatory` |
| Environmental | `scoring/site.py` | 环境压力、约束严重度 | `environmental` |
| **BESS Suitability** | `scoring/suitability.py` | 六维加权综合 | `overall` |

默认权重见 `config.SuitabilityWeights`：market 0.32 / grid 0.26 / permitting 0.14 /
land 0.12 / environmental 0.10 / community 0.06。`regulatory = 0.7·permitting + 0.3·community`。

## 测试

```bash
cd data-pipeline
python -m pytest -q
```

## 重要说明

- 国家画像与市场基准为**公开经验值**，非实时数据，仅用于演示与联调。
- 收益模型为**简化版**（单日套利循环 + 线性衰减 + 固定辅助服务），用于早期筛选，非投资级测算。
