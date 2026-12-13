# -*- coding: utf-8 -*-

from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.stock.models import CyclecountModeDay, ManualCyclecountMode
from apps.stock.services import StockService
from apps.stock.views.filters import CyclecountModeDayFilter, ManualCyclecountModeFilter
from apps.stock.views.serializers import (
    CyclecountModeDaySerializer,
    ManualCyclecountModeSerializer,
)
from utils.jsonResponse import DetailResponse, ErrorResponse


class CyclecountModeDayViewSet(CustomModelViewSet):
    """动态盘点视图集（待盘点数据，cyclecount_status=0）"""

    queryset = CyclecountModeDay.objects.filter(is_delete=False, cyclecount_status=0)
    serializer_class = CyclecountModeDaySerializer
    filterset_class = CyclecountModeDayFilter
    search_fields = ["bin_name", "goods_code", "t_code"]
    ordering_fields = ["bin_name", "goods_code", "goods_qty", "count_date", "update_datetime"]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]
    export_field_dict = {
        "bin_name": "库位名称",
        "goods_code": "商品编码",
        "goods_qty": "现有数量",
        "physical_inventory": "实盘数量",
        "difference": "差异",
        "t_code": "盘点批次",
        "count_date": "盘点日期",
        "creater": "盘点人",
    }

    @action(methods=["post"], detail=False)
    def generate(self, request, *args, **kwargs):
        """生成动态盘点表"""
        rows = StockService.from_request(request).generate_daily_cyclecount()
        serializer = self.get_serializer(rows, many=True)
        return DetailResponse(data=serializer.data, msg=f"已生成 {len(rows)} 条动态盘点明细")

    @action(methods=["post"], detail=False)
    def confirm(self, request, *args, **kwargs):
        """确认动态盘点结果"""
        items = request.data.get("items")
        if not isinstance(items, list):
            if isinstance(request.data, list):
                items = request.data
            else:
                return ErrorResponse(msg="请传入 items 盘点明细数组")
        rows = StockService.from_request(request).confirm_daily_cyclecount(items=items)
        serializer = self.get_serializer(rows, many=True)
        return DetailResponse(data=serializer.data, msg=f"已确认 {len(rows)} 条动态盘点结果")

    @action(methods=["post"], detail=True)
    def reset(self, request, pk=None, *args, **kwargs):
        """复盘：重置单行实盘数量为0"""
        instance = self.get_object()
        instance.physical_inventory = 0
        instance.difference = 0
        instance.save(update_fields=["physical_inventory", "difference", "update_datetime"])
        serializer = self.get_serializer(instance)
        return DetailResponse(data=serializer.data, msg="已重置该行盘点数量")


class CyclecountRecorderViewSet(CustomModelViewSet):
    """盘点记录视图集（已完成动态盘点，cyclecount_status=1）"""

    queryset = CyclecountModeDay.objects.filter(is_delete=False, cyclecount_status=1).order_by(
        "-update_datetime", "bin_name", "goods_code"
    )
    serializer_class = CyclecountModeDaySerializer
    filterset_class = CyclecountModeDayFilter
    search_fields = ["bin_name", "goods_code", "t_code", "creater"]
    ordering_fields = ["count_date", "bin_name", "goods_code", "difference", "update_datetime"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "bin_name": "库位名称",
        "goods_code": "商品编码",
        "goods_qty": "现有数量",
        "physical_inventory": "实盘数量",
        "difference": "差异",
        "t_code": "盘点批次",
        "count_date": "盘点日期",
        "creater": "盘点人",
        "create_datetime": "创建时间",
        "update_datetime": "盘点时间",
    }


class ManualCyclecountModeViewSet(CustomModelViewSet):
    """单项盘点视图集（待盘点数据，cyclecount_status=0）"""

    queryset = ManualCyclecountMode.objects.filter(is_delete=False, cyclecount_status=0)
    serializer_class = ManualCyclecountModeSerializer
    filterset_class = ManualCyclecountModeFilter
    search_fields = ["bin_name", "goods_code", "t_code"]
    ordering_fields = ["bin_name", "goods_code", "goods_qty", "count_date", "update_datetime"]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]
    export_field_dict = {
        "bin_name": "库位名称",
        "goods_code": "商品编码",
        "goods_qty": "现有数量",
        "physical_inventory": "实盘数量",
        "difference": "差异",
        "t_code": "盘点批次",
        "count_date": "盘点日期",
        "creater": "盘点人",
    }

    @action(methods=["post"], detail=False)
    def generate(self, request, *args, **kwargs):
        """按商品编码生成单项盘点任务"""
        goods_code = (request.data.get("goods_code") or "").strip()
        rows = StockService.from_request(request).generate_manual_cyclecount(goods_code=goods_code)
        serializer = self.get_serializer(rows, many=True)
        return DetailResponse(data=serializer.data, msg=f"已生成 {len(rows)} 条单项盘点明细")

    @action(methods=["post"], detail=False)
    def confirm(self, request, *args, **kwargs):
        """确认单项盘点结果"""
        items = request.data.get("items")
        if not isinstance(items, list):
            if isinstance(request.data, list):
                items = request.data
            else:
                return ErrorResponse(msg="请传入 items 盘点明细数组")
        rows = StockService.from_request(request).confirm_manual_cyclecount(items=items)
        serializer = self.get_serializer(rows, many=True)
        return DetailResponse(data=serializer.data, msg=f"已确认 {len(rows)} 条单项盘点结果")

    @action(methods=["post"], detail=True)
    def reset(self, request, pk=None, *args, **kwargs):
        """复盘：重置单行实盘数量为0"""
        instance = self.get_object()
        instance.physical_inventory = 0
        instance.difference = 0
        instance.save(update_fields=["physical_inventory", "difference", "update_datetime"])
        serializer = self.get_serializer(instance)
        return DetailResponse(data=serializer.data, msg="已重置该行盘点数量")


class ManualCyclecountRecorderViewSet(CustomModelViewSet):
    """单项盘点记录视图集（已完成单项盘点，cyclecount_status=1）"""

    queryset = ManualCyclecountMode.objects.filter(is_delete=False, cyclecount_status=1).order_by(
        "-update_datetime", "bin_name", "goods_code"
    )
    serializer_class = ManualCyclecountModeSerializer
    filterset_class = ManualCyclecountModeFilter
    search_fields = ["bin_name", "goods_code", "t_code", "creater"]
    ordering_fields = ["count_date", "bin_name", "goods_code", "difference", "update_datetime"]
    http_method_names = ["get", "post", "head", "options"]
    export_field_dict = {
        "bin_name": "库位名称",
        "goods_code": "商品编码",
        "goods_qty": "现有数量",
        "physical_inventory": "实盘数量",
        "difference": "差异",
        "t_code": "盘点批次",
        "count_date": "盘点日期",
        "creater": "盘点人",
        "create_datetime": "创建时间",
        "update_datetime": "盘点时间",
    }
