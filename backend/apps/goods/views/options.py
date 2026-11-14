# -*- coding: utf-8 -*-

"""
@Remark: 商品管理公共下拉选项接口
"""
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.goods.models import (
    GoodsUnit,
    GoodsClass,
    GoodsColor,
    GoodsBrand,
    GoodsShape,
    GoodsSpecs,
    GoodsOrigin,
    Supplier,
)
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
        goods_unit_list = list(
            GoodsUnit.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "goods_unit")
        )
        goods_class_list = list(
            GoodsClass.objects.filter(is_delete=False)
            .order_by("sort", "-create_datetime")
            .values("id", "goods_class", "parent", "sort")
        )
        goods_color_list = list(
            GoodsColor.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "goods_color")
        )
        goods_brand_list = list(
            GoodsBrand.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "goods_brand")
        )
        goods_shape_list = list(
            GoodsShape.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "goods_shape")
        )
        goods_specs_list = list(
            GoodsSpecs.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "goods_specs")
        )
        goods_origin_list = list(
            GoodsOrigin.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "goods_origin")
        )
        supplier_list = list(
            Supplier.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "supplier_name", "supplier_city", "supplier_level")
        )
        return DetailResponse(
            data={
                "goods_unit_list": goods_unit_list,
                "goods_class_list": goods_class_list,
                "goods_color_list": goods_color_list,
                "goods_brand_list": goods_brand_list,
                "goods_shape_list": goods_shape_list,
                "goods_specs_list": goods_specs_list,
                "goods_origin_list": goods_origin_list,
                "supplier_list": supplier_list,
            },
            msg="获取成功",
        )
