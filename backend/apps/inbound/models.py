# -*- coding: utf-8 -*-

"""
@Remark: 收货管理模型（参考 GreaterWMS asn 模块）
"""
from django.db import models
from utils.models import CoreModel


class AsnList(CoreModel):
    """
    到货通知书主表模型（参考 GreaterWMS asnlist）
    asn_status: 1=待到货, 2=待卸货, 3=待分拣, 4=已分拣(待上架), 5=收货完成
    """
    asn_code = models.CharField(max_length=255, unique=True, verbose_name="到货通知书单号", help_text="到货通知书单号")
    asn_status = models.BigIntegerField(default=1, verbose_name="到货通知书状态", help_text="到货通知书状态")
    total_weight = models.FloatField(default=0, verbose_name="总重量(kg)", help_text="总重量(单位:千克)")
    total_volume = models.FloatField(default=0, verbose_name="总体积(m³)", help_text="总体积(单位:立方米)")
    total_cost = models.FloatField(default=0, verbose_name="总成本", help_text="总成本")
    supplier = models.CharField(max_length=255, blank=True, default="", verbose_name="供应商", help_text="供应商名称")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    bar_code = models.CharField(max_length=255, blank=True, default="", verbose_name="条码标识", help_text="条码标识")
    transportation_fee = models.JSONField(default=dict, blank=True, verbose_name="预估运费", help_text="预估运费")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "asn_list"
        verbose_name = "到货通知书"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class AsnDetail(CoreModel):
    """
    到货通知书明细模型（参考 GreaterWMS asndetail）
    """
    asn_code = models.CharField(max_length=255, db_index=True, verbose_name="到货通知书单号", help_text="到货通知书单号")
    asn_status = models.BigIntegerField(default=1, verbose_name="到货通知书状态", help_text="到货通知书状态")
    supplier = models.CharField(max_length=255, blank=True, default="", verbose_name="供应商", help_text="供应商名称")
    goods_code = models.CharField(max_length=255, verbose_name="商品编码", help_text="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述", help_text="商品描述")
    goods_image = models.CharField(max_length=500, blank=True, default="", verbose_name="商品主图", help_text="商品主图URL")
    goods_qty = models.BigIntegerField(default=0, verbose_name="到货通知书数量", help_text="到货通知书数量")
    goods_actual_qty = models.BigIntegerField(default=0, verbose_name="实际到货数量", help_text="实际到货数量")
    sorted_qty = models.BigIntegerField(default=0, verbose_name="已入库数量", help_text="已入库数量")
    goods_shortage_qty = models.BigIntegerField(default=0, verbose_name="到货短少数量", help_text="到货短少数量")
    goods_more_qty = models.BigIntegerField(default=0, verbose_name="多到货数量", help_text="多到货数量")
    goods_damage_qty = models.BigIntegerField(default=0, verbose_name="到货破损数量", help_text="到货破损数量")
    goods_weight = models.FloatField(default=0, verbose_name="商品重量(kg)", help_text="商品重量(单位:千克)")
    goods_volume = models.FloatField(default=0, verbose_name="商品体积(m³)", help_text="商品体积(单位:立方米)")
    purchase_price = models.FloatField(null=True, blank=True, default=None, verbose_name="进货价格", help_text="进货单价")
    goods_cost = models.FloatField(default=0, verbose_name="商品成本", help_text="商品成本")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "asn_detail"
        verbose_name = "到货通知书明细"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class AsnPutawayRecord(CoreModel):
    """
    收货上架记录模型（记录已分拣商品移入库位明细）
    """
    asn_code = models.CharField(max_length=255, db_index=True, verbose_name="到货通知书单号", help_text="到货通知书单号")
    asn_detail_id = models.CharField(max_length=64, verbose_name="ASN明细ID", help_text="ASN明细ID")
    goods_code = models.CharField(max_length=255, verbose_name="商品编码", help_text="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述", help_text="商品描述")
    goods_image = models.CharField(max_length=500, blank=True, default="", verbose_name="商品主图", help_text="商品主图URL")
    bin_name = models.CharField(max_length=255, verbose_name="库位名称", help_text="库位名称")
    bin_size = models.CharField(max_length=255, blank=True, default="", verbose_name="库位尺寸", help_text="库位尺寸")
    bin_property = models.CharField(max_length=64, blank=True, default="", verbose_name="库位属性", help_text="库位属性")
    qty = models.BigIntegerField(default=0, verbose_name="上架数量", help_text="上架数量")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="操作人", help_text="操作人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "asn_putaway_record"
        verbose_name = "收货上架记录"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)
