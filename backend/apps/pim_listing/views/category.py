# -*- coding: utf-8 -*-

"""
@Remark: 平台类目预测与类目属性 Schema（7天缓存 + 自动预填）接口
"""
from typing import Any, Dict

from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.pim_listing.models import MasterProductProfile, PlatformChoices
from apps.pim_listing.services import (
    AdapterError,
    PlatformAPIError,
    PlatformAdapterFactory,
    PlatformNotImplementedError,
    SchemaService,
)
from utils.jsonResponse import DetailResponse, ErrorResponse


class CategoryPredictAPIView(CustomAPIView):
    """
    标题预测推荐类目接口：
    GET /api/pim/categories/predict/?platform={platform}&q={title}&shop_id={optional}
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        platform = str(request.query_params.get("platform") or "").strip().upper()
        title = str(request.query_params.get("q") or "").strip()
        shop_id = str(request.query_params.get("shop_id") or "").strip() or None

        if platform not in PlatformChoices.values:
            return ErrorResponse(
                msg=f"无效的平台参数 platform（支持: {', '.join(PlatformChoices.values)}）",
                code=400,
            )
        if not title:
            return ErrorResponse(msg="请提供商品标题查询参数 q", code=400)

        shop = SchemaService.resolve_shop_for_platform(platform, shop_id=shop_id)
        try:
            adapter = PlatformAdapterFactory.get_adapter(platform, shop=shop)
            predictions = adapter.predict_category(title)
        except (AdapterError, PlatformAPIError, PlatformNotImplementedError) as exc:
            return ErrorResponse(msg=str(exc), code=400)

        return DetailResponse(
            data={
                "platform": platform,
                "query": title,
                "categories": predictions,
            },
            msg="类目预测成功",
        )


class CategorySchemaAPIView(CustomAPIView):
    """
    获取平台类目清洗后的统一前端表单 Schema（7 天缓存机制），
    并在传入 profile_id 时自动结合 ChannelAttributeMapping 计算 prefilled_values：
    GET /api/pim/categories/schema/?platform={platform}&category_id={id}&profile_id={optional}
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        platform = str(request.query_params.get("platform") or "").strip().upper()
        category_id = str(request.query_params.get("category_id") or "").strip()
        profile_id = str(request.query_params.get("profile_id") or "").strip()
        shop_id = str(request.query_params.get("shop_id") or "").strip() or None
        force_refresh = str(request.query_params.get("refresh") or "").strip().lower() in (
            "1",
            "true",
            "yes",
        )

        if platform not in PlatformChoices.values:
            return ErrorResponse(
                msg=f"无效的平台参数 platform（支持: {', '.join(PlatformChoices.values)}）",
                code=400,
            )
        if not category_id:
            return ErrorResponse(msg="请提供类目参数 category_id", code=400)

        profile = None
        if profile_id:
            profile = MasterProductProfile.objects.filter(id=profile_id).first()
            if profile is None:
                return ErrorResponse(msg=f"未找到指定的产品母档案: {profile_id}", code=404)

        shop = SchemaService.resolve_shop_for_platform(platform, shop_id=shop_id)
        try:
            schema_obj, from_cache = SchemaService.get_or_sync_category_schema(
                platform=platform,
                category_id=category_id,
                shop=shop,
                force_refresh=force_refresh,
            )
        except (AdapterError, PlatformAPIError, PlatformNotImplementedError) as exc:
            return ErrorResponse(msg=str(exc), code=400)

        prefilled_values: Dict[str, Any] = {}
        if profile is not None:
            prefilled_values = SchemaService.compute_prefilled_values(
                platform=platform,
                category_id=category_id,
                profile=profile,
            )

        synced_at_str = (
            schema_obj.synced_at.strftime("%Y-%m-%d %H:%M:%S")
            if schema_obj.synced_at
            else None
        )
        return DetailResponse(
            data={
                "platform": platform,
                "category_id": category_id,
                "category_name": schema_obj.category_name,
                "from_cache": from_cache,
                "synced_at": synced_at_str,
                "normalized_schema": schema_obj.normalized_schema,
                "prefilled_values": prefilled_values,
            },
            msg="获取类目 Schema 成功",
        )
