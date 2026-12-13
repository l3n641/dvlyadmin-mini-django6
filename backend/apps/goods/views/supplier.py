# -*- coding: utf-8 -*-

"""
@Remark: 供应商视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import Supplier
from apps.goods.services import GoodsService
from apps.goods.views.serializers import SupplierSerializer
from apps.goods.views.filters import SupplierFilterSet
from utils.jsonResponse import DetailResponse


class SupplierViewSet(CustomModelViewSet):
    """
    供应商接口
    list: 查询供应商列表
    create: 新增供应商
    update: 修改供应商
    retrieve: 供应商详情
    destroy: 删除供应商
    """
    queryset = Supplier.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = SupplierSerializer
    create_serializer_class = SupplierSerializer
    update_serializer_class = SupplierSerializer
    filterset_class = SupplierFilterSet
    search_fields = [
        "supplier_name",
        "supplier_city",
        "supplier_address",
        "supplier_contact",
        "supplier_manager",
    ]
    export_field_dict = {
        "supplier_name": "供应商名称",
        "supplier_city": "所在城市",
        "supplier_address": "地址",
        "supplier_contact": "联系方式",
        "supplier_manager": "负责人",
        "supplier_level": "供应商等级",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "供应商名称": {"field": "supplier_name", "example": "华东一号供应商"},
        "所在城市": {"field": "supplier_city", "example": "上海市"},
        "地址": {"field": "supplier_address", "example": "浦东新区世纪大道100号"},
        "联系方式": {"field": "supplier_contact", "example": "13800138000"},
        "负责人": {"field": "supplier_manager", "example": "王经理"},
        "供应商等级": {"field": "supplier_level", "example": 1},
    }
    import_serializer_class = SupplierSerializer

    def before_import_row(self, row_data, row_num):
        val = row_data.get("supplier_level")
        if val not in (None, ""):
            row_data["supplier_level"] = int(float(val))
        else:
            row_data["supplier_level"] = 1
        return row_data

    def perform_update(self, serializer):
        old_val = serializer.instance.supplier_name
        instance = serializer.save()
        GoodsService.from_request(self.request).sync_supplier_rename(old_val, instance.supplier_name)

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).delete_suppliers(self.get_object_list())
        return DetailResponse(data=[], msg="删除成功")
