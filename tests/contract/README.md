# tests/contract/

Python 后端引擎与 TypeScript ``packages/scoring-engine`` / ``packages/revenue-engine`` 的**契约一致性测试**。

## 运行前
```bash
npm run build:scoring
npm run build:revenue
cd apps/api && pytest tests/test_contract_engines.py
```

## 原理
1. ``fixtures/engines.json`` 定义输入用例；
2. ``run_ts_engines.mjs`` 调用 TS 引擎输出 golden JSON；
3. ``apps/api/tests/test_contract_engines.py`` 用相同输入跑 Python port 并逐字段比对。

Python 评分/财务实现须与 TS 引擎保持同步；变更任一侧时须同时更新并跑通本测试。
