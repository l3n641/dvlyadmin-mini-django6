# -*- coding: utf-8 -*-

"""
@Remark: 商品管理公共下拉选项接口
"""
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.goods.services import GoodsService
from utils.jsonResponse import DetailResponse


class GoodsOptionsAPIView(CustomAPIView):
    """
    商品管理公共下拉选项接口（继承 apps.custom_api_view.CustomAPIView）
    返回：
    - goods_unit_list（商品单位列表）
    - goods_class_list（商品类别列表）
    - goods_color_list（商品颜色列表）
    - goods_brand_list（商品品牌列表）
    - goods_shape_list（商品形状列表）
    - goods_specs_list（商品规格列表）
    - goods_origin_list（商品产地列表）
    - supplier_list（供应商列表）
    """
    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        data = GoodsService.from_request(request).get_options()
        return DetailResponse(data=data, msg="获取成功")
