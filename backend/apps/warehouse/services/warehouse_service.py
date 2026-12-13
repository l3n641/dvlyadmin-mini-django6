# -*- coding: utf-8 -*-

"""
@Remark: 仓库与库位管理业务服务类
"""
from __future__ import annotations

from django.db import transaction

from apps.base_service import BaseService, ServiceError
from apps.warehouse.models import BinProperty, BinSet, BinSize, Warehouse


class WarehouseService(BaseService):
    """仓库设置、库位、库位尺寸与库位属性业务服务"""

    @transaction.atomic
    def delete_warehouses(self, queryset) -> None:
        """逻辑删除仓库（校验不存在未删除的关联库位）"""
        if BinSet.objects.filter(warehouse__in=queryset, is_delete=False).exists():
            raise ServiceError("所选仓库下仍存在关联库位，请先清理库位后再删除仓库")
        queryset.update(is_delete=True, **self.update_audit_fields())

    @transaction.atomic
    def publish_warehouse(
        self,
        *,
        warehouse_id,
        is_published=True,
        square_measure: str | None = "",
    ) -> tuple[Warehouse, str]:
        """发布仓库或撤回仓库发布"""
        instance = Warehouse.objects.filter(id=warehouse_id, is_delete=False).first()
        if not instance:
            raise ServiceError("未找到该仓库")

        if isinstance(is_published, str):
            is_published = is_published.lower() in ("true", "1", "yes")

        instance.is_published = bool(is_published)
        if instance.is_published and square_measure is not None:
            instance.square_measure = str(square_measure).strip()
        if self.modifier:
            instance.modifier = self.modifier
        instance.save()
        msg = "仓库发布成功" if instance.is_published else "已撤回仓库发布"
        return instance, msg

    @transaction.atomic
    def delete_bin_sets(self, queryset) -> None:
        """逻辑删除库位"""
        queryset.update(is_delete=True, **self.update_audit_fields())

    @transaction.atomic
    def sync_bin_size_rename(self, old_name: str, new_name: str) -> None:
        """同步库位尺寸名称变更到关联库位"""
        if old_name and old_name != new_name:
            BinSet.objects.filter(bin_size=old_name, is_delete=False).update(bin_size=new_name)

    @transaction.atomic
    def delete_bin_sizes(self, queryset) -> None:
        """逻辑删除库位尺寸（校验未被库位引用）"""
        size_names = list(queryset.values_list("bin_size", flat=True))
        if BinSet.objects.filter(bin_size__in=size_names, is_delete=False).exists():
            raise ServiceError("所选库位尺寸已被库位使用，无法直接删除")
        queryset.update(is_delete=True, **self.update_audit_fields())

    @transaction.atomic
    def sync_bin_property_rename(self, old_name: str, new_name: str) -> None:
        """同步库位属性名称变更到关联库位"""
        if old_name and old_name != new_name:
            BinSet.objects.filter(bin_property=old_name, is_delete=False).update(bin_property=new_name)

    @transaction.atomic
    def delete_bin_properties(self, queryset) -> None:
        """逻辑删除库位属性（校验非内置属性且未被库位引用）"""
        if queryset.filter(is_default=True).exists():
            raise ServiceError("系统内置库位属性（正常库位/破损/质检/锁货）不可删除")
        prop_names = list(queryset.values_list("bin_property", flat=True))
        if BinSet.objects.filter(bin_property__in=prop_names, is_delete=False).exists():
            raise ServiceError("所选库位属性已被库位使用，无法直接删除")
        queryset.update(is_delete=True, **self.update_audit_fields())

    def get_options(self) -> dict:
        """获取仓库设置公共下拉选项"""
        warehouses = list(
            Warehouse.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "warehouse_name", "warehouse_city", "is_published")
        )
        bin_sizes = list(
            BinSize.objects.filter(is_delete=False)
            .order_by("-create_datetime")
            .values("id", "bin_size", "bin_size_w", "bin_size_d", "bin_size_h")
        )
        bin_properties = list(
            BinProperty.objects.filter(is_delete=False)
            .order_by("create_datetime")
            .values("id", "bin_property", "bin_property_code", "is_default")
        )
        return {
            "warehouse_list": warehouses,
            "bin_size_list": bin_sizes,
            "bin_property_list": bin_properties,
        }
