# -*- coding: utf-8 -*-

"""
@Remark: 标准产品母档案管理视图集（含仓库 goods 表商品 SKU/SPU/标题搜索接口）
"""
from django.db.models import Q, Sum
from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import Goods
from apps.pim_listing.models import MasterProductProfile
from apps.pim_listing.serializers import MasterProductProfileSerializer
from apps.stock.models import StockList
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
            page = max(1, int(request.query_params.get("page", 1)))
        except (TypeError, ValueError):
            page = 1
        try:
            limit = min(100, max(1, int(request.query_params.get("limit", 20))))
        except (TypeError, ValueError):
            limit = 20

        qs = Goods.objects.filter(is_delete=False).order_by("-create_datetime")
        if keyword:
            if search_field == "sku":
                qs = qs.filter(Q(goods_code__icontains=keyword) | Q(goods_barcode__icontains=keyword))
            elif search_field == "spu":
                qs = qs.filter(spu__icontains=keyword)
            elif search_field == "title":
                qs = qs.filter(goods_desc__icontains=keyword)
            else:
                qs = qs.filter(
                    Q(goods_code__icontains=keyword)
                    | Q(spu__icontains=keyword)
                    | Q(goods_desc__icontains=keyword)
                    | Q(goods_barcode__icontains=keyword)
                )

        total = qs.count()
        offset = (page - 1) * limit
        goods_list = list(qs[offset : offset + limit])

        codes = [g.goods_code for g in goods_list if g.goods_code]
        stock_map = {}
        if codes:
            stock_rows = (
                StockList.objects.filter(goods_code__in=codes, is_delete=False)
                .values("goods_code")
                .annotate(
                    can_order=Sum("can_order_stock"),
                    on_hand=Sum("on_hand_stock"),
                )
            )
            for row in stock_rows:
                can_order = int(row.get("can_order") or 0)
                on_hand = int(row.get("on_hand") or 0)
                stock_map[row["goods_code"]] = max(0, can_order if can_order > 0 else on_hand)

        items = []
        for g in goods_list:
            collected_images = []
            if g.goods_image and str(g.goods_image).strip():
                collected_images.append(str(g.goods_image).strip())
            if isinstance(g.goods_images, list):
                for img in g.goods_images:
                    u = str(img or "").strip()
                    if u and u not in collected_images:
                        collected_images.append(u)

            items.append(
                {
                    "id": str(g.id),
                    "goods_code": g.goods_code,
                    "spu": g.spu or "",
                    "goods_desc": g.goods_desc or "",
                    "goods_brand": g.goods_brand or "",
                    "goods_barcode": g.goods_barcode or "",
                    "goods_weight": int(round(float(g.goods_weight or 0))),
                    "goods_w": float(g.goods_w or 0),
                    "goods_d": float(g.goods_d or 0),
                    "goods_h": float(g.goods_h or 0),
                    "goods_cost": float(g.goods_cost or 0),
                    "goods_price": float(g.goods_price or 0),
                    "goods_image": collected_images[0] if collected_images else "",
                    "goods_images": collected_images,
                    "available_stock": stock_map.get(g.goods_code, 0),
                }
            )

        return SuccessResponse(
            data=items,
            page=page,
            limit=limit,
            total=total,
            msg="查询成功",
        )
