# -*- coding: utf-8 -*-

"""
@Remark: 商品类别视图集（支持无限级父子分类）
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import GoodsClass
from apps.goods.services import GoodsService
from apps.goods.views.serializers import GoodsClassSerializer, GoodsClassImportSerializer
from apps.goods.views.filters import GoodsClassFilterSet
from utils.jsonResponse import DetailResponse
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
        GoodsService.from_request(self.request).sync_attribute_rename("goods_class", old_val, instance.goods_class)

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).delete_goods_classes(self.get_object_list())
        return DetailResponse(data=[], msg="删除成功")
