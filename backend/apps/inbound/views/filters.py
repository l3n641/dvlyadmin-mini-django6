# -*- coding: utf-8 -*-

"""
@Remark: 收货管理过滤器
"""
import django_filters
from apps.inbound.models import AsnList, AsnDetail


class AsnListFilterSet(django_filters.rest_framework.FilterSet):
    """到货通知书主表过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    asn_code = django_filters.CharFilter(field_name="asn_code", lookup_expr="icontains")
    asn_status = django_filters.NumberFilter(field_name="asn_status", lookup_expr="exact")
    supplier = django_filters.CharFilter(field_name="supplier", lookup_expr="icontains")
    creater = django_filters.CharFilter(field_name="creater", lookup_expr="icontains")

    class Meta:
        model = AsnList
        fields = ["beginAt", "endAt", "asn_code", "asn_status", "supplier", "creater"]


class AsnDetailFilterSet(django_filters.rest_framework.FilterSet):
    """到货通知书明细过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    asn_code = django_filters.CharFilter(field_name="asn_code", lookup_expr="icontains")
    asn_status = django_filters.NumberFilter(field_name="asn_status", lookup_expr="exact")
    supplier = django_filters.CharFilter(field_name="supplier", lookup_expr="icontains")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    goods_desc = django_filters.CharFilter(field_name="goods_desc", lookup_expr="icontains")
    creater = django_filters.CharFilter(field_name="creater", lookup_expr="icontains")
    shortage_only = django_filters.BooleanFilter(method="filter_shortage_only")
    more_only = django_filters.BooleanFilter(method="filter_more_only")

    def filter_shortage_only(self, queryset, name, value):
        if value:
            return queryset.filter(goods_shortage_qty__gt=0)
        return queryset

    def filter_more_only(self, queryset, name, value):
        if value:
            return queryset.filter(goods_more_qty__gt=0)
        return queryset

    class Meta:
        model = AsnDetail
        fields = [
            "beginAt",
            "endAt",
            "asn_code",
            "asn_status",
            "supplier",
            "goods_code",
            "goods_desc",
            "creater",
            "shortage_only",
            "more_only",
        ]
