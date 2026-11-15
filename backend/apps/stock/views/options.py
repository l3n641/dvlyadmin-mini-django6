# -*- coding: utf-8 -*-

from collections import defaultdict

from django.db.models import Count, Q, Sum
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.custom_model_viewset import CustomModelViewSet
from apps.stock.models import QtyRecorder, StockBin
from apps.stock.views.filters import QtyRecorderFilter
from apps.stock.views.serializers import QtyRecorderSerializer
from apps.warehouse.models import BinSet
from utils.jsonResponse import DetailResponse


class StockGoodsSearchView(CustomAPIView):
    """查询当前在库商品选项（用于单项盘点选择商品）"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        keyword = (request.query_params.get("q") or request.query_params.get("search") or "").strip()
        qs = StockBin.objects.filter(is_delete=False, goods_qty__gt=0)
        if keyword:
            qs = qs.filter(Q(goods_code__icontains=keyword) | Q(goods_desc__icontains=keyword))

        rows = (
            qs.values("goods_code", "goods_desc")
            .annotate(total_qty=Sum("goods_qty"), bin_count=Count("bin_name", distinct=True))
            .order_by("goods_code")[:50]
        )
        data = [
            {
                "goods_code": r["goods_code"],
                "goods_desc": r["goods_desc"] or "",
                "total_qty": int(r["total_qty"] or 0),
                "bin_count": int(r["bin_count"] or 0),
            }
            for r in rows
        ]
        return DetailResponse(data=data, msg="获取成功")


class StockTargetBinOptionsView(CustomAPIView):
    """查询可用目标库位选项（用于库位列表移库）"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        keyword = (request.query_params.get("q") or request.query_params.get("search") or "").strip()
        exclude_bin = (request.query_params.get("exclude_bin") or "").strip()

        qs = BinSet.objects.filter(is_delete=False)
        if exclude_bin:
            qs = qs.exclude(bin_name=exclude_bin)
        if keyword:
            qs = qs.filter(Q(bin_name__icontains=keyword) | Q(bin_property__icontains=keyword))
        bins = list(qs.order_by("-empty_label", "bin_name")[:100])

        bin_goods_map: dict[str, list[dict]] = defaultdict(list)
        if bins:
            bin_names = [b.bin_name for b in bins]
            sb_rows = (
                StockBin.objects.filter(is_delete=False, goods_qty__gt=0, bin_name__in=bin_names)
                .values("bin_name", "goods_code", "goods_qty")
                .order_by("bin_name", "goods_code")
            )
            for r in sb_rows:
                bin_goods_map[r["bin_name"]].append(
                    {"goods_code": r["goods_code"], "total_qty": int(r["goods_qty"] or 0)}
                )

        data = [
            {
                "id": str(b.id),
                "bin_name": b.bin_name,
                "bin_size": b.bin_size,
                "bin_property": b.bin_property,
                "empty_label": b.empty_label,
                "stored_goods": bin_goods_map.get(b.bin_name, []),
            }
            for b in bins
        ]
        return DetailResponse(data=data, msg="获取成功")


class StockQtyRecorderViewSet(CustomModelViewSet):
    """库存数量变更流水视图集"""

    queryset = QtyRecorder.objects.filter(is_delete=False)
    serializer_class = QtyRecorderSerializer
    filterset_class = QtyRecorderFilter
    search_fields = ["bin_name", "goods_code", "store_code", "mode_code", "creater"]
    ordering_fields = ["create_datetime", "goods_qty"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "bin_name": "库位名称",
        "goods_code": "商品编码",
        "goods_desc": "商品描述",
        "goods_qty": "变动数量",
        "mode_code": "业务类型",
        "store_code": "来源单号",
        "creater": "操作人",
        "create_datetime": "创建时间",
    }
