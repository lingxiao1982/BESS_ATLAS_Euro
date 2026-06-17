# tests/

跨包/集成测试**协调目录**（AGENT_TASKS §3，共享）。

各模块的单元测试就近放置，不集中于此：
- 后端：`apps/api/tests/`（pytest）
- TS 数据管道：`packages/data-pipeline/tests/`（node:test）
- 评分/收益引擎：`packages/scoring-engine/`、`packages/revenue-engine/`（待建）
- 前端：`apps/web/`（待建）

本目录用于后续承载**契约一致性测试**（前端 mock JSON ↔ 后端响应 ↔ shared-types）
与端到端验收脚本（对照 `docs/ACCEPTANCE.md` §20 Demo Script）。
