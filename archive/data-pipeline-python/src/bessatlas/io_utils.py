"""输出工具：统一写出 CSV / Parquet / JSON。

约定：表格类数据同时写 ``.csv`` 与 ``.parquet``（供后端/分析）；
API 形状数据写 ``.json``（供前端直接消费）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def ensure_dir(path: Path) -> Path:
    """确保目录存在并返回。"""
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_table(df: pd.DataFrame, out_dir: Path, name: str) -> dict[str, str]:
    """将 DataFrame 同时写为 CSV 与 Parquet。

    Args:
        df: 待写出的表。
        out_dir: 输出目录。
        name: 文件名（不含扩展名）。

    Returns:
        dict：``{"csv": path, "parquet": path}``。
    """
    ensure_dir(out_dir)
    csv_path = out_dir / f"{name}.csv"
    parquet_path = out_dir / f"{name}.parquet"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    df.to_parquet(parquet_path, index=False)
    return {"csv": str(csv_path), "parquet": str(parquet_path)}


def write_json(data: Any, out_dir: Path, name: str) -> str:
    """写出 JSON（UTF-8，保留非 ASCII，缩进 2）。"""
    ensure_dir(out_dir)
    path = out_dir / f"{name}.json"
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, default=_json_default)
    return str(path)


def _json_default(obj: Any) -> Any:
    """兜底序列化：pandas/np 标量与 Timestamp。"""
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    if hasattr(obj, "item"):
        return obj.item()
    return str(obj)


def strip_internal_keys(record: dict) -> dict:
    """移除以下划线开头的内部辅助字段，得到对外 API 形状。"""
    return {k: v for k, v in record.items() if not k.startswith("_")}
