# -*- coding: utf-8 -*-

"""
@Remark: 业务层公共纯函数工具（金额精度、日期区间、操作人/审计字段）
"""
from __future__ import annotations

from datetime import date, datetime, time

from django.utils import timezone
from django.utils.dateparse import parse_date


def round_money(value) -> float:
    """统一金额两位小数精度"""
    return round(float(value or 0.0), 2)


def get_local_today() -> date:
    """获取当前时区的本地日期"""
    now = timezone.now()
    return timezone.localdate(now) if timezone.is_aware(now) else now.date()


def parse_date_range(
    start_date: str = "",
    end_date: str = "",
) -> tuple[datetime | None, datetime | None]:
    """将 YYYY-MM-DD 起止日期解析为时区感知的起止 datetime"""
    start_dt = None
    end_dt = None
    aware = timezone.is_aware(timezone.now())

    if start_date:
        parsed_start = parse_date(str(start_date).strip())
        if parsed_start:
            start_dt = datetime.combine(parsed_start, time.min)
            if aware:
                start_dt = timezone.make_aware(start_dt)

    if end_date:
        parsed_end = parse_date(str(end_date).strip())
        if parsed_end:
            end_dt = datetime.combine(parsed_end, time.max)
            if aware:
                end_dt = timezone.make_aware(end_dt)

    return start_dt, end_dt


def resolve_operator_name(user, default: str = "") -> str:
    """从认证用户对象解析操作人显示名称"""
    if user and getattr(user, "is_authenticated", False):
        return getattr(user, "name", "") or getattr(user, "username", "") or default
    return default


def resolve_modifier(user) -> str | None:
    """从认证用户对象解析修改人标识"""
    if user and getattr(user, "is_authenticated", False):
        return getattr(user, "username", None) or str(user.id)
    return None


def build_create_audit_fields(user=None, creater: str = "", default_creater: str = "") -> dict:
    """构造模型创建时的审计字段（creater / creator）"""
    auth_user = user if (user and getattr(user, "is_authenticated", False)) else None
    resolved_creater = (creater or "").strip() or resolve_operator_name(auth_user, default=default_creater)
    return {
        "creater": resolved_creater,
        "creator": auth_user,
    }


def build_update_audit_fields(user=None) -> dict:
    """构造模型更新时的修改人字段（modifier）"""
    modifier = resolve_modifier(user)
    return {"modifier": modifier} if modifier else {}
