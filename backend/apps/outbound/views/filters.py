# -*- coding: utf-8 -*-

"""
@Remark: 发货管理过滤器
"""
import django_filters

from apps.outbound.models import DnDetail, DnList, PickingList, WavePick


class DnListFilterSet(django_filters.rest_framework.FilterSet):
    """发货单主表过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    dn_code = django_filters.CharFilter(field_name="dn_code", lookup_expr="icontains")
    dn_status = django_filters.NumberFilter(field_name="dn_status", lookup_expr="exact")
    customer = django_filters.CharFilter(field_name="customer", lookup_expr="icontains")
    creater = django_filters.CharFilter(field_name="creater", lookup_expr="icontains")
    back_order_label = django_filters.BooleanFilter(field_name="back_order_label")
    wave_code = django_filters.CharFilter(field_name="wave_code", lookup_expr="icontains")

    class Meta:
        model = DnList
        fields = [
            "beginAt",
            "endAt",
            "dn_code",
            "dn_status",
            "customer",
            "creater",
            "back_order_label",
            "wave_code",
        ]


class DnDetailFilterSet(django_filters.rest_framework.FilterSet):
    """发货单明细过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    dn_code = django_filters.CharFilter(field_name="dn_code", lookup_expr="icontains")
    dn_status = django_filters.NumberFilter(field_name="dn_status", lookup_expr="exact")
    customer = django_filters.CharFilter(field_name="customer", lookup_expr="icontains")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    goods_desc = django_filters.CharFilter(field_name="goods_desc", lookup_expr="icontains")
    creater = django_filters.CharFilter(field_name="creater", lookup_expr="icontains")
    back_order_label = django_filters.BooleanFilter(field_name="back_order_label")
    pick_only = django_filters.BooleanFilter(method="filter_pick_only")
    picked_only = django_filters.BooleanFilter(method="filter_picked_only")
    intransit_only = django_filters.BooleanFilter(method="filter_intransit_only")
    shortage_only = django_filters.BooleanFilter(method="filter_shortage_only")
    more_only = django_filters.BooleanFilter(method="filter_more_only")
    damage_only = django_filters.BooleanFilter(method="filter_damage_only")

    def filter_pick_only(self, queryset, name, value):
        if value:
            return queryset.filter(pick_qty__gt=0)
        return queryset

    def filter_picked_only(self, queryset, name, value):
        if value:
            return queryset.filter(picked_qty__gt=0)
        return queryset

    def filter_intransit_only(self, queryset, name, value):
        if value:
            return queryset.filter(intransit_qty__gte=0)
        return queryset

    def filter_shortage_only(self, queryset, name, value):
        if value:
            return queryset.filter(delivery_shortage_qty__gt=0)
        return queryset

    def filter_more_only(self, queryset, name, value):
        if value:
            return queryset.filter(delivery_more_qty__gt=0)
        return queryset

    def filter_damage_only(self, queryset, name, value):
        if value:
            return queryset.filter(delivery_damage_qty__gt=0)
        return queryset

    class Meta:
        model = DnDetail
        fields = [
            "beginAt",
            "endAt",
            "dn_code",
            "dn_status",
            "customer",
            "goods_code",
            "goods_desc",
            "creater",
            "back_order_label",
            "pick_only",
            "picked_only",
            "intransit_only",
            "shortage_only",
            "more_only",
            "damage_only",
        ]


class PickingListFilterSet(django_filters.rest_framework.FilterSet):
    """拣货单明细过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    dn_code = django_filters.CharFilter(field_name="dn_code", lookup_expr="icontains")
    wave_code = django_filters.CharFilter(field_name="wave_code", lookup_expr="icontains")
    bin_name = django_filters.CharFilter(field_name="bin_name", lookup_expr="icontains")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    goods_desc = django_filters.CharFilter(field_name="goods_desc", lookup_expr="icontains")
    picking_status = django_filters.NumberFilter(field_name="picking_status", lookup_expr="exact")
    creater = django_filters.CharFilter(field_name="creater", lookup_expr="icontains")

    class Meta:
        model = PickingList
        fields = [
            "beginAt",
            "endAt",
            "dn_code",
            "wave_code",
            "bin_name",
            "goods_code",
            "goods_desc",
            "picking_status",
            "creater",
        ]


class WavePickFilterSet(django_filters.rest_framework.FilterSet):
    """波次拣货过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    wave_code = django_filters.CharFilter(field_name="wave_code", lookup_expr="icontains")
    wave_status = django_filters.NumberFilter(field_name="wave_status", lookup_expr="exact")
    dn_code = django_filters.CharFilter(field_name="dn_codes_summary", lookup_expr="icontains")
    customer = django_filters.CharFilter(field_name="customer_summary", lookup_expr="icontains")
    creater = django_filters.CharFilter(field_name="creater", lookup_expr="icontains")

    class Meta:
        model = WavePick
        fields = [
            "beginAt",
            "endAt",
            "wave_code",
            "wave_status",
            "dn_code",
            "customer",
            "creater",
        ]
