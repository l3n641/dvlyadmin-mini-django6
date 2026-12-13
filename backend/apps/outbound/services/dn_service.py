# -*- coding: utf-8 -*-

"""
@Remark: 发货管理（DN）核心业务服务类（单价核算、明细构建、出库 FIFO 成本分摊）
"""
from __future__ import annotations

import math

from django.db import transaction

from apps.base_service import BaseService, ServiceError
from apps.common_utils import round_money
from apps.goods.models import Goods
from apps.outbound.models import DnDetail, DnList
from apps.stock.services import StockCostFifoService


class DnService(BaseService):
    """发货单（DN）业务服务"""

    default_creater = "系统"

    @classmethod
    def get_goods_unit_price(cls, goods_obj: Goods) -> float:
        """获取商品默认销售单价（优先 goods_price，回退 goods_cost）"""
        price = float(goods_obj.goods_price or 0)
        if price > 0:
            return round_money(price)
        return round_money(goods_obj.goods_cost)

    @classmethod
    def resolve_detail_sale_price(cls, detail: DnDetail, goods_obj: Goods | None = None) -> float:
        """解析发货单明细销售单价（兼容历史未填 sale_price 的记录）"""
        if detail.sale_price is not None:
            return round_money(detail.sale_price)
        if detail.goods_qty and detail.goods_cost:
            return round_money(float(detail.goods_cost) / detail.goods_qty)
        if goods_obj is not None:
            return cls.get_goods_unit_price(goods_obj)
        g = Goods.objects.filter(goods_code=detail.goods_code, is_delete=False).first()
        return cls.get_goods_unit_price(g) if g else 0.0

    def parse_and_build_items(self, raw_items, dn_code: str, customer_name: str):
        """校验并合并发货单明细行（相同 goods_code 自动合并数量），支持自定义销售单价"""
        if not isinstance(raw_items, list) or len(raw_items) == 0:
            raise ServiceError("请至少添加一条商品明细")

        merged_rows_map = {}
        merged_image_map = {}
        ordered_codes = []
        for idx, item in enumerate(raw_items, start=1):
            if not isinstance(item, dict):
                raise ServiceError(f"第 {idx} 行商品数据格式不正确")
            code = str(item.get("goods_code") or "").strip()
            if not code:
                raise ServiceError(f"第 {idx} 行请选择商品编码")
            try:
                qty = int(item.get("goods_qty") or 0)
            except (TypeError, ValueError):
                raise ServiceError(f"商品 {code} 的数量必须为正整数")
            if qty <= 0:
                raise ServiceError(f"商品 {code} 的数量必须大于 0")

            raw_price = item.get("sale_price")
            parsed_price = None
            if raw_price is not None and str(raw_price).strip() != "":
                try:
                    parsed_price = float(raw_price)
                except (TypeError, ValueError):
                    raise ServiceError(f"商品 {code} 的销售单价格式不正确")
                if not math.isfinite(parsed_price) or parsed_price < 0:
                    raise ServiceError(f"商品 {code} 的销售单价不能小于 0")
                parsed_price = round_money(parsed_price)

            if code not in merged_rows_map:
                merged_rows_map[code] = []
                ordered_codes.append(code)
            merged_rows_map[code].append((qty, parsed_price))
            item_image = str(item.get("goods_image") or "").strip()
            if item_image and not merged_image_map.get(code):
                merged_image_map[code] = item_image

        goods_map = {
            g.goods_code: g
            for g in Goods.objects.filter(goods_code__in=ordered_codes, is_delete=False)
        }
        missing = [code for code in ordered_codes if code not in goods_map]
        if missing:
            raise ServiceError(f"商品编码不存在：{', '.join(missing)}")

        detail_objs = []
        total_weight = 0.0
        total_volume = 0.0
        total_cost = 0.0

        for code in ordered_codes:
            g = goods_map[code]
            default_price = self.get_goods_unit_price(g)
            rows = merged_rows_map[code]
            qty = sum(r_qty for r_qty, _ in rows)
            resolved_prices = [r_price if r_price is not None else default_price for _, r_price in rows]
            raw_line_amount = sum(r_qty * r_price for (r_qty, _), r_price in zip(rows, resolved_prices))
            if len(set(resolved_prices)) == 1:
                unit_price = resolved_prices[0]
            else:
                unit_price = round_money(raw_line_amount / qty) if qty > 0 else 0.0
            w = round((g.goods_weight or 0) * qty / 1000, 4)
            v = round((g.unit_volume or 0) * qty, 4)
            c = round_money(raw_line_amount)
            total_weight = round(total_weight + w, 4)
            total_volume = round(total_volume + v, 4)
            total_cost = round_money(total_cost + c)
            fallback_image = str(g.goods_image or "").strip()
            if not fallback_image and isinstance(g.goods_images, list) and g.goods_images:
                fallback_image = str(g.goods_images[0] or "").strip()
            goods_image = merged_image_map.get(code) or fallback_image
            detail_objs.append(
                DnDetail(
                    dn_code=dn_code,
                    dn_status=1,
                    customer=customer_name,
                    goods_code=code,
                    goods_desc=g.goods_desc or "",
                    goods_image=goods_image,
                    goods_qty=qty,
                    goods_weight=w,
                    goods_volume=v,
                    sale_price=unit_price,
                    goods_cost=c,
                    back_order_label=False,
                    **self.create_audit_fields(),
                )
            )

        return detail_objs, total_weight, total_volume, total_cost

    @transaction.atomic
    def apply_fifo_cost_on_dispatch(
        self,
        *,
        dn_obj: DnList,
        dn_details: list[DnDetail],
    ) -> dict:
        """
        装车发货时按 FIFO 扣减库存成本批次，计算每条明细及发货单主表的 FIFO 成本与毛利。
        """
        fifo_svc = self.use(StockCostFifoService)
        total_sale_amount = 0.0
        total_fifo_cost = 0.0

        for detail in dn_details:
            shipped_qty = int(detail.picked_qty or 0)
            sale_unit_price = self.resolve_detail_sale_price(detail)
            fifo_result = fifo_svc.allocate_for_outbound(
                dn_code=dn_obj.dn_code,
                dn_detail_id=str(detail.id),
                goods_code=detail.goods_code,
                shipped_qty=shipped_qty,
                sale_unit_price=sale_unit_price,
                goods_desc=detail.goods_desc or "",
                customer=dn_obj.customer or detail.customer or "",
            )
            detail.sale_price = sale_unit_price
            detail.goods_cost = fifo_result["sale_amount"]
            detail.fifo_cost = fifo_result["fifo_cost"]
            detail.gross_profit = fifo_result["gross_profit"]
            detail.save(
                update_fields=[
                    "sale_price",
                    "goods_cost",
                    "fifo_cost",
                    "gross_profit",
                    "update_datetime",
                ]
            )
            total_sale_amount = round_money(total_sale_amount + fifo_result["sale_amount"])
            total_fifo_cost = round_money(total_fifo_cost + fifo_result["fifo_cost"])

        total_gross_profit = round_money(total_sale_amount - total_fifo_cost)
        dn_obj.total_cost = total_sale_amount
        dn_obj.total_fifo_cost = total_fifo_cost
        dn_obj.total_gross_profit = total_gross_profit
        dn_obj.save(
            update_fields=[
                "total_cost",
                "total_fifo_cost",
                "total_gross_profit",
                "update_datetime",
            ]
        )
        return {
            "total_sale_amount": total_sale_amount,
            "total_fifo_cost": total_fifo_cost,
            "total_gross_profit": total_gross_profit,
        }
