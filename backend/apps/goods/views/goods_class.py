# -*- coding: utf-8 -*-

"""
@Remark: 商品类别视图集（支持无限级父子分类）
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsClass, Goods
from apps.goods.views.serializers import GoodsClassSerializer, GoodsClassImportSerializer
from apps.goods.views.filters import GoodsClassFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse
from utils.pagination import CustomPagination


class GoodsClassTreePagination(CustomPagination):
    """商品类别树形表格默认返回全量节点以便前端构建无限级分类树"""
    page_size = 999
    max_page_size = 9999


class GoodsClassViewSet(CustomModelViewSet):
    """
    商品类别接口（支持无限级父子分类）
    list: 查询商品类别列表
    create: 新增商品类别
    update: 修改商品类别
    retrieve: 商品类别详情
    destroy: 删除商品类别
    """
    queryset = (
        GoodsClass.objects.filter(is_delete=False)
        .select_related("creator", "parent")
        .order_by("sort", "-create_datetime")
    )
    serializer_class = GoodsClassSerializer
    create_serializer_class = GoodsClassSerializer
    update_serializer_class = GoodsClassSerializer
    pagination_class = GoodsClassTreePagination
    filterset_class = GoodsClassFilterSet
    search_fields = ["goods_class"]
    export_field_dict = {
        "goods_class": "商品类别",
        "parent_name": "上级类别",
        "sort": "排序",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "商品类别": {"field": "goods_class", "example": "手机数码"},
        "上级类别": {"field": "parent_name", "example": "电子产品"},
        "排序": {"field": "sort", "example": 1},
    }
    import_serializer_class = GoodsClassImportSerializer

    def perform_update(self, serializer):
        old_val = serializer.instance.goods_class
        instance = serializer.save()
        if old_val and old_val != instance.goods_class:
            Goods.objects.filter(goods_class=old_val, is_delete=False).update(goods_class=instance.goods_class)

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        ids = list(instance_qs.values_list("id", flat=True))
        # 若所选类别下存在未删除的子类别（且子类别不在本次一并删除的集合内），则不允许直接删除
        if GoodsClass.objects.filter(parent_id__in=ids, is_delete=False).exclude(id__in=ids).exists():
            return ErrorResponse(msg="所选商品类别下存在子类别，请先删除子类别")
        names = list(instance_qs.values_list("goods_class", flat=True))
        if Goods.objects.filter(goods_class__in=names, is_delete=False).exists():
            return ErrorResponse(msg="所选商品类别已被商品使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
