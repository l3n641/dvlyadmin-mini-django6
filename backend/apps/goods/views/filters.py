# -*- coding: utf-8 -*-

"""
@Remark: 商品管理及供应商过滤器
"""
import django_filters
from django.db.models import Q
from apps.goods.models import (
    Goods,
    GoodsUnit,
    GoodsClass,
    GoodsColor,
    GoodsBrand,
    GoodsShape,
    GoodsSpecs,
    GoodsOrigin,
    Supplier,
)


class GoodsUnitFilterSet(django_filters.rest_framework.FilterSet):
    """商品单位过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    goods_unit = django_filters.CharFilter(field_name="goods_unit", lookup_expr="icontains")

    class Meta:
        model = GoodsUnit
        fields = ["beginAt", "endAt", "goods_unit"]


class GoodsClassFilterSet(django_filters.rest_framework.FilterSet):
    """商品类别过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    goods_class = django_filters.CharFilter(field_name="goods_class", lookup_expr="icontains")
    parent = django_filters.CharFilter(field_name="parent_id", lookup_expr="exact")

    class Meta:
        model = GoodsClass
        fields = ["beginAt", "endAt", "goods_class", "parent"]


class GoodsColorFilterSet(django_filters.rest_framework.FilterSet):
    """商品颜色过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    goods_color = django_filters.CharFilter(field_name="goods_color", lookup_expr="icontains")

    class Meta:
        model = GoodsColor
        fields = ["beginAt", "endAt", "goods_color"]


class GoodsBrandFilterSet(django_filters.rest_framework.FilterSet):
    """商品品牌过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    goods_brand = django_filters.CharFilter(field_name="goods_brand", lookup_expr="icontains")

    class Meta:
        model = GoodsBrand
        fields = ["beginAt", "endAt", "goods_brand"]


class GoodsShapeFilterSet(django_filters.rest_framework.FilterSet):
    """商品形状过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    goods_shape = django_filters.CharFilter(field_name="goods_shape", lookup_expr="icontains")

    class Meta:
        model = GoodsShape
        fields = ["beginAt", "endAt", "goods_shape"]


class GoodsSpecsFilterSet(django_filters.rest_framework.FilterSet):
    """商品规格过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    goods_specs = django_filters.CharFilter(field_name="goods_specs", lookup_expr="icontains")

    class Meta:
        model = GoodsSpecs
        fields = ["beginAt", "endAt", "goods_specs"]


class GoodsOriginFilterSet(django_filters.rest_framework.FilterSet):
    """商品产地过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    goods_origin = django_filters.CharFilter(field_name="goods_origin", lookup_expr="icontains")

    class Meta:
        model = GoodsOrigin
        fields = ["beginAt", "endAt", "goods_origin"]


class SupplierFilterSet(django_filters.rest_framework.FilterSet):
    """供应商过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    supplier_name = django_filters.CharFilter(field_name="supplier_name", lookup_expr="icontains")
    supplier_city = django_filters.CharFilter(field_name="supplier_city", lookup_expr="icontains")
    supplier_address = django_filters.CharFilter(field_name="supplier_address", lookup_expr="icontains")
    supplier_contact = django_filters.CharFilter(field_name="supplier_contact", lookup_expr="icontains")
    supplier_manager = django_filters.CharFilter(field_name="supplier_manager", lookup_expr="icontains")
    supplier_level = django_filters.NumberFilter(field_name="supplier_level", lookup_expr="exact")

    class Meta:
        model = Supplier
        fields = [
            "beginAt",
            "endAt",
            "supplier_name",
            "supplier_city",
            "supplier_address",
            "supplier_contact",
            "supplier_manager",
            "supplier_level",
        ]


class GoodsFilterSet(django_filters.rest_framework.FilterSet):
    """商品列表过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    goods_code = django_filters.CharFilter(field_name="goods_code", lookup_expr="icontains")
    spu = django_filters.CharFilter(field_name="spu", lookup_expr="icontains")
    goods_desc = django_filters.CharFilter(field_name="goods_desc", lookup_expr="icontains")
    goods_supplier = django_filters.CharFilter(method="filter_goods_supplier")
    goods_unit = django_filters.CharFilter(field_name="goods_unit", lookup_expr="exact")
    goods_class = django_filters.CharFilter(method="filter_goods_class")
    goods_brand = django_filters.CharFilter(field_name="goods_brand", lookup_expr="exact")
    goods_color = django_filters.CharFilter(field_name="goods_color", lookup_expr="exact")
    goods_shape = django_filters.CharFilter(field_name="goods_shape", lookup_expr="exact")
    goods_specs = django_filters.CharFilter(field_name="goods_specs", lookup_expr="exact")
    goods_origin = django_filters.CharFilter(field_name="goods_origin", lookup_expr="exact")
    goods_barcode = django_filters.CharFilter(field_name="goods_barcode", lookup_expr="icontains")
    bar_code = django_filters.CharFilter(field_name="bar_code", lookup_expr="exact")

    def filter_goods_supplier(self, queryset, name, value):
        """支持按单个供应商筛选多供应商商品"""
        val = (value or "").strip()
        if not val:
            return queryset
        return queryset.filter(
            Q(goods_supplier=val)
            | Q(goods_supplier__startswith=f"{val}, ")
            | Q(goods_supplier__endswith=f", {val}")
            | Q(goods_supplier__contains=f", {val}, ")
        )

    def filter_goods_class(self, queryset, name, value):
        """支持按父类查询该类及其所有子孙类别下的商品"""
        if not value:
            return queryset
        all_classes = list(
            GoodsClass.objects.filter(is_delete=False).values("id", "goods_class", "parent_id")
        )
        target_ids = {item["id"] for item in all_classes if item["goods_class"] == value}
        if not target_ids:
            return queryset.filter(goods_class=value)

        children_map = {}
        id_to_name = {}
        for item in all_classes:
            id_to_name[item["id"]] = item["goods_class"]
            pid = item["parent_id"]
            if pid:
                children_map.setdefault(pid, []).append(item["id"])

        collected_ids = set(target_ids)
        queue = list(target_ids)
        while queue:
            curr_id = queue.pop(0)
            for child_id in children_map.get(curr_id, []):
                if child_id not in collected_ids:
                    collected_ids.add(child_id)
                    queue.append(child_id)

        class_names = [id_to_name[cid] for cid in collected_ids if cid in id_to_name]
        return queryset.filter(goods_class__in=class_names)

    class Meta:
        model = Goods
        fields = [
            "beginAt",
            "endAt",
            "goods_code",
            "spu",
            "goods_desc",
            "goods_supplier",
            "goods_unit",
            "goods_class",
            "goods_brand",
            "goods_color",
            "goods_shape",
            "goods_specs",
            "goods_origin",
            "goods_barcode",
            "bar_code",
        ]
