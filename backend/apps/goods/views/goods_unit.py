# -*- coding: utf-8 -*-

"""
@Remark: 商品单位视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsUnit, Goods
from apps.goods.views.serializers import GoodsUnitSerializer
from apps.goods.views.filters import GoodsUnitFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse


class GoodsUnitViewSet(CustomModelViewSet):
    """
    商品单位接口
    list: 查询商品单位列表
    create: 新增商品单位
    update: 修改商品单位
    retrieve: 商品单位详情
    destroy: 删除商品单位
    """
    queryset = GoodsUnit.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = GoodsUnitSerializer
    create_serializer_class = GoodsUnitSerializer
    update_serializer_class = GoodsUnitSerializer
    filterset_class = GoodsUnitFilterSet
    search_fields = ["goods_unit"]
    export_field_dict = {
        "goods_unit": "商品单位",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "商品单位": {"field": "goods_unit", "example": "件"},
    }
    import_serializer_class = GoodsUnitSerializer

    def perform_update(self, serializer):
        old_val = serializer.instance.goods_unit
        instance = serializer.save()
        if old_val and old_val != instance.goods_unit:
            Goods.objects.filter(goods_unit=old_val, is_delete=False).update(goods_unit=instance.goods_unit)

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        names = list(instance_qs.values_list("goods_unit", flat=True))
        if Goods.objects.filter(goods_unit__in=names, is_delete=False).exists():
            return ErrorResponse(msg="所选商品单位已被商品使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
