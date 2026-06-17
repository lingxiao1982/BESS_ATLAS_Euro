# API Spec Changelog

> 依据 `docs/AGENT_TASKS.md` 黄金规则 #10：当实现与 `docs/API_SPEC.md` 出现差异时，
> 各 agent 必须在此登记并说明原因。`docs/API_SPEC.md` 始终为唯一契约来源。

格式：

```
## [日期] - <agent> - <分支>
### Changed / Added / Deprecated
- 字段/端点：原 → 新（原因）
```

---

## [Baseline] 2026-06-17 - Claude Code - feature/backend-api

### Status
- 后端 `apps/api` 实现与 `docs/API_SPEC.md` **完全对齐**，无契约偏差。
- 本文件作为基线建立；后续任何偏差需在此追加条目。

### Notes（非契约变更，仅实现说明）
- 几何字段在响应中按 API_SPEC §18.4 使用 GeoJSON；数据库开发态以 JSON 存储、
  生产态以 PostGIS `geometry(...,4326)` 存储（见 `database/` 与 `DATA_DICTIONARY.md`）。
- 评分权重严格采用 ACCEPTANCE §AC-SCORE-002 / API_SPEC §9.1：
  `0.25/0.25/0.15/0.15/0.10/0.10`（market/grid/land/permitting/community/environmental）。
  修改该权重属 AGENT_TASKS §18 停止条件，需人工批准。
