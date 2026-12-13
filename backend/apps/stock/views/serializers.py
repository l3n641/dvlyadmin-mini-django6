# -*- coding: utf-8 -*-

from collections import defaultdict

from rest_framework import serializers

from apps.stock.models import (
    CyclecountModeDay,
    ManualCyclecountMode,
    QtyRecorder,
    StockBin,
    StockCostAllocation,
    StockCostLayer,
    StockList,
)
from apps.warehouse.models import BinSet
from utils.serializers import CustomModelSerializer


class StockListSerializer(CustomModelSerializer):
    """库存列表序列化器"""

    class Meta:
        model = StockList
        fields = [
            "id",
            "goods_code",
            "goods_desc",
            "goods_qty",
            "on_hand_stock",
            "can_order_stock",
            "ordered_stock",
            "inspect_stock",
            "hold_stock",
            "damage_stock",
            "asn_stock",
            "dn_stock",
            "pre_load_stock",
            "pre_sort_stock",
            "sorted_stock",
            "pick_stock",
            "picked_stock",
            "back_order_stock",
            "supplier",
            "creater",
            "create_datetime",
            "update_datetime",
        ]


class StockBinSerializer(CustomModelSerializer):
    """库位库存序列化器"""

    available_qty = serializers.SerializerMethodField()

    class Meta:
        model = StockBin
        fields = [
            "id",
            "bin_name",
            "goods_code",
            "goods_desc",
            "goods_qty",
            "pick_qty",
            "picked_qty",
            "available_qty",
            "bin_size",
            "bin_property",
            "asn_code",
            "t_code",
            "creater",
            "create_datetime",
            "update_datetime",
        ]

    def get_available_qty(self, obj):
        return max(0, int(obj.goods_qty or 0) - int(obj.pick_qty or 0))


class StockBinMoveSerializer(serializers.Serializer):
    """库位间移库参数序列化器"""

    bin_name = serializers.CharField(max_length=255, required=True, allow_blank=False)
    move_qty = serializers.IntegerField(min_value=1, required=True)


class BinStockStatusSerializer(CustomModelSerializer):
    """空库位 / 有货库位序列化器"""

    creater = serializers.SerializerMethodField()
    stored_goods = serializers.SerializerMethodField()
    total_goods_qty = serializers.SerializerMethodField()

    class Meta:
        model = BinSet
        fields = [
            "id",
            "bin_name",
            "bin_size",
            "bin_property",
            "empty_label",
            "creater",
            "stored_goods",
            "total_goods_qty",
            "create_datetime",
            "update_datetime",
        ]

    def get_creater(self, obj):
        if obj.creator:
            return getattr(obj.creator, "name", "") or getattr(obj.creator, "username", "") or ""
        return ""

    def _get_bin_goods_map(self) -> dict[str, list[dict]]:
        cached = self.context.get("_bin_goods_map")
        if cached is not None:
            return cached
        rows = (
            StockBin.objects.filter(is_delete=False, goods_qty__gt=0)
            .values("bin_name", "goods_code", "goods_desc", "goods_qty")
            .order_by("bin_name", "goods_code")
        )
        mapping: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            mapping[row["bin_name"]].append(
                {
                    "goods_code": row["goods_code"],
                    "goods_desc": row["goods_desc"] or "",
                    "qty": int(row["goods_qty"] or 0),
                }
            )
        result = dict(mapping)
        self.context["_bin_goods_map"] = result
        return result

    def get_stored_goods(self, obj):
        if obj.empty_label:
            return []
        return self._get_bin_goods_map().get(obj.bin_name, [])

    def get_total_goods_qty(self, obj):
        if obj.empty_label:
            return 0
        return sum(item["qty"] for item in self._get_bin_goods_map().get(obj.bin_name, []))


class CyclecountModeDaySerializer(CustomModelSerializer):
    """动态盘点 & 盘点记录序列化器"""

    class Meta:
        model = CyclecountModeDay
        fields = [
            "id",
            "creater",
            "cyclecount_status",
            "bin_name",
            "goods_code",
            "goods_qty",
            "physical_inventory",
            "difference",
            "t_code",
            "count_date",
            "create_datetime",
            "update_datetime",
        ]


class ManualCyclecountModeSerializer(CustomModelSerializer):
    """单项盘点 & 单项盘点记录序列化器"""

    class Meta:
        model = ManualCyclecountMode
        fields = [
            "id",
            "creater",
            "cyclecount_status",
            "bin_name",
            "goods_code",
            "goods_qty",
            "physical_inventory",
            "difference",
            "t_code",
            "count_date",
            "create_datetime",
            "update_datetime",
        ]


class QtyRecorderSerializer(CustomModelSerializer):
    """库存数量变更流水序列化器"""

    class Meta:
        model = QtyRecorder
        fields = [
            "id",
            "bin_name",
            "goods_code",
            "goods_desc",
            "goods_qty",
            "store_code",
            "mode_code",
            "creater",
            "create_datetime",
            "update_datetime",
        ]


SOURCE_TYPE_LABEL_MAP = dict(StockCostLayer.SOURCE_TYPE_CHOICES)


class StockCostLayerSerializer(CustomModelSerializer):
    """库存成本批次序列化器"""

    source_type_label = serializers.SerializerMethodField()
    remaining_value = serializers.SerializerMethodField()
    consumed_qty = serializers.SerializerMethodField()

    class Meta:
        model = StockCostLayer
        fields = [
            "id",
            "goods_code",
            "goods_desc",
            "source_type",
            "source_type_label",
            "source_code",
            "source_detail_id",
            "supplier",
            "unit_cost",
            "in_qty",
            "consumed_qty",
            "remaining_qty",
            "remaining_value",
            "in_datetime",
            "creater",
            "remark",
            "create_datetime",
            "update_datetime",
        ]

    def get_source_type_label(self, obj):
        return SOURCE_TYPE_LABEL_MAP.get(obj.source_type, obj.source_type)

    def get_consumed_qty(self, obj):
        return max(0, int(obj.in_qty or 0) - int(obj.remaining_qty or 0))

    def get_remaining_value(self, obj):
        return round(float(obj.remaining_qty or 0) * float(obj.unit_cost or 0), 2)


class StockCostAllocationSerializer(CustomModelSerializer):
    """出库成本分摊明细序列化器"""

    source_type_label = serializers.SerializerMethodField()
    gross_margin_rate = serializers.SerializerMethodField()

    class Meta:
        model = StockCostAllocation
        fields = [
            "id",
            "dn_code",
            "dn_detail_id",
            "goods_code",
            "goods_desc",
            "customer",
            "cost_layer",
            "source_type",
            "source_type_label",
            "source_code",
            "allocated_qty",
            "unit_cost",
            "total_cost",
            "sale_unit_price",
            "sale_amount",
            "gross_profit",
            "gross_margin_rate",
            "allocated_datetime",
            "creater",
            "create_datetime",
            "update_datetime",
        ]

    def get_source_type_label(self, obj):
        return SOURCE_TYPE_LABEL_MAP.get(obj.source_type, obj.source_type)

    def get_gross_margin_rate(self, obj):
        sale_amount = float(obj.sale_amount or 0)
        if sale_amount <= 0:
            return 0.0
        return round((float(obj.gross_profit or 0) / sale_amount) * 100.0, 2)
