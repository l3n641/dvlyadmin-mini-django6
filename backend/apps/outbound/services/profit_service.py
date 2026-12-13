# -*- coding: utf-8 -*-

"""
@Remark: 出库 FIFO 利润统计服务类
"""
from __future__ import annotations

from collections import defaultdict

from django.utils import timezone

from apps.base_service import BaseService
from apps.common_utils import parse_date_range, round_money
from apps.stock.models import StockCostAllocation


class ProfitService(BaseService):
    """出库 FIFO 利润汇总与多维度统计服务"""

    @staticmethod
    def calc_margin_rate(gross_profit: float, revenue: float) -> float:
        if revenue <= 0:
            return 0.0
        return round((gross_profit / revenue) * 100.0, 2)

    def _filter_allocations(
        self,
        *,
        dn_code: str = "",
        goods_code: str = "",
        customer: str = "",
        source_code: str = "",
        start_date: str = "",
        end_date: str = "",
    ):
        qs = StockCostAllocation.objects.filter(is_delete=False)
        if dn_code:
            qs = qs.filter(dn_code__icontains=dn_code.strip())
        if goods_code:
            qs = qs.filter(goods_code__icontains=goods_code.strip())
        if customer:
            qs = qs.filter(customer__icontains=customer.strip())
        if source_code:
            qs = qs.filter(source_code__icontains=source_code.strip())
        start_dt, end_dt = parse_date_range(start_date=start_date, end_date=end_date)
        if start_dt:
            qs = qs.filter(allocated_datetime__gte=start_dt)
        if end_dt:
            qs = qs.filter(allocated_datetime__lte=end_dt)
        return qs

    def get_summary(
        self,
        *,
        dn_code: str = "",
        goods_code: str = "",
        customer: str = "",
        source_code: str = "",
        start_date: str = "",
        end_date: str = "",
        group_by: str = "order",
    ) -> dict:
        """
        基于 StockCostAllocation 统计 FIFO 销售收入、成本与毛利。
        group_by: 'order'(按发货单) | 'sku'(按商品) | 'customer'(按客户)
        """
        if group_by not in ("order", "sku", "customer"):
            group_by = "order"

        qs = self._filter_allocations(
            dn_code=dn_code,
            goods_code=goods_code,
            customer=customer,
            source_code=source_code,
            start_date=start_date,
            end_date=end_date,
        ).order_by("-allocated_datetime", "-id")

        rows = list(
            qs.values(
                "dn_code",
                "goods_code",
                "goods_desc",
                "customer",
                "allocated_qty",
                "total_cost",
                "sale_amount",
                "gross_profit",
                "allocated_datetime",
            )
        )

        order_set = set()
        sku_set = set()
        total_qty = 0
        total_revenue = 0.0
        total_fifo_cost = 0.0

        grouped: dict[str, dict] = {}
        group_orders: dict[str, set] = defaultdict(set)
        group_skus: dict[str, set] = defaultdict(set)

        for r in rows:
            dn_c = r["dn_code"] or ""
            g_c = r["goods_code"] or ""
            cust = r["customer"] or ""
            qty = int(r["allocated_qty"] or 0)
            cost = float(r["total_cost"] or 0.0)
            rev = float(r["sale_amount"] or 0.0)
            dt = r["allocated_datetime"]

            if dn_c:
                order_set.add(dn_c)
            if g_c:
                sku_set.add(g_c)
            total_qty += qty
            total_revenue += rev
            total_fifo_cost += cost

            if group_by == "sku":
                key = g_c
            elif group_by == "customer":
                key = cust or "未指定客户"
            else:
                key = dn_c

            if key not in grouped:
                grouped[key] = {
                    "group_key": key,
                    "dn_code": dn_c if group_by == "order" else "",
                    "goods_code": g_c if group_by == "sku" else "",
                    "goods_desc": (r["goods_desc"] or "") if group_by == "sku" else "",
                    "customer": cust if group_by in ("order", "customer") else "",
                    "shipped_qty": 0,
                    "revenue": 0.0,
                    "fifo_cost": 0.0,
                    "gross_profit": 0.0,
                    "latest_datetime": dt,
                }

            item = grouped[key]
            item["shipped_qty"] += qty
            item["revenue"] += rev
            item["fifo_cost"] += cost
            if dt and (item["latest_datetime"] is None or dt > item["latest_datetime"]):
                item["latest_datetime"] = dt
            if dn_c:
                group_orders[key].add(dn_c)
            if g_c:
                group_skus[key].add(g_c)

        total_revenue = round_money(total_revenue)
        total_fifo_cost = round_money(total_fifo_cost)
        total_gross_profit = round_money(total_revenue - total_fifo_cost)

        result_items = []
        for key, item in grouped.items():
            rev = round_money(item["revenue"])
            cost = round_money(item["fifo_cost"])
            profit = round_money(rev - cost)
            dt_val = item["latest_datetime"]
            if dt_val is not None:
                local_dt = timezone.localtime(dt_val) if timezone.is_aware(dt_val) else dt_val
                dt_str = local_dt.strftime("%Y-%m-%d %H:%M:%S")
            else:
                dt_str = ""
            result_items.append(
                {
                    "group_key": key,
                    "dn_code": item["dn_code"],
                    "goods_code": item["goods_code"],
                    "goods_desc": item["goods_desc"],
                    "customer": item["customer"],
                    "order_count": len(group_orders[key]),
                    "sku_count": len(group_skus[key]),
                    "shipped_qty": item["shipped_qty"],
                    "revenue": rev,
                    "fifo_cost": cost,
                    "gross_profit": profit,
                    "gross_margin_rate": self.calc_margin_rate(profit, rev),
                    "latest_datetime": dt_str,
                }
            )

        result_items.sort(key=lambda x: (x["latest_datetime"], x["revenue"]), reverse=True)

        return {
            "summary": {
                "order_count": len(order_set),
                "sku_count": len(sku_set),
                "total_shipped_qty": total_qty,
                "total_revenue": total_revenue,
                "total_fifo_cost": total_fifo_cost,
                "total_gross_profit": total_gross_profit,
                "gross_margin_rate": self.calc_margin_rate(total_gross_profit, total_revenue),
            },
            "items": result_items,
        }
