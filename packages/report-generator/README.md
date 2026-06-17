# packages/report-generator

一页式「场址初筛报告」生成器（Python 包 `bessatlas_reports`）。

## 安装
```bash
pip install -e packages/report-generator
```

## 使用
```python
from bessatlas_reports import SiteReportData, render_markdown

md = render_markdown(SiteReportData(...))
```

## 测试
```bash
cd packages/report-generator && pytest
```

后端 `apps/api/app/services/reporting.py` 为薄封装，将 ORM 转为 ``SiteReportData`` 后调用本包。
