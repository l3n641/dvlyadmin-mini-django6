# -*- coding: utf-8 -*-

"""
@Remark: 商品单位视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsUnit
from apps.goods.services import GoodsService
from apps.goods.views.serializers import GoodsUnitSerializer
from apps.goods.views.filters import GoodsUnitFilterSet
from utils.jsonResponse import DetailResponse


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
        GoodsService.from_request(self.request).sync_attribute_rename("goods_unit", old_val, instance.goods_unit)

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).delete_attribute_items(
            self.get_object_list(),
            attr_field="goods_unit",
            goods_field="goods_unit",
            label="商品单位",
        )
        return DetailResponse(data=[], msg="删除成功")
