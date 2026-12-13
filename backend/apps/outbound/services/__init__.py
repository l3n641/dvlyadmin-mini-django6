# -*- coding: utf-8 -*-

from .dn_service import DnService
from .profit_service import ProfitService

# 向后兼容的函数式薄包装（推荐新代码直接使用 DnService / ProfitService）
get_goods_unit_price = DnService.get_goods_unit_price
resolve_dn_detail_sale_price = DnService.resolve_detail_sale_price


def parse_and_build_dn_items(raw_items, dn_code: str, customer_name: str, creater: str = ""):
    return DnService(creater=creater).parse_and_build_items(raw_items, dn_code, customer_name)


def apply_fifo_cost_on_dispatch(*, dn_obj, dn_details, creater: str = "", user=None):
    return DnService(user=user, creater=creater).apply_fifo_cost_on_dispatch(
        dn_obj=dn_obj, dn_details=dn_details
    )


def get_profit_summary(**kwargs):
    return ProfitService().get_summary(**kwargs)


__all__ = [
    "DnService",
    "ProfitService",
    "apply_fifo_cost_on_dispatch",
    "get_goods_unit_price",
    "get_profit_summary",
    "parse_and_build_dn_items",
    "resolve_dn_detail_sale_price",
]
