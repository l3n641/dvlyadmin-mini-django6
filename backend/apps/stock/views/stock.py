# -*- coding: utf-8 -*-

from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.stock.models import StockBin, StockList
from apps.stock.services import backfill_stock_from_inbound, move_stock_bin
from apps.stock.views.filters import BinStatusFilter, StockBinFilter, StockListFilter
from apps.stock.views.serializers import (
    BinStockStatusSerializer,
    StockBinMoveSerializer,
    StockBinSerializer,
    StockListSerializer,
)
from apps.warehouse.models import BinSet
from utils.jsonResponse import DetailResponse, ErrorResponse


def _resolve_creater(request) -> str:
    user = getattr(request, "user", None)
    if user and getattr(user, "is_authenticated", False):
        return getattr(user, "name", "") or getattr(user, "username", "") or ""
    return ""


class StockListViewSet(CustomModelViewSet):
    """库存列表视图集（参考 GreaterWMS stocklist）"""

    queryset = StockList.objects.filter(is_delete=False)
    serializer_class = StockListSerializer
    filterset_class = StockListFilter
    search_fields = ["goods_code", "goods_desc", "supplier"]
    ordering_fields = ["goods_code", "goods_qty", "on_hand_stock", "can_order_stock", "update_datetime"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "goods_code": "商品编码",
        "goods_desc": "商品描述",
        "goods_qty": "总库存",
        "on_hand_stock": "现有库存",
        "can_order_stock": "可下单库存",
        "ordered_stock": "已下单库存",
        "inspect_stock": "质检库存",
        "hold_stock": "锁货库存",
        "damage_stock": "破损库存",
        "asn_stock": "到货通知库存",
        "dn_stock": "发货通知库存",
        "pre_load_stock": "预卸货库存",
        "pre_sort_stock": "预分拣库存",
        "sorted_stock": "已分拣库存",
        "pick_stock": "拣货库存",
        "picked_stock": "已拣货库存",
        "back_order_stock": "欠货库存",
        "supplier": "供应商",
        "update_datetime": "更新时间",
    }

    @action(methods=["post"], detail=False)
    def sync(self, request, *args, **kwargs):
        """手动同步库存聚合数据"""
        result = backfill_stock_from_inbound()
        return DetailResponse(data=result, msg="库存数据同步成功")


class StockBinViewSet(CustomModelViewSet):
    """库位列表视图集（参考 GreaterWMS stockbinlist）"""

    queryset = StockBin.objects.filter(is_delete=False, goods_qty__gt=0)
    serializer_class = StockBinSerializer
    filterset_class = StockBinFilter
    search_fields = ["bin_name", "goods_code", "goods_desc", "asn_code", "bin_property"]
    ordering_fields = ["bin_name", "goods_code", "goods_qty", "update_datetime"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "bin_name": "库位名称",
        "goods_code": "商品编码",
        "goods_desc": "商品描述",
        "goods_qty": "库位数量",
        "pick_qty": "拣货数量",
        "picked_qty": "已拣货数量",
        "bin_size": "库位尺寸",
        "bin_property": "库位属性",
        "asn_code": "ASN单号",
        "creater": "创建人",
        "update_datetime": "更新时间",
    }

    @action(methods=["post"], detail=True)
    def movetobin(self, request, pk=None, *args, **kwargs):
        """库位间移库"""
        serializer = StockBinMoveSerializer(data=request.data)
        if not serializer.is_valid():
            return ErrorResponse(msg=self._format_validation_detail(serializer.errors))

        target_bin_name = serializer.validated_data["bin_name"].strip()
        move_qty = serializer.validated_data["move_qty"]
        try:
            result = move_stock_bin(
                stock_bin_id=str(pk),
                target_bin_name=target_bin_name,
                move_qty=move_qty,
                creater=_resolve_creater(request),
                user=request.user,
            )
        except ValueError as exc:
            return ErrorResponse(msg=str(exc))

        return DetailResponse(data=result, msg="移库成功")


class EmptyBinViewSet(CustomModelViewSet):
    """空库位列表视图集（参考 GreaterWMS emptybin）"""

    queryset = BinSet.objects.filter(is_delete=False, empty_label=True)
    serializer_class = BinStockStatusSerializer
    filterset_class = BinStatusFilter
    search_fields = ["bin_name", "bin_size", "bin_property"]
    ordering_fields = ["bin_name", "bin_size", "bin_property", "update_datetime"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "bin_name": "库位名称",
        "bin_size": "库位尺寸",
        "bin_property": "库位属性",
        "empty_label": "空库位标识",
        "creater": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }


class OccupiedBinViewSet(CustomModelViewSet):
    """有货库位列表视图集（参考 GreaterWMS occupiedbin）"""

    queryset = BinSet.objects.filter(is_delete=False, empty_label=False)
    serializer_class = BinStockStatusSerializer
    filterset_class = BinStatusFilter
    search_fields = ["bin_name", "bin_size", "bin_property"]
    ordering_fields = ["bin_name", "bin_size", "bin_property", "update_datetime"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "bin_name": "库位名称",
        "bin_size": "库位尺寸",
        "bin_property": "库位属性",
        "total_goods_qty": "在库总数量",
        "creater": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
