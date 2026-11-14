# -*- coding: utf-8 -*-

"""
@Remark: 仓库设置视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.warehouse.models import Warehouse, BinSet
from apps.warehouse.views.serializers import WarehouseSerializer
from apps.warehouse.views.filters import WarehouseFilterSet
from utils.jsonResponse import DetailResponse, ErrorResponse
from utils.common import get_parameter_dic


class WarehouseViewSet(CustomModelViewSet):
    """
    仓库设置接口（支持多仓库）
    list: 查询仓库列表
    create: 新增仓库
    update: 修改仓库
    retrieve: 仓库详情
    destroy: 删除仓库（支持批量删除）
    """
    queryset = Warehouse.objects.filter(is_delete=False).order_by("-create_datetime")
    serializer_class = WarehouseSerializer
    create_serializer_class = WarehouseSerializer
    update_serializer_class = WarehouseSerializer
    filterset_class = WarehouseFilterSet
    search_fields = ["warehouse_name", "warehouse_city", "warehouse_address", "warehouse_contact", "warehouse_manager"]
    export_field_dict = {
        "warehouse_name": "仓库名称",
        "warehouse_city": "所在城市",
        "warehouse_address": "地址",
        "warehouse_contact": "联系方式",
        "warehouse_manager": "负责人",
        "square_measure": "可用面积",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "仓库名称": {"field": "warehouse_name", "example": "一号中心仓"},
        "所在城市": {"field": "warehouse_city", "example": "上海市"},
        "地址": {"field": "warehouse_address", "example": "浦东新区张江路88号"},
        "联系方式": {"field": "warehouse_contact", "example": "13800138000"},
        "负责人": {"field": "warehouse_manager", "example": "张经理"},
        "可用面积": {"field": "square_measure", "example": "5000㎡"},
    }
    import_serializer_class = WarehouseSerializer

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        if BinSet.objects.filter(warehouse__in=instance_qs, is_delete=False).exists():
            return ErrorResponse(msg="所选仓库下仍存在关联库位，请先清理库位后再删除仓库")
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")

    def publish(self, request, *args, **kwargs):
        """
        发布仓库 / 撤回仓库发布（参考 GreaterWMS 仓库发布功能）
        """
        req_data = get_parameter_dic(request)
        warehouse_id = req_data.get("id")
        is_published = req_data.get("is_published", True)
        square_measure = req_data.get("square_measure", "")

        instance = self.get_queryset().filter(id=warehouse_id).first()
        if not instance:
            return ErrorResponse(msg="未找到该仓库")

        if isinstance(is_published, str):
            is_published = is_published.lower() in ("true", "1", "yes")

        instance.is_published = bool(is_published)
        if is_published and square_measure is not None:
            instance.square_measure = str(square_measure).strip()
        instance.save()
        msg = "仓库发布成功" if instance.is_published else "已撤回仓库发布"
        return DetailResponse(data=WarehouseSerializer(instance).data, msg=msg)

    publish.step_permission = True
