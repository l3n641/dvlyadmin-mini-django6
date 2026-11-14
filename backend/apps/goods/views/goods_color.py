# -*- coding: utf-8 -*-

"""
@Remark: 商品颜色视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsColor, Goods
from apps.goods.views.serializers import GoodsColorSerializer
from apps.goods.views.filters import GoodsColorFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse


class GoodsColorViewSet(CustomModelViewSet):
    """
    商品颜色接口
    list: 查询商品颜色列表
    create: 新增商品颜色
    update: 修改商品颜色
    retrieve: 商品颜色详情
    destroy: 删除商品颜色
    """
    queryset = GoodsColor.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = GoodsColorSerializer
    create_serializer_class = GoodsColorSerializer
    update_serializer_class = GoodsColorSerializer
    filterset_class = GoodsColorFilterSet
    search_fields = ["goods_color"]
    export_field_dict = {
        "goods_color": "商品颜色",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "商品颜色": {"field": "goods_color", "example": "黑色"},
    }
    import_serializer_class = GoodsColorSerializer

    def perform_update(self, serializer):
        old_val = serializer.instance.goods_color
        instance = serializer.save()
        if old_val and old_val != instance.goods_color:
            Goods.objects.filter(goods_color=old_val, is_delete=False).update(goods_color=instance.goods_color)

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        names = list(instance_qs.values_list("goods_color", flat=True))
        if Goods.objects.filter(goods_color__in=names, is_delete=False).exists():
            return ErrorResponse(msg="所选商品颜色已被商品使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
