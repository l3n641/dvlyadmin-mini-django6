# -*- coding: utf-8 -*-

"""
@Remark: 仓库公共下拉选项接口
"""
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.warehouse.services import WarehouseService
from utils.jsonResponse import DetailResponse


class WarehouseOptionsAPIView(CustomAPIView):
    """
    仓库设置公共下拉选项接口（继承 apps.custom_api_view.CustomAPIView）
    返回：warehouse_list（仓库列表）、bin_size_list（库位尺寸列表）、bin_property_list（库位属性列表）
    """
    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        data = WarehouseService.from_request(request).get_options()
        return DetailResponse(data=data, msg="获取成功")
