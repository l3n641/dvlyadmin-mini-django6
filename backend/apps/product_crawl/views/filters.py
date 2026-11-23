# -*- coding: utf-8 -*-

"""
@Remark: 商品采集过滤器
"""
import django_filters
from django.db.models import Q
from apps.goods.models import GoodsClass
from apps.product_crawl.models import CrawlProduct


class CrawlProductFilterSet(django_filters.rest_framework.FilterSet):
    """采集商品列表过滤器"""
    beginAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="gte")
    endAt = django_filters.DateTimeFilter(field_name="create_datetime", lookup_expr="lte")
    spu = django_filters.CharFilter(field_name="spu", lookup_expr="icontains")
    title = django_filters.CharFilter(field_name="title", lookup_expr="icontains")
    spider_name = django_filters.CharFilter(field_name="spider_name", lookup_expr="exact")
    supplier_name = django_filters.CharFilter(field_name="supplier_name", lookup_expr="icontains")
    goods_class = django_filters.CharFilter(method="filter_goods_class")
    goods_brand = django_filters.CharFilter(field_name="goods_brand", lookup_expr="exact")
    crawl_status = django_filters.NumberFilter(field_name="crawl_status", lookup_expr="exact")

    def filter_goods_class(self, queryset, name, value):
        """支持按父类查询该类及其所有子孙类别下的采集商品"""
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
        model = CrawlProduct
        fields = [
            "beginAt",
            "endAt",
            "spu",
            "title",
            "spider_name",
            "supplier_name",
            "goods_class",
            "goods_brand",
            "crawl_status",
        ]
