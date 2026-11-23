# -*- coding: utf-8 -*-

"""
@Remark: 商品管理及供应商模型（参考 GreaterWMS 商品管理与供应商模块）
"""
from django.db import models
from utils.models import CoreModel


class GoodsUnit(CoreModel):
    """
    商品单位模型
    """
    goods_unit = models.CharField(max_length=255, verbose_name="商品单位", help_text="商品单位")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "goods_unit"
        verbose_name = "商品单位"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class GoodsClass(CoreModel):
    """
    商品类别模型（支持无限级父子分类）
    """
    goods_class = models.CharField(max_length=255, verbose_name="商品类别", help_text="商品类别")
    parent = models.ForeignKey(
        to="self",
        on_delete=models.CASCADE,
        default=None,
        verbose_name="上级类别",
        db_constraint=False,
        null=True,
        blank=True,
        related_name="children",
        help_text="上级类别",
    )
    sort = models.IntegerField(default=1, verbose_name="排序", help_text="显示排序")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "goods_class"
        verbose_name = "商品类别"
        verbose_name_plural = verbose_name
        ordering = ("sort", "-create_datetime")


class GoodsColor(CoreModel):
    """
    商品颜色模型
    """
    goods_color = models.CharField(max_length=255, verbose_name="商品颜色", help_text="商品颜色")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "goods_color"
        verbose_name = "商品颜色"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class GoodsBrand(CoreModel):
    """
    商品品牌模型
    """
    goods_brand = models.CharField(max_length=255, verbose_name="商品品牌", help_text="商品品牌")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "goods_brand"
        verbose_name = "商品品牌"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class GoodsShape(CoreModel):
    """
    商品形状模型
    """
    goods_shape = models.CharField(max_length=255, verbose_name="商品形状", help_text="商品形状")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "goods_shape"
        verbose_name = "商品形状"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class GoodsSpecs(CoreModel):
    """
    商品规格模型
    """
    goods_specs = models.CharField(max_length=255, verbose_name="商品规格", help_text="商品规格")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "goods_specs"
        verbose_name = "商品规格"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class GoodsOrigin(CoreModel):
    """
    商品产地模型
    """
    goods_origin = models.CharField(max_length=255, verbose_name="商品产地", help_text="商品产地")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "goods_origin"
        verbose_name = "商品产地"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class Supplier(CoreModel):
    """
    供应商模型
    """
    supplier_name = models.CharField(max_length=255, verbose_name="供应商名称", help_text="供应商名称")
    supplier_city = models.CharField(max_length=255, verbose_name="所在城市", help_text="所在城市")
    supplier_address = models.CharField(max_length=255, verbose_name="地址", help_text="详细地址")
    supplier_contact = models.CharField(max_length=255, verbose_name="联系方式", help_text="联系方式")
    supplier_manager = models.CharField(max_length=255, verbose_name="负责人", help_text="负责人")
    supplier_level = models.BigIntegerField(default=1, verbose_name="供应商等级", help_text="供应商等级")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "supplier"
        verbose_name = "供应商"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class Goods(CoreModel):
    """
    商品列表模型
    """
    goods_code = models.CharField(max_length=255, verbose_name="商品编码", help_text="商品编码")
    spu = models.CharField(max_length=255, blank=True, default="", verbose_name="SPU", help_text="商品SPU")
    goods_desc = models.CharField(max_length=255, blank=True, default="", verbose_name="商品描述", help_text="商品描述")
    goods_supplier = models.CharField(max_length=500, verbose_name="供应商", help_text="供应商名称")
    goods_suppliers = models.JSONField(default=list, blank=True, verbose_name="供应商列表", help_text="供应商名称列表")
    goods_weight = models.FloatField(default=0, verbose_name="商品重量(单位:克)", help_text="商品重量(单位:克)")
    goods_w = models.FloatField(default=0, verbose_name="商品长度(单位:毫米)", help_text="商品长度(单位:毫米)")
    goods_d = models.FloatField(default=0, verbose_name="商品宽度(单位:毫米)", help_text="商品宽度(单位:毫米)")
    goods_h = models.FloatField(default=0, verbose_name="商品高度(单位:毫米)", help_text="商品高度(单位:毫米)")
    unit_volume = models.FloatField(default=0, verbose_name="最小单位体积", help_text="最小单位体积(立方米)")
    goods_unit = models.CharField(max_length=255, verbose_name="商品单位", help_text="商品单位")
    goods_class = models.CharField(max_length=255, verbose_name="商品类别", help_text="商品类别")
    goods_brand = models.CharField(max_length=255, verbose_name="商品品牌", help_text="商品品牌")
    goods_color = models.CharField(max_length=255, blank=True, default="", verbose_name="商品颜色", help_text="商品颜色")
    goods_shape = models.CharField(max_length=255, blank=True, default="", verbose_name="商品形状", help_text="商品形状")
    goods_specs = models.CharField(max_length=255, verbose_name="商品规格", help_text="商品规格")
    spec_attrs = models.JSONField(default=dict, blank=True, verbose_name="变体属性键值", help_text="结构化多维变体属性键值对（供多平台刊登），如 {'颜色': '黑色', '插头': '欧规'}")
    goods_origin = models.CharField(max_length=255, verbose_name="商品产地", help_text="商品产地")
    safety_stock = models.BigIntegerField(default=0, verbose_name="安全库存", help_text="安全库存")
    goods_cost = models.FloatField(default=0, verbose_name="商品成本", help_text="商品成本")
    goods_price = models.FloatField(default=0, verbose_name="商品价格", help_text="商品价格")
    goods_barcode = models.CharField(max_length=255, blank=True, default="", verbose_name="商品条形码", help_text="商品条形码")
    goods_image = models.CharField(max_length=500, blank=True, default="", verbose_name="商品主图", help_text="商品主图URL")
    goods_images = models.JSONField(default=list, blank=True, verbose_name="商品图片列表", help_text="商品图片URL列表")
    bar_code = models.CharField(max_length=255, blank=True, default="", verbose_name="条码标识", help_text="条码标识")
    is_delete = models.BooleanField(default=False, verbose_name="是否逻辑删除", help_text="是否逻辑删除")

    class Meta:
        db_table = "goods"
        verbose_name = "商品列表"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)
