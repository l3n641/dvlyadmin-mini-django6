# -*- coding: utf-8 -*-

"""
@Remark: 库存成本批次与 FIFO 出库成本分摊明细视图集
"""
from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.stock.models import StockCostAllocation, StockCostLayer
from apps.stock.services import get_cost_layer_summary, init_opening_cost_layers
from apps.stock.views.filters import StockCostAllocationFilter, StockCostLayerFilter
from apps.stock.views.serializers import StockCostAllocationSerializer, StockCostLayerSerializer
from utils.jsonResponse import DetailResponse


def _resolve_creater(request) -> str:
    user = getattr(request, "user", None)
    if user and getattr(user, "is_authenticated", False):
        return getattr(user, "name", "") or getattr(user, "username", "") or ""
    return ""


class StockCostLayerViewSet(CustomModelViewSet):
    """库存成本批次视图集（记录每次入库进货价及批次剩余库存）"""

    queryset = StockCostLayer.objects.filter(is_delete=False).order_by("-in_datetime", "-id")
    serializer_class = StockCostLayerSerializer
    filterset_class = StockCostLayerFilter
    search_fields = ["goods_code", "goods_desc", "source_code", "supplier", "remark"]
    ordering_fields = ["in_datetime", "unit_cost", "in_qty", "remaining_qty", "goods_code"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "goods_code": "商品编码",
        "goods_desc": "商品描述",
        "source_type_label": "来源类型",
        "source_code": "来源单号",
        "supplier": "供应商",
        "unit_cost": "单位进货成本",
        "in_qty": "入库数量",
        "consumed_qty": "已消耗数量",
        "remaining_qty": "剩余库存数",
        "remaining_value": "结存价值",
        "in_datetime": "入库时间",
        "creater": "操作人",
        "remark": "备注",
    }

    @action(methods=["get"], detail=False)
    def summary(self, request, *args, **kwargs):
        """查询当前筛选条件下的库存成本批次汇总"""
        queryset = self.filter_queryset(self.get_queryset())
        data = get_cost_layer_summary(queryset)
        return DetailResponse(data=data, msg="获取成功")

    @action(methods=["post"], detail=False)
    def init_opening(self, request, *args, **kwargs):
        """幂等初始化现有良品库存的期初成本批次"""
        result = init_opening_cost_layers(creater=_resolve_creater(request), user=request.user)
        return DetailResponse(data=result, msg="期初成本批次初始化成功")


class StockCostAllocationViewSet(CustomModelViewSet):
    """出库成本分摊明细视图集（记录每笔发货单按 FIFO 消耗的批次、成本与毛利）"""

    queryset = StockCostAllocation.objects.filter(is_delete=False).select_related("cost_layer").order_by(
        "-allocated_datetime", "-id"
    )
    serializer_class = StockCostAllocationSerializer
    filterset_class = StockCostAllocationFilter
    search_fields = ["dn_code", "goods_code", "goods_desc", "customer", "source_code"]
    ordering_fields = ["allocated_datetime", "allocated_qty", "total_cost", "sale_amount", "gross_profit"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "dn_code": "发货单号",
        "customer": "客户",
        "goods_code": "商品编码",
        "goods_desc": "商品描述",
        "source_type_label": "批次来源",
        "source_code": "来源单号",
        "allocated_qty": "消耗数量",
        "unit_cost": "批次进货价",
        "total_cost": "FIFO成本",
        "sale_unit_price": "销售单价",
        "sale_amount": "销售金额",
        "gross_profit": "毛利",
        "gross_margin_rate": "毛利率(%)",
        "allocated_datetime": "出库时间",
        "creater": "操作人",
    }
