# -*- coding: utf-8 -*-

"""
@Remark: Amazon 巴西站（SP-API）平台适配器标准桩代码（二期接入预留）
"""
from typing import Any, Dict, List

from apps.pim_listing.models import ChannelListing, PlatformChoices
from apps.pim_listing.services.adapters.base import (
    BasePlatformAdapter,
    PlatformNotImplementedError,
)


class AmazonAdapter(BasePlatformAdapter):
    """
    Amazon Brazil (SP-API, Marketplace A2Q3Y263D00KWC) 预留标准适配器桩代码。

    二期对接计划:
    - predict_category: GET /definitions/2020-09-01/productTypes?keywords={title}&marketplaceIds=A2Q3Y263D00KWC
    - fetch_and_normalize_schema: GET /definitions/2020-09-01/productTypes/{productType} 解析 JSON Schema
    - publish_item: PUT /listings/2021-08-01/items/{sellerId}/{sku}（父子变体通过 parentage_level/child_parent_sku_relationship 绑定）
    """

    platform = PlatformChoices.AMAZON
    MARKETPLACE_ID = "A2Q3Y263D00KWC"
    SP_API_ENDPOINT = "https://sellingpartnerapi-na.amazon.com"

    def predict_category(self, title: str) -> List[Dict[str, Any]]:
        raise PlatformNotImplementedError(
            "Amazon BR 类目预测接口尚未实现（二期 SP-API 预留桩代码）"
        )

    def fetch_and_normalize_schema(self, category_id: str) -> Dict[str, Any]:
        raise PlatformNotImplementedError(
            "Amazon BR Product Type 属性 Schema 清洗接口尚未实现（二期 SP-API 预留桩代码）"
        )

    def validate_before_publish(self, listing: ChannelListing) -> None:
        raise PlatformNotImplementedError(
            "Amazon BR 刊登前置校验尚未实现（二期 SP-API 预留桩代码）"
        )

    def publish_item(self, listing: ChannelListing) -> Dict[str, Any]:
        raise PlatformNotImplementedError(
            "Amazon BR 一键刊登接口尚未实现（二期 SP-API 预留桩代码）"
        )
