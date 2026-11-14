# -*- coding: utf-8 -*-

"""
@Remark: 供应商视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import Supplier, Goods
from apps.goods.views.serializers import SupplierSerializer
from apps.goods.views.filters import SupplierFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse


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
        if old_val and old_val != instance.supplier_name:
            for goods_obj in Goods.objects.filter(is_delete=False, goods_supplier__icontains=old_val):
                suppliers = list(goods_obj.goods_suppliers or [])
                if not suppliers and goods_obj.goods_supplier:
                    suppliers = [s.strip() for s in goods_obj.goods_supplier.replace("，", ",").split(",") if s.strip()]
                if old_val in suppliers:
                    updated_suppliers = [instance.supplier_name if s == old_val else s for s in suppliers]
                    goods_obj.goods_suppliers = updated_suppliers
                    goods_obj.goods_supplier = ", ".join(updated_suppliers)
                    goods_obj.save(update_fields=["goods_suppliers", "goods_supplier", "update_datetime"])

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        names = set(instance_qs.values_list("supplier_name", flat=True))
        for goods_obj in Goods.objects.filter(is_delete=False).only("goods_supplier", "goods_suppliers"):
            suppliers = list(goods_obj.goods_suppliers or [])
            if not suppliers and goods_obj.goods_supplier:
                suppliers = [s.strip() for s in goods_obj.goods_supplier.replace("，", ",").split(",") if s.strip()]
            if any(name in names for name in suppliers):
                return ErrorResponse(msg="所选供应商已被商品使用，无法直接删除")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")
