# -*- coding: utf-8 -*-

"""
@Remark: 库存成本批次与 FIFO（先进先出）核算服务类
"""
from __future__ import annotations

from collections import defaultdict

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.base_service import BaseService
from apps.common_utils import round_money
from apps.goods.models import Goods
from apps.inbound.models import AsnDetail
from apps.stock.models import StockBin, StockCostAllocation, StockCostLayer


class StockCostFifoService(BaseService):
    """库存成本批次与先进先出（FIFO）出库成本分摊服务"""

    @staticmethod
    def is_damage_bin(bin_property: str) -> bool:
        prop = (bin_property or "").strip().lower()
        return any(k in prop for k in ("damage", "破损", "残次"))

    @classmethod
    def resolve_default_unit_cost(cls, goods_code: str, fallback: float | None = None) -> float:
        """解析商品默认单位进货成本：优先传参 -> 最近一次有效 ASN 进货价 -> Goods.goods_cost"""
        if fallback is not None:
            return round_money(max(float(fallback), 0.0))

        latest_asn = (
            AsnDetail.objects.filter(goods_code=goods_code, is_delete=False, purchase_price__isnull=False)
            .order_by("-create_datetime", "-id")
            .values("purchase_price")
            .first()
        )
        if latest_asn and latest_asn.get("purchase_price") is not None:
            return round_money(max(float(latest_asn["purchase_price"]), 0.0))

        goods_row = (
            Goods.objects.filter(goods_code=goods_code, is_delete=False)
            .values("goods_cost")
            .first()
        )
        if goods_row and goods_row.get("goods_cost") is not None:
            return round_money(max(float(goods_row["goods_cost"]), 0.0))
        return 0.0

    @transaction.atomic
    def record_inbound_layer(
        self,
        *,
        goods_code: str,
        qty: int,
        unit_cost: float | None = None,
        source_type: str = StockCostLayer.SOURCE_TYPE_ASN,
        source_code: str = "",
        source_detail_id: str = "",
        goods_desc: str = "",
        supplier: str = "",
        in_datetime=None,
        remark: str = "",
    ) -> StockCostLayer | None:
        """
        记录或累加库存成本批次（用于采购上架入库 / 盘盈 / 退货等）。
        同一 source_detail_id 分批上架时自动累加到同一批次层。
        """
        add_qty = int(qty or 0)
        if not goods_code or add_qty <= 0:
            return None

        resolved_cost = self.resolve_default_unit_cost(goods_code, fallback=unit_cost)

        if not goods_desc or not supplier:
            goods_obj = Goods.objects.filter(goods_code=goods_code, is_delete=False).first()
            if goods_obj:
                if not goods_desc:
                    goods_desc = goods_obj.goods_desc or ""
                if not supplier:
                    supplier = goods_obj.goods_supplier or ""

        existing = None
        if source_detail_id:
            existing = (
                StockCostLayer.objects.select_for_update()
                .filter(
                    source_type=source_type,
                    source_detail_id=str(source_detail_id),
                    goods_code=goods_code,
                    is_delete=False,
                )
                .first()
            )

        if existing:
            existing.in_qty = int(existing.in_qty or 0) + add_qty
            existing.remaining_qty = int(existing.remaining_qty or 0) + add_qty
            if unit_cost is not None:
                existing.unit_cost = resolved_cost
            if goods_desc and not existing.goods_desc:
                existing.goods_desc = goods_desc
            if supplier and not existing.supplier:
                existing.supplier = supplier
            if self.modifier:
                existing.modifier = self.modifier
            existing.save()
            return existing

        return StockCostLayer.objects.create(
            goods_code=goods_code,
            goods_desc=goods_desc or "",
            source_type=source_type,
            source_code=source_code or "",
            source_detail_id=str(source_detail_id or ""),
            supplier=supplier or "",
            unit_cost=resolved_cost,
            in_qty=add_qty,
            remaining_qty=add_qty,
            in_datetime=in_datetime or timezone.now(),
            remark=remark or "",
            **self.create_audit_fields(),
        )

    @transaction.atomic
    def allocate_for_outbound(
        self,
        *,
        dn_code: str,
        dn_detail_id: str,
        goods_code: str,
        shipped_qty: int,
        sale_unit_price: float,
        goods_desc: str = "",
        customer: str = "",
    ) -> dict:
        """
        按先进先出（FIFO: in_datetime ASC, id ASC）扣减库存成本批次，并生成出库成本分摊明细。
        幂等保护：同一 dn_detail_id 已有分摊记录时直接汇总返回，不重复扣减。
        """
        qty_to_allocate = int(shipped_qty or 0)
        unit_sale = round_money(max(float(sale_unit_price or 0.0), 0.0))

        if qty_to_allocate <= 0:
            return {
                "fifo_cost": 0.0,
                "sale_amount": 0.0,
                "gross_profit": 0.0,
                "allocations": [],
            }

        existing_allocs = list(
            StockCostAllocation.objects.filter(
                dn_detail_id=str(dn_detail_id),
                is_delete=False,
            )
        )
        if existing_allocs:
            total_fifo = round_money(sum(float(a.total_cost or 0) for a in existing_allocs))
            total_sale = round_money(sum(float(a.sale_amount or 0) for a in existing_allocs))
            return {
                "fifo_cost": total_fifo,
                "sale_amount": total_sale,
                "gross_profit": round_money(total_sale - total_fifo),
                "allocations": existing_allocs,
            }

        now = timezone.now()
        layers = list(
            StockCostLayer.objects.select_for_update()
            .filter(goods_code=goods_code, is_delete=False, remaining_qty__gt=0)
            .order_by("in_datetime", "id")
        )

        available_total = sum(int(layer.remaining_qty or 0) for layer in layers)
        if available_total < qty_to_allocate:
            shortfall = qty_to_allocate - available_total
            fallback_cost = self.resolve_default_unit_cost(goods_code)
            goods_obj = Goods.objects.filter(goods_code=goods_code, is_delete=False).first()
            opening_layer = StockCostLayer.objects.create(
                goods_code=goods_code,
                goods_desc=goods_desc or (goods_obj.goods_desc if goods_obj else ""),
                source_type=StockCostLayer.SOURCE_TYPE_OPENING,
                source_code=f"OPENING-{now.strftime('%Y%m%d')}",
                source_detail_id="",
                supplier=goods_obj.goods_supplier if goods_obj else "",
                unit_cost=fallback_cost,
                in_qty=shortfall,
                remaining_qty=shortfall,
                in_datetime=now,
                creater=self.creater or "system",
                remark="出库时批次余量不足自动补建期初成本批次",
                creator=self.user,
            )
            layers.append(opening_layer)

        remaining_need = qty_to_allocate
        created_allocations: list[StockCostAllocation] = []
        total_fifo_cost = 0.0
        total_sale_amount = 0.0

        for layer in layers:
            if remaining_need <= 0:
                break
            layer_rem = int(layer.remaining_qty or 0)
            if layer_rem <= 0:
                continue
            take_qty = min(remaining_need, layer_rem)
            layer.remaining_qty = layer_rem - take_qty
            if self.modifier:
                layer.modifier = self.modifier
            layer.save(update_fields=["remaining_qty", "modifier", "update_datetime"])

            layer_unit_cost = round_money(layer.unit_cost)
            alloc_cost = round_money(take_qty * layer_unit_cost)
            alloc_sale = round_money(take_qty * unit_sale)
            alloc_profit = round_money(alloc_sale - alloc_cost)

            alloc = StockCostAllocation.objects.create(
                dn_code=dn_code,
                dn_detail_id=str(dn_detail_id),
                goods_code=goods_code,
                goods_desc=goods_desc or layer.goods_desc or "",
                customer=customer or "",
                cost_layer=layer,
                source_type=layer.source_type,
                source_code=layer.source_code,
                allocated_qty=take_qty,
                unit_cost=layer_unit_cost,
                total_cost=alloc_cost,
                sale_unit_price=unit_sale,
                sale_amount=alloc_sale,
                gross_profit=alloc_profit,
                allocated_datetime=now,
                **self.create_audit_fields(),
            )
            created_allocations.append(alloc)
            total_fifo_cost = round_money(total_fifo_cost + alloc_cost)
            total_sale_amount = round_money(total_sale_amount + alloc_sale)
            remaining_need -= take_qty

        return {
            "fifo_cost": total_fifo_cost,
            "sale_amount": total_sale_amount,
            "gross_profit": round_money(total_sale_amount - total_fifo_cost),
            "allocations": created_allocations,
        }

    @transaction.atomic
    def init_opening_layers(self) -> dict:
        """
        幂等初始化期初成本批次：
        对比各 SKU 在库良品库存（StockBin.goods_qty + StockBin.picked_qty，不含破损库位）
        与 StockCostLayer.remaining_qty 汇总差额，对未覆盖部分补建 OPENING 期初批次。
        """
        physical_qty_map: dict[str, int] = defaultdict(int)
        desc_map: dict[str, str] = {}
        for sb in StockBin.objects.filter(is_delete=False):
            if self.is_damage_bin(sb.bin_property):
                continue
            qty = max(0, int(sb.goods_qty or 0)) + max(0, int(sb.picked_qty or 0))
            if qty > 0:
                physical_qty_map[sb.goods_code] += qty
                if sb.goods_desc and sb.goods_code not in desc_map:
                    desc_map[sb.goods_code] = sb.goods_desc

        if not physical_qty_map:
            return {"created_layers": 0, "total_qty": 0, "skipped_goods": 0}

        layer_rem_map = {
            row["goods_code"]: int(row["total_rem"] or 0)
            for row in (
                StockCostLayer.objects.filter(
                    goods_code__in=physical_qty_map.keys(),
                    is_delete=False,
                    remaining_qty__gt=0,
                )
                .values("goods_code")
                .annotate(total_rem=Sum("remaining_qty"))
            )
        }

        goods_map = {
            g.goods_code: g
            for g in Goods.objects.filter(goods_code__in=physical_qty_map.keys(), is_delete=False)
        }

        now = timezone.now()
        batch_code = f"OPENING-{now.strftime('%Y%m%d%H%M%S')}"
        created_layers = 0
        total_qty = 0
        skipped_goods = 0

        for code, phys_qty in sorted(physical_qty_map.items()):
            existing_rem = layer_rem_map.get(code, 0)
            diff = phys_qty - existing_rem
            if diff <= 0:
                skipped_goods += 1
                continue
            g_obj = goods_map.get(code)
            unit_cost = self.resolve_default_unit_cost(code)
            StockCostLayer.objects.create(
                goods_code=code,
                goods_desc=desc_map.get(code) or (g_obj.goods_desc if g_obj else ""),
                source_type=StockCostLayer.SOURCE_TYPE_OPENING,
                source_code=batch_code,
                source_detail_id="",
                supplier=g_obj.goods_supplier if g_obj else "",
                unit_cost=unit_cost,
                in_qty=diff,
                remaining_qty=diff,
                in_datetime=now,
                creater=self.creater or "system",
                remark="根据现有在库良品库存初始化期初批次",
                creator=self.user,
            )
            created_layers += 1
            total_qty += diff

        return {
            "created_layers": created_layers,
            "total_qty": total_qty,
            "skipped_goods": skipped_goods,
        }

    def get_summary(self, queryset=None) -> dict:
        """统计库存成本批次汇总指标（活跃批次数、总剩余库存数、结存库存总价值）"""
        qs = queryset if queryset is not None else StockCostLayer.objects.filter(is_delete=False)
        total_batch_count = qs.count()
        active_qs = qs.filter(remaining_qty__gt=0)
        active_batch_count = active_qs.count()
        agg = qs.aggregate(
            total_in_qty=Sum("in_qty"),
            total_remaining_qty=Sum("remaining_qty"),
        )
        total_remaining_value = 0.0
        for row in active_qs.values("remaining_qty", "unit_cost"):
            total_remaining_value += float(row["remaining_qty"] or 0) * float(row["unit_cost"] or 0)
        return {
            "total_batch_count": total_batch_count,
            "active_batch_count": active_batch_count,
            "total_in_qty": int(agg["total_in_qty"] or 0),
            "total_remaining_qty": int(agg["total_remaining_qty"] or 0),
            "total_remaining_value": round_money(total_remaining_value),
        }
