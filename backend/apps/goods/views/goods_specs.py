# -*- coding: utf-8 -*-

"""
@Remark: 商品规格视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsSpecs
from apps.goods.services import GoodsService
from apps.goods.views.serializers import GoodsSpecsSerializer
from apps.goods.views.filters import GoodsSpecsFilterSet
from utils.jsonResponse import DetailResponse


class GoodsSpecsViewSet(CustomModelViewSet):
    """
    商品规格接口
    list: 查询商品规格列表
    create: 新增商品规格
    update: 修改商品规格
    retrieve: 商品规格详情
    destroy: 删除商品规格
    """
    queryset = GoodsSpecs.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = GoodsSpecsSerializer
    create_serializer_class = GoodsSpecsSerializer
    update_serializer_class = GoodsSpecsSerializer
    filterset_class = GoodsSpecsFilterSet
    search_fields = ["goods_specs"]
    export_field_dict = {
        "goods_specs": "商品规格",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "商品规格": {"field": "goods_specs", "example": "标准版"},
    }
    import_serializer_class = GoodsSpecsSerializer

    def perform_update(self, serializer):
        old_val = serializer.instance.goods_specs
        instance = serializer.save()
        GoodsService.from_request(self.request).sync_attribute_rename("goods_specs", old_val, instance.goods_specs)

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).delete_attribute_items(
            self.get_object_list(),
            attr_field="goods_specs",
            goods_field="goods_specs",
            label="商品规格",
        )
        return DetailResponse(data=[], msg="删除成功")
