# -*- coding: utf-8 -*-

"""
@Remark: 库存管理核心业务服务类（库位库存、总库存同步、移库、盘点、期初回填）
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Iterable

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.base_service import BaseService, ServiceError
from apps.common_utils import get_local_today
from apps.goods.models import Goods
from apps.inbound.models import AsnDetail, AsnList, AsnPutawayRecord
from apps.stock.models import (
    CyclecountModeDay,
    ManualCyclecountMode,
    QtyRecorder,
    StockBin,
    StockCostLayer,
    StockList,
)
from apps.stock.services.cost_fifo_service import StockCostFifoService
from apps.warehouse.models import BinSet


class StockService(BaseService):
    """库存管理核心服务（同步库存、收货上架入库、库位移库、动态/单项盘点、期初回填）"""

    @staticmethod
    def get_bin_property_bucket(bin_property: str) -> str:
        """将库位属性映射为库存分类字段名。"""
        prop = (bin_property or "").strip().lower()
        if any(k in prop for k in ("damage", "破损", "残次")):
            return "damage_stock"
        if any(k in prop for k in ("inspection", "inspect", "质检")):
            return "inspect_stock"
        if any(k in prop for k in ("holding", "hold", "锁货")):
            return "hold_stock"
        return "can_order_stock"

    @staticmethod
    def _resolve_goods_meta(goods_code: str, goods_desc: str = "", supplier: str = "") -> tuple[str, str]:
        desc = goods_desc or ""
        sup = supplier or ""
        if not desc or not sup:
            goods_obj = Goods.objects.filter(goods_code=goods_code, is_delete=False).first()
            if goods_obj:
                if not desc:
                    desc = goods_obj.goods_desc or ""
                if not sup:
                    sup = getattr(goods_obj, "goods_supplier", "") or ""
        return desc, sup

    @staticmethod
    def refresh_bin_empty_label(bin_name: str) -> None:
        """根据 StockBin 实际库存刷新 BinSet.empty_label。"""
        if not bin_name:
            return
        has_stock = StockBin.objects.filter(
            bin_name=bin_name,
            is_delete=False,
            goods_qty__gt=0,
        ).exists()
        BinSet.objects.filter(bin_name=bin_name, is_delete=False).update(
            empty_label=not has_stock,
            update_datetime=timezone.now(),
        )

    def upsert_daily_cyclecount(
        self,
        *,
        bin_name: str,
        goods_code: str,
        goods_qty: int,
    ) -> CyclecountModeDay | None:
        """同步当日待盘点动态盘点记录。"""
        today = get_local_today()
        pending_qs = CyclecountModeDay.objects.filter(
            bin_name=bin_name,
            goods_code=goods_code,
            count_date=today,
            cyclecount_status=0,
        )
        if goods_qty <= 0:
            pending_qs.delete()
            return None

        existing = pending_qs.first()
        if existing:
            existing.goods_qty = goods_qty
            existing.difference = existing.physical_inventory - goods_qty
            if self.creater and not existing.creater:
                existing.creater = self.creater
            if self.modifier:
                existing.modifier = self.modifier
            existing.save(update_fields=["goods_qty", "difference", "creater", "modifier", "update_datetime"])
            return existing

        return CyclecountModeDay.objects.create(
            cyclecount_status=0,
            bin_name=bin_name,
            goods_code=goods_code,
            goods_qty=goods_qty,
            physical_inventory=0,
            difference=0,
            t_code=f"CC{datetime.now().strftime('%Y%m%d')}",
            count_date=today,
            **self.create_audit_fields(),
        )

    def sync_goods_stock(
        self,
        goods_code: str,
        goods_desc: str = "",
        supplier: str = "",
    ) -> StockList | None:
        """按商品编码聚合库位库存与在途 ASN/DN 明细，刷新 StockList。"""
        if not goods_code:
            return None

        bins = StockBin.objects.filter(
            goods_code=goods_code,
            is_delete=False,
        )
        on_hand_stock = 0
        pick_stock = 0
        picked_stock = 0
        buckets = {
            "can_order_stock": 0,
            "inspect_stock": 0,
            "hold_stock": 0,
            "damage_stock": 0,
        }
        first_bin_desc = ""
        for b in bins:
            qty = int(b.goods_qty or 0)
            pick_stock += max(0, int(b.pick_qty or 0))
            picked_stock += max(0, int(b.picked_qty or 0))
            if qty > 0:
                on_hand_stock += qty
                bucket = self.get_bin_property_bucket(b.bin_property)
                buckets[bucket] += qty
            if not first_bin_desc and b.goods_desc:
                first_bin_desc = b.goods_desc

        active_asn_status_map = dict(
            AsnList.objects.filter(is_delete=False).values_list("asn_code", "asn_status")
        )
        asn_details = AsnDetail.objects.filter(
            goods_code=goods_code,
            is_delete=False,
            asn_code__in=active_asn_status_map.keys(),
        )

        asn_stock = 0
        pre_load_stock = 0
        pre_sort_stock = 0
        sorted_stock = 0
        asn_supplier = ""
        asn_desc = ""

        for d in asn_details:
            status = active_asn_status_map.get(d.asn_code, d.asn_status)
            if not asn_supplier and d.supplier:
                asn_supplier = d.supplier
            if not asn_desc and d.goods_desc:
                asn_desc = d.goods_desc
            if status == 1:
                asn_stock += int(d.goods_qty or 0)
            elif status == 2:
                pre_load_stock += int(d.goods_qty or 0)
            elif status == 3:
                pre_sort_stock += int(d.goods_qty or 0)
            elif status == 4:
                remaining = max(0, int(d.goods_actual_qty or 0) - int(d.sorted_qty or 0))
                sorted_stock += remaining

        dn_stock = 0
        ordered_stock = 0
        back_order_stock = 0
        dn_desc = ""
        try:
            from apps.outbound.models import DnDetail, DnList

            active_dn_status_map = dict(
                DnList.objects.filter(is_delete=False).values_list("dn_code", "dn_status")
            )
            dn_details = DnDetail.objects.filter(
                goods_code=goods_code,
                is_delete=False,
                dn_code__in=active_dn_status_map.keys(),
            )
            for d in dn_details:
                status = active_dn_status_map.get(d.dn_code, d.dn_status)
                if not dn_desc and d.goods_desc:
                    dn_desc = d.goods_desc
                d_qty = max(0, int(d.goods_qty or 0))
                if status == 1:
                    dn_stock += d_qty
                elif status == 2:
                    ordered_stock += d_qty
                    if d.back_order_label:
                        back_order_stock += d_qty
        except Exception:
            existing_tmp = StockList.objects.filter(goods_code=goods_code).first()
            if existing_tmp:
                dn_stock = existing_tmp.dn_stock
                ordered_stock = existing_tmp.ordered_stock
                back_order_stock = existing_tmp.back_order_stock

        existing = StockList.objects.filter(goods_code=goods_code).first()
        resolved_desc, resolved_sup = self._resolve_goods_meta(
            goods_code,
            goods_desc or first_bin_desc or asn_desc or dn_desc or (existing.goods_desc if existing else ""),
            supplier or asn_supplier or (existing.supplier if existing else ""),
        )

        can_order_stock = max(0, buckets["can_order_stock"] - pick_stock - ordered_stock)
        total_qty = on_hand_stock + picked_stock + asn_stock + pre_load_stock + pre_sort_stock + sorted_stock

        if (
            not existing
            and total_qty == 0
            and on_hand_stock == 0
            and dn_stock == 0
            and ordered_stock == 0
            and back_order_stock == 0
        ):
            return None

        defaults = {
            "goods_desc": resolved_desc,
            "goods_qty": total_qty,
            "on_hand_stock": on_hand_stock,
            "can_order_stock": can_order_stock,
            "ordered_stock": ordered_stock,
            "inspect_stock": buckets["inspect_stock"],
            "hold_stock": buckets["hold_stock"],
            "damage_stock": buckets["damage_stock"],
            "asn_stock": asn_stock,
            "dn_stock": dn_stock,
            "pre_load_stock": pre_load_stock,
            "pre_sort_stock": pre_sort_stock,
            "sorted_stock": sorted_stock,
            "pick_stock": pick_stock,
            "picked_stock": picked_stock,
            "back_order_stock": back_order_stock,
            "supplier": resolved_sup,
        }
        if existing:
            for field, value in defaults.items():
                setattr(existing, field, value)
            if self.creater and not existing.creater:
                existing.creater = self.creater
            if self.modifier:
                existing.modifier = self.modifier
            existing.save()
            return existing

        return StockList.objects.create(
            goods_code=goods_code,
            **self.create_audit_fields(),
            **defaults,
        )

    def sync_multiple_goods_stock(self, goods_codes: Iterable[str]) -> None:
        for code in sorted({c for c in goods_codes if c}):
            self.sync_goods_stock(code)

    @transaction.atomic
    def record_putaway(
        self,
        *,
        asn_code: str,
        goods_code: str,
        goods_desc: str,
        bin_obj: BinSet,
        qty: int,
        t_code: str = "",
        asn_detail_id: str = "",
        unit_cost: float | None = None,
        supplier: str = "",
    ) -> StockBin:
        """收货上架时同步写入 StockBin、成本批次层(非破损库位)、流水、动态盘点及 StockList。"""
        stock_bin = StockBin.objects.filter(
            bin_name=bin_obj.bin_name,
            goods_code=goods_code,
            is_delete=False,
        ).first()

        if stock_bin:
            stock_bin.goods_qty = int(stock_bin.goods_qty or 0) + int(qty)
            if goods_desc:
                stock_bin.goods_desc = goods_desc
            stock_bin.bin_size = bin_obj.bin_size
            stock_bin.bin_property = bin_obj.bin_property
            if asn_code:
                stock_bin.asn_code = asn_code
            if t_code:
                stock_bin.t_code = t_code
            if self.modifier:
                stock_bin.modifier = self.modifier
            stock_bin.save()
        else:
            stock_bin = StockBin.objects.create(
                bin_name=bin_obj.bin_name,
                goods_code=goods_code,
                goods_desc=goods_desc or "",
                goods_qty=int(qty),
                bin_size=bin_obj.bin_size,
                bin_property=bin_obj.bin_property,
                asn_code=asn_code or "",
                t_code=t_code or "",
                **self.create_audit_fields(),
            )

        QtyRecorder.objects.create(
            bin_name=bin_obj.bin_name,
            goods_code=goods_code,
            goods_desc=goods_desc or "",
            goods_qty=int(qty),
            store_code=asn_code or "",
            mode_code="PUTAWAY",
            **self.create_audit_fields(),
        )

        if self.get_bin_property_bucket(bin_obj.bin_property) != "damage_stock":
            self.use(StockCostFifoService).record_inbound_layer(
                goods_code=goods_code,
                qty=int(qty),
                unit_cost=unit_cost,
                source_type=StockCostLayer.SOURCE_TYPE_ASN,
                source_code=asn_code or "",
                source_detail_id=str(asn_detail_id or ""),
                goods_desc=goods_desc or "",
                supplier=supplier or "",
            )

        self.refresh_bin_empty_label(bin_obj.bin_name)
        self.upsert_daily_cyclecount(
            bin_name=bin_obj.bin_name,
            goods_code=goods_code,
            goods_qty=stock_bin.goods_qty,
        )
        self.sync_goods_stock(goods_code, goods_desc=goods_desc, supplier=supplier)
        return stock_bin

    @transaction.atomic
    def move_bin(
        self,
        *,
        stock_bin_id: str,
        target_bin_name: str,
        move_qty: int,
    ) -> dict:
        """库位间移库（参考 GreaterWMS stockbinlist movetobin）。"""
        src_bin = StockBin.objects.select_for_update().filter(id=stock_bin_id, is_delete=False).first()
        if not src_bin:
            raise ServiceError("源库位库存记录不存在")

        target_bin = BinSet.objects.filter(bin_name=target_bin_name, is_delete=False).first()
        if not target_bin:
            raise ServiceError("目标库位不存在")

        if target_bin.bin_name == src_bin.bin_name:
            raise ServiceError("目标库位不能与源库位相同")

        if move_qty <= 0:
            raise ServiceError("移库数量必须大于0")

        available_qty = int(src_bin.goods_qty or 0) - int(src_bin.pick_qty or 0)
        if move_qty > available_qty:
            raise ServiceError(f"移库数量超出可用数量（当前可用 {available_qty}）")

        src_bin_name = src_bin.bin_name
        goods_code = src_bin.goods_code
        goods_desc = src_bin.goods_desc

        src_bin.goods_qty = int(src_bin.goods_qty or 0) - move_qty
        if src_bin.goods_qty <= 0 and int(src_bin.pick_qty or 0) == 0 and int(src_bin.picked_qty or 0) == 0:
            src_bin.goods_qty = 0
            src_bin.is_delete = True
        if self.modifier:
            src_bin.modifier = self.modifier
        src_bin.save()

        dst_bin = StockBin.objects.select_for_update().filter(
            bin_name=target_bin.bin_name,
            goods_code=goods_code,
            is_delete=False,
        ).first()
        if dst_bin:
            dst_bin.goods_qty = int(dst_bin.goods_qty or 0) + move_qty
            dst_bin.bin_size = target_bin.bin_size
            dst_bin.bin_property = target_bin.bin_property
            if src_bin.asn_code and not dst_bin.asn_code:
                dst_bin.asn_code = src_bin.asn_code
            if self.modifier:
                dst_bin.modifier = self.modifier
            dst_bin.save()
        else:
            dst_bin = StockBin.objects.create(
                bin_name=target_bin.bin_name,
                goods_code=goods_code,
                goods_desc=goods_desc,
                goods_qty=move_qty,
                bin_size=target_bin.bin_size,
                bin_property=target_bin.bin_property,
                asn_code=src_bin.asn_code,
                t_code=src_bin.t_code,
                creater=self.creater or src_bin.creater,
                creator=self.user,
            )

        QtyRecorder.objects.create(
            bin_name=src_bin_name,
            goods_code=goods_code,
            goods_desc=goods_desc,
            goods_qty=-move_qty,
            store_code=f"{src_bin_name}->{target_bin.bin_name}",
            mode_code="MOVE_OUT",
            **self.create_audit_fields(),
        )
        QtyRecorder.objects.create(
            bin_name=target_bin.bin_name,
            goods_code=goods_code,
            goods_desc=goods_desc,
            goods_qty=move_qty,
            store_code=f"{src_bin_name}->{target_bin.bin_name}",
            mode_code="MOVE_IN",
            **self.create_audit_fields(),
        )

        self.refresh_bin_empty_label(src_bin_name)
        self.refresh_bin_empty_label(target_bin.bin_name)

        self.upsert_daily_cyclecount(
            bin_name=src_bin_name,
            goods_code=goods_code,
            goods_qty=0 if src_bin.is_delete else src_bin.goods_qty,
        )
        self.upsert_daily_cyclecount(
            bin_name=target_bin.bin_name,
            goods_code=goods_code,
            goods_qty=dst_bin.goods_qty,
        )
        self.sync_goods_stock(goods_code, goods_desc=goods_desc)

        return {
            "source_bin": src_bin_name,
            "target_bin": target_bin.bin_name,
            "goods_code": goods_code,
            "move_qty": move_qty,
        }

    @transaction.atomic
    def generate_daily_cyclecount(self) -> list[CyclecountModeDay]:
        """生成或刷新当日动态盘点明细（从有货库位聚合）。"""
        today = get_local_today()
        active_bins = StockBin.objects.filter(is_delete=False, goods_qty__gt=0).order_by("bin_name", "goods_code")
        if not active_bins.exists():
            raise ServiceError("当前没有在库库存，无法生成动态盘点表")

        pending_pairs = set(
            CyclecountModeDay.objects.filter(
                count_date=today,
                cyclecount_status=0,
            ).values_list("bin_name", "goods_code")
        )

        created_or_updated: list[CyclecountModeDay] = []
        for sb in active_bins:
            if (sb.bin_name, sb.goods_code) in pending_pairs:
                obj = self.upsert_daily_cyclecount(
                    bin_name=sb.bin_name,
                    goods_code=sb.goods_code,
                    goods_qty=sb.goods_qty,
                )
            else:
                obj = CyclecountModeDay.objects.create(
                    cyclecount_status=0,
                    bin_name=sb.bin_name,
                    goods_code=sb.goods_code,
                    goods_qty=sb.goods_qty,
                    physical_inventory=0,
                    difference=0,
                    t_code=f"CC{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    count_date=today,
                    **self.create_audit_fields(),
                )
            if obj:
                created_or_updated.append(obj)
        return created_or_updated

    @transaction.atomic
    def confirm_daily_cyclecount(self, items: list[dict]) -> list[CyclecountModeDay]:
        """确认动态盘点结果并归档至盘点记录。"""
        if not items:
            raise ServiceError("请提交需要确认的盘点数据")

        today = get_local_today()
        item_map = {str(item["id"]): int(item.get("physical_inventory", 0) or 0) for item in items if item.get("id")}
        if not item_map:
            raise ServiceError("盘点明细参数无效")

        rows = list(
            CyclecountModeDay.objects.select_for_update().filter(
                id__in=item_map.keys(),
                cyclecount_status=0,
            )
        )
        if not rows:
            raise ServiceError("未找到待确认的动态盘点记录")

        confirmed: list[CyclecountModeDay] = []
        for row in rows:
            phys = item_map[str(row.id)]
            if phys < 0:
                raise ServiceError(f"库位 {row.bin_name} 商品 {row.goods_code} 的实盘数量不能为负数")
            row.physical_inventory = phys
            row.difference = phys - int(row.goods_qty or 0)
            row.cyclecount_status = 1
            row.count_date = today
            if self.creater:
                row.creater = self.creater
            if self.modifier:
                row.modifier = self.modifier
            row.save()
            confirmed.append(row)
        return confirmed

    @transaction.atomic
    def generate_manual_cyclecount(self, goods_code: str) -> list[ManualCyclecountMode]:
        """按商品编码生成单项盘点任务（参考 GreaterWMS manualcyclecount）。"""
        code = (goods_code or "").strip()
        if not code:
            raise ServiceError("请选择商品编码")

        bins = list(
            StockBin.objects.filter(
                goods_code=code,
                is_delete=False,
                goods_qty__gt=0,
            ).order_by("bin_name")
        )
        if not bins:
            raise ServiceError(f"商品 {code} 当前无有货库位，无法生成单项盘点")

        today = get_local_today()
        batch_code = f"HC{datetime.now().strftime('%Y%m%d%H%M%S')}"
        ManualCyclecountMode.objects.filter(cyclecount_status=0).delete()

        created: list[ManualCyclecountMode] = []
        for b in bins:
            created.append(
                ManualCyclecountMode.objects.create(
                    cyclecount_status=0,
                    bin_name=b.bin_name,
                    goods_code=b.goods_code,
                    goods_qty=int(b.goods_qty or 0),
                    physical_inventory=0,
                    difference=0,
                    t_code=batch_code,
                    count_date=today,
                    **self.create_audit_fields(),
                )
            )
        return created

    @transaction.atomic
    def confirm_manual_cyclecount(self, items: list[dict]) -> list[ManualCyclecountMode]:
        """确认单项盘点结果并归档至单项盘点记录。"""
        if not items:
            raise ServiceError("请提交需要确认的单项盘点数据")

        today = get_local_today()
        item_map = {str(item["id"]): int(item.get("physical_inventory", 0) or 0) for item in items if item.get("id")}
        if not item_map:
            raise ServiceError("单项盘点明细参数无效")

        rows = list(
            ManualCyclecountMode.objects.select_for_update().filter(
                id__in=item_map.keys(),
                cyclecount_status=0,
            )
        )
        if not rows:
            raise ServiceError("未找到待确认的单项盘点记录")

        confirmed: list[ManualCyclecountMode] = []
        for row in rows:
            phys = item_map[str(row.id)]
            if phys < 0:
                raise ServiceError(f"库位 {row.bin_name} 商品 {row.goods_code} 的实盘数量不能为负数")
            row.physical_inventory = phys
            row.difference = phys - int(row.goods_qty or 0)
            row.cyclecount_status = 1
            row.count_date = today
            if self.creater:
                row.creater = self.creater
            if self.modifier:
                row.modifier = self.modifier
            row.save()
            confirmed.append(row)
        return confirmed

    @transaction.atomic
    def backfill_from_inbound(self) -> dict:
        """幂等回填已有收货上架与 ASN 数据到 StockBin / StockList / StockCostLayer。"""
        created_bins = 0
        if not StockBin.objects.filter(is_delete=False).exists():
            putaway_rows = (
                AsnPutawayRecord.objects.filter(is_delete=False, qty__gt=0)
                .values("bin_name", "goods_code")
                .annotate(total_qty=Sum("qty"))
                .filter(total_qty__gt=0)
            )
            bin_meta = {
                b.bin_name: b
                for b in BinSet.objects.filter(is_delete=False)
            }
            latest_meta: dict[tuple[str, str], dict] = defaultdict(dict)
            for rec in AsnPutawayRecord.objects.filter(is_delete=False, qty__gt=0).order_by("-create_datetime"):
                key = (rec.bin_name, rec.goods_code)
                if key not in latest_meta:
                    latest_meta[key] = {
                        "goods_desc": rec.goods_desc,
                        "asn_code": rec.asn_code,
                        "bin_size": rec.bin_size,
                        "bin_property": rec.bin_property,
                        "creater": rec.creater,
                    }

            for row in putaway_rows:
                bname = row["bin_name"]
                gcode = row["goods_code"]
                total_qty = int(row["total_qty"] or 0)
                meta = latest_meta.get((bname, gcode), {})
                b_obj = bin_meta.get(bname)
                StockBin.objects.create(
                    bin_name=bname,
                    goods_code=gcode,
                    goods_desc=meta.get("goods_desc", ""),
                    goods_qty=total_qty,
                    bin_size=b_obj.bin_size if b_obj else meta.get("bin_size", ""),
                    bin_property=b_obj.bin_property if b_obj else meta.get("bin_property", ""),
                    asn_code=meta.get("asn_code", ""),
                    creater=meta.get("creater", "system"),
                )
                QtyRecorder.objects.create(
                    bin_name=bname,
                    goods_code=gcode,
                    goods_desc=meta.get("goods_desc", ""),
                    goods_qty=total_qty,
                    store_code=meta.get("asn_code", ""),
                    mode_code="BACKFILL",
                    creater="system",
                )
                created_bins += 1

        for b in BinSet.objects.filter(is_delete=False):
            self.refresh_bin_empty_label(b.bin_name)

        codes = set(
            StockBin.objects.filter(is_delete=False).values_list("goods_code", flat=True)
        ) | set(
            AsnDetail.objects.filter(is_delete=False).values_list("goods_code", flat=True)
        ) | set(
            StockList.objects.values_list("goods_code", flat=True)
        )
        sys_stock_svc = StockService(user=self.user, creater=self.creater or "system")
        sys_stock_svc.sync_multiple_goods_stock(codes)
        opening_res = sys_stock_svc.use(StockCostFifoService).init_opening_layers()
        return {
            "created_bins": created_bins,
            "synced_goods": len(codes),
            "opening_cost_layers": opening_res,
        }
