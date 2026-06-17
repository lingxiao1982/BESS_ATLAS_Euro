"""通用工具：日期/时间解析。

后端内部统一以 **naive UTC** datetime 比较（DB 存储 naive UTC）。
"""

from __future__ import annotations

from datetime import datetime, timezone

from dateutil import parser as _dateutil_parser

from .common import bad_request


def parse_date(value: str | None) -> datetime | None:
    """解析日期或日期时间字符串为 naive(UTC) datetime；None 透传。

    支持 ``YYYY-MM-DD`` 与 ISO datetime（含 ``Z`` / 时区偏移，统一归一到 UTC）。
    解析失败抛 400。
    """
    if value is None or value == "":
        return None
    try:
        dt = _dateutil_parser.parse(value)
    except (ValueError, OverflowError) as exc:
        raise bad_request(f"Invalid date: {value!r}", {"error": str(exc)})
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


#: 时间解析（带时区归一到 UTC）的别名，语义更清晰。
parse_datetime_utc = parse_date
