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
