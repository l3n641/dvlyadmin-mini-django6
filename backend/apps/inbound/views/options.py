# -*- coding: utf-8 -*-

"""
@Remark: 收货管理公共下拉选项接口
"""
from collections import defaultdict

from django.db.models import Q, Sum
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.goods.models import Goods, Supplier
from apps.inbound.models import AsnPutawayRecord
from apps.warehouse.models import BinSet
from utils.jsonResponse import DetailResponse

GOODS_OPTION_FIELDS = (
    "id",
    "goods_code",
    "goods_desc",
    "goods_weight",
    "unit_volume",
    "goods_cost",
    "goods_unit",
    "goods_supplier",
    "goods_image",
    "goods_images",
)


def _serialize_goods_options(queryset) -> list[dict]:
    """将商品查询结果转换为下拉选项结构（补充默认主图）"""
    goods_list = []
    for item in queryset.values(*GOODS_OPTION_FIELDS):
        imgs = item.pop("goods_images", None) or []
        if not item.get("goods_image") and isinstance(imgs, list) and imgs:
            item["goods_image"] = str(imgs[0] or "").strip()
        goods_list.append(item)
    return goods_list


def _parse_bool_flag(raw_val, default: bool = True) -> bool:
    if raw_val is None:
        return default
    return str(raw_val).strip().lower() not in ("0", "false", "no")


def get_bin_stored_goods_map(bin_name: str | None = None) -> dict[str, list[dict]]:
    """
    统计库位中已上架的商品及数量汇总。
    优先读取 StockBin（可实时反映移库后的实际库存），当尚无 StockBin 数据时回退至 AsnPutawayRecord。
    """
    from apps.stock.models import StockBin

    if StockBin.objects.exists():
        qs = StockBin.objects.filter(is_delete=False, goods_qty__gt=0)
        if bin_name:
            qs = qs.filter(bin_name=bin_name)
        rows = (
            qs.values("bin_name", "goods_code", "goods_desc")
            .annotate(total_qty=Sum("goods_qty"))
            .filter(total_qty__gt=0)
            .order_by("bin_name", "goods_code")
        )
    else:
        qs = AsnPutawayRecord.objects.filter(is_delete=False, qty__gt=0)
        if bin_name:
            qs = qs.filter(bin_name=bin_name)
        rows = (
            qs.values("bin_name", "goods_code", "goods_desc")
            .annotate(total_qty=Sum("qty"))
            .filter(total_qty__gt=0)
            .order_by("bin_name", "goods_code")
        )

    bin_goods_map: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        bin_goods_map[row["bin_name"]].append(
            {
                "goods_code": row["goods_code"],
                "goods_desc": row["goods_desc"] or "",
                "total_qty": int(row["total_qty"] or 0),
            }
        )
    return dict(bin_goods_map)


class InboundOptionsAPIView(CustomAPIView):
    """
    收货管理公共下拉选项接口（继承 apps.custom_api_view.CustomAPIView）
    返回：
    - supplier_list（供应商列表）
    - goods_list（商品列表，默认限制返回条数避免海量商品全量加载）
    - bin_list（库位列表）
    支持通过 include_suppliers / include_goods / include_bins（1/0）按需加载。
    """
    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        include_suppliers = _parse_bool_flag(request.query_params.get("include_suppliers"), True)
        include_goods = _parse_bool_flag(request.query_params.get("include_goods"), True)
        include_bins = _parse_bool_flag(request.query_params.get("include_bins"), True)

        supplier_list = []
        if include_suppliers:
            supplier_list = list(
                Supplier.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "supplier_name", "supplier_city", "supplier_level")
            )

        goods_list = []
        if include_goods:
            try:
                goods_limit = int(request.query_params.get("goods_limit", 50))
            except (TypeError, ValueError):
                goods_limit = 50
            goods_limit = max(1, min(goods_limit, 100))
            goods_list = _serialize_goods_options(
                Goods.objects.filter(is_delete=False).order_by("-create_datetime")[:goods_limit]
            )

        bin_list = []
        if include_bins:
            bin_goods_map = get_bin_stored_goods_map()
            raw_bins = list(
                BinSet.objects.filter(is_delete=False)
                .order_by("bin_name")
                .values("id", "bin_name", "bin_size", "bin_property", "empty_label")
            )
            for item in raw_bins:
                item["stored_goods"] = bin_goods_map.get(item["bin_name"], [])
                bin_list.append(item)

        return DetailResponse(
            data={
                "supplier_list": supplier_list,
                "goods_list": goods_list,
                "bin_list": bin_list,
            },
            msg="获取成功",
        )


class InboundGoodsSearchAPIView(CustomAPIView):
    """
    收货管理商品动态远程搜索接口（继承 apps.custom_api_view.CustomAPIView）
    参数：
    - keyword: 按商品编码或商品描述模糊搜索
    - goods_codes: 逗号分隔的精确商品编码列表，用于编辑回显补充商品信息
    - limit: 返回条数限制（默认 30，最大 100）
    """
    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        keyword = str(request.query_params.get("keyword") or "").strip()
        raw_codes = str(request.query_params.get("goods_codes") or "").strip()
        try:
            limit = int(request.query_params.get("limit", 30))
        except (TypeError, ValueError):
            limit = 30
        limit = max(1, min(limit, 100))

        qs = Goods.objects.filter(is_delete=False)
        if raw_codes:
            codes = [c.strip() for c in raw_codes.split(",") if c.strip()]
            if not codes:
                return DetailResponse(data=[], msg="获取成功")
            goods_list = _serialize_goods_options(
                qs.filter(goods_code__in=codes).order_by("goods_code")[:max(len(codes), limit)]
            )
            return DetailResponse(data=goods_list, msg="获取成功")

        if keyword:
            qs = qs.filter(Q(goods_code__icontains=keyword) | Q(goods_desc__icontains=keyword))

        goods_list = _serialize_goods_options(qs.order_by("-create_datetime")[:limit])
        return DetailResponse(data=goods_list, msg="获取成功")
