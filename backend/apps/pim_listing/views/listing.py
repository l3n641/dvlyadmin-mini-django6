# -*- coding: utf-8 -*-

"""
@Remark: 平台刊登草稿嵌套管理、一键发布与美客多防呆拆分视图集
"""
from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.pim_listing.models import ChannelListing
from apps.pim_listing.serializers import ChannelListingSerializer
from apps.pim_listing.services import (
    AdapterError,
    ListingService,
    ListingValidationError,
    PlatformAPIError,
    PlatformNotImplementedError,
    PublishService,
)
from utils.jsonResponse import DetailResponse, ErrorResponse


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
        delete_source = bool(request.data.get("delete_source", False))
        source_id, ordered_listings = ListingService.from_request(request).split_to_singles(
            source_listing,
            delete_source=delete_source,
        )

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
