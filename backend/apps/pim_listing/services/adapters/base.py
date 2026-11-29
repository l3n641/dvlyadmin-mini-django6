# -*- coding: utf-8 -*-

"""
@Remark: 多平台刊登适配器抽象基类、统一异常与标准前端表单协议构造器
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import requests

from apps.pim_listing.models import (
    ChannelListing,
    ChannelListingVariant,
    ChannelShopConfig,
)


class AdapterError(Exception):
    """平台适配器基础业务异常"""

    def __init__(self, message: str, *, code: str = "ADAPTER_ERROR", detail: Any = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.detail = detail


class ListingValidationError(AdapterError):
    """刊登前置校验失败异常（向前端透传明确业务提示）"""

    def __init__(self, message: str, *, detail: Any = None):
        super().__init__(message, code="LISTING_VALIDATION_ERROR", detail=detail)


class PlatformAPIError(AdapterError):
    """外部电商平台 API 调用异常"""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        response_body: Any = None,
    ):
        super().__init__(message, code="PLATFORM_API_ERROR", detail=response_body)
        self.status_code = status_code
        self.response_body = response_body


class PlatformNotImplementedError(NotImplementedError, AdapterError):
    """平台适配器预留桩代码未实现异常"""

    def __init__(self, message: str):
        NotImplementedError.__init__(self, message)
        AdapterError.__init__(self, message, code="PLATFORM_NOT_IMPLEMENTED")


class NormalizedSchemaBuilder:
    """
    统一前端表单 JSON 协议（Normalized Schema）构造器
    """

    VALID_FIELD_TYPES = ("text", "select", "multi_select", "number_unit", "boolean")

    @classmethod
    def build_field(
        cls,
        *,
        field_id: str,
        name: str,
        field_type: str = "text",
        options: Optional[List[Dict[str, Any]]] = None,
        units: Optional[List[Dict[str, Any]]] = None,
        is_required: bool = False,
    ) -> Dict[str, Any]:
        """
        构造符合统一前端表单 JSON 协议的单条字段描述
        """
        normalized_type = field_type if field_type in cls.VALID_FIELD_TYPES else "text"
        return {
            "id": str(field_id),
            "name": str(name or field_id),
            "type": normalized_type,
            "options": list(options or []),
            "units": list(units or []),
            "is_required": bool(is_required),
        }

    @staticmethod
    def build_schema(
        *,
        platform: str,
        category_id: str,
        required_fields: Optional[List[Dict[str, Any]]] = None,
        variation_fields: Optional[List[Dict[str, Any]]] = None,
        optional_fields: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        构造统一前端表单 JSON 协议（Normalized Schema）
        """
        return {
            "platform": str(platform),
            "category_id": str(category_id),
            "required_fields": list(required_fields or []),
            "variation_fields": list(variation_fields or []),
            "optional_fields": list(optional_fields or []),
        }


class BasePlatformAdapter(ABC):
    """
    多平台刊登适配器抽象基类（MeLi / Shopee / Amazon）
    """

    platform: str = ""

    def __init__(
        self,
        shop: Optional[ChannelShopConfig] = None,
        *,
        timeout: int = 20,
        session: Optional[requests.Session] = None,
    ):
        self.shop = shop
        self.credentials: Dict[str, Any] = dict(shop.credentials or {}) if shop else {}
        self.timeout = timeout
        self.session = session or requests.Session()

    def _require_credentials(self, *keys: str) -> Dict[str, Any]:
        missing = [k for k in keys if not self.credentials.get(k)]
        if missing:
            raise PlatformAPIError(
                f"{self.platform or '平台'}店铺授权凭证缺少必要字段: {', '.join(missing)}"
            )
        return self.credentials

    @staticmethod
    def _get_listing_variants(listing: ChannelListing) -> List[ChannelListingVariant]:
        return list(listing.variants.all())

    @abstractmethod
    def predict_category(self, title: str) -> List[Dict[str, Any]]:
        """
        根据商品标题预测推荐类目
        """
        raise NotImplementedError

    @abstractmethod
    def fetch_and_normalize_schema(self, category_id: str) -> Dict[str, Any]:
        """
        拉取平台原生类目属性，并清洗为统一前端表单 JSON 协议（Normalized Schema）
        """
        raise NotImplementedError

    def fetch_schema_with_raw(self, category_id: str) -> tuple[Any, Dict[str, Any]]:
        """
        同时返回原始类目 Schema 与清洗后的 Normalized Schema（便于缓存入库）
        """
        normalized = self.fetch_and_normalize_schema(category_id)
        return {}, normalized

    @abstractmethod
    def validate_before_publish(self, listing: ChannelListing) -> None:
        """
        平台专属发品前置校验；不通过时抛出 ListingValidationError
        """
        raise NotImplementedError

    @abstractmethod
    def publish_item(self, listing: ChannelListing) -> Dict[str, Any]:
        """
        将 ChannelListing 反向序列化为平台建品 Payload 并调用建品接口。

        返回约定结构:
        {
            "platform_item_id": "<平台商品ID / ASIN>",
            "variant_ids": {"<ChannelListingVariant.id>": "<平台变体ID>", ...},
            "variant_ids_by_sku": {"<seller_sku>": "<平台变体ID>", ...},
            "raw_response": {...},
        }
        """
        raise NotImplementedError
