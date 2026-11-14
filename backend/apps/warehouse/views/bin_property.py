# -*- coding: utf-8 -*-

"""
@Remark: 库位属性视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.warehouse.models import BinProperty, BinSet
from apps.warehouse.views.serializers import BinPropertySerializer
from apps.warehouse.views.filters import BinPropertyFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse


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
        if old_prop and old_prop != instance.bin_property:
            BinSet.objects.filter(bin_property=old_prop, is_delete=False).update(bin_property=instance.bin_property)

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        if instance_qs.filter(is_default=True).exists():
            return ErrorResponse(msg="系统内置库位属性（正常库位/破损/质检/锁货）不可删除")
        prop_names = list(instance_qs.values_list("bin_property", flat=True))
        if BinSet.objects.filter(bin_property__in=prop_names, is_delete=False).exists():
            return ErrorResponse(msg="所选库位属性已被库位使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
