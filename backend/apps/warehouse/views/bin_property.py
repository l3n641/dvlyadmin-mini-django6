# -*- coding: utf-8 -*-

"""
@Remark: 库位属性视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.warehouse.models import BinProperty
from apps.warehouse.services import WarehouseService
from apps.warehouse.views.serializers import BinPropertySerializer
from apps.warehouse.views.filters import BinPropertyFilterSet
from utils.jsonResponse import DetailResponse


class BinPropertyViewSet(CustomModelViewSet):
    """
    库位属性接口
    list: 查询库位属性列表
    create: 新增库位属性
    update: 修改库位属性
    retrieve: 库位属性详情
    destroy: 删除库位属性
    """
    queryset = BinProperty.objects.filter(is_delete=False).order_by("create_datetime")
    serializer_class = BinPropertySerializer
    create_serializer_class = BinPropertySerializer
    update_serializer_class = BinPropertySerializer
    filterset_class = BinPropertyFilterSet
    search_fields = ["bin_property", "bin_property_code", "remark"]
    export_field_dict = {
        "bin_property": "库位属性",
        "bin_property_code": "属性编码",
        "remark": "备注",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }

    def perform_update(self, serializer):
        old_prop = serializer.instance.bin_property
        instance = serializer.save()
        WarehouseService.from_request(self.request).sync_bin_property_rename(old_prop, instance.bin_property)

    def destroy(self, request, *args, **kwargs):
        WarehouseService.from_request(request).delete_bin_properties(self.get_object_list())
        return DetailResponse(data=[], msg="删除成功")
