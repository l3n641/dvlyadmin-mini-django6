# -*- coding: utf-8 -*-

"""
@Remark: 平台刊登草稿嵌套管理、一键发布与美客多防呆拆分视图集
"""
import copy
from typing import Any, Dict, List

from django.db import transaction
from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.pim_listing.models import (
    ChannelListing,
    ChannelListingVariant,
    ListingStatusChoices,
    PlatformChoices,
)
from apps.pim_listing.serializers import ChannelListingSerializer
from apps.pim_listing.services import (
    AdapterError,
    ListingValidationError,
    PlatformAPIError,
    PlatformNotImplementedError,
    PublishService,
)
from utils.jsonResponse import DetailResponse, ErrorResponse

PLATFORM_TITLE_MAX_LENGTH = {
    PlatformChoices.MERCADO: 60,
    PlatformChoices.SHOPEE: 120,
    PlatformChoices.AMAZON: 200,
}


def _build_split_title(base_title: str, variant: ChannelListingVariant, platform: str) -> str:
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


def _merge_split_pictures(parent_pictures: List[Any], variant_picture_url: str) -> List[Any]:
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


def _merge_spu_and_variant_attributes(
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


class ChannelListingViewSet(CustomModelViewSet):
    """
    平台刊登草稿管理与一键发布接口：
    - GET / POST /api/pim/listings/
    - GET / PUT / PATCH / DELETE /api/pim/listings/{id}/
    - POST /api/pim/listings/{id}/publish/
    - POST /api/pim/listings/{id}/split-to-singles/
    """
    queryset = (
        ChannelListing.objects.select_related("shop")
        .prefetch_related("variants", "variants__master_profile")
        .order_by("-updated_at")
    )
    serializer_class = ChannelListingSerializer
    create_serializer_class = ChannelListingSerializer
    update_serializer_class = ChannelListingSerializer
    filterset_fields = ("platform", "status", "shop", "has_variations", "category_id")
    search_fields = (
        "title",
        "category_id",
        "platform_item_id",
        "variants__target_sku",
        "variants__seller_sku",
    )

    @action(methods=["post"], detail=True, url_path="publish")
    def publish(self, request, *args, **kwargs):
        """
        触发一键发布至对应平台并回写 oms_analytics.models.PlatformSkuMapping
        """
        listing = self.get_object()
        try:
            result = PublishService.publish(listing)
        except ListingValidationError as exc:
            return ErrorResponse(msg=str(exc), code=400)
        except (AdapterError, PlatformAPIError, PlatformNotImplementedError) as exc:
            listing.refresh_from_db()
            return ErrorResponse(
                msg=str(exc),
                code=400,
                data={
                    "listing_id": str(listing.id),
                    "status": listing.status,
                    "error_message": listing.error_message,
                },
            )

        listing.refresh_from_db()
        if getattr(listing, "_prefetched_objects_cache", None):
            listing._prefetched_objects_cache = {}
        serializer = self.get_serializer(listing)
        return DetailResponse(
            data={
                **result,
                "listing": serializer.data,
            },
            msg="刊登发布成功",
        )

    @action(methods=["post"], detail=True, url_path="split-to-singles")
    def split_to_singles(self, request, *args, **kwargs):
        """
        美客多防呆辅助接口：
        将多价格/多变体草稿一键裂变为 N 条独立的单品/组合装 ChannelListing 草稿。
        可选请求体参数：{"delete_source": false}
        """
        source_listing = self.get_object()
        if source_listing.status == ListingStatusChoices.PUBLISHED:
            return ErrorResponse(msg="已发布的刊登链接不支持拆分操作", code=400)

        variants = list(source_listing.variants.all())
        if len(variants) < 2:
            return ErrorResponse(msg="当前草稿变体数量少于 2 个，无需拆分为独立链接", code=400)

        delete_source = bool(request.data.get("delete_source", False))
        user = getattr(request, "user", None)
        if user and str(user) != "AnonymousUser":
            audit_kwargs: Dict[str, Any] = {
                "creator": user,
                "modifier": getattr(user, "id", None),
                "dept_belong": getattr(user, "dept_id", None) or source_listing.dept_belong,
            }
        else:
            audit_kwargs = {
                "creator": source_listing.creator,
                "modifier": source_listing.modifier,
                "dept_belong": source_listing.dept_belong,
            }

        created_listings: List[ChannelListing] = []
        source_id = str(source_listing.id)

        with transaction.atomic():
            for variant in variants:
                new_title = _build_split_title(
                    source_listing.title, variant, source_listing.platform
                )
                new_pictures = _merge_split_pictures(
                    source_listing.pictures or [], variant.picture_url
                )
                new_spu_attrs = _merge_spu_and_variant_attributes(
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

        serializer = self.get_serializer(ordered_listings, many=True)
        return DetailResponse(
            data={
                "source_listing_id": source_id,
                "source_deleted": delete_source,
                "created_count": len(ordered_listings),
                "listings": serializer.data,
            },
            msg=f"已成功拆分为 {len(ordered_listings)} 条独立单品/组合装刊登草稿",
        )
