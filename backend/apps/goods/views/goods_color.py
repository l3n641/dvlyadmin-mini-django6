# -*- coding: utf-8 -*-

"""
@Remark: 商品颜色视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsColor
from apps.goods.services import GoodsService
from apps.goods.views.serializers import GoodsColorSerializer
from apps.goods.views.filters import GoodsColorFilterSet
from utils.jsonResponse import DetailResponse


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
        GoodsService.from_request(self.request).sync_attribute_rename("goods_color", old_val, instance.goods_color)

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).delete_attribute_items(
            self.get_object_list(),
            attr_field="goods_color",
            goods_field="goods_color",
            label="商品颜色",
        )
        return DetailResponse(data=[], msg="删除成功")
