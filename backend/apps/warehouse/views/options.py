# -*- coding: utf-8 -*-

"""
@Remark: 仓库公共下拉选项接口
"""
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.warehouse.models import Warehouse, BinSize, BinProperty
from utils.jsonResponse import DetailResponse


class WarehouseOptionsAPIView(CustomAPIView):
    """
    仓库设置公共下拉选项接口（继承 apps.custom_api_view.CustomAPIView）
    返回：warehouse_list（仓库列表）、bin_size_list（库位尺寸列表）、bin_property_list（库位属性列表）
    """
    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        warehouses = list(
            Warehouse.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "warehouse_name", "warehouse_city", "is_published")
        )
        bin_sizes = list(
            BinSize.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "bin_size", "bin_size_w", "bin_size_d", "bin_size_h")
        )
        bin_properties = list(
            BinProperty.objects.filter(is_delete=False)
            .order_by("create_datetime")
            .values("id", "bin_property", "bin_property_code", "is_default")
        )
        return DetailResponse(
            data={
                "warehouse_list": warehouses,
                "bin_size_list": bin_sizes,
                "bin_property_list": bin_properties,
            },
            msg="获取成功",
        )
