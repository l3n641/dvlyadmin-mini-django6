# -*- coding: utf-8 -*-

"""
@Remark: 商品产地视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsOrigin
from apps.goods.services import GoodsService
from apps.goods.views.serializers import GoodsOriginSerializer
from apps.goods.views.filters import GoodsOriginFilterSet
from utils.jsonResponse import DetailResponse


class GoodsOriginViewSet(CustomModelViewSet):
    """
    商品产地接口
    list: 查询商品产地列表
    create: 新增商品产地
    update: 修改商品产地
    retrieve: 商品产地详情
    destroy: 删除商品产地
    """
    queryset = GoodsOrigin.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = GoodsOriginSerializer
    create_serializer_class = GoodsOriginSerializer
    update_serializer_class = GoodsOriginSerializer
    filterset_class = GoodsOriginFilterSet
    search_fields = ["goods_origin"]
    export_field_dict = {
        "goods_origin": "商品产地",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "商品产地": {"field": "goods_origin", "example": "中国深圳"},
    }
    import_serializer_class = GoodsOriginSerializer

    def perform_update(self, serializer):
        old_val = serializer.instance.goods_origin
        instance = serializer.save()
        GoodsService.from_request(self.request).sync_attribute_rename("goods_origin", old_val, instance.goods_origin)

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).delete_attribute_items(
            self.get_object_list(),
            attr_field="goods_origin",
            goods_field="goods_origin",
            label="商品产地",
        )
        return DetailResponse(data=[], msg="删除成功")
