# -*- coding: utf-8 -*-

"""
@Remark: 商品品牌视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsBrand, Goods
from apps.goods.views.serializers import GoodsBrandSerializer
from apps.goods.views.filters import GoodsBrandFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse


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
        if old_val and old_val != instance.goods_brand:
            Goods.objects.filter(goods_brand=old_val, is_delete=False).update(goods_brand=instance.goods_brand)

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        names = list(instance_qs.values_list("goods_brand", flat=True))
        if Goods.objects.filter(goods_brand__in=names, is_delete=False).exists():
            return ErrorResponse(msg="所选商品品牌已被商品使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
