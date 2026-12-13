# -*- coding: utf-8 -*-

"""
@Remark: 平台刊登草稿拆分等编排业务服务类
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List

from django.db import transaction

from apps.base_service import BaseService, ServiceError
from apps.pim_listing.models import (
    ChannelListing,
    ChannelListingVariant,
    ListingStatusChoices,
    PlatformChoices,
)

PLATFORM_TITLE_MAX_LENGTH = {
    PlatformChoices.MERCADO: 60,
    PlatformChoices.SHOPEE: 120,
    PlatformChoices.AMAZON: 200,
}


class ListingService(BaseService):
    """平台刊登草稿业务服务（防呆拆分为单品等）"""

    @staticmethod
    def build_split_title(base_title: str, variant: ChannelListingVariant, platform: str) -> str:
        suffix_parts: List[str] = []
        for attr in variant.variant_attributes or []:
            if isinstance(attr, dict):
                val = str(attr.get("value_name") or attr.get("value_id") or "").strip()
                if val:
                    suffix_parts.append(val)

        suffix = " ".join(suffix_parts).strip() or (variant.seller_sku or variant.target_sku or "").strip()
        combined = f"{(base_title or '').strip()} - {suffix}" if suffix else (base_title or "").strip()

        max_len = PLATFORM_TITLE_MAX_LENGTH.get(platform, 255)
        if len(combined) > max_len:
            combined = combined[:max_len].rstrip(" -")
        return combined

    @staticmethod
    def merge_split_pictures(parent_pictures: List[Any], variant_picture_url: str) -> List[Any]:
        result: List[Any] = []
        seen = set()

        def _add(item: Any) -> None:
            key = item.get("source") or item.get("url") or item.get("id") if isinstance(item, dict) else str(item).strip()
            if key and key not in seen:
                seen.add(key)
                result.append(item)

        if (variant_picture_url or "").strip():
            _add(variant_picture_url.strip())
        for pic in parent_pictures or []:
            _add(pic)
        return result

    @staticmethod
    def merge_spu_and_variant_attributes(
        spu_attributes: List[Any],
        variant_attributes: List[Any],
    ) -> List[Any]:
        merged: List[Any] = copy.deepcopy(spu_attributes or [])
        existing_ids = {
            str(a.get("id")).strip().upper()
            for a in merged
            if isinstance(a, dict) and a.get("id")
        }
        for v_attr in variant_attributes or []:
            if not isinstance(v_attr, dict):
                continue
            attr_id = str(v_attr.get("id") or "").strip().upper()
            if attr_id and attr_id in existing_ids:
                continue
            merged.append(copy.deepcopy(v_attr))
            if attr_id:
                existing_ids.add(attr_id)
        return merged

    @transaction.atomic
    def split_to_singles(
        self,
        source_listing: ChannelListing,
        *,
        delete_source: bool = False,
    ) -> tuple[str, List[ChannelListing]]:
        """
        将多价格/多变体草稿一键裂变为 N 条独立的单品/组合装 ChannelListing 草稿。
        返回 (source_listing_id, ordered_created_listings)。
        """
        if source_listing.status == ListingStatusChoices.PUBLISHED:
            raise ServiceError("已发布的刊登链接不支持拆分操作")

        variants = list(source_listing.variants.all())
        if len(variants) < 2:
            raise ServiceError("当前草稿变体数量少于 2 个，无需拆分为独立链接")

        if self.user is not None:
            audit_kwargs: Dict[str, Any] = {
                "creator": self.user,
                "modifier": getattr(self.user, "id", None),
                "dept_belong": getattr(self.user, "dept_id", None) or source_listing.dept_belong,
            }
        else:
            audit_kwargs = {
                "creator": source_listing.creator,
                "modifier": source_listing.modifier,
                "dept_belong": source_listing.dept_belong,
            }

        created_listings: List[ChannelListing] = []
        source_id = str(source_listing.id)

        for variant in variants:
            new_title = self.build_split_title(
                source_listing.title, variant, source_listing.platform
            )
            new_pictures = self.merge_split_pictures(
                source_listing.pictures or [], variant.picture_url
            )
            new_spu_attrs = self.merge_spu_and_variant_attributes(
                source_listing.spu_attributes or [],
                variant.variant_attributes or [],
            )

            new_listing = ChannelListing.objects.create(
                shop=source_listing.shop,
                platform=source_listing.platform,
                category_id=source_listing.category_id,
                title=new_title,
                description=source_listing.description,
                pictures=new_pictures,
                has_variations=False,
                spu_attributes=new_spu_attrs,
                extra_config=copy.deepcopy(source_listing.extra_config or {}),
                status=ListingStatusChoices.DRAFT,
                error_message="",
                **audit_kwargs,
            )

            ChannelListingVariant.objects.create(
                listing=new_listing,
                master_profile=variant.master_profile,
                target_type=variant.target_type,
                target_sku=variant.target_sku,
                seller_sku=variant.seller_sku or variant.target_sku,
                variant_attributes=[],
                price=variant.price,
                available_quantity=variant.available_quantity,
                picture_url=variant.picture_url,
                **audit_kwargs,
            )
            created_listings.append(new_listing)

        if delete_source:
            source_listing.delete()

        created_ids = [item.id for item in created_listings]
        hydrated = (
            ChannelListing.objects.filter(id__in=created_ids)
            .select_related("shop")
            .prefetch_related("variants", "variants__master_profile")
        )
        hydrated_map = {str(obj.id): obj for obj in hydrated}
        ordered_listings = [
            hydrated_map[str(item.id)]
            for item in created_listings
            if str(item.id) in hydrated_map
        ]
        return source_id, ordered_listings
