# -*- coding: utf-8 -*-

"""
@Remark: 商品形状视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsShape, Goods
from apps.goods.views.serializers import GoodsShapeSerializer
from apps.goods.views.filters import GoodsShapeFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse


class GoodsShapeViewSet(CustomModelViewSet):
    """
    商品形状接口
    list: 查询商品形状列表
    create: 新增商品形状
    update: 修改商品形状
    retrieve: 商品形状详情
    destroy: 删除商品形状
    """
    queryset = GoodsShape.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = GoodsShapeSerializer
    create_serializer_class = GoodsShapeSerializer
    update_serializer_class = GoodsShapeSerializer
    filterset_class = GoodsShapeFilterSet
    search_fields = ["goods_shape"]
    export_field_dict = {
        "goods_shape": "商品形状",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "商品形状": {"field": "goods_shape", "example": "标准盒装"},
    }
    import_serializer_class = GoodsShapeSerializer

    def perform_update(self, serializer):
        old_val = serializer.instance.goods_shape
        instance = serializer.save()
        if old_val and old_val != instance.goods_shape:
            Goods.objects.filter(goods_shape=old_val, is_delete=False).update(goods_shape=instance.goods_shape)

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        names = list(instance_qs.values_list("goods_shape", flat=True))
        if Goods.objects.filter(goods_shape__in=names, is_delete=False).exists():
            return ErrorResponse(msg="所选商品形状已被商品使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
