# -*- coding: utf-8 -*-

"""
@Remark: 发货管理模型（参考 GreaterWMS dn / customer / driver 模块）
"""
from django.db import models
from utils.models import CoreModel


class Customer(CoreModel):
    """
    客户模型（参考 GreaterWMS customer）
    """
    customer_name = models.CharField(max_length=255, verbose_name="客户名称", help_text="客户名称")
    customer_city = models.CharField(max_length=255, blank=True, default="", verbose_name="所在城市", help_text="所在城市")
    customer_address = models.CharField(max_length=255, blank=True, default="", verbose_name="详细地址", help_text="详细地址")
    customer_contact = models.CharField(max_length=255, blank=True, default="", verbose_name="联系方式", help_text="联系方式")
    customer_manager = models.CharField(max_length=255, blank=True, default="", verbose_name="负责人", help_text="负责人")
    customer_level = models.BigIntegerField(default=1, verbose_name="客户等级", help_text="客户等级")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "customer"
        verbose_name = "客户"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class Driver(CoreModel):
    """
    司机模型（参考 GreaterWMS driver）
    """
    driver_name = models.CharField(max_length=255, verbose_name="司机姓名", help_text="司机姓名")
    license_plate = models.CharField(max_length=255, blank=True, default="", verbose_name="车牌号", help_text="车牌号")
    contact = models.CharField(max_length=255, blank=True, default="", verbose_name="联系方式", help_text="联系方式")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "driver"
        verbose_name = "司机"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class DispatchList(CoreModel):
    """
    装车派送记录模型（参考 GreaterWMS dispatchlist）
    """
    driver_name = models.CharField(max_length=255, verbose_name="司机姓名", help_text="司机姓名")
    dn_code = models.CharField(max_length=255, db_index=True, verbose_name="发货单号", help_text="发货单号")
    contact = models.CharField(max_length=255, blank=True, default="", verbose_name="联系方式", help_text="联系方式")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "dispatch_list"
        verbose_name = "派车记录"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class DnList(CoreModel):
    """
    发货单主表模型（参考 GreaterWMS dnlist）
    dn_status: 1=预发货单, 2=新发货单, 3=待拣货, 4=已拣货, 5=已发货, 6=已签收
    """
    dn_code = models.CharField(max_length=255, unique=True, verbose_name="发货单号", help_text="发货单号")
    dn_status = models.BigIntegerField(default=1, db_index=True, verbose_name="发货单状态", help_text="发货单状态")
    total_weight = models.FloatField(default=0, verbose_name="总重量(kg)", help_text="总重量(单位:千克)")
    total_volume = models.FloatField(default=0, verbose_name="总体积(m³)", help_text="总体积(单位:立方米)")
    total_cost = models.FloatField(default=0, verbose_name="总金额", help_text="总金额")
    total_fifo_cost = models.FloatField(default=0, verbose_name="FIFO总成本", help_text="先进先出总成本")
    total_gross_profit = models.FloatField(default=0, verbose_name="总毛利", help_text="发货单总毛利")
    customer = models.CharField(max_length=255, blank=True, default="", verbose_name="客户", help_text="客户名称")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    bar_code = models.CharField(max_length=255, blank=True, default="", verbose_name="条码标识", help_text="条码标识")
    back_order_label = models.BooleanField(default=False, db_index=True, verbose_name="欠货标识", help_text="是否欠货订单")
    wave_code = models.CharField(max_length=255, blank=True, default="", db_index=True, verbose_name="波次单号", help_text="关联波次拣货单号")
    transportation_fee = models.JSONField(default=dict, blank=True, verbose_name="预估运费", help_text="预估运费")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "dn_list"
        verbose_name = "发货单"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime", "-id")


class DnDetail(CoreModel):
    """
    发货单明细模型（参考 GreaterWMS dndetail）
    """
    dn_code = models.CharField(max_length=255, db_index=True, verbose_name="发货单号", help_text="发货单号")
    dn_status = models.BigIntegerField(default=1, db_index=True, verbose_name="发货单状态", help_text="发货单状态")
    customer = models.CharField(max_length=255, blank=True, default="", verbose_name="客户", help_text="客户名称")
    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码", help_text="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述", help_text="商品描述")
    goods_image = models.CharField(max_length=500, blank=True, default="", verbose_name="商品主图", help_text="商品主图URL")
    goods_qty = models.BigIntegerField(default=0, verbose_name="订单数量", help_text="订单数量")
    pick_qty = models.BigIntegerField(default=0, verbose_name="待拣货数量", help_text="待拣货数量")
    picked_qty = models.BigIntegerField(default=0, verbose_name="已拣货数量", help_text="已拣货数量")
    intransit_qty = models.BigIntegerField(default=0, verbose_name="已发货数量", help_text="已发货数量")
    delivery_actual_qty = models.BigIntegerField(default=0, verbose_name="实际到货数量", help_text="实际到货数量")
    delivery_shortage_qty = models.BigIntegerField(default=0, verbose_name="到货短少", help_text="到货短少数量")
    delivery_more_qty = models.BigIntegerField(default=0, verbose_name="多到货", help_text="多到货数量")
    delivery_damage_qty = models.BigIntegerField(default=0, verbose_name="到货破损", help_text="到货破损数量")
    goods_weight = models.FloatField(default=0, verbose_name="商品重量(kg)", help_text="商品重量(单位:千克)")
    goods_volume = models.FloatField(default=0, verbose_name="商品体积(m³)", help_text="商品体积(单位:立方米)")
    sale_price = models.FloatField(null=True, blank=True, default=None, verbose_name="销售单价", help_text="销售单价")
    goods_cost = models.FloatField(default=0, verbose_name="商品金额", help_text="商品金额")
    fifo_cost = models.FloatField(default=0, verbose_name="FIFO成本", help_text="先进先出分摊成本")
    gross_profit = models.FloatField(default=0, verbose_name="毛利", help_text="商品毛利(销售金额-FIFO成本)")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    back_order_label = models.BooleanField(default=False, db_index=True, verbose_name="欠货标识", help_text="是否欠货订单")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "dn_detail"
        verbose_name = "发货单明细"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime", "-id")


class PickingList(CoreModel):
    """
    拣货单明细模型（参考 GreaterWMS pickinglist）
    picking_status: 0=待拣货, 1=已拣货
    """
    dn_code = models.CharField(max_length=255, db_index=True, verbose_name="发货单号", help_text="发货单号")
    bin_name = models.CharField(max_length=255, db_index=True, verbose_name="库位名称", help_text="库位名称")
    goods_code = models.CharField(max_length=255, db_index=True, verbose_name="商品编码", help_text="商品编码")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述", help_text="商品描述")
    picking_status = models.SmallIntegerField(default=0, db_index=True, verbose_name="拣货状态", help_text="拣货状态: 0=待拣货, 1=已拣货")
    pick_qty = models.BigIntegerField(default=0, verbose_name="待拣货数量", help_text="待拣货数量")
    picked_qty = models.BigIntegerField(default=0, verbose_name="已拣货数量", help_text="已拣货数量")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    t_code = models.CharField(max_length=255, blank=True, default="", verbose_name="事务编码", help_text="关联库位库存编码")
    wave_code = models.CharField(max_length=255, blank=True, default="", db_index=True, verbose_name="波次单号", help_text="关联波次拣货单号")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "picking_list"
        verbose_name = "拣货单明细"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime", "-id")


class WavePick(CoreModel):
    """
    波次拣货主表模型
    wave_status: 1=待拣货, 2=已完成, 3=已取消
    """
    wave_code = models.CharField(max_length=255, unique=True, verbose_name="波次单号", help_text="波次单号")
    wave_status = models.SmallIntegerField(default=1, db_index=True, verbose_name="波次状态", help_text="波次状态: 1=待拣货, 2=已完成, 3=已取消")
    dn_count = models.BigIntegerField(default=0, verbose_name="发货单数", help_text="包含发货单数量")
    sku_count = models.BigIntegerField(default=0, verbose_name="商品种类数", help_text="包含商品SKU种类数")
    total_pick_qty = models.BigIntegerField(default=0, verbose_name="总待拣数量", help_text="波次总待拣货数量")
    total_picked_qty = models.BigIntegerField(default=0, verbose_name="总已拣数量", help_text="波次总已拣货数量")
    customer_summary = models.CharField(max_length=500, blank=True, default="", verbose_name="关联客户", help_text="关联客户汇总")
    dn_codes_summary = models.CharField(max_length=1000, blank=True, default="", verbose_name="关联发货单", help_text="关联发货单号汇总")
    remark = models.CharField(max_length=255, blank=True, default="", verbose_name="备注", help_text="备注")
    creater = models.CharField(max_length=255, blank=True, default="", verbose_name="创建人", help_text="创建人")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "wave_pick"
        verbose_name = "波次拣货"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime", "-id")
