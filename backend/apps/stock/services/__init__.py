# -*- coding: utf-8 -*-

from .cost_fifo_service import StockCostFifoService
from .stock_service import StockService

# 向后兼容的函数式薄包装（推荐新代码直接使用 StockService / StockCostFifoService）
get_bin_property_bucket = StockService.get_bin_property_bucket
refresh_bin_empty_label = StockService.refresh_bin_empty_label
resolve_default_unit_cost = StockCostFifoService.resolve_default_unit_cost


def upsert_daily_cyclecount(bin_name: str, goods_code: str, goods_qty: int, creater: str = "", user=None):
    return StockService(user=user, creater=creater).upsert_daily_cyclecount(
        bin_name=bin_name, goods_code=goods_code, goods_qty=goods_qty
    )


def sync_goods_stock(goods_code: str, goods_desc: str = "", supplier: str = "", creater: str = "", user=None):
    return StockService(user=user, creater=creater).sync_goods_stock(
        goods_code=goods_code, goods_desc=goods_desc, supplier=supplier
    )


def sync_multiple_goods_stock(goods_codes, creater: str = "", user=None):
    return StockService(user=user, creater=creater).sync_multiple_goods_stock(goods_codes)


def record_putaway_to_stock(*, creater: str = "", user=None, **kwargs):
    return StockService(user=user, creater=creater).record_putaway(**kwargs)


def move_stock_bin(*, creater: str = "", user=None, **kwargs):
    return StockService(user=user, creater=creater).move_bin(**kwargs)


def generate_daily_cyclecount(creater: str = "", user=None):
    return StockService(user=user, creater=creater).generate_daily_cyclecount()


def confirm_daily_cyclecount(items: list[dict], creater: str = "", user=None):
    return StockService(user=user, creater=creater).confirm_daily_cyclecount(items)


def generate_manual_cyclecount(goods_code: str, creater: str = "", user=None):
    return StockService(user=user, creater=creater).generate_manual_cyclecount(goods_code)


def confirm_manual_cyclecount(items: list[dict], creater: str = "", user=None):
    return StockService(user=user, creater=creater).confirm_manual_cyclecount(items)


def backfill_stock_from_inbound():
    return StockService(creater="system").backfill_from_inbound()


def record_inbound_cost_layer(*, creater: str = "", user=None, **kwargs):
    return StockCostFifoService(user=user, creater=creater).record_inbound_layer(**kwargs)


def allocate_fifo_for_outbound(*, creater: str = "", user=None, **kwargs):
    return StockCostFifoService(user=user, creater=creater).allocate_for_outbound(**kwargs)


def init_opening_cost_layers(creater: str = "system", user=None):
    return StockCostFifoService(user=user, creater=creater).init_opening_layers()


def get_cost_layer_summary(queryset=None):
    return StockCostFifoService().get_summary(queryset=queryset)


__all__ = [
    "StockService",
    "StockCostFifoService",
    "allocate_fifo_for_outbound",
    "backfill_stock_from_inbound",
    "confirm_daily_cyclecount",
    "confirm_manual_cyclecount",
    "generate_daily_cyclecount",
    "generate_manual_cyclecount",
    "get_bin_property_bucket",
    "get_cost_layer_summary",
    "init_opening_cost_layers",
    "move_stock_bin",
    "record_inbound_cost_layer",
    "record_putaway_to_stock",
    "refresh_bin_empty_label",
    "resolve_default_unit_cost",
    "sync_goods_stock",
    "sync_multiple_goods_stock",
    "upsert_daily_cyclecount",
]
