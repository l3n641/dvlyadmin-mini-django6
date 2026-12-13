# -*- coding: utf-8 -*-

"""
@Remark: 标准产品母档案管理视图集（含仓库 goods 表商品 SKU/SPU/标题搜索接口）
"""
from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.pim_listing.models import MasterProductProfile
from apps.pim_listing.serializers import MasterProductProfileSerializer
from apps.pim_listing.services import ProfileService
from utils.jsonResponse import SuccessResponse


class MasterProductProfileViewSet(CustomModelViewSet):
    """
    标准产品母档案管理接口：
    GET / POST /api/pim/profiles/
    GET / PUT / PATCH / DELETE /api/pim/profiles/{id}/
    GET /api/pim/profiles/goods-search/?search_field=all|sku|spu|title&keyword=xxx&page=1&limit=20
    """
    queryset = MasterProductProfile.objects.all().order_by("-updated_at")
    serializer_class = MasterProductProfileSerializer
    create_serializer_class = MasterProductProfileSerializer
    update_serializer_class = MasterProductProfileSerializer
    filterset_fields = ("target_type", "brand_name")
    search_fields = ("target_sku", "standard_title", "brand_name", "gtin_ean")

    @action(detail=False, methods=["get"], url_path="goods-search")
    def goods_search(self, request):
        """
        按 SKU (goods_code) / SPU (spu) / 标题 (goods_desc) 搜索仓库 goods 表产品，
        返回商品基础信息、全部图片（供自动同步图册）与实时可售库存。
        """
        search_field = str(request.query_params.get("search_field") or "all").strip().lower()
        keyword = str(
            request.query_params.get("keyword")
            or request.query_params.get("search")
            or ""
        ).strip()
        try:
            page = int(request.query_params.get("page", 1))
        except (TypeError, ValueError):
            page = 1
        try:
            limit = int(request.query_params.get("limit", 20))
        except (TypeError, ValueError):
            limit = 20

        result = ProfileService.from_request(request).search_warehouse_goods(
            search_field=search_field,
            keyword=keyword,
            page=page,
            limit=limit,
        )
        return SuccessResponse(
            data=result["items"],
            page=result["page"],
            limit=result["limit"],
            total=result["total"],
            msg="查询成功",
        )
