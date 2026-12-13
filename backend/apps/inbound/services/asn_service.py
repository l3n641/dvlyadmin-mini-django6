# -*- coding: utf-8 -*-

"""
@Remark: 收货管理（ASN）核心业务服务类
"""
from __future__ import annotations

import math

from django.db import transaction
from django.utils import timezone

from apps.base_service import BaseService, ServiceError
from apps.common_utils import round_money
from apps.goods.models import Goods
from apps.inbound.models import AsnDetail, AsnList, AsnPutawayRecord
from apps.stock.services import StockService
from apps.warehouse.models import BinSet


class AsnService(BaseService):
    """到货通知书（ASN）业务服务"""

    default_creater = "系统"

    @staticmethod
    def generate_asn_code() -> str:
        """生成到货通知书单号：ASN{YYYYMMDD}{序号}"""
        order_day = timezone.now().strftime("%Y%m%d")
        prefix = f"ASN{order_day}"
        last_obj = (
            AsnList.objects.filter(asn_code__startswith=prefix)
            .order_by("-asn_code")
            .first()
        )
        if last_obj and last_obj.asn_code[len(prefix):].isdigit():
            seq = int(last_obj.asn_code[len(prefix):]) + 1
        else:
            seq = 1
        return f"{prefix}{seq}"

    @classmethod
    def resolve_detail_purchase_price(cls, detail: AsnDetail, fallback_goods_cost: float | None = None) -> float:
        """解析到货通知书明细的进货单价（兼容历史未填 purchase_price 的数据）"""
        if detail.purchase_price is not None:
            return round_money(detail.purchase_price)
        base_qty = (
            detail.goods_actual_qty
            if (detail.asn_status >= 4 and detail.goods_actual_qty)
            else detail.goods_qty
        )
        if base_qty and detail.goods_cost:
            return round_money(float(detail.goods_cost) / base_qty)
        if fallback_goods_cost is not None:
            return round_money(fallback_goods_cost)
        goods_row = (
            Goods.objects.filter(goods_code=detail.goods_code, is_delete=False)
            .values("goods_cost")
            .first()
        )
        if goods_row and goods_row.get("goods_cost") is not None:
            return round_money(goods_row["goods_cost"])
        return 0.0

    def parse_and_build_items(self, raw_items, asn_code: str, supplier_name: str):
        """校验并合并明细行（相同 goods_code 自动合并数量），计算重量/体积/成本"""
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

            raw_price = item.get("purchase_price")
            parsed_price = None
            if raw_price is not None and str(raw_price).strip() != "":
                try:
                    parsed_price = float(raw_price)
                except (TypeError, ValueError):
                    raise ServiceError(f"商品 {code} 的进货价格格式不正确")
                if not math.isfinite(parsed_price) or parsed_price < 0:
                    raise ServiceError(f"商品 {code} 的进货价格不能小于 0")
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
            default_price = round_money(g.goods_cost)
            rows = merged_rows_map[code]
            qty = sum(r_qty for r_qty, _ in rows)
            resolved_prices = [r_price if r_price is not None else default_price for _, r_price in rows]
            raw_line_cost = sum(r_qty * r_price for (r_qty, _), r_price in zip(rows, resolved_prices))
            if len(set(resolved_prices)) == 1:
                unit_price = resolved_prices[0]
            else:
                unit_price = round_money(raw_line_cost / qty) if qty > 0 else 0.0
            w = round((g.goods_weight or 0) * qty / 1000, 4)
            v = round((g.unit_volume or 0) * qty, 4)
            c = round_money(raw_line_cost)
            total_weight = round(total_weight + w, 4)
            total_volume = round(total_volume + v, 4)
            total_cost = round_money(total_cost + c)
            fallback_image = str(g.goods_image or "").strip()
            if not fallback_image and isinstance(g.goods_images, list) and g.goods_images:
                fallback_image = str(g.goods_images[0] or "").strip()
            goods_image = merged_image_map.get(code) or fallback_image
            detail_objs.append(
                AsnDetail(
                    asn_code=asn_code,
                    asn_status=1,
                    supplier=supplier_name,
                    goods_code=code,
                    goods_desc=g.goods_desc or "",
                    goods_image=goods_image,
                    goods_qty=qty,
                    goods_weight=w,
                    goods_volume=v,
                    purchase_price=unit_price,
                    goods_cost=c,
                    **self.create_audit_fields(),
                )
            )

        return detail_objs, total_weight, total_volume, total_cost

    @transaction.atomic
    def putaway_detail(
        self,
        *,
        detail: AsnDetail,
        bin_obj: BinSet,
        qty: int,
    ) -> AsnDetail:
        """执行已分拣商品上架移入库位，并同步写入库存库位与成本批次层"""
        remaining = int(detail.goods_actual_qty or 0) - int(detail.sorted_qty or 0) - int(qty)
        if remaining < 0:
            raise ServiceError("上架数量不能超过待上架数量")

        unit_cost = self.resolve_detail_purchase_price(detail)

        detail.sorted_qty = int(detail.sorted_qty or 0) + int(qty)
        prop_lower = (bin_obj.bin_property or "").lower()
        if "damage" in prop_lower or "破损" in prop_lower or "残次" in prop_lower:
            detail.goods_damage_qty = int(detail.goods_damage_qty or 0) + int(qty)
        if remaining == 0:
            detail.asn_status = 5
        detail.save()

        AsnPutawayRecord.objects.create(
            asn_code=detail.asn_code,
            asn_detail_id=str(detail.id),
            goods_code=detail.goods_code,
            goods_desc=detail.goods_desc,
            goods_image=detail.goods_image,
            bin_name=bin_obj.bin_name,
            bin_size=bin_obj.bin_size,
            bin_property=bin_obj.bin_property,
            qty=int(qty),
            **self.create_audit_fields(),
        )

        if bin_obj.empty_label:
            bin_obj.empty_label = False
            bin_obj.save(update_fields=["empty_label", "update_datetime"])

        self.use(StockService).record_putaway(
            asn_code=detail.asn_code,
            goods_code=detail.goods_code,
            goods_desc=detail.goods_desc,
            bin_obj=bin_obj,
            qty=int(qty),
            asn_detail_id=str(detail.id),
            unit_cost=unit_cost,
            supplier=detail.supplier or "",
        )

        if remaining == 0:
            has_other_sorting = AsnDetail.objects.filter(
                asn_code=detail.asn_code,
                asn_status=4,
                is_delete=False,
            ).exists()
            if not has_other_sorting:
                AsnList.objects.filter(asn_code=detail.asn_code, is_delete=False).update(asn_status=5)

        return detail
