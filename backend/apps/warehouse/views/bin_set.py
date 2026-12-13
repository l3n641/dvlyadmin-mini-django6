# -*- coding: utf-8 -*-

"""
@Remark: 库位设置视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.warehouse.models import BinSet
from apps.warehouse.services import WarehouseService
from apps.warehouse.views.serializers import BinSetSerializer, BinSetImportSerializer
from apps.warehouse.views.filters import BinSetFilterSet
from utils.jsonResponse import DetailResponse


class BinSetViewSet(CustomModelViewSet):
    """
    库位设置接口（支持多仓库关联）
    list: 查询库位列表
    create: 新增库位
    update: 修改库位
    retrieve: 库位详情
    destroy: 删除库位
    """
    queryset = BinSet.objects.filter(is_delete=False).select_related("warehouse", "creator").order_by("bin_name")
    serializer_class = BinSetSerializer
    create_serializer_class = BinSetSerializer
    update_serializer_class = BinSetSerializer
    filterset_class = BinSetFilterSet
    search_fields = ["bin_name", "bin_size", "bin_property", "warehouse__warehouse_name"]
    export_field_dict = {
        "warehouse_name": "所属仓库",
        "bin_name": "库位名称",
        "bin_size": "库位尺寸",
        "bin_property": "库位属性",
        "empty_label": "空库位标识",
        "bar_code": "条码标识",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "所属仓库": {"field": "warehouse_name", "example": "一号中心仓"},
        "库位名称": {"field": "bin_name", "example": "A01-01-01"},
        "库位尺寸": {"field": "bin_size", "example": "标准托盘位"},
        "库位属性": {"field": "bin_property", "example": "正常库位"},
    }
    import_serializer_class = BinSetImportSerializer

    def destroy(self, request, *args, **kwargs):
        WarehouseService.from_request(request).delete_bin_sets(self.get_object_list())
        return DetailResponse(data=[], msg="删除成功")
