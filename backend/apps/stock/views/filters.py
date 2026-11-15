# -*- coding: utf-8 -*-

import django_filters

from apps.stock.models import (
    CyclecountModeDay,
    ManualCyclecountMode,
    QtyRecorder,
    StockBin,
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
