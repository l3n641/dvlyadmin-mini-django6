# -*- coding: utf-8 -*-

from .asn_service import AsnService

# 向后兼容的函数式薄包装（推荐新代码直接使用 AsnService）
generate_asn_code = AsnService.generate_asn_code
resolve_detail_purchase_price = AsnService.resolve_detail_purchase_price


def parse_and_build_asn_items(raw_items, asn_code: str, supplier_name: str, creater: str = ""):
    return AsnService(creater=creater).parse_and_build_items(raw_items, asn_code, supplier_name)


def putaway_asn_detail(*, detail, bin_obj, qty: int, creater: str = "", user=None):
    return AsnService(user=user, creater=creater).putaway_detail(detail=detail, bin_obj=bin_obj, qty=qty)


__all__ = [
    "AsnService",
    "generate_asn_code",
    "parse_and_build_asn_items",
    "putaway_asn_detail",
    "resolve_detail_purchase_price",
]
