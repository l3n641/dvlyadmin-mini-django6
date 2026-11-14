# -*- coding: utf-8 -*-

"""
@Remark: 库位尺寸视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.warehouse.models import BinSize, BinSet
from apps.warehouse.views.serializers import BinSizeSerializer
from apps.warehouse.views.filters import BinSizeFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse


class BinSizeViewSet(CustomModelViewSet):
    """
    库位尺寸接口
    list: 查询库位尺寸列表
    create: 新增库位尺寸
    update: 修改库位尺寸
    retrieve: 库位尺寸详情
    destroy: 删除库位尺寸
    """
    queryset = BinSize.objects.filter(is_delete=False).order_by("-create_datetime")
    serializer_class = BinSizeSerializer
    create_serializer_class = BinSizeSerializer
    update_serializer_class = BinSizeSerializer
    filterset_class = BinSizeFilterSet
    search_fields = ["bin_size"]
    export_field_dict = {
        "bin_size": "库位尺寸",
        "bin_size_w": "库位长度(单位:毫米)",
        "bin_size_d": "库位宽度(单位:毫米)",
        "bin_size_h": "库位高度(单位:毫米)",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "库位尺寸": {"field": "bin_size", "example": "标准托盘位"},
        "库位长度(单位:毫米)": {"field": "bin_size_w", "example": 1200},
        "库位宽度(单位:毫米)": {"field": "bin_size_d", "example": 1000},
        "库位高度(单位:毫米)": {"field": "bin_size_h", "example": 1500},
    }
    import_serializer_class = BinSizeSerializer

    def before_import_row(self, row_data, row_num):
        for field in ("bin_size_w", "bin_size_d", "bin_size_h"):
            val = row_data.get(field)
            if val not in (None, ""):
                row_data[field] = float(val)
        return row_data

    def perform_update(self, serializer):
        old_bin_size = serializer.instance.bin_size
        instance = serializer.save()
        if old_bin_size and old_bin_size != instance.bin_size:
            BinSet.objects.filter(bin_size=old_bin_size, is_delete=False).update(bin_size=instance.bin_size)

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        size_names = list(instance_qs.values_list("bin_size", flat=True))
        if BinSet.objects.filter(bin_size__in=size_names, is_delete=False).exists():
            return ErrorResponse(msg="所选库位尺寸已被库位使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
