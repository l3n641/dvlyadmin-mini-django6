# -*- coding: utf-8 -*-

"""
@Remark: 商品规格视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsSpecs, Goods
from apps.goods.views.serializers import GoodsSpecsSerializer
from apps.goods.views.filters import GoodsSpecsFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse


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
        if old_val and old_val != instance.goods_specs:
            Goods.objects.filter(goods_specs=old_val, is_delete=False).update(goods_specs=instance.goods_specs)

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        names = list(instance_qs.values_list("goods_specs", flat=True))
        if Goods.objects.filter(goods_specs__in=names, is_delete=False).exists():
            return ErrorResponse(msg="所选商品规格已被商品使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
