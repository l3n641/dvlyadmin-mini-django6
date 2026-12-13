# -*- coding: utf-8 -*-

from datetime import datetime, time

import django_filters
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.stock.models import (
    CyclecountModeDay,
    ManualCyclecountMode,
    QtyRecorder,
    StockBin,
    StockCostAllocation,
    StockCostLayer,
    StockList,
)
from apps.warehouse.models import BinSet


class StockListFilter(django_filters.FilterSet):
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    goods_desc = django_filters.CharFilter(field_name="goods_desc", lookup_expr="icontains")
    supplier = django_filters.CharFilter(field_name="supplier", lookup_expr="icontains")

    class Meta:
        model = StockList
        fields = ["goods_code", "goods_desc", "supplier"]


class StockBinFilter(django_filters.FilterSet):
    bin_name = django_filters.CharFilter(field_name="bin_name", lookup_expr="icontains")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    goods_desc = django_filters.CharFilter(field_name="goods_desc", lookup_expr="icontains")
    bin_property = django_filters.CharFilter(field_name="bin_property", lookup_expr="icontains")
    asn_code = django_filters.CharFilter(field_name="asn_code", lookup_expr="icontains")

    class Meta:
        model = StockBin
        fields = ["bin_name", "goods_code", "goods_desc", "bin_property", "asn_code"]


class BinStatusFilter(django_filters.FilterSet):
    bin_name = django_filters.CharFilter(field_name="bin_name", lookup_expr="icontains")
    bin_size = django_filters.CharFilter(field_name="bin_size", lookup_expr="icontains")
    bin_property = django_filters.CharFilter(field_name="bin_property", lookup_expr="icontains")

    class Meta:
        model = BinSet
        fields = ["bin_name", "bin_size", "bin_property"]


class CyclecountModeDayFilter(django_filters.FilterSet):
    bin_name = django_filters.CharFilter(field_name="bin_name", lookup_expr="icontains")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    t_code = django_filters.CharFilter(field_name="t_code", lookup_expr="icontains")
    count_date = django_filters.DateFilter(field_name="count_date")
    count_date_after = django_filters.DateFilter(field_name="count_date", lookup_expr="gte")
    count_date_before = django_filters.DateFilter(field_name="count_date", lookup_expr="lte")

    class Meta:
        model = CyclecountModeDay
        fields = ["bin_name", "goods_code", "t_code", "count_date", "cyclecount_status"]


class ManualCyclecountModeFilter(django_filters.FilterSet):
    bin_name = django_filters.CharFilter(field_name="bin_name", lookup_expr="icontains")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    t_code = django_filters.CharFilter(field_name="t_code", lookup_expr="icontains")
    count_date = django_filters.DateFilter(field_name="count_date")
    count_date_after = django_filters.DateFilter(field_name="count_date", lookup_expr="gte")
    count_date_before = django_filters.DateFilter(field_name="count_date", lookup_expr="lte")

    class Meta:
        model = ManualCyclecountMode
        fields = ["bin_name", "goods_code", "t_code", "count_date", "cyclecount_status"]


class QtyRecorderFilter(django_filters.FilterSet):
    bin_name = django_filters.CharFilter(field_name="bin_name", lookup_expr="icontains")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    mode_code = django_filters.CharFilter(field_name="mode_code", lookup_expr="icontains")
    store_code = django_filters.CharFilter(field_name="store_code", lookup_expr="icontains")

    class Meta:
        model = QtyRecorder
        fields = ["bin_name", "goods_code", "mode_code", "store_code"]


class StockCostLayerFilter(django_filters.FilterSet):
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    goods_desc = django_filters.CharFilter(field_name="goods_desc", lookup_expr="icontains")
    source_type = django_filters.CharFilter(field_name="source_type", lookup_expr="exact")
    source_code = django_filters.CharFilter(field_name="source_code", lookup_expr="icontains")
    supplier = django_filters.CharFilter(field_name="supplier", lookup_expr="icontains")
    only_remaining = django_filters.BooleanFilter(method="filter_only_remaining")

    class Meta:
        model = StockCostLayer
        fields = ["goods_code", "goods_desc", "source_type", "source_code", "supplier", "only_remaining"]

    def filter_only_remaining(self, queryset, name, value):
        if value:
            return queryset.filter(remaining_qty__gt=0)
        return queryset


class StockCostAllocationFilter(django_filters.FilterSet):
    dn_code = django_filters.CharFilter(field_name="dn_code", lookup_expr="icontains")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    customer = django_filters.CharFilter(field_name="customer", lookup_expr="icontains")
    source_code = django_filters.CharFilter(field_name="source_code", lookup_expr="icontains")
    cost_layer = django_filters.CharFilter(field_name="cost_layer_id", lookup_expr="exact")
    start_date = django_filters.CharFilter(method="filter_start_date")
    end_date = django_filters.CharFilter(method="filter_end_date")

    class Meta:
        model = StockCostAllocation
        fields = ["dn_code", "goods_code", "customer", "source_code", "cost_layer", "start_date", "end_date"]

    def filter_start_date(self, queryset, name, value):
        parsed = parse_date(str(value or "").strip())
        if not parsed:
            return queryset
        dt = datetime.combine(parsed, time.min)
        if timezone.is_aware(timezone.now()):
            dt = timezone.make_aware(dt)
        return queryset.filter(allocated_datetime__gte=dt)

    def filter_end_date(self, queryset, name, value):
        parsed = parse_date(str(value or "").strip())
        if not parsed:
            return queryset
        dt = datetime.combine(parsed, time.max)
        if timezone.is_aware(timezone.now()):
            dt = timezone.make_aware(dt)
        return queryset.filter(allocated_datetime__lte=dt)
