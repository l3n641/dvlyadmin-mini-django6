# -*- coding: utf-8 -*-

"""
@Remark: 发货管理公共下拉选项与商品搜索接口（继承 apps.custom_api_view.CustomAPIView）
"""
from django.db.models import Q
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.goods.models import Goods
from apps.outbound.models import Customer, Driver
from apps.stock.models import StockList
from utils.jsonResponse import DetailResponse

GOODS_OPTION_FIELDS = (
    "id",
    "goods_code",
    "goods_desc",
    "goods_weight",
    "unit_volume",
    "goods_cost",
    "goods_price",
    "goods_unit",
    "goods_supplier",
    "goods_image",
    "goods_images",
)


def _serialize_outbound_goods_options(queryset) -> list[dict]:
    """将商品查询结果转换为下拉选项结构（补充默认主图及当前可下单/现有库存）"""
    rows = list(queryset.values(*GOODS_OPTION_FIELDS))
    codes = [r["goods_code"] for r in rows if r.get("goods_code")]
    stock_map = {}
    if codes:
        for s in StockList.objects.filter(goods_code__in=codes, is_delete=False).values(
            "goods_code", "on_hand_stock", "can_order_stock"
        ):
            stock_map[s["goods_code"]] = s

    goods_list = []
    for item in rows:
        imgs = item.pop("goods_images", None) or []
        if not item.get("goods_image") and isinstance(imgs, list) and imgs:
            item["goods_image"] = str(imgs[0] or "").strip()
        stock_info = stock_map.get(item["goods_code"], {})
        item["on_hand_stock"] = int(stock_info.get("on_hand_stock") or 0)
        item["can_order_stock"] = int(stock_info.get("can_order_stock") or 0)
        goods_list.append(item)
    return goods_list


def _parse_bool_flag(raw_val, default: bool = True) -> bool:
    if raw_val is None:
        return default
    return str(raw_val).strip().lower() not in ("0", "false", "no")


class OutboundOptionsAPIView(CustomAPIView):
    """
    发货管理公共下拉选项接口（继承 apps.custom_api_view.CustomAPIView）
    返回：
    - customer_list（客户列表）
    - driver_list（司机列表）
    - goods_list（商品列表）
    支持通过 include_customers / include_drivers / include_goods（1/0）按需加载。
    """
    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        include_customers = _parse_bool_flag(request.query_params.get("include_customers"), True)
        include_drivers = _parse_bool_flag(request.query_params.get("include_drivers"), True)
        include_goods = _parse_bool_flag(request.query_params.get("include_goods"), True)

        customer_list = []
        if include_customers:
            customer_list = list(
                Customer.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values(
                    "id",
                    "customer_name",
                    "customer_city",
                    "customer_address",
                    "customer_contact",
                    "customer_manager",
                    "customer_level",
                )
            )

        driver_list = []
        if include_drivers:
            driver_list = list(
                Driver.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "driver_name", "license_plate", "contact")
            )

        goods_list = []
        if include_goods:
            try:
                goods_limit = int(request.query_params.get("goods_limit", 50))
            except (TypeError, ValueError):
                goods_limit = 50
            goods_limit = max(1, min(goods_limit, 100))
            goods_list = _serialize_outbound_goods_options(
                Goods.objects.filter(is_delete=False).order_by("-create_datetime")[:goods_limit]
            )

        return DetailResponse(
            data={
                "customer_list": customer_list,
                "driver_list": driver_list,
                "goods_list": goods_list,
            },
            msg="获取成功",
        )


class OutboundGoodsSearchAPIView(CustomAPIView):
    """
    发货管理商品动态远程搜索接口（继承 apps.custom_api_view.CustomAPIView）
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
            goods_list = _serialize_outbound_goods_options(
                qs.filter(goods_code__in=codes).order_by("goods_code")[:max(len(codes), limit)]
            )
            return DetailResponse(data=goods_list, msg="获取成功")

        if keyword:
            qs = qs.filter(Q(goods_code__icontains=keyword) | Q(goods_desc__icontains=keyword))

        goods_list = _serialize_outbound_goods_options(qs.order_by("-create_datetime")[:limit])
        return DetailResponse(data=goods_list, msg="获取成功")
