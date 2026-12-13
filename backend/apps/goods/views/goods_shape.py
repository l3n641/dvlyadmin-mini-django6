# -*- coding: utf-8 -*-

"""
@Remark: 商品形状视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsShape
from apps.goods.services import GoodsService
from apps.goods.views.serializers import GoodsShapeSerializer
from apps.goods.views.filters import GoodsShapeFilterSet
from utils.jsonResponse import DetailResponse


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
        GoodsService.from_request(self.request).sync_attribute_rename("goods_shape", old_val, instance.goods_shape)

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).delete_attribute_items(
            self.get_object_list(),
            attr_field="goods_shape",
            goods_field="goods_shape",
            label="商品形状",
        )
        return DetailResponse(data=[], msg="删除成功")
