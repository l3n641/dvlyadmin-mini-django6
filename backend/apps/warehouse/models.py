# -*- coding: utf-8 -*-

"""
@Remark: 仓库管理模型（参考 GreaterWMS 仓库设置模块，支持多仓库）
"""
from django.db import models
from utils.models import CoreModel


class Warehouse(CoreModel):
    """
    仓库设置模型（支持多仓库）
    """
    warehouse_name = models.CharField(max_length=45, verbose_name="仓库名称", help_text="仓库名称")
    warehouse_city = models.CharField(max_length=255, verbose_name="所在城市", help_text="所在城市")
    warehouse_address = models.CharField(max_length=255, verbose_name="地址", help_text="地址")
    warehouse_contact = models.CharField(max_length=255, verbose_name="联系方式", help_text="联系方式")
    warehouse_manager = models.CharField(max_length=255, verbose_name="负责人", help_text="负责人")
    square_measure = models.CharField(max_length=100, null=True, blank=True, default="", verbose_name="可用面积", help_text="可用面积")
    is_published = models.BooleanField(default=False, verbose_name="是否发布", help_text="是否发布")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "warehouse"
        verbose_name = "仓库设置"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class BinSize(CoreModel):
    """
    库位尺寸模型（全局通用）
    """
    bin_size = models.CharField(max_length=255, verbose_name="库位尺寸", help_text="库位尺寸名称")
    bin_size_w = models.FloatField(default=0, verbose_name="库位长度(单位:毫米)", help_text="库位长度(单位:毫米)")
    bin_size_d = models.FloatField(default=0, verbose_name="库位宽度(单位:毫米)", help_text="库位宽度(单位:毫米)")
    bin_size_h = models.FloatField(default=0, verbose_name="库位高度(单位:毫米)", help_text="库位高度(单位:毫米)")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "bin_size"
        verbose_name = "库位尺寸"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class BinProperty(CoreModel):
    """
    库位属性模型（预置4种默认属性，同时支持自定义扩展）
    """
    bin_property = models.CharField(max_length=64, verbose_name="库位属性", help_text="库位属性名称")
    bin_property_code = models.CharField(max_length=64, null=True, blank=True, default="", verbose_name="属性编码", help_text="属性编码")
    is_default = models.BooleanField(default=False, verbose_name="是否内置", help_text="是否系统内置属性")
    remark = models.CharField(max_length=255, null=True, blank=True, default="", verbose_name="备注", help_text="备注")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "bin_property"
        verbose_name = "库位属性"
        verbose_name_plural = verbose_name
        ordering = ("create_datetime",)


class BinSet(CoreModel):
    """
    库位设置模型（关联所属仓库）
    """
    warehouse = models.ForeignKey(
        to=Warehouse,
        on_delete=models.CASCADE,
        db_constraint=False,
        null=True,
        blank=True,
        related_name="bin_sets",
        verbose_name="所属仓库",
        help_text="所属仓库",
    )
    bin_name = models.CharField(max_length=255, verbose_name="库位名称", help_text="库位名称")
    bin_size = models.CharField(max_length=255, verbose_name="库位尺寸", help_text="库位尺寸")
    bin_property = models.CharField(max_length=64, verbose_name="库位属性", help_text="库位属性")
    empty_label = models.BooleanField(default=True, verbose_name="空库位标识", help_text="空库位标识")
    bar_code = models.CharField(max_length=255, blank=True, default="", verbose_name="条码标识", help_text="条码标识")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "bin_set"
        verbose_name = "库位设置"
        verbose_name_plural = verbose_name
        ordering = ("bin_name",)
