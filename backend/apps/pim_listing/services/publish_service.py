# -*- coding: utf-8 -*-

"""
@Remark: 一键发布与出单线库存映射闭环服务
"""
import importlib
import logging
from typing import Any, Dict, Iterable, List, Optional

from django.apps import apps as django_apps
from django.db import transaction

from apps.base_service import BaseService
from apps.pim_listing.models import (
    ChannelListing,
    ChannelListingVariant,
    ListingStatusChoices,
)
from apps.pim_listing.services.adapters import (
    BasePlatformAdapter,
    ListingValidationError,
    PlatformAdapterFactory,
)

logger = logging.getLogger(__name__)


class PublishService(BaseService):
    """
    一键发布与库存映射闭环服务：
    1. 执行 adapter.validate_before_publish(listing)
    2. 调用 adapter.publish_item(listing)：
       - 失败：记录 listing.error_message，状态置为 FAILED
       - 成功：在 transaction.atomic() 中更新 listing.platform_item_id、status='PUBLISHED'
         以及各变体的 platform_variation_id
    3. 自动打通出单线：遍历 listing.variants.all()，将每条变体 update_or_create 写入
       oms_analytics.models.PlatformSkuMapping
    """

    @staticmethod
    def resolve_platform_sku_mapping_model():
        """
        动态解析 oms_analytics.models.PlatformSkuMapping 模型。
        兼容顶层应用 `oms_analytics` 与 `apps.oms_analytics` 两种路径。
        """
        for module_path in ("oms_analytics.models", "apps.oms_analytics.models"):
            try:
                module = importlib.import_module(module_path)
                model_cls = getattr(module, "PlatformSkuMapping", None)
                if model_cls is not None:
                    return model_cls
            except ImportError:
                continue

        try:
            return django_apps.get_model("oms_analytics", "PlatformSkuMapping")
        except LookupError:
            return None

    @classmethod
    def sync_variants_to_platform_sku_mapping(
        cls,
        listing: ChannelListing,
        variants: Optional[Iterable[ChannelListingVariant]] = None,
        *,
        mapping_model: Any = None,
        strict: bool = False,
    ) -> int:
        """
        将刊登成功的所有变体批量 update_or_create 写入 oms_analytics.models.PlatformSkuMapping。
        返回成功写入/更新的映射条数。
        """
        sku_mapping_cls = mapping_model or cls.resolve_platform_sku_mapping_model()
        if sku_mapping_cls is None:
            msg = (
                "未找到 oms_analytics.models.PlatformSkuMapping 模型，"
                f"跳过刊登单 {listing.id} 的出单线 SKU 映射写入"
            )
            if strict:
                raise ImportError(msg)
            logger.warning(msg)
            return 0

        variant_list: List[ChannelListingVariant] = (
            list(variants) if variants is not None else list(listing.variants.all())
        )
        synced_count = 0
        shop_id = listing.shop.shop_id

        for variant in variant_list:
            platform_sku = (variant.seller_sku or variant.target_sku or "").strip()
            if not platform_sku:
                continue
            sku_mapping_cls.objects.update_or_create(
                platform=listing.platform,
                shop_id=shop_id,
                platform_sku=platform_sku,
                defaults={
                    "target_type": variant.target_type,
                    "target_sku": variant.target_sku,
                },
            )
            synced_count += 1

        return synced_count

    @classmethod
    def publish(
        cls,
        listing: ChannelListing,
        *,
        adapter: Optional[BasePlatformAdapter] = None,
        mapping_model: Any = None,
        strict_sku_mapping: bool = False,
    ) -> Dict[str, Any]:
        """
        执行一键刊登闭环流程。
        """
        if not listing.shop_id or not listing.shop:
            raise ListingValidationError("刊登草稿未关联店铺授权配置（shop）")
        if not listing.shop.is_active:
            raise ListingValidationError(
                f"店铺 {listing.shop.shop_name} ({listing.shop.shop_id}) 授权已停用，无法发布"
            )

        platform_adapter = adapter or PlatformAdapterFactory.get_adapter(listing.platform, shop=listing.shop)

        # 1. 前置校验（如 MeLi 多变体不同价拦截）；校验失败不调用外部 API，直接抛给前端
        platform_adapter.validate_before_publish(listing)

        # 2. 调用外部平台建品 API
        try:
            publish_result = platform_adapter.publish_item(listing)
        except Exception as exc:
            listing.status = ListingStatusChoices.FAILED
            listing.error_message = str(exc)
            listing.save(update_fields=["status", "error_message", "updated_at", "update_datetime"])
            raise

        platform_item_id = str(publish_result.get("platform_item_id") or "").strip()
        variant_ids_map: Dict[str, str] = publish_result.get("variant_ids") or {}
        variant_ids_by_sku: Dict[str, str] = publish_result.get("variant_ids_by_sku") or {}

        # 3. 原子更新刊登主表、变体明细表，并写入 oms_analytics.models.PlatformSkuMapping
        with transaction.atomic():
            listing.platform_item_id = platform_item_id
            listing.status = ListingStatusChoices.PUBLISHED
            listing.error_message = ""
            listing.save(
                update_fields=[
                    "platform_item_id",
                    "status",
                    "error_message",
                    "updated_at",
                    "update_datetime",
                ]
            )

            variants = list(listing.variants.all())
            for variant in variants:
                sku = (variant.seller_sku or variant.target_sku or "").strip()
                platform_var_id = variant_ids_map.get(str(variant.id)) or variant_ids_by_sku.get(sku)
                if platform_var_id:
                    variant.platform_variation_id = str(platform_var_id)
                    variant.save(update_fields=["platform_variation_id", "update_datetime"])

            synced_mappings = cls.sync_variants_to_platform_sku_mapping(
                listing,
                variants=variants,
                mapping_model=mapping_model,
                strict=strict_sku_mapping,
            )

        return {
            "listing_id": str(listing.id),
            "platform": listing.platform,
            "platform_item_id": platform_item_id,
            "status": listing.status,
            "variant_ids": variant_ids_map,
            "sku_mappings_synced": synced_mappings,
        }
