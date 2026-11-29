# -*- coding: utf-8 -*-

"""
@Remark: 多平台刊登适配器工厂与导出入口
"""
from typing import Dict, Optional, Type

from apps.pim_listing.models import ChannelShopConfig, PlatformChoices
from apps.pim_listing.services.adapters.amazon_adapter import AmazonAdapter
from apps.pim_listing.services.adapters.base import (
    AdapterError,
    BasePlatformAdapter,
    ListingValidationError,
    NormalizedSchemaBuilder,
    PlatformAPIError,
    PlatformNotImplementedError,
)
from apps.pim_listing.services.adapters.meli_adapter import MeliAdapter
from apps.pim_listing.services.adapters.shopee_adapter import ShopeeAdapter


class PlatformAdapterFactory:
    """
    多平台刊登适配器工厂类
    """

    REGISTRY: Dict[str, Type[BasePlatformAdapter]] = {
        PlatformChoices.MERCADO: MeliAdapter,
        PlatformChoices.SHOPEE: ShopeeAdapter,
        PlatformChoices.AMAZON: AmazonAdapter,
    }

    @classmethod
    def register(cls, platform: str, adapter_cls: Type[BasePlatformAdapter]) -> None:
        """
        注册或覆盖指定平台的适配器实现类
        """
        platform_key = (platform or "").strip().upper()
        if not platform_key:
            raise AdapterError("平台标识不能为空")
        cls.REGISTRY[platform_key] = adapter_cls

    @classmethod
    def get_adapter(
        cls,
        platform: str,
        shop: Optional[ChannelShopConfig] = None,
        **kwargs,
    ) -> BasePlatformAdapter:
        """
        根据平台标识获取对应平台适配器实例
        """
        platform_key = (platform or "").strip().upper()
        adapter_cls = cls.REGISTRY.get(platform_key)
        if adapter_cls is None:
            raise AdapterError(f"不支持的刊登平台: {platform}")
        return adapter_cls(shop=shop, **kwargs)


__all__ = [
    "AdapterError",
    "AmazonAdapter",
    "BasePlatformAdapter",
    "ListingValidationError",
    "MeliAdapter",
    "NormalizedSchemaBuilder",
    "PlatformAPIError",
    "PlatformAdapterFactory",
    "PlatformNotImplementedError",
    "ShopeeAdapter",
]
