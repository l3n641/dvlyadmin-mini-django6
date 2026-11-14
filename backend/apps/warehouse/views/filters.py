# -*- coding: utf-8 -*-

"""
@Remark: 仓库管理过滤器
"""
import django_filters
from apps.warehouse.models import Warehouse, BinSize, BinProperty, BinSet


class WarehouseFilterSet(django_filters.rest_framework.FilterSet):
    """仓库设置过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    warehouse_name = django_filters.CharFilter(field_name="warehouse_name", lookup_expr="icontains")
    warehouse_city = django_filters.CharFilter(field_name="warehouse_city", lookup_expr="icontains")
    warehouse_address = django_filters.CharFilter(field_name="warehouse_address", lookup_expr="icontains")
    warehouse_contact = django_filters.CharFilter(field_name="warehouse_contact", lookup_expr="icontains")
    warehouse_manager = django_filters.CharFilter(field_name="warehouse_manager", lookup_expr="icontains")
    is_published = django_filters.BooleanFilter(field_name="is_published")

    class Meta:
        model = Warehouse
        fields = [
            "beginAt",
            "endAt",
            "warehouse_name",
            "warehouse_city",
            "warehouse_address",
            "warehouse_contact",
            "warehouse_manager",
            "is_published",
        ]


class BinSizeFilterSet(django_filters.rest_framework.FilterSet):
    """库位尺寸过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    bin_size = django_filters.CharFilter(field_name="bin_size", lookup_expr="icontains")

    class Meta:
        model = BinSize
        fields = ["beginAt", "endAt", "bin_size"]


class BinPropertyFilterSet(django_filters.rest_framework.FilterSet):
    """库位属性过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    bin_property = django_filters.CharFilter(field_name="bin_property", lookup_expr="icontains")
    is_default = django_filters.BooleanFilter(field_name="is_default")

    class Meta:
        model = BinProperty
        fields = ["beginAt", "endAt", "bin_property", "is_default"]


class BinSetFilterSet(django_filters.rest_framework.FilterSet):
    """库位设置过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    warehouse = django_filters.CharFilter(field_name="warehouse_id", lookup_expr="exact")
    bin_name = django_filters.CharFilter(field_name="bin_name", lookup_expr="icontains")
    bin_size = django_filters.CharFilter(field_name="bin_size", lookup_expr="exact")
    bin_property = django_filters.CharFilter(field_name="bin_property", lookup_expr="exact")
    empty_label = django_filters.BooleanFilter(field_name="empty_label")
    bar_code = django_filters.CharFilter(field_name="bar_code", lookup_expr="exact")

    class Meta:
        model = BinSet
        fields = ["beginAt", "endAt", "warehouse", "bin_name", "bin_size", "bin_property", "empty_label", "bar_code"]
