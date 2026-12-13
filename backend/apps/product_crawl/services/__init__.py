# -*- coding: utf-8 -*-

from .crawl_extension_service import CrawlExtensionService
from .crawl_product_service import CrawlProductService

# 向后兼容的函数式薄包装（推荐新代码直接使用 CrawlProductService / CrawlExtensionService）
resolve_extension_user = CrawlExtensionService.resolve_extension_user


def ingest_extension_payload(payload: dict, creator=None):
    return CrawlProductService(user=creator).ingest_extension_payload(payload)


def claim_crawl_products_to_goods(product_ids: list, user=None) -> dict:
    return CrawlProductService(user=user).claim_to_goods(product_ids)


__all__ = [
    "CrawlExtensionService",
    "CrawlProductService",
    "claim_crawl_products_to_goods",
    "ingest_extension_payload",
    "resolve_extension_user",
]
