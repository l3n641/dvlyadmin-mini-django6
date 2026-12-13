# -*- coding: utf-8 -*-

"""
@Remark: 商品品牌视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsBrand
from apps.goods.services import GoodsService
from apps.goods.views.serializers import GoodsBrandSerializer
from apps.goods.views.filters import GoodsBrandFilterSet
from utils.jsonResponse import DetailResponse


class GoodsBrandViewSet(CustomModelViewSet):
    """
    商品品牌接口
    list: 查询商品品牌列表
    create: 新增商品品牌
    update: 修改商品品牌
    retrieve: 商品品牌详情
    destroy: 删除商品品牌
    """
    queryset = GoodsBrand.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = GoodsBrandSerializer
    create_serializer_class = GoodsBrandSerializer
    update_serializer_class = GoodsBrandSerializer
    filterset_class = GoodsBrandFilterSet
    search_fields = ["goods_brand"]
    export_field_dict = {
        "goods_brand": "商品品牌",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "商品品牌": {"field": "goods_brand", "example": "自有品牌"},
    }
    import_serializer_class = GoodsBrandSerializer

    def perform_update(self, serializer):
        old_val = serializer.instance.goods_brand
        instance = serializer.save()
        GoodsService.from_request(self.request).sync_attribute_rename("goods_brand", old_val, instance.goods_brand)

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).delete_attribute_items(
            self.get_object_list(),
            attr_field="goods_brand",
            goods_field="goods_brand",
            label="商品品牌",
        )
        return DetailResponse(data=[], msg="删除成功")
