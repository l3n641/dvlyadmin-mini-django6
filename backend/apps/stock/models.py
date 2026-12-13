from django.db import models
from django.utils import timezone

from utils.models import CoreModel


def get_today():
    now = timezone.now()
    return timezone.localdate(now) if timezone.is_aware(now) else now.date()


class StockList(CoreModel):
    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述")
    goods_qty = models.BigIntegerField(default=0, verbose_name="总库存")
    on_hand_stock = models.BigIntegerField(default=0, verbose_name="现有库存")
    can_order_stock = models.BigIntegerField(default=0, verbose_name="可下单库存")
    ordered_stock = models.BigIntegerField(default=0, verbose_name="已下单库存")
    inspect_stock = models.BigIntegerField(default=0, verbose_name="质检库存")
    hold_stock = models.BigIntegerField(default=0, verbose_name="锁货库存")
    damage_stock = models.BigIntegerField(default=0, verbose_name="破损库存")
    asn_stock = models.BigIntegerField(default=0, verbose_name="到货通知库存")
    dn_stock = models.BigIntegerField(default=0, verbose_name="发货通知库存")
    pre_load_stock = models.BigIntegerField(default=0, verbose_name="预卸货库存")
    pre_sort_stock = models.BigIntegerField(default=0, verbose_name="预分拣库存")
    sorted_stock = models.BigIntegerField(default=0, verbose_name="已分拣库存")
    pick_stock = models.BigIntegerField(default=0, verbose_name="拣货库存")
    picked_stock = models.BigIntegerField(default=0, verbose_name="已拣货库存")
    back_order_stock = models.BigIntegerField(default=0, verbose_name="欠货库存")
    supplier = models.CharField(max_length=255, blank=True, default="", verbose_name="供应商")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除")

    class Meta:
        db_table = "stock_list"
        verbose_name = "库存列表"
        verbose_name_plural = verbose_name
        ordering = ["-update_datetime", "-id"]

    def __str__(self):
        return f"{self.goods_code} ({self.on_hand_stock})"


class StockBin(CoreModel):
    bin_name = models.CharField(max_length=255, db_index=True, verbose_name="库位名称")
    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述")
    goods_qty = models.BigIntegerField(default=0, verbose_name="库位数量")
    pick_qty = models.BigIntegerField(default=0, verbose_name="拣货数量")
    picked_qty = models.BigIntegerField(default=0, verbose_name="已拣货数量")
    bin_size = models.CharField(max_length=255, blank=True, default="", verbose_name="库位尺寸")
    bin_property = models.CharField(max_length=255, blank=True, default="", verbose_name="库位属性")
    asn_code = models.CharField(max_length=255, blank=True, default="", verbose_name="ASN单号")
    t_code = models.CharField(max_length=255, blank=True, default="", verbose_name="跟踪编码")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除")

    class Meta:
        db_table = "stock_bin"
        verbose_name = "库位库存"
        verbose_name_plural = verbose_name
        ordering = ["-update_datetime", "-id"]

    def __str__(self):
        return f"{self.bin_name} - {self.goods_code} ({self.goods_qty})"


class QtyRecorder(CoreModel):
    bin_name = models.CharField(max_length=255, blank=True, default="", verbose_name="库位名称")
    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述")
    goods_qty = models.BigIntegerField(default=0, verbose_name="变动数量")
    store_code = models.CharField(max_length=255, blank=True, default="", verbose_name="来源单号")
    mode_code = models.CharField(max_length=64, blank=True, default="", verbose_name="业务类型")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="操作人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除")

    class Meta:
        db_table = "stock_qty_recorder"
        verbose_name = "库存数量流水"
        verbose_name_plural = verbose_name
        ordering = ["-create_datetime", "-id"]


class CyclecountModeDay(CoreModel):
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="盘点人")
    cyclecount_status = models.BigIntegerField(default=0, db_index=True, verbose_name="盘点状态")
    bin_name = models.CharField(max_length=255, db_index=True, verbose_name="库位名称")
    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码")
    goods_qty = models.BigIntegerField(default=0, verbose_name="现有数量")
    physical_inventory = models.BigIntegerField(default=0, verbose_name="实盘数量")
    difference = models.BigIntegerField(default=0, verbose_name="差异数量")
    t_code = models.CharField(max_length=255, blank=True, default="", verbose_name="盘点编码")
    count_date = models.DateField(default=get_today, db_index=True, verbose_name="盘点日期")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除")

    class Meta:
        db_table = "stock_cyclecount_day"
        verbose_name = "动态盘点"
        verbose_name_plural = verbose_name
        ordering = ["bin_name", "goods_code", "-id"]


class ManualCyclecountMode(CoreModel):
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="盘点人")
    cyclecount_status = models.BigIntegerField(default=0, db_index=True, verbose_name="盘点状态")
    bin_name = models.CharField(max_length=255, db_index=True, verbose_name="库位名称")
    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码")
    goods_qty = models.BigIntegerField(default=0, verbose_name="现有数量")
    physical_inventory = models.BigIntegerField(default=0, verbose_name="实盘数量")
    difference = models.BigIntegerField(default=0, verbose_name="差异数量")
    t_code = models.CharField(max_length=255, blank=True, default="", verbose_name="盘点编码")
    count_date = models.DateField(default=get_today, db_index=True, verbose_name="盘点日期")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除")

    class Meta:
        db_table = "stock_manual_cyclecount"
        verbose_name = "单项盘点"
        verbose_name_plural = verbose_name
        ordering = ["bin_name", "goods_code", "-id"]


class StockCostLayer(CoreModel):
    """库存成本批次表（记录每批入库进货价及当前剩余库存，支撑 FIFO 成本核算）"""

    SOURCE_TYPE_ASN = "ASN"
    SOURCE_TYPE_OPENING = "OPENING"
    SOURCE_TYPE_ADJUST_IN = "ADJUST_IN"
    SOURCE_TYPE_RETURN = "RETURN"
    SOURCE_TYPE_CHOICES = (
        (SOURCE_TYPE_ASN, "采购入库"),
        (SOURCE_TYPE_OPENING, "期初库存"),
        (SOURCE_TYPE_ADJUST_IN, "盘盈入库"),
        (SOURCE_TYPE_RETURN, "退货入库"),
    )

    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述")
    source_type = models.CharField(
        max_length=32,
        choices=SOURCE_TYPE_CHOICES,
        default=SOURCE_TYPE_ASN,
        db_index=True,
        verbose_name="来源类型",
    )
    source_code = models.CharField(max_length=255, blank=True, default="", db_index=True, verbose_name="来源单号")
    source_detail_id = models.CharField(max_length=64, blank=True, default="", db_index=True, verbose_name="来源明细ID")
    supplier = models.CharField(max_length=255, blank=True, default="", verbose_name="供应商")
    unit_cost = models.FloatField(default=0, verbose_name="单位进货成本")
    in_qty = models.BigIntegerField(default=0, verbose_name="入库数量")
    remaining_qty = models.BigIntegerField(default=0, db_index=True, verbose_name="剩余库存数")
    in_datetime = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="入库时间")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="操作人")
    remark = models.CharField(max_length=255, blank=True, default="", verbose_name="备注")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除")

    class Meta:
        db_table = "stock_cost_layer"
        verbose_name = "库存成本批次"
        verbose_name_plural = verbose_name
        ordering = ["-in_datetime", "-id"]

    def __str__(self):
        return f"{self.goods_code} [{self.source_code}] unit={self.unit_cost} rem={self.remaining_qty}/{self.in_qty}"


class StockCostAllocation(CoreModel):
    """出库成本分摊明细表（记录每笔发货单按 FIFO 消耗的批次、成本与毛利）"""

    dn_code = models.CharField(max_length=255, db_index=True, verbose_name="发货单号")
    dn_detail_id = models.CharField(max_length=64, db_index=True, verbose_name="发货明细ID")
    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述")
    customer = models.CharField(max_length=255, blank=True, default="", verbose_name="客户")
    cost_layer = models.ForeignKey(
        StockCostLayer,
        on_delete=models.PROTECT,
        db_constraint=False,
        related_name="allocations",
        verbose_name="关联成本批次",
    )
    source_type = models.CharField(max_length=32, blank=True, default="", verbose_name="批次来源类型")
    source_code = models.CharField(max_length=255, blank=True, default="", verbose_name="批次来源单号")
    allocated_qty = models.BigIntegerField(default=0, verbose_name="消耗数量")
    unit_cost = models.FloatField(default=0, verbose_name="批次单位成本")
    total_cost = models.FloatField(default=0, verbose_name="分摊成本")
    sale_unit_price = models.FloatField(default=0, verbose_name="销售单价")
    sale_amount = models.FloatField(default=0, verbose_name="销售金额")
    gross_profit = models.FloatField(default=0, verbose_name="毛利")
    allocated_datetime = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="扣减时间")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="操作人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除")

    class Meta:
        db_table = "stock_cost_allocation"
        verbose_name = "出库成本分摊明细"
        verbose_name_plural = verbose_name
        ordering = ["-allocated_datetime", "-id"]

    def __str__(self):
        return f"{self.dn_code} - {self.goods_code} qty={self.allocated_qty} cost={self.total_cost}"
